"""Menu 'Mais' (celular): atalhos para todas as outras seções."""
import streamlit as st

ITEMS = [
    ("categories", "Categorias", ":material/donut_small:"),
    ("recurring", "Fixas e assinaturas", ":material/autorenew:"),
    ("calendar", "Calendário", ":material/calendar_month:"),
    ("investments", "Investimentos", ":material/trending_up:"),
    ("history", "Histórico", ":material/history:"),
    ("account", "Conta e backup", ":material/person:"),
]


def render(ctx):
    with st.container(key="menu_list"):
        for pid, label, icon in ITEMS:
            st.button(label, icon=icon, key=f"menu_{pid}", width="stretch",
                      on_click=ctx.goto, args=(pid,))
