import sqlite3
import hashlib
import hmac
import secrets
import time
from contextlib import contextmanager

DB_NAME = "AbuBank.db" # Название базы данных

def get_connection():
    """ Функция для работы с базой """
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_cursor(commit: bool = False):
    """ Контекстный менеджер для удобного пользования через with """
    conn = get_connection()
    try:
        cur = conn.cursor()
        yield cur
        if commit:
            conn.commit()
    except Exception:
        if commit:
            conn.rollback()
        raise
    finally:
        conn.close()

def _hash_password(password):
    rounds = 600_000
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds)
    return f"pbkdf2_sha256${rounds}${salt.hex()}${digest.hex()}"


def _verify_password(password, encoded):
    try:
        scheme, rounds, salt, expected = encoded.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(rounds)).hex()
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def log_create_table():
    with db_cursor(commit=True) as cur:
        cur.execute("CREATE TABLE IF NOT EXISTS log (id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT, log TEXT NOT NULL, password TEXT NOT NULL)")
        cur.execute("CREATE TABLE IF NOT EXISTS auth_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        if not cur.execute("SELECT 1 FROM auth_settings WHERE key = 'secret'").fetchone():
            cur.execute("INSERT INTO auth_settings (key, value) VALUES ('secret', ?)", (secrets.token_hex(32),))
        for row in cur.execute("SELECT id, password FROM log").fetchall():
            if not row["password"].startswith("pbkdf2_sha256$"):
                cur.execute("UPDATE log SET password = ? WHERE id = ?", (_hash_password(row["password"]), row["id"]))


def get_legacy_owner_id():
    with db_cursor() as cur:
        row=cur.execute("SELECT MIN(id) AS id FROM log").fetchone()
        return row["id"] if row else None

def get_account_id(username):
    with db_cursor() as cur:
        row=cur.execute("SELECT MIN(id) AS id FROM log WHERE log=?",(username,)).fetchone()
        return row["id"] if row else None

def create_account(username, password):
    with db_cursor(commit=True) as cur:
        if cur.execute("SELECT 1 FROM log WHERE log = ? LIMIT 1", (username,)).fetchone():
            return False
        cur.execute("INSERT INTO log (log, password) VALUES (?, ?)", (username, _hash_password(password)))
        return True


def create_session_token(account_id):
    with db_cursor(commit=True) as cur:
        cur.execute("CREATE TABLE IF NOT EXISTS auth_settings (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
        row=cur.execute("SELECT value FROM auth_settings WHERE key='secret'").fetchone()
        if row: secret=row["value"]
        else:
            secret=secrets.token_hex(32)
            cur.execute("INSERT INTO auth_settings VALUES ('secret',?)",(secret,))
    payload=f"{account_id}.{int(time.time())}"
    signature=hmac.new(secret.encode(),payload.encode(),hashlib.sha256).hexdigest()
    return payload+"."+signature

def get_session_account_id(token):
    try:
        account_id,issued,signature=token.split(".",2)
        with db_cursor() as cur:
            row=cur.execute("SELECT value FROM auth_settings WHERE key='secret'").fetchone()
            exists=cur.execute("SELECT 1 FROM log WHERE id=?",(int(account_id),)).fetchone()
        if not row or not exists: return None
        payload=f"{account_id}.{issued}"
        expected=hmac.new(row["value"].encode(),payload.encode(),hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature,expected) or time.time()-int(issued)>2592000: return None
        return int(account_id)
    except (ValueError,TypeError,AttributeError): return None

def migrate_legacy_profiles(owner_id):
    if owner_id is None: return
    with db_cursor(commit=True) as cur:
        for table in ("profile","about_me"):
            cols={r["name"] for r in cur.execute(f"PRAGMA table_info({table})")}
            if "account_id" not in cols: cur.execute(f"ALTER TABLE {table} ADD COLUMN account_id INTEGER")
            cur.execute(f"UPDATE {table} SET account_id=? WHERE account_id IS NULL",(owner_id,))

def authenticate_account(username, password):
    with db_cursor() as cur:
        rows = cur.execute("SELECT password FROM log WHERE log = ? ORDER BY id DESC", (username,)).fetchall()
    return any(_verify_password(password, row["password"]) for row in rows)


def about_me():
    with db_cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS about_me (id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT, about_me TEXT NOT NULL, account_id INTEGER)""")

def add_am(account_id,text):
    with db_cursor(commit=True) as cur:
        cur.execute("INSERT INTO about_me (about_me,account_id) VALUES (?,?)", (text,account_id))

def update_am(account_id,text):
    with db_cursor(commit=True) as cur:
        cur.execute(
            """UPDATE about_me SET about_me = ? WHERE account_id = ?""",(text,account_id)
        )
def get_am(account_id):
    with db_cursor() as cur:
        cur.execute("SELECT * FROM about_me WHERE account_id = ? ORDER BY id DESC LIMIT 1", (account_id,))
        return cur.fetchone()

def profile_table():
    with db_cursor() as cur:
        cur.execute('''
        CREATE TABLE IF NOT EXISTS profile (
        id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        surname TEXT NOT NULL,
        age INTEGER NOT NULL,
        balance INTEGER NOT NULL,
        currency TEXT NOT NULL, account_id INTEGER)''')

def add_profile(account_id: int, name: str, surname: str, age: int, balance: int, currency: str):
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO profile (name, surname, age, balance, currency, account_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, surname, age, balance, currency, account_id),
        )


def add_log(log: str, password: str):
    return create_account(log, password)

def get_profile(account_id):
    with db_cursor() as cur:
        cur.execute("SELECT * FROM profile WHERE account_id = ? ORDER BY id DESC LIMIT 1", (account_id,))
        return cur.fetchone()

def delete_log(log: str):
    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM log WHERE log = ?", (log,))

def delete_profile():
    with db_cursor() as cur:
        cur.execute("DELETE FROM profile")


