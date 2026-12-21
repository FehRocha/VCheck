"""Dashboard completo: cota do dia, indicadores, vencimentos, gráficos, dívidas e investimentos."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import database as db
import finance_logic as fl
import ui
from ui import AMBER, DANGER, GOLD, TEAL, fmt_money
from views.common import due_label, invested_by_debt, investments_total


def _salary_config(ctx):
    with st.expander("Salário e meta do mês", expanded=(ctx.salary <= 0)):
        c1, c2 = st.columns(2)
        salary = c1.number_input("Salário / renda do mês (R$)", min_value=0.0,
                                 value=float(ctx.salary), step=50.0, format="%.2f")
        goal = c2.number_input("Meta de economia (R$)", min_value=0.0,
                               value=float(ctx.savings_goal), step=50.0, format="%.2f",
                               help="Quanto você quer guardar além das contas. Sai antes de calcular a cota diária.")
        if st.button("Salvar", type="primary", key="save_salary"):
            db.update_month(ctx.month_id, salary, goal)
            st.toast("Salvo")
            st.rerun()


def _hero(ctx):
    b = ctx.budget
    chips, bar = "", ""
    if b["available"] <= 0:
        label, color = "Orçamento do mês", DANGER
        big = fmt_money(b["available"])
        sub = "Suas contas e metas passam do salário. Revise em Contas."
    elif ctx.is_current:
        spent = sum(s["amount"] for s in ctx.daily_spending if s["day"] == ctx.today.day)
        remaining = b["daily_base"] - spent
        pct = spent / b["daily_base"] * 100 if b["daily_base"] > 0 else 0
        color = TEAL if remaining >= 0 else DANGER
        label, big = "Você pode gastar hoje", fmt_money(remaining)
        sub = f"Gasto hoje {fmt_money(spent)} de {fmt_money(b['daily_base'])}"
        bar = ui.progress_bar(pct, color)
        streak = fl.compute_budget_streak(b)
        if streak > 0:
            s = "s" if streak != 1 else ""
            chips += (f'<span class="chip gold">{ui.icon("local_fire_department")}'
                      f'{streak} dia{s} seguido{s} dentro do orçamento</span> ')
        if fl.month_ended_positive(b):
            chips += f'<span class="chip teal">{ui.icon("emoji_events")}Mês no positivo</span>'
    else:
        label, color = "Cota livre por dia", TEAL
        big = fmt_money(b["daily_base"])
        sub = f"{ui.MESES_PT[ctx.month]} de {ctx.year} (mês selecionado)"
    ui.html(f'<div class="hero"><div class="lbl">{label}</div>'
            f'<div class="big" style="color:{color}">{big}</div>'
            f'<div class="sub">{sub}</div>{bar}{chips}</div>')


def _kpis(ctx):
    b, s = ctx.budget, ctx.summary
    bal = b["balance_until_today"]
    n_pend = sum(1 for e in ctx.expenses if not e["paid"])
    ui.tiles([
        ("Salário do mês", fmt_money(ctx.salary), ui.TEXT, ""),
        ("Total em contas", fmt_money(s["total_expenses"]), ui.TEXT, f"{len(ctx.expenses)} conta(s)"),
        ("Pendente de pagar", fmt_money(s["total_pending"]), AMBER, f"{n_pend} conta(s)"),
        ("Saldo acumulado", fmt_money(bal), TEAL if bal >= 0 else DANGER, "gastou menos que a cota = sobra"),
        ("Cota livre por dia", fmt_money(b["daily_base"]), TEAL, "salário − contas − meta"),
        ("Gasto avulso no mês", fmt_money(b["total_spent_month"]), ui.TEXT, ""),
    ], cols=3)


def _upcoming(ctx):
    pending = sorted([e for e in ctx.expenses if not e["paid"]], key=lambda e: e["due_day"])
    paid_n = len(ctx.expenses) - len(pending)
    ui.section("Próximos vencimentos", f"{paid_n} paga(s)" if paid_n else "")
    if not ctx.expenses:
        ui.empty_state("receipt_long", "Nenhuma conta neste mês",
                       "Cadastre em Contas do mês, ou crie contas fixas em Fixas e assinaturas.")
        return
    if not pending:
        ui.empty_state("task_alt", "Tudo pago por aqui", "Nenhuma conta pendente neste mês.")
        return
    shown = pending[:8]
    for e in shown:
        sub, cls = due_label(e, ctx)
        with st.container(key=f"keep_home_{e['id']}"):
            c1, c2 = st.columns([6, 1.3], vertical_alignment="center")
            with c1:
                ui.html(ui.line_row(ui.cat_icon(e["category"]), e["description"], sub,
                                    fmt_money(e["amount"]), cls))
            with c2:
                if st.toggle("Pago", value=False, key=f"home_paid_{e['id']}", label_visibility="collapsed"):
                    db.toggle_expense_paid(e["id"], True)
                    st.rerun()
    if len(pending) > len(shown):
        st.caption(f"+ {len(pending) - len(shown)} conta(s) pendente(s) em Contas do mês")


def _chart_balance(ctx):
    b = ctx.budget
    ui.section("Saldo acumulado por dia")
    df = pd.DataFrame(b["rows"])
    fig = go.Figure(go.Scatter(
        x=df["day"], y=df["running_balance"], mode="lines",
        line=dict(color=TEAL, width=3), fill="tozeroy", fillcolor="rgba(43,179,177,0.12)", name="Saldo"))
    fig.add_hline(y=0, line_dash="dot", line_color=ui.MUTED)
    if b["is_current_month"]:
        fig.add_vline(x=b["today_day"], line_dash="dash", line_color=GOLD)
    fig.update_layout(showlegend=False)
    st.plotly_chart(ui.style_fig(fig, 300), width="stretch")


def _chart_categories(ctx):
    ui.section("Contas por categoria")
    if not ctx.expenses:
        ui.empty_state("donut_small", "Sem contas neste mês", "Cadastre contas para ver a divisão por categoria.")
        return
    cat = pd.DataFrame(ctx.expenses).groupby("category")["amount"].sum().reset_index().sort_values("amount")
    fig = go.Figure(go.Bar(
        x=cat["amount"], y=cat["category"], orientation="h", marker=dict(color=TEAL),
        text=[fmt_money(v) for v in cat["amount"]], textposition="outside", cliponaxis=False))
    fig.update_layout(margin=dict(l=8, r=80, t=8, b=8), showlegend=False)
    st.plotly_chart(ui.style_fig(fig, max(260, 46 * len(cat))), width="stretch")


def _debts(ctx):
    debts = [dict(d) for d in db.list_debts(active_only=True)]
    if not debts:
        return
    linked = invested_by_debt(ctx.year, ctx.month)
    ui.section("Dívidas")
    for d in debts[:4]:
        remaining = max(d["total_amount"] - d["paid_amount"], 0)
        pct = d["paid_amount"] / d["total_amount"] * 100 if d["total_amount"] else 0
        proj = fl.project_debt_payoff(d["total_amount"], d["paid_amount"], d["monthly_payment"], d["interest_rate"])
        right = ("parcela insuficiente" if proj["months"] is None else
                 "quitada" if proj["months"] == 0 else f"{proj['months']} meses restantes")
        invested = sum(v for _, v in linked.get(d["id"], []))
        foot = ""
        if invested > 0:
            net = max(remaining - invested, 0)
            foot = (f'<div style="margin-top:8px;font-size:0.812rem"><span class="chip gold">{ui.icon("savings")}'
                    f'Investimento abate {fmt_money(min(invested, remaining))}</span> '
                    f'<span style="color:#8FA5B5">saldo líquido {fmt_money(net)}</span></div>')
        ui.html(f'<div class="panel"><div style="display:flex;justify-content:space-between;align-items:baseline">'
                f'<b>{d["name"]}</b><span style="font-size:0.750rem;color:#8FA5B5">{right}</span></div>'
                f'{ui.progress_bar(pct)}<div style="font-size:0.750rem;color:#8FA5B5">'
                f'{pct:.0f}% quitado · falta {fmt_money(remaining)}</div>{foot}</div>')


def _investments(ctx):
    total, contributed, interest, n = investments_total(ctx.year, ctx.month)
    if n == 0:
        return
    ui.section("Investimentos", f"{n} aplicação(ões)")
    ui.tiles([("Valor atual", fmt_money(total), TEAL, f"aportado {fmt_money(contributed)}"),
              ("Juros acumulados", fmt_money(interest), GOLD, "")])


def _shortcuts(ctx):
    if ctx.expenses:
        return
    ui.section("Por onde começar")
    with st.container(key="menu_list"):
        st.button("Adicionar uma conta do mês", icon=":material/receipt_long:", key="sc_bills",
                  width="stretch", on_click=ctx.goto, args=("bills",))
        st.button("Criar conta fixa ou assinatura", icon=":material/autorenew:", key="sc_rec",
                  width="stretch", on_click=ctx.goto, args=("recurring",))
        st.button("Lançar um gasto de hoje", icon=":material/add:", key="sc_spend",
                  width="stretch", on_click=ctx.goto, args=("spending",))


def render(ctx):
    _salary_config(ctx)
    if ctx.salary <= 0:
        ui.empty_state("payments", "Comece informando seu salário",
                       "Abra \"Salário e meta do mês\" acima para ver sua cota diária e os indicadores.")
        return
    with st.container(key="stack_home_a"):
        left, right = st.columns([1.2, 1], gap="large")
        with left:
            _hero(ctx)
            _kpis(ctx)
        with right:
            _upcoming(ctx)
            _debts(ctx)
            _investments(ctx)
            _shortcuts(ctx)
    with st.container(key="stack_home_b"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            _chart_balance(ctx)
        with c2:
            _chart_categories(ctx)
