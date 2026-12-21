"""Gasto rápido (botão +): lançar o gasto do dia e acompanhar a cota."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import database as db
import ui
from ui import DANGER, TEAL, fmt_money


def render(ctx):
    b = ctx.budget
    ui.section("Lançar gasto")
    if ctx.salary <= 0:
        ui.empty_state("payments", "Informe seu salário primeiro",
                       "Vá em Início e abra \"Salário e meta do mês\".")
        return

    if ctx.is_current:
        spent = sum(s["amount"] for s in ctx.daily_spending if s["day"] == ctx.today.day)
        remaining = b["daily_base"] - spent
        ui.tiles([
            ("Pode gastar hoje", fmt_money(remaining), TEAL if remaining >= 0 else DANGER,
             f"cota do dia {fmt_money(b['daily_base'])}"),
            ("Saldo acumulado", fmt_money(b["balance_until_today"]),
             TEAL if b["balance_until_today"] >= 0 else DANGER, ""),
        ])
    else:
        ui.tiles([("Cota livre por dia", fmt_money(b["daily_base"]), TEAL, ""),
                  ("Gasto avulso no mês", fmt_money(b["total_spent_month"]), ui.TEXT, "")])

    default_day = ctx.today.day if ctx.is_current else 1
    with st.form("form_daily_spending", clear_on_submit=True):
        amount = st.number_input("Valor gasto (R$)", min_value=0.0, step=5.0, format="%.2f")
        c1, c2 = st.columns([1, 2])
        day = c1.number_input("Dia", min_value=1, max_value=b["n_days"], value=default_day, step=1)
        note = c2.text_input("Nota (opcional)", placeholder="Mercado, Uber, café...")
        if st.form_submit_button("Lançar gasto", type="primary", width="stretch"):
            if amount > 0:
                db.add_daily_spending(ctx.month_id, int(day), amount, note)
                st.toast("Gasto lançado")
                st.rerun()
            else:
                st.error("Informe um valor maior que zero.")

    ui.section("Gastos do mês", fmt_money(b["total_spent_month"]))
    if not ctx.daily_spending:
        ui.empty_state("shopping_bag", "Nenhum gasto lançado", "Seus gastos avulsos aparecem aqui.")
    for s in sorted(ctx.daily_spending, key=lambda x: (-x["day"], -x["id"])):
        with st.container(key=f"keep_spend_{s['id']}"):
            c1, c2 = st.columns([7, 1], vertical_alignment="center")
            with c1:
                ui.html(ui.line_row(ui.icon("shopping_bag"), s["note"] or "Gasto", f"Dia {s['day']}",
                                    fmt_money(s["amount"])))
            with c2:
                if st.button(":material/delete:", key=f"delspend_{s['id']}", help="Excluir gasto"):
                    db.delete_daily_spending(s["id"])
                    st.rerun()

    with st.expander("Cota diária vs. gasto real"):
        df = pd.DataFrame(b["rows"])
        fig = go.Figure()
        fig.add_trace(go.Bar(x=df["day"], y=df["daily_budget"], name="Cota", marker_color="rgba(43,179,177,0.35)"))
        fig.add_trace(go.Bar(x=df["day"], y=df["spent"], name="Gasto", marker_color=DANGER))
        fig.update_layout(barmode="overlay")
        st.plotly_chart(ui.style_fig(fig, 260), width="stretch")
