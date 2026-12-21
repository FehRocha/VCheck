"""Contas fixas e assinaturas: cadastre uma vez, o app repete nos meses seguintes."""
import streamlit as st

import database as db
import finance_logic as fl
import ui
from ui import fmt_money


def render(ctx):
    ui.section("Contas fixas e assinaturas")
    st.caption("Cadastre uma vez. Elas aparecem sozinhas nos próximos meses.")

    with st.expander("Nova conta fixa ou assinatura", expanded=False):
        with st.form("form_add_recurring", clear_on_submit=True, border=False):
            desc = st.text_input("Descrição", placeholder="Aluguel, Academia, Netflix...")
            c1, c2, c3 = st.columns([2, 1.2, 1])
            cat = c1.selectbox("Categoria", list(fl.CATEGORIES.keys()), key="rec_cat")
            amount = c2.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f", key="rec_amount")
            due = c3.number_input("Dia venc.", min_value=1, max_value=31, value=5, step=1, key="rec_due")
            c4, c5 = st.columns(2)
            start_month = c4.selectbox("Mês de início", list(range(1, 13)), index=ctx.month - 1,
                                       format_func=lambda m: ui.MESES_PT[m], key="rec_sm")
            start_year = c5.selectbox("Ano de início", list(range(ctx.today.year - 1, ctx.today.year + 3)),
                                      index=1, key="rec_sy")
            c6, c7 = st.columns(2)
            indefinite = c6.checkbox("Sem prazo (assinatura)", key="rec_indef")
            n_months = c7.number_input("Por quantos meses?", min_value=1, max_value=120, value=12, step=1,
                                       key="rec_months", help="Vale só se \"Sem prazo\" estiver desmarcado.")
            if st.form_submit_button("Cadastrar", type="primary", width="stretch"):
                if desc.strip() and amount > 0:
                    db.add_recurring_expense(desc.strip(), cat, amount, int(due), start_year, start_month,
                                             None if indefinite else int(n_months))
                    st.toast("Cadastrada")
                    st.rerun()
                else:
                    st.error("Preencha a descrição e um valor maior que zero.")

    items = [dict(r) for r in db.list_recurring_expenses()]
    if not items:
        ui.empty_state("autorenew", "Nada cadastrado ainda", "Aluguel, academia, streaming... cadastre aqui.")
        return

    for r in items:
        if r["duration_months"] is None:
            end = "sem prazo"
        else:
            y, m = r["start_year"], r["start_month"] + r["duration_months"] - 1
            y += (m - 1) // 12
            m = ((m - 1) % 12) + 1
            end = f"até {ui.MESES_PT[m][:3]}/{y} ({r['duration_months']} meses)"
        sub = f"{r['category']} · dia {r['due_day']} · desde {ui.MESES_PT[r['start_month']][:3]}/{r['start_year']} · {end}"
        with st.container(key=f"keep_rec_{r['id']}"):
            c1, c2, c3 = st.columns([6, 1.3, 0.9], vertical_alignment="center")
            with c1:
                ui.html(ui.line_row(ui.cat_icon(r["category"]), r["description"], sub,
                                    fmt_money(r["amount"]), "" if r["active"] else "late"))
            with c2:
                active = st.toggle("Ativa", value=bool(r["active"]), key=f"recactive_{r['id']}",
                                   label_visibility="collapsed", help="Desative para pausar")
                if active != bool(r["active"]):
                    db.update_recurring_expense(r["id"], r["description"], r["category"], r["amount"],
                                                r["due_day"], r["duration_months"], 1 if active else 0)
                    st.rerun()
            with c3:
                if st.button(":material/delete:", key=f"delrec_{r['id']}", help="Remover (meses já lançados continuam)"):
                    db.delete_recurring_expense(r["id"])
                    st.rerun()
        ui.html('<div class="rowline"></div>')
    st.caption("Desativar pausa a geração nos próximos meses. Remover não apaga o que já foi lançado.")
