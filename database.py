"""
Camada de acesso a dados do VChek.

Funciona em dois modos, sem precisar mudar nada no resto do app:

- LOCAL (padrão): salva em um arquivo financas.db na mesma pasta (SQLite).
- NUVEM: se existir uma variável de ambiente / secret DATABASE_URL apontando
  para um banco Postgres (ex: Neon, Supabase), o app usa esse banco — assim
  os dados persistem mesmo quando o servidor reinicia, o que é essencial ao
  hospedar no Streamlit Community Cloud.

Todas as funções retornam objetos que se comportam como dicionário
(dá pra fazer `dict(row)` ou `row["coluna"]`), independente do banco por trás.
"""

import os
from datetime import datetime

from sqlalchemy import create_engine, text


def _resolve_database_url() -> str:
    # 1) variável de ambiente (funciona local, em VPS, ou no Streamlit Cloud
    #    — secrets configurados lá também ficam disponíveis como env vars)
    url = os.environ.get("DATABASE_URL")

    # 2) st.secrets, caso exista e a variável de ambiente não tenha vindo
    if not url:
        try:
            import streamlit as st
            url = st.secrets.get("DATABASE_URL")
        except Exception:
            url = None

    # 3) padrão: arquivo SQLite local, uso 100% offline, zero configuração
    if not url:
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "financas.db")
        url = f"sqlite:///{db_path}"

    # normaliza "postgres://" (formato antigo usado por alguns provedores)
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)

    # fixa o driver psycopg2 (instalado pelo requirements.txt): versões novas do
    # SQLAlchemy escolheriam outro driver por conta própria e dariam erro.
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)

    return url


DATABASE_URL = _resolve_database_url()
IS_POSTGRES = DATABASE_URL.startswith("postgresql")

_connect_args = {"check_same_thread": False} if not IS_POSTGRES else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True)

# tipo da chave primária: sintaxe diferente entre SQLite e Postgres
PK = "SERIAL PRIMARY KEY" if IS_POSTGRES else "INTEGER PRIMARY KEY AUTOINCREMENT"


def init_db():
    with engine.begin() as conn:
        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS months (
                id {PK},
                year INTEGER NOT NULL,
                month INTEGER NOT NULL,
                salary REAL NOT NULL DEFAULT 0,
                savings_goal REAL NOT NULL DEFAULT 0,
                UNIQUE(year, month)
            )
        """))

        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS expenses (
                id {PK},
                month_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                due_day INTEGER NOT NULL,
                paid INTEGER NOT NULL DEFAULT 0,
                recurring_id INTEGER
            )
        """))

        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS daily_spending (
                id {PK},
                month_id INTEGER NOT NULL,
                day INTEGER NOT NULL,
                amount REAL NOT NULL,
                note TEXT
            )
        """))

        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS debts (
                id {PK},
                name TEXT NOT NULL,
                total_amount REAL NOT NULL,
                paid_amount REAL NOT NULL DEFAULT 0,
                monthly_payment REAL NOT NULL DEFAULT 0,
                interest_rate REAL NOT NULL DEFAULT 0,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT
            )
        """))

        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS investments (
                id {PK},
                name TEXT NOT NULL,
                initial_value REAL NOT NULL DEFAULT 0,
                monthly_contribution REAL NOT NULL DEFAULT 0,
                percent_cdi REAL NOT NULL DEFAULT 100,
                annual_cdi_rate REAL NOT NULL DEFAULT 10.5,
                start_year INTEGER NOT NULL,
                start_month INTEGER NOT NULL,
                linked_debt_id INTEGER,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT
            )
        """))

        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS investment_checkins (
                id {PK},
                investment_id INTEGER NOT NULL,
                year INTEGER NOT NULL,
                month INTEGER NOT NULL,
                real_balance REAL NOT NULL,
                note TEXT,
                created_at TEXT
            )
        """))

        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS recurring_expenses (
                id {PK},
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                due_day INTEGER NOT NULL,
                start_year INTEGER NOT NULL,
                start_month INTEGER NOT NULL,
                duration_months INTEGER,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT
            )
        """))

    if not IS_POSTGRES:
        _migrate_existing_sqlite()


def _migrate_existing_sqlite():
    """Adiciona colunas novas em bancos financas.db criados por versões
    antigas do app, sem apagar nenhum dado já salvo. Só roda no modo local
    (SQLite) — um banco Postgres novo já nasce com o schema atual."""
    with engine.begin() as conn:
        def _column_exists(table, column):
            cols = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            return column in [c[1] for c in cols]

        if not _column_exists("expenses", "recurring_id"):
            conn.execute(text("ALTER TABLE expenses ADD COLUMN recurring_id INTEGER"))

        if not _column_exists("investments", "linked_debt_id"):
            conn.execute(text("ALTER TABLE investments ADD COLUMN linked_debt_id INTEGER"))


# ---------------------------------------------------------------- MESES ----

def get_or_create_month(year: int, month: int):
    with engine.begin() as conn:
        row = conn.execute(
            text("SELECT * FROM months WHERE year=:y AND month=:m"),
            {"y": year, "m": month},
        ).mappings().first()
        is_new = row is None
        if is_new:
            conn.execute(
                text("INSERT INTO months (year, month, salary, savings_goal) "
                     "VALUES (:y, :m, 0, 0)"),
                {"y": year, "m": month},
            )
            row = conn.execute(
                text("SELECT * FROM months WHERE year=:y AND month=:m"),
                {"y": year, "m": month},
            ).mappings().first()
    if is_new:
        _generate_recurring_for_month(row["id"], year, month)
    return row


def update_month(month_id: int, salary: float, savings_goal: float):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE months SET salary=:s, savings_goal=:g WHERE id=:id"),
            {"s": salary, "g": savings_goal, "id": month_id},
        )


def list_months():
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM months ORDER BY year DESC, month DESC")
        ).mappings().all()
    return rows


# ------------------------------------------------------------- DESPESAS ----

def add_expense(month_id, description, category, amount, due_day):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO expenses (month_id, description, category, amount, "
                 "due_day, paid) VALUES (:mid, :desc, :cat, :amt, :day, 0)"),
            {"mid": month_id, "desc": description, "cat": category,
             "amt": amount, "day": due_day},
        )


def update_expense(expense_id, description, category, amount, due_day):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE expenses SET description=:desc, category=:cat, amount=:amt, "
                 "due_day=:day WHERE id=:id"),
            {"desc": description, "cat": category, "amt": amount,
             "day": due_day, "id": expense_id},
        )


def toggle_expense_paid(expense_id, paid: bool):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE expenses SET paid=:p WHERE id=:id"),
            {"p": 1 if paid else 0, "id": expense_id},
        )


def delete_expense(expense_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM expenses WHERE id=:id"), {"id": expense_id})


def list_expenses(month_id):
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM expenses WHERE month_id=:mid ORDER BY due_day ASC"),
            {"mid": month_id},
        ).mappings().all()
    return rows


# --------------------------------------------------------- GASTO DIÁRIO ----

def add_daily_spending(month_id, day, amount, note=""):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO daily_spending (month_id, day, amount, note) "
                 "VALUES (:mid, :day, :amt, :note)"),
            {"mid": month_id, "day": day, "amt": amount, "note": note},
        )


def delete_daily_spending(entry_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM daily_spending WHERE id=:id"), {"id": entry_id})


def list_daily_spending(month_id):
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM daily_spending WHERE month_id=:mid ORDER BY day ASC, id ASC"),
            {"mid": month_id},
        ).mappings().all()
    return rows


# --------------------------------------------------------------- DÍVIDAS ---

def add_debt(name, total_amount, paid_amount, monthly_payment, interest_rate):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO debts (name, total_amount, paid_amount, monthly_payment, "
                 "interest_rate, active, created_at) VALUES "
                 "(:name, :total, :paid, :monthly, :rate, 1, :created)"),
            {"name": name, "total": total_amount, "paid": paid_amount,
             "monthly": monthly_payment, "rate": interest_rate,
             "created": datetime.now().isoformat()},
        )


def update_debt(debt_id, name, total_amount, paid_amount, monthly_payment, interest_rate, active):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE debts SET name=:name, total_amount=:total, paid_amount=:paid, "
                 "monthly_payment=:monthly, interest_rate=:rate, active=:active WHERE id=:id"),
            {"name": name, "total": total_amount, "paid": paid_amount,
             "monthly": monthly_payment, "rate": interest_rate,
             "active": active, "id": debt_id},
        )


def delete_debt(debt_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM debts WHERE id=:id"), {"id": debt_id})


def list_debts(active_only=False):
    query = "SELECT * FROM debts"
    if active_only:
        query += " WHERE active=1"
    query += " ORDER BY created_at ASC"
    with engine.connect() as conn:
        rows = conn.execute(text(query)).mappings().all()
    return rows


# ----------------------------------------------------------- INVESTIMENTOS -

def add_investment(name, initial_value, monthly_contribution, percent_cdi,
                    annual_cdi_rate, start_year, start_month, linked_debt_id=None):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO investments (name, initial_value, monthly_contribution, "
                 "percent_cdi, annual_cdi_rate, start_year, start_month, linked_debt_id, "
                 "active, created_at) VALUES (:name, :init, :monthly, :pct, :rate, "
                 ":sy, :sm, :debt, 1, :created)"),
            {"name": name, "init": initial_value, "monthly": monthly_contribution,
             "pct": percent_cdi, "rate": annual_cdi_rate, "sy": start_year,
             "sm": start_month, "debt": linked_debt_id, "created": datetime.now().isoformat()},
        )


def update_investment(investment_id, name, initial_value, monthly_contribution,
                       percent_cdi, annual_cdi_rate, start_year, start_month,
                       linked_debt_id=None, active=1):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE investments SET name=:name, initial_value=:init, "
                 "monthly_contribution=:monthly, percent_cdi=:pct, annual_cdi_rate=:rate, "
                 "start_year=:sy, start_month=:sm, linked_debt_id=:debt, active=:active "
                 "WHERE id=:id"),
            {"name": name, "init": initial_value, "monthly": monthly_contribution,
             "pct": percent_cdi, "rate": annual_cdi_rate, "sy": start_year,
             "sm": start_month, "debt": linked_debt_id, "active": active, "id": investment_id},
        )


def delete_investment(investment_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM investments WHERE id=:id"), {"id": investment_id})


def list_investments(active_only=False):
    query = "SELECT * FROM investments"
    if active_only:
        query += " WHERE active=1"
    query += " ORDER BY created_at ASC"
    with engine.connect() as conn:
        rows = conn.execute(text(query)).mappings().all()
    return rows


def add_investment_checkin(investment_id, year, month, real_balance, note=""):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO investment_checkins (investment_id, year, month, "
                 "real_balance, note, created_at) VALUES "
                 "(:iid, :y, :m, :bal, :note, :created)"),
            {"iid": investment_id, "y": year, "m": month, "bal": real_balance,
             "note": note, "created": datetime.now().isoformat()},
        )


def delete_investment_checkin(checkin_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM investment_checkins WHERE id=:id"), {"id": checkin_id})


def list_investment_checkins(investment_id):
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM investment_checkins WHERE investment_id=:iid "
                 "ORDER BY year ASC, month ASC"),
            {"iid": investment_id},
        ).mappings().all()
    return rows


# ----------------------------------------------- CONTAS FIXAS / ASSINATURAS

def _recurring_applies(rec, year, month):
    """True se a conta recorrente `rec` deve existir no mês (year, month)."""
    start = (rec["start_year"], rec["start_month"])
    current = (year, month)
    if current < start:
        return False
    duration = rec["duration_months"]
    if duration is None:
        return True  # assinatura: sem prazo, repete para sempre
    months_since_start = (year - rec["start_year"]) * 12 + (month - rec["start_month"])
    return months_since_start < duration


def _generate_recurring_for_month(month_id, year, month):
    """Cria automaticamente, no mês informado, as contas provenientes de
    templates recorrentes ativos que se aplicam a ele (se ainda não existirem)."""
    with engine.begin() as conn:
        recs = conn.execute(
            text("SELECT * FROM recurring_expenses WHERE active=1")
        ).mappings().all()
        for rec in recs:
            if not _recurring_applies(rec, year, month):
                continue
            exists = conn.execute(
                text("SELECT id FROM expenses WHERE month_id=:mid AND recurring_id=:rid"),
                {"mid": month_id, "rid": rec["id"]},
            ).first()
            if exists is None:
                conn.execute(
                    text("INSERT INTO expenses (month_id, description, category, amount, "
                         "due_day, paid, recurring_id) VALUES "
                         "(:mid, :desc, :cat, :amt, :day, 0, :rid)"),
                    {"mid": month_id, "desc": rec["description"], "cat": rec["category"],
                     "amt": rec["amount"], "day": rec["due_day"], "rid": rec["id"]},
                )


def add_recurring_expense(description, category, amount, due_day,
                           start_year, start_month, duration_months):
    """duration_months = None -> assinatura sem prazo definido (repete sempre)."""
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO recurring_expenses (description, category, amount, due_day, "
                 "start_year, start_month, duration_months, active, created_at) VALUES "
                 "(:desc, :cat, :amt, :day, :sy, :sm, :dur, 1, :created)"),
            {"desc": description, "cat": category, "amt": amount, "day": due_day,
             "sy": start_year, "sm": start_month, "dur": duration_months,
             "created": datetime.now().isoformat()},
        )
        month_row = conn.execute(
            text("SELECT id FROM months WHERE year=:y AND month=:m"),
            {"y": start_year, "m": start_month},
        ).mappings().first()

    # se o mês inicial já existir no app, gera a conta nele imediatamente
    if month_row is not None:
        _generate_recurring_for_month(month_row["id"], start_year, start_month)


def update_recurring_expense(recurring_id, description, category, amount, due_day,
                              duration_months, active=1):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE recurring_expenses SET description=:desc, category=:cat, "
                 "amount=:amt, due_day=:day, duration_months=:dur, active=:active "
                 "WHERE id=:id"),
            {"desc": description, "cat": category, "amt": amount, "day": due_day,
             "dur": duration_months, "active": active, "id": recurring_id},
        )


def delete_recurring_expense(recurring_id):
    """Remove o template. As contas já geradas em meses anteriores permanecem
    intactas (viram contas normais, independentes)."""
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM recurring_expenses WHERE id=:id"), {"id": recurring_id})


def list_recurring_expenses(active_only=False):
    query = "SELECT * FROM recurring_expenses"
    if active_only:
        query += " WHERE active=1"
    query += " ORDER BY created_at ASC"
    with engine.connect() as conn:
        rows = conn.execute(text(query)).mappings().all()
    return rows


# ------------------------------------------------------------------ BACKUP --

TABLES = [
    "months", "expenses", "daily_spending", "debts", "investments",
    "investment_checkins", "recurring_expenses",
]


def export_all() -> dict:
    """Retorna todos os dados em um dicionário {tabela: [linhas]} (para backup)."""
    data = {}
    with engine.connect() as conn:
        for table in TABLES:
            rows = conn.execute(text(f"SELECT * FROM {table} ORDER BY id")).mappings().all()
            data[table] = [dict(r) for r in rows]
    return data


def backend_name() -> str:
    return "Postgres (nuvem)" if IS_POSTGRES else "SQLite (arquivo local)"
