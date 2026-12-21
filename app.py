"""
VChek — controle de contas, orçamento diário, dívidas e investimentos.

Rodar localmente:
    pip install -r requirements.txt
    streamlit run app.py
"""
import base64
import os
from functools import lru_cache
from types import SimpleNamespace

import streamlit as st
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")

# Precisa ser o primeiro comando do Streamlit
st.set_page_config(
    page_title="VChek",
    page_icon=Image.open(os.path.join(ASSETS, "favicon.png")),
    layout="wide",
    initial_sidebar_state="auto",
)

import auth  # noqa: E402
import database as db  # noqa: E402
import finance_logic as fl  # noqa: E402
import ui  # noqa: E402
from views import (account, bills, calendar_view, categories, debts, history,  # noqa: E402
                   home, investments, menu, recurring, spending)

ui.inject_css()


@lru_cache(maxsize=1)
def _logo_b64() -> str:
    with open(os.path.join(ASSETS, "logo.png"), "rb") as f:
        return base64.b64encode(f.read()).decode()


def _login_header():
    ui.html(
        f'<div style="text-align:center;margin:2.2rem 0 .4rem">'
        f'<img src="data:image/png;base64,{_logo_b64()}" width="76" style="border-radius:20px"/>'
        f'<div style="font-size:1.75rem;font-weight:600;margin-top:.7rem">VChek</div>'
        f'<div style="color:#8FA5B5;font-size:.9rem">Suas contas sob controle</div></div>'
    )


# ---- login (só ativa se configurado nos Secrets) ----
if not auth.require_login(header=_login_header):
    st.stop()

db.init_db()
today = fl.today_local()

# ---------------------------------------------------------------- navegação --
# id: (nome, ícone, tela)
PAGES = {
    "home": ("Dashboard", "dashboard", home),
    "bills": ("Contas do mês", "receipt_long", bills),
    "categories": ("Categorias", "donut_small", categories),
    "recurring": ("Fixas e assinaturas", "autorenew", recurring),
    "calendar": ("Calendário", "calendar_month", calendar_view),
    "spending": ("Gastos diários", "payments", spending),
    "debts": ("Dívidas", "credit_card", debts),
    "investments": ("Investimentos", "trending_up", investments),
    "history": ("Histórico", "history", history),
    "account": ("Conta e backup", "person", account),
}
# barra de baixo (celular): 4 atalhos + "Mais" (menu com as demais seções)
BOTTOM = [("home", "home", "Início"), ("bills", "receipt_long", "Contas"), ("spending", "add", "Gasto"),
          ("debts", "credit_card", "Dívidas"), ("more", "more_horiz", "Mais")]
BOTTOM_IDS = {pid for pid, _, _ in BOTTOM}

st.session_state.setdefault("page", "home")
if st.session_state.page not in PAGES and st.session_state.page != "more":
    st.session_state.page = "home"


def goto(pid: str):
    st.session_state.page = pid


page = st.session_state.page
ui.mark_active(page, page if page in BOTTOM_IDS else "more")

# ---- barra lateral (computador): menu completo + cotações ----
with st.sidebar:
    ui.html(f'<div class="brand" style="margin:.2rem 0 .8rem"><img src="data:image/png;base64,{_logo_b64()}"/>VChek</div>')
    with st.container(key="sidenav"):
        for pid, (name, icon_name, _) in PAGES.items():
            st.button(name, icon=f":material/{icon_name}:", key=f"side_{pid}", width="stretch",
                      on_click=goto, args=(pid,))
    st.markdown("---")
    ui.render_quotes()

# ---- topo: título da tela + mês e ano ----
title = PAGES[page][0] if page in PAGES else "Menu"
with st.container(key="keep_period"):
    c1, c2, c3 = st.columns([2.3, 2, 1.4], vertical_alignment="center")
    with c1:
        ui.html(f'<div class="brand"><img src="data:image/png;base64,{_logo_b64()}"/>'
                f'<span style="font-size:1.15rem">{title}</span></div>')
    sel_month = c2.selectbox("Mês", list(range(1, 13)), index=today.month - 1,
                             format_func=lambda m: ui.MESES_PT[m], key="sel_month", label_visibility="collapsed")
    sel_year = c3.selectbox("Ano", list(range(today.year - 3, today.year + 3)), index=3,
                            key="sel_year", label_visibility="collapsed")

# ---- dados do mês selecionado ----
month_row = db.get_or_create_month(sel_year, sel_month)
expenses = [dict(e) for e in db.list_expenses(month_row["id"])]
daily = [dict(d) for d in db.list_daily_spending(month_row["id"])]
salary, goal = float(month_row["salary"]), float(month_row["savings_goal"])
budget = fl.compute_daily_budget(sel_year, sel_month, salary, goal, expenses, daily)

ctx = SimpleNamespace(
    year=sel_year, month=sel_month, today=today, month_id=month_row["id"],
    salary=salary, savings_goal=goal, expenses=expenses, daily_spending=daily,
    summary=fl.compute_month_summary(salary, goal, expenses),
    budget=budget, is_current=budget["is_current_month"], goto=goto,
)

# ---- voltar ao menu (celular), nas telas que ficam dentro de "Mais" ----
if page in PAGES and page not in BOTTOM_IDS:
    with st.container(key="backmore"):
        st.button("Menu", icon=":material/arrow_back:", key="back_to_menu", on_click=goto, args=("more",))

# ---- tela atual ----
if page == "more":
    menu.render(ctx)
else:
    PAGES[page][2].render(ctx)

# ---- barra de baixo (celular) ----
with st.container(key="keep_bottomnav"):
    for col, (pid, icon_name, name) in zip(st.columns(5), BOTTOM):
        with col:
            st.button(name, icon=f":material/{icon_name}:", key=f"bot_{pid}", width="stretch",
                      on_click=goto, args=(pid,))
