"""Calendário de vencimentos: grade no computador, lista no celular."""
import calendar as pycal
from datetime import date

import streamlit as st

import finance_logic as fl
import ui
from ui import fmt_money

WEEKDAYS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def render(ctx):
    n_days = fl.days_in_month(ctx.year, ctx.month)
    by_day = {}
    for e in ctx.expenses:
        by_day.setdefault(min(e["due_day"], n_days), []).append(e)

    ui.section("Vencimentos", f"{ui.MESES_PT[ctx.month]} de {ctx.year}")
    if not ctx.expenses:
        ui.empty_state("calendar_month", "Sem vencimentos neste mês", "Cadastre contas na aba Contas.")
        return

    # ---- lista (celular) ----
    with st.container(key="cal_list"):
        for d in sorted(by_day):
            wd = WEEKDAYS[date(ctx.year, ctx.month, d).weekday()]
            is_today = ctx.is_current and d == ctx.today.day
            items = ""
            for e in by_day[d]:
                sub, cls = ("Pago", "ok") if e["paid"] else (e["category"], "")
                items += ui.line_row(ui.cat_icon(e["category"]), e["description"], sub, fmt_money(e["amount"]), cls)
                items += '<div style="height:8px"></div>'
            ui.html(f'<div class="dayrow"><div class="daybox{" today" if is_today else ""}"><b>{d}</b>'
                    f'<span>{wd}</span></div><div style="flex:1;min-width:0">{items}</div></div>')

    # ---- grade (computador) ----
    with st.container(key="cal_grid"):
        heads = st.columns(7)
        for i, lbl in enumerate(["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]):
            heads[i].markdown(f"<div class='cal-head'>{lbl}</div>", unsafe_allow_html=True)
        for week in pycal.Calendar(firstweekday=6).monthdayscalendar(ctx.year, ctx.month):
            cols = st.columns(7)
            for i, day in enumerate(week):
                if day == 0:
                    continue
                items = "".join(
                    f"<div class='item{' paid' if e['paid'] else ''}'>{e['description'][:14]}</div>"
                    for e in by_day.get(day, []))
                today_cls = " today" if (ctx.is_current and day == ctx.today.day) else ""
                cols[i].markdown(f"<div class='cal-day{today_cls}'><div class='num'>{day}</div>{items}</div>",
                                 unsafe_allow_html=True)
    st.caption("Laranja = pendente · verde = pago")
