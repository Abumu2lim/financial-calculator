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


def create_db():
    """ Создание базы данных с именем AbuBank и с параметрами id,data,balance,currency,name_of_expense,expenses,data_of_expenses,new_balance """
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS AbuBank (
                id INTEGER PRIMARY KEY,
                data INTEGER,
                balance INTEGER,
                currency TEXT,
                name_of_expense TEXT,
                expenses INTEGER,
                data_of_expenses INTEGER,
                new_balance INTEGER,
                account_id INTEGER
            )
            """
        )
        columns = {row["name"] for row in cur.execute("PRAGMA table_info(AbuBank)")}
        if "account_id" not in columns:
            cur.execute("ALTER TABLE AbuBank ADD COLUMN account_id INTEGER")


def create_expense(data, balance, currency, name_of_expense, expenses, data_of_expenses, new_balance, account_id):
    """ Функция для добовление информации в базу """
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO AbuBank (data, balance, currency, name_of_expense, expenses, data_of_expenses, new_balance, account_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (data, balance, currency, name_of_expense, expenses, data_of_expenses, new_balance, account_id),
        )


def get_expenses(account_id):
    """ Получение информации из базы данных """
    with db_cursor() as cur:
        return cur.execute("SELECT * FROM AbuBank WHERE account_id = ? ORDER BY id", (account_id,)).fetchall()

def get_last_balance(account_id):
    with db_cursor() as cur:
        return cur.execute(
            """
            SELECT COALESCE(new_balance, balance) AS balance, currency
            FROM AbuBank
            WHERE account_id = ?
            ORDER BY id DESC
            LIMIT 1
            """
            , (account_id,)
        ).fetchone()

def update_balance(new_balance, account_id):
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            UPDATE profile
            SET balance = ?
            WHERE id = (SELECT MAX(id) FROM profile WHERE account_id = ?)
            """,
            (new_balance, account_id),
        )
def delete_all():
    """ Удаляет все записи из всех таблиц базы данных """
    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM AbuBank")
        cur.execute("DELETE FROM credit")
        cur.execute("DELETE FROM ipoteca")
        cur.execute("DELETE FROM log")
        cur.execute("DELETE FROM profile")
        cur.execute("DELETE FROM about_me")

def migrate_legacy_expenses(owner_id):
    if owner_id is None: return
    with db_cursor(commit=True) as cur:
        cols = {row["name"] for row in cur.execute("PRAGMA table_info(AbuBank)")}
        if "account_id" not in cols: cur.execute("ALTER TABLE AbuBank ADD COLUMN account_id INTEGER")
        cur.execute("UPDATE AbuBank SET account_id=? WHERE account_id IS NULL", (owner_id,))
