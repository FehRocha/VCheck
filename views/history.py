"""Histórico dos meses, com selo para os que fecharam no positivo."""
import streamlit as st

import database as db
import finance_logic as fl
import ui
from ui import GOLD, TEAL, DANGER, fmt_money


def render(ctx):
    ui.section("Histórico")
    months = [dict(m) for m in db.list_months()]
    if not months:
        ui.empty_state("history", "Nenhum mês salvo ainda", "Seus meses aparecem aqui conforme você usa o app.")
        return

    rows, positives = [], 0
    for m in months:
        exps = [dict(e) for e in db.list_expenses(m["id"])]
        spend = [dict(s) for s in db.list_daily_spending(m["id"])]
        summary = fl.compute_month_summary(m["salary"], m["savings_goal"], exps)
        budget = fl.compute_daily_budget(m["year"], m["month"], m["salary"], m["savings_goal"], exps, spend)
        ok = m["salary"] > 0 and fl.month_ended_positive(budget)
        positives += 1 if ok else 0
        rows.append((m, summary, budget, ok))

    if positives:
        ui.html(f'<div class="panel"><span class="chip gold">{ui.icon("emoji_events")}'
                f'{positives} de {len(months)} mês(es) fecharam no positivo</span></div>')

    for m, summary, budget, ok in rows:
        icon_html = ui.icon("emoji_events") if ok else ui.icon("calendar_month")
        bal = budget["balance_until_today"]
        ui.html(ui.line_row(
            f'<span style="color:{GOLD if ok else ui.MUTED}">{icon_html}</span>',
            f"{ui.MESES_PT[m['month']]} de {m['year']}",
            f"Salário {fmt_money(m['salary'])} · contas {fmt_money(summary['total_expenses'])}",
            f'<span style="color:{TEAL if bal >= 0 else DANGER}">{fmt_money(bal)}</span>'))
        ui.html('<div class="rowline"></div>')
