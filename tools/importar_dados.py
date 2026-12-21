"""Importa os dados de um financas.db ANTIGO (versão 1.x do app) para o banco atual.

Serve para levar o seu histórico para a versão nova, seja no computador (SQLite)
ou na nuvem (Neon/Postgres). Pode rodar mais de uma vez: o que já foi importado
não é duplicado.

Uso (na pasta do projeto, com o .venv ativo):

    # 1) simulação, não grava nada:
    python tools/importar_dados.py caminho/do/financas_antigo.db --dry-run

    # 2) importar de verdade:
    python tools/importar_dados.py caminho/do/financas_antigo.db

Para importar para a NUVEM, defina a DATABASE_URL antes (a mesma dos Secrets):
    Windows PowerShell:  $env:DATABASE_URL="postgresql://..."
    Mac/Linux:           export DATABASE_URL="postgresql://..."
"""
import argparse
import os
import sqlite3
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text  # noqa: E402

import database as db  # noqa: E402

NOW = datetime.now().isoformat()

# tabela -> {coluna: valor padrão quando o banco antigo não tem a coluna}. None = obrigatória.
SPEC = {
    "months": {"year": None, "month": None, "salary": 0, "savings_goal": 0},
    "recurring_expenses": {"description": None, "category": "Outros", "amount": 0, "due_day": 1,
                           "start_year": None, "start_month": None, "duration_months": None,
                           "active": 1, "created_at": NOW},
    "debts": {"name": None, "total_amount": 0, "paid_amount": 0, "monthly_payment": 0,
              "interest_rate": 0, "active": 1, "created_at": NOW},
    "investments": {"name": None, "initial_value": 0, "monthly_contribution": 0, "percent_cdi": 100,
                    "annual_cdi_rate": 10.5, "start_year": None, "start_month": None,
                    "linked_debt_id": None, "active": 1, "created_at": NOW},
    "investment_checkins": {"investment_id": None, "year": None, "month": None, "real_balance": 0,
                            "note": None, "created_at": NOW},
    "expenses": {"month_id": None, "description": None, "category": "Outros", "amount": 0,
                 "due_day": 1, "paid": 0, "recurring_id": None},
    "daily_spending": {"month_id": None, "day": 1, "amount": 0, "note": None},
}

# colunas que identificam um registro (para não duplicar)
KEYS = {
    "months": ("year", "month"),
    "recurring_expenses": ("description", "category", "amount", "due_day", "start_year", "start_month"),
    "debts": ("name", "total_amount"),
    "investments": ("name", "start_year", "start_month", "initial_value"),
    "investment_checkins": ("investment_id", "year", "month"),
    "expenses": ("month_id", "description", "category", "amount", "due_day"),
    "daily_spending": ("month_id", "day", "amount", "note"),
}


def _norm(v):
    return round(v, 2) if isinstance(v, float) else v


def _read_source(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    data = {}
    for table in SPEC:
        data[table] = [dict(r) for r in con.execute(f"SELECT * FROM {table}")] if table in tables else []
    con.close()
    return data


def _existing(conn, table):
    cols = KEYS[table]
    rows = conn.execute(text(f"SELECT id, {', '.join(cols)} FROM {table}")).fetchall()
    return {tuple(_norm(v) for v in r[1:]): r[0] for r in rows}


def _insert(conn, table, values):
    cols = list(values)
    sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)})")
    if db.IS_POSTGRES:
        return conn.execute(text(sql + " RETURNING id"), values).scalar()
    return conn.execute(text(sql), values).lastrowid


def run(source_path, dry_run=False):
    data = _read_source(source_path)
    maps = {t: {} for t in SPEC}
    report = {}

    class Rollback(Exception):
        pass

    try:
        with db.engine.begin() as conn:
            for table in ["months", "recurring_expenses", "debts", "investments",
                          "investment_checkins", "expenses", "daily_spending"]:
                index = _existing(conn, table)
                added = skipped = 0
                for row in data[table]:
                    values = {}
                    for col, default in SPEC[table].items():
                        val = row.get(col, default)
                        if val is None and default is None and col not in ("linked_debt_id", "recurring_id"):
                            raise SystemExit(f"Linha inválida em {table}: falta a coluna obrigatória '{col}'.")
                        values[col] = val
                    # reconectar as relações com os novos ids
                    for fk, parent in (("month_id", "months"), ("recurring_id", "recurring_expenses"),
                                       ("linked_debt_id", "debts"), ("investment_id", "investments")):
                        if fk in values and values[fk] is not None:
                            values[fk] = maps[parent].get(values[fk])
                    if table in ("expenses", "daily_spending") and values["month_id"] is None:
                        skipped += 1
                        continue
                    if table == "investment_checkins" and values["investment_id"] is None:
                        skipped += 1
                        continue

                    key = tuple(_norm(values[c]) for c in KEYS[table])
                    if key in index:
                        maps[table][row["id"]] = index[key]
                        skipped += 1
                        # mês já existente e sem salário no banco atual: aproveitar o salário antigo
                        if table == "months" and values["salary"]:
                            cur = conn.execute(text("SELECT salary FROM months WHERE id=:i"),
                                               {"i": index[key]}).scalar()
                            if not cur:
                                conn.execute(text("UPDATE months SET salary=:s, savings_goal=:g WHERE id=:i"),
                                             {"s": values["salary"], "g": values["savings_goal"], "i": index[key]})
                        continue
                    new_id = _insert(conn, table, values)
                    maps[table][row["id"]] = new_id
                    index[key] = new_id
                    added += 1
                report[table] = (len(data[table]), added, skipped)
            if dry_run:
                raise Rollback()
    except Rollback:
        pass
    return report


def main():
    ap = argparse.ArgumentParser(description="Importa um financas.db antigo para o banco atual do VChek.")
    ap.add_argument("origem", help="caminho do financas.db antigo (versão 1.x)")
    ap.add_argument("--dry-run", action="store_true", help="simula, sem gravar nada")
    ap.add_argument("--yes", action="store_true", help="não pedir confirmação")
    args = ap.parse_args()

    if not os.path.isfile(args.origem):
        raise SystemExit(f"Arquivo não encontrado: {args.origem}")

    destino = db.backend_name()
    print(f"Origem : {os.path.abspath(args.origem)}")
    print(f"Destino: {destino}")
    if not db.IS_POSTGRES:
        local = db.DATABASE_URL.replace("sqlite:///", "")
        if os.path.abspath(local) == os.path.abspath(args.origem):
            raise SystemExit("A origem e o destino são o mesmo arquivo. Copie o backup para outro lugar e tente de novo.")
        print(f"          ({local})")
    if not args.dry_run and not args.yes:
        if input("Importar agora? (s/n) ").strip().lower() not in ("s", "sim", "y", "yes"):
            raise SystemExit("Cancelado.")

    db.init_db()
    report = run(args.origem, dry_run=args.dry_run)

    nomes = {"months": "meses", "expenses": "contas", "daily_spending": "gastos diários",
             "debts": "dívidas", "investments": "investimentos", "investment_checkins": "check-ins de investimento",
             "recurring_expenses": "contas fixas/assinaturas"}
    print("\n" + ("SIMULAÇÃO (nada foi gravado)" if args.dry_run else "IMPORTAÇÃO CONCLUÍDA"))
    for table, (total, added, skipped) in report.items():
        print(f"  {nomes[table]:<28} no backup: {total:>4} | novos: {added:>4} | já existiam: {skipped:>4}")


if __name__ == "__main__":
    main()
