"""Contas do mês: cadastro (avulsa ou recorrente) e lista com 'pago'."""
import streamlit as st

import database as db
import finance_logic as fl
import ui
from ui import AMBER, TEAL, fmt_money
from views.common import due_label


def _add_form(ctx):
    with st.expander("Adicionar conta", expanded=not ctx.expenses):
        with st.form("form_add_expense", clear_on_submit=True, border=False):
            desc = st.text_input("Descrição", placeholder="Ex: Aluguel, Internet, Cartão...")
            c1, c2, c3 = st.columns([2, 1.2, 1])
            cat = c1.selectbox("Categoria", list(fl.CATEGORIES.keys()))
            amount = c2.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
            due_day = c3.number_input("Dia venc.", min_value=1, max_value=31, value=5, step=1)
            is_rec = st.checkbox("Repetir nos próximos meses (conta fixa ou assinatura)")
            c4, c5 = st.columns(2)
            indefinite = c4.checkbox("Sem prazo (assinatura)")
            n_months = c5.number_input("Por quantos meses?", min_value=1, max_value=120, value=12, step=1,
                                       help="Vale só se \"Sem prazo\" estiver desmarcado.")
            if st.form_submit_button("Adicionar conta", type="primary", width="stretch"):
                if desc.strip() and amount > 0:
                    if is_rec:
                        db.add_recurring_expense(desc.strip(), cat, amount, int(due_day), ctx.year, ctx.month,
                                                 None if indefinite else int(n_months))
                        st.toast("Conta fixa cadastrada. Ela aparece sozinha nos próximos meses.")
                    else:
                        db.add_expense(ctx.month_id, desc.strip(), cat, amount, int(due_day))
                        st.toast("Conta adicionada")
                    st.rerun()
                else:
                    st.error("Preencha a descrição e um valor maior que zero.")


def render(ctx):
    ui.section("Contas do mês", f"{ui.MESES_PT[ctx.month]} de {ctx.year}")
    _add_form(ctx)

    if not ctx.expenses:
        ui.empty_state("receipt_long", "Nenhuma conta cadastrada",
                       "Use \"Adicionar conta\" acima para começar.")
        return

    total = sum(e["amount"] for e in ctx.expenses)
    pend = ctx.summary["total_pending"]
    ui.tiles([("Total do mês", fmt_money(total), ui.TEXT, f"{len(ctx.expenses)} conta(s)"),
              ("Falta pagar", fmt_money(pend), AMBER if pend > 0 else TEAL, "")])

    for e in sorted(ctx.expenses, key=lambda x: (x["paid"], x["due_day"])):
        sub, cls = due_label(e, ctx)
        tag = " · fixa" if e.get("recurring_id") else ""
        with st.container(key=f"keep_bill_{e['id']}"):
            c1, c2, c3 = st.columns([6, 1.3, 0.9], vertical_alignment="center")
            with c1:
                ui.html(ui.line_row(ui.cat_icon(e["category"]), e["description"],
                                    f"{e['category']} · {sub}{tag}", fmt_money(e["amount"]), cls))
            with c2:
                paid = st.toggle("Pago", value=bool(e["paid"]), key=f"paid_{e['id']}",
                                 label_visibility="collapsed")
                if paid != bool(e["paid"]):
                    db.toggle_expense_paid(e["id"], paid)
                    st.rerun()
            with c3:
                if st.button(":material/delete:", key=f"del_{e['id']}", help="Excluir conta"):
                    db.delete_expense(e["id"])
                    st.rerun()
        ui.html('<div class="rowline"></div>')
