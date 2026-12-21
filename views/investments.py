"""Investimentos atrelados a % do CDI, com aporte mensal, check-in de saldo real e vínculo com dívida."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import database as db
import finance_logic as fl
import ui
from ui import GOLD, TEAL, fmt_money

NO_DEBT = "Nenhuma (investimento livre)"


def _debt_options():
    opts = {NO_DEBT: None}
    opts.update({d["name"]: d["id"] for d in (dict(x) for x in db.list_debts(active_only=True))})
    return opts


def render(ctx):
    investments = [dict(i) for i in db.list_investments()]
    ui.section("Investimentos")
    st.caption("Rendimento calculado como % do CDI. Mantenha a taxa CDI atualizada para a projeção ficar precisa.")

    with st.expander("Cadastrar investimento", expanded=not investments):
        opts = _debt_options()
        with st.form("form_add_investment", clear_on_submit=True, border=False):
            name = st.text_input("Nome", placeholder="CDB Banco X, Tesouro Selic...")
            c1, c2 = st.columns(2)
            initial = c1.number_input("Aporte inicial (R$)", min_value=0.0, step=100.0, format="%.2f")
            monthly = c2.number_input("Aporte mensal (R$)", min_value=0.0, step=50.0, format="%.2f")
            c3, c4 = st.columns(2)
            pct = c3.number_input("% do CDI", min_value=0.0, value=100.0, step=5.0, format="%.2f")
            cdi = c4.number_input("CDI atual ao ano (%)", min_value=0.0, value=10.5, step=0.25, format="%.2f")
            c5, c6 = st.columns(2)
            sm = c5.selectbox("Mês do aporte inicial", list(range(1, 13)), index=ctx.today.month - 1,
                              format_func=lambda m: ui.MESES_PT[m], key="inv_sm")
            sy = c6.selectbox("Ano", list(range(ctx.today.year - 5, ctx.today.year + 1)), index=5, key="inv_sy")
            link = st.selectbox("Vincular a uma dívida (opcional)", list(opts.keys()),
                                help="O saldo do investimento abate visualmente essa dívida.")
            if st.form_submit_button("Adicionar investimento", type="primary", width="stretch"):
                if name.strip():
                    db.add_investment(name.strip(), initial, monthly, pct, cdi, sy, sm, linked_debt_id=opts[link])
                    st.toast("Investimento cadastrado")
                    st.rerun()
                else:
                    st.error("Informe o nome do investimento.")

    if not investments:
        ui.empty_state("trending_up", "Nenhum investimento cadastrado", "Cadastre acima para ver a evolução com juros do CDI.")
        return

    for inv in investments:
        checkins = [dict(c) for c in db.list_investment_checkins(inv["id"])]
        cmap = {(c["year"], c["month"]): c["real_balance"] for c in checkins}
        sim = fl.simulate_investment(inv["initial_value"], inv["monthly_contribution"], inv["percent_cdi"],
                                     inv["annual_cdi_rate"], inv["start_year"], inv["start_month"],
                                     ctx.year, ctx.month, checkins=cmap)
        ui.section(inv["name"], f"{inv['percent_cdi']:.0f}% do CDI")
        ui.tiles([
            ("Valor atual (projetado)", fmt_money(sim["current_balance"]), TEAL, ""),
            ("Total aportado", fmt_money(sim["total_contributed"]), ui.TEXT, ""),
            ("Juros acumulados", fmt_money(sim["total_interest"]), GOLD, ""),
            ("Rendimento mensal", f"{sim['monthly_rate'] * 100:.2f}%", ui.TEXT, f"CDI {inv['annual_cdi_rate']:.2f}% ao ano"),
        ])
        if sim["rows"]:
            df = pd.DataFrame(sim["rows"])
            df["label"] = df.apply(lambda r: f"{ui.MESES_PT[r['month']][:3]}/{str(r['year'])[2:]}", axis=1)
            fig = go.Figure()
            fig.add_trace(go.Bar(x=df["label"], y=df["total_contributed"], name="Aportado",
                                 marker_color="rgba(43,179,177,0.35)"))
            fig.add_trace(go.Scatter(x=df["label"], y=df["balance"], name="Saldo", mode="lines+markers",
                                     line=dict(color=GOLD, width=3),
                                     marker=dict(size=[10 if c else 4 for c in df["is_checkin"]],
                                                 symbol=["star" if c else "circle" for c in df["is_checkin"]])))
            fig.update_layout(barmode="overlay")
            st.plotly_chart(ui.style_fig(fig, 260), width="stretch", key=f"inv_chart_{inv['id']}")
            st.caption("Estrela = saldo real informado (check-in), que recalibra a projeção.")

        with st.expander("Editar taxa, registrar saldo real ou remover"):
            new_cdi = st.number_input("CDI ao ano (%)", min_value=0.0, value=float(inv["annual_cdi_rate"]),
                                      step=0.25, format="%.2f", key=f"cdi_{inv['id']}")
            new_pct = st.number_input("% do CDI", min_value=0.0, value=float(inv["percent_cdi"]),
                                      step=5.0, format="%.2f", key=f"pct_{inv['id']}")
            opts = _debt_options()
            cur = next((k for k, v in opts.items() if v == inv.get("linked_debt_id")), NO_DEBT)
            new_link = st.selectbox("Vincular a uma dívida", list(opts.keys()),
                                    index=list(opts.keys()).index(cur), key=f"link_{inv['id']}")
            if st.button("Salvar taxa e vínculo", key=f"savetax_{inv['id']}", width="stretch"):
                db.update_investment(inv["id"], inv["name"], inv["initial_value"], inv["monthly_contribution"],
                                     new_pct, new_cdi, inv["start_year"], inv["start_month"],
                                     linked_debt_id=opts[new_link])
                st.toast("Atualizado")
                st.rerun()
            st.markdown("---")
            real = st.number_input(f"Saldo real em {ui.MESES_PT[ctx.month]}/{ctx.year} (R$)", min_value=0.0,
                                   step=50.0, format="%.2f", key=f"real_{inv['id']}")
            if st.button("Registrar saldo real (check-in)", key=f"checkin_{inv['id']}", width="stretch"):
                if real > 0:
                    db.add_investment_checkin(inv["id"], ctx.year, ctx.month, real)
                    st.toast("Saldo real registrado")
                    st.rerun()
                else:
                    st.error("Informe um saldo maior que zero.")
            for c in checkins:
                cc1, cc2, cc3 = st.columns([2, 2, 1], vertical_alignment="center")
                cc1.write(f"{ui.MESES_PT[c['month']]}/{c['year']}")
                cc2.write(fmt_money(c["real_balance"]))
                if cc3.button(":material/delete:", key=f"delcheckin_{c['id']}"):
                    db.delete_investment_checkin(c["id"])
                    st.rerun()
            st.markdown("---")
            if st.button("Remover investimento", key=f"delinv_{inv['id']}"):
                db.delete_investment(inv["id"])
                st.rerun()
        ui.html('<div class="rowline"></div>')
