"""Dívidas: cadastro, progresso, pagamento extra e simulador 'e se'."""
import streamlit as st

import database as db
import finance_logic as fl
import ui
from ui import DANGER, GOLD, TEAL, fmt_money
from views.common import invested_by_debt


def render(ctx):
    debts = [dict(d) for d in db.list_debts()]
    ui.section("Dívidas")

    with st.expander("Cadastrar dívida", expanded=not debts):
        with st.form("form_add_debt", clear_on_submit=True, border=False):
            name = st.text_input("Nome da dívida", placeholder="Cartão de crédito, empréstimo...")
            c1, c2 = st.columns(2)
            total = c1.number_input("Valor total (R$)", min_value=0.0, step=50.0, format="%.2f")
            paid = c2.number_input("Já pago (R$)", min_value=0.0, step=50.0, format="%.2f")
            c3, c4 = st.columns(2)
            monthly = c3.number_input("Parcela mensal (R$)", min_value=0.0, step=50.0, format="%.2f")
            rate = c4.number_input("Juros ao ano (%)", min_value=0.0, step=0.5, format="%.2f")
            if st.form_submit_button("Adicionar dívida", type="primary", width="stretch"):
                if name.strip() and total > 0:
                    db.add_debt(name.strip(), total, paid, monthly, rate)
                    st.toast("Dívida cadastrada")
                    st.rerun()
                else:
                    st.error("Informe o nome e um valor total maior que zero.")

    if not debts:
        ui.empty_state("credit_card", "Nenhuma dívida cadastrada",
                       "Cadastre acima para ver prazo de quitação e simular pagamentos extras.")
        return

    linked = invested_by_debt(ctx.year, ctx.month)

    for d in debts:
        remaining = max(d["total_amount"] - d["paid_amount"], 0)
        pct = d["paid_amount"] / d["total_amount"] * 100 if d["total_amount"] else 0
        proj = fl.project_debt_payoff(d["total_amount"], d["paid_amount"], d["monthly_payment"], d["interest_rate"])
        if proj["months"] is None:
            prev, prev_color, prev_sub = "Parcela insuficiente", DANGER, "não cobre os juros"
        elif proj["months"] == 0:
            prev, prev_color, prev_sub = "Quitada", TEAL, ""
        else:
            prev, prev_color = f"{proj['months']} meses", ui.TEXT
            prev_sub = f"juros estimados {fmt_money(proj['total_interest'] or 0)}"

        ui.html(f'<div class="sec"><span>{d["name"]}</span><small>{pct:.0f}% quitado</small></div>')
        ui.html(ui.progress_bar(pct))
        ui.tiles([
            ("Total", fmt_money(d["total_amount"]), ui.TEXT, ""),
            ("Já pago", fmt_money(d["paid_amount"]), TEAL, ""),
            ("Falta pagar", fmt_money(remaining), DANGER if remaining > 0 else TEAL, ""),
            ("Previsão de quitação", prev, prev_color, prev_sub),
        ])
        invested = sum(v for _, v in linked.get(d["id"], []))
        if invested > 0:
            names = ", ".join(n for n, _ in linked[d["id"]])
            net = max(remaining - invested, 0)
            ui.html(f'<div class="panel"><span class="chip gold">{ui.icon("savings")}Abatimento por investimento</span>'
                    f'<div style="margin-top:8px;font-size:0.812rem;color:#8FA5B5">{names} cobre '
                    f'<b style="color:{GOLD}">{fmt_money(min(invested, remaining))}</b>. '
                    f'Saldo devedor líquido: <b>{fmt_money(net)}</b></div></div>')

        with st.expander("Pagamento extra"):
            extra = st.number_input("Valor pago (R$)", min_value=0.0, step=50.0, format="%.2f", key=f"extra_{d['id']}")
            if st.button("Registrar pagamento", key=f"apply_{d['id']}", width="stretch"):
                if extra > 0:
                    db.update_debt(d["id"], d["name"], d["total_amount"],
                                   min(d["paid_amount"] + extra, d["total_amount"]),
                                   d["monthly_payment"], d["interest_rate"], d["active"])
                    st.toast("Pagamento registrado")
                    st.rerun()

        if remaining > 0:
            with st.expander("Simulador: e se eu pagasse mais por mês?"):
                extra_m = st.slider("Quanto a mais por mês (R$)", 0, max(int(remaining), 100), 0, 25,
                                    key=f"simextra_{d['id']}")
                new_monthly = d["monthly_payment"] + extra_m
                pn = fl.project_debt_payoff(d["total_amount"], d["paid_amount"], new_monthly, d["interest_rate"])
                now_txt = f"{proj['months']} meses" if proj["months"] is not None else "—"
                new_txt = f"{pn['months']} meses" if pn["months"] is not None else "insuficiente"
                ui.tiles([("Hoje", now_txt, ui.TEXT, f"parcela {fmt_money(d['monthly_payment'])}"),
                          ("Com o extra", new_txt, TEAL if pn["months"] is not None else DANGER,
                           f"parcela {fmt_money(new_monthly)}")])
                if proj["months"] and pn["months"] is not None and extra_m > 0:
                    saved_m = proj["months"] - pn["months"]
                    saved_i = max((proj["total_interest"] or 0) - (pn["total_interest"] or 0), 0)
                    st.success(f"Você quitaria {saved_m} mes(es) antes e economizaria {fmt_money(saved_i)} em juros.")
                else:
                    st.caption("Mova o controle para simular um valor extra mensal.")

        with st.expander("Mais opções"):
            if st.button("Remover dívida", key=f"deldebt_{d['id']}"):
                db.delete_debt(d["id"])
                st.rerun()
        ui.html('<div class="rowline"></div>')
