"""Categorias: quanto vai para cada categoria no mês e quais contas pertencem a ela."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from ui import AMBER, TEAL, fmt_money
from views.common import due_label


def render(ctx):
    ui.section("Categorias", f"{ui.MESES_PT[ctx.month]} de {ctx.year}")
    if not ctx.expenses:
        ui.empty_state("donut_small", "Nenhuma conta neste mês", "Cadastre contas para ver a divisão por categoria.")
        return

    df = pd.DataFrame(ctx.expenses)
    agg = (df.groupby("category").agg(total=("amount", "sum"), n=("amount", "count"))
             .reset_index().sort_values("total", ascending=False))
    total = agg["total"].sum()
    biggest = agg.iloc[0]
    pct_salary = f"{total / ctx.salary * 100:.0f}% do salário" if ctx.salary > 0 else ""
    ui.tiles([("Total em contas", fmt_money(total), ui.TEXT, pct_salary),
              ("Maior categoria", biggest["category"], AMBER, f"{fmt_money(biggest['total'])} · {biggest['total'] / total * 100:.0f}%")])

    fig = go.Figure(go.Pie(labels=agg["category"], values=agg["total"], hole=0.62, sort=False,
                           marker=dict(colors=[TEAL, "#E8B84A", "#F2A65A", "#5BC0DE", "#9B8CE6",
                                               "#7FD6A3", "#F0716F", "#8FA5B5", "#C9A66B", "#4F8FA3"]),
                           textinfo="percent", textfont=dict(color="#06202B")))
    st.plotly_chart(ui.style_fig(fig, 300).update_layout(showlegend=False), width="stretch")
    # (a legenda é substituída pelos botões de categoria logo abaixo)

    options = ["Todas"] + list(agg["category"])
    choice = st.pills("Categoria", options, default="Todas", key="cat_filter", label_visibility="collapsed") or "Todas"

    ui.section("Contas" if choice == "Todas" else choice)
    items = [e for e in ctx.expenses if choice == "Todas" or e["category"] == choice]
    for e in sorted(items, key=lambda x: (x["category"], x["due_day"])):
        sub, cls = due_label(e, ctx)
        ui.html(ui.line_row(ui.cat_icon(e["category"]), e["description"], f"{e['category']} · {sub}",
                            fmt_money(e["amount"]), cls))
        ui.html('<div class="rowline"></div>')
    sel_total = sum(e["amount"] for e in items)
    st.caption(f"{len(items)} conta(s) · {fmt_money(sel_total)}")
