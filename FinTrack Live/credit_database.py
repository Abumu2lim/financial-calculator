import sqlite3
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


def ipoteca_create_db():
    with db_cursor(commit=True) as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS ipoteca (
                id INTEGER PRIMARY KEY,
                name_of_ipoteca TEXT NOT NULL,
                sum_of_house INTEGER NOT NULL,
                first_sum INTEGER NOT NULL,
                type_of_ipoteca TEXT NOT NULL,
                interest_rate REAL NOT NULL,
                commission INTEGER NOT NULL,
                time_of_ipoteca INTEGER NOT NULL,
                special TEXT NOT NULL
            )
        """)
        _ensure_status_column(cur, "ipoteca")
        _ensure_account_column(cur, "ipoteca")


def add_ipoteca(account_id, name, summ, first, type_, interest, commission, time, special):
    with db_cursor(commit=True) as cur:
        cur.execute("""
            INSERT INTO ipoteca (
                name_of_ipoteca,
                sum_of_house,
                first_sum,
                type_of_ipoteca,
                interest_rate,
                commission,
                time_of_ipoteca,
                special, account_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, summ, first, type_, interest, commission, time, special, account_id))


def credit_create_db():
    """ Создание таблицы credit в базе данных AbuBank """
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS credit (
                id INTEGER PRIMARY KEY,
                name TEXT,
                number INTEGER,
                procent INTEGER,
                time INTEGER,
                type_of_credit TEXT,
                special TEXT
            )
            """
        )
        _ensure_status_column(cur, "credit")
        _ensure_account_column(cur, "credit")

def add_credit(
        account_id:int,
        name:str,
        number:int,
        procent:int,
        time:int,
        type_of_credit:str,
        special:str
):
    with db_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO credit (name,number,procent,time,type_of_credit,special,account_id) VALUES (?,?,?,?,?,?,?)",
            (name,number,procent,time,type_of_credit,special,account_id)
        )

def _ensure_account_column(cur, table_name):
    columns = {row["name"] for row in cur.execute(f"PRAGMA table_info({table_name})")}
    if "account_id" not in columns:
        cur.execute(f"ALTER TABLE {table_name} ADD COLUMN account_id INTEGER")


def migrate_legacy_products(owner_id):
    if owner_id is None:
        return
    with db_cursor(commit=True) as cur:
        cur.execute("UPDATE credit SET account_id = ? WHERE account_id IS NULL", (owner_id,))
        cur.execute("UPDATE ipoteca SET account_id = ? WHERE account_id IS NULL", (owner_id,))


def _ensure_status_column(cur, table_name):
    columns = {row["name"] for row in cur.execute(f"PRAGMA table_info({table_name})")}
    if "status" not in columns:
        cur.execute(
            f"ALTER TABLE {table_name} ADD COLUMN status TEXT NOT NULL DEFAULT 'active'"
        )


def get_specific_ipotecas(account_id):
    with db_cursor() as cur:
        return cur.execute(
            "SELECT * FROM ipoteca WHERE special = 'yes' AND status = 'active' AND account_id = ?", (account_id,)
        ).fetchall()


def get_specific_credit(account_id):
    with db_cursor() as cur:
        return cur.execute(
            "SELECT * FROM credit WHERE special = 'yes' AND status = 'active' AND account_id = ?", (account_id,)
        ).fetchall()


def get_credits(account_id, status="active"):
    with db_cursor() as cur:
        return cur.execute(
            "SELECT * FROM credit WHERE account_id = ? AND status = ? ORDER BY id DESC", (account_id, status)
        ).fetchall()


def get_ipotecas(account_id, status="active"):
    with db_cursor() as cur:
        return cur.execute(
            "SELECT * FROM ipoteca WHERE account_id = ? AND status = ? ORDER BY id DESC", (account_id, status)
        ).fetchall()


def complete_credit(account_id, credit_id):
    with db_cursor(commit=True) as cur:
        cur.execute(
            "UPDATE credit SET status = 'completed' WHERE id = ? AND account_id = ? AND status = 'active'",
            (credit_id, account_id),
        )


def complete_ipoteca(account_id, ipoteca_id):
    with db_cursor(commit=True) as cur:
        cur.execute(
            "UPDATE ipoteca SET status = 'completed' WHERE id = ? AND account_id = ? AND status = 'active'",
            (ipoteca_id, account_id),
        )


def delete_credit_by_id(account_id, credit_id):
    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM credit WHERE id = ? AND account_id = ?", (credit_id, account_id))


def delete_ipoteca_by_id(account_id, ipoteca_id):
    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM ipoteca WHERE id = ? AND account_id = ?", (ipoteca_id, account_id))


def delete_credit():
    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM credit ")

def delete_ipotecas():
    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM ipoteca ")