"""
Regras de negócio: orçamento diário acumulativo e projeção de quitação de dívidas.
"""

import calendar
import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

# O servidor do Streamlit Cloud roda em UTC. Sem isso, depois das 21h no
# Brasil o app acharia que já é "amanhã" (e bagunçaria cota diária e streak).
APP_TIMEZONE = os.environ.get("VCHEK_TZ", "America/Sao_Paulo")


def today_local() -> date:
    """Data de hoje no fuso horário do usuário (padrão: Brasília)."""
    return datetime.now(ZoneInfo(APP_TIMEZONE)).date()


CATEGORIES = {
    "Moradia": "🏠",
    "Contas Fixas": "💡",
    "Alimentação": "🍽️",
    "Transporte": "🚗",
    "Saúde": "⚕️",
    "Educação": "📚",
    "Lazer": "🎮",
    "Dívidas": "💳",
    "Assinaturas": "📱",
    "Outros": "📦",
}


def days_in_month(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def compute_month_summary(salary: float, savings_goal: float, expenses: list):
    """Retorna totais gerais do mês."""
    total_expenses = sum(e["amount"] for e in expenses)
    total_paid = sum(e["amount"] for e in expenses if e["paid"])
    total_pending = total_expenses - total_paid
    available_for_daily = salary - total_expenses - savings_goal
    return {
        "total_expenses": total_expenses,
        "total_paid": total_paid,
        "total_pending": total_pending,
        "available_for_daily": available_for_daily,
    }


def compute_daily_budget(year, month, salary, savings_goal, expenses, daily_spending):
    """
    Calcula o orçamento diário base e o saldo acumulado dia a dia.

    Lógica: o valor "livre" do mês (salário - contas - meta de economia) é
    dividido igualmente pelos dias do mês. A cada dia, se você gastar menos
    que a cota do dia, a diferença positiva vai para o saldo acumulado
    (podendo ser usado/gasto depois ou virar economia extra). Se gastar mais,
    o saldo acumulado cai.
    """
    n_days = days_in_month(year, month)
    total_expenses = sum(e["amount"] for e in expenses)
    available = salary - total_expenses - savings_goal
    daily_base = available / n_days if n_days else 0

    spending_by_day = {}
    for s in daily_spending:
        spending_by_day[s["day"]] = spending_by_day.get(s["day"], 0) + s["amount"]

    today = today_local()
    is_current_month = (today.year == year and today.month == month)
    last_day_to_project = today.day if is_current_month else n_days

    rows = []
    running_balance = 0.0
    for day in range(1, n_days + 1):
        spent = spending_by_day.get(day, 0.0)
        running_balance += daily_base - spent
        rows.append({
            "day": day,
            "daily_budget": daily_base,
            "spent": spent,
            "diff": daily_base - spent,
            "running_balance": running_balance,
        })

    # Saldo "oficial" até hoje (não conta dias futuros que ainda não aconteceram)
    balance_until_today = 0.0
    for r in rows:
        if r["day"] <= last_day_to_project:
            balance_until_today = r["running_balance"]

    total_spent_month = sum(spending_by_day.values())

    return {
        "daily_base": daily_base,
        "available": available,
        "rows": rows,
        "balance_until_today": balance_until_today,
        "total_spent_month": total_spent_month,
        "n_days": n_days,
        "today_day": today.day if is_current_month else None,
        "is_current_month": is_current_month,
    }


def month_range(start_year, start_month, end_year, end_month):
    """Lista de tuplas (ano, mês) do início ao fim, inclusive."""
    result = []
    y, m = start_year, start_month
    while (y, m) <= (end_year, end_month):
        result.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return result


def simulate_investment(initial_value, monthly_contribution, percent_cdi,
                         annual_cdi_rate, start_year, start_month,
                         end_year, end_month, checkins=None):
    """
    Simula a evolução de um investimento atrelado a um percentual do CDI.

    - No primeiro mês, o saldo é o valor inicial (aporte inicial) e já
      recebe o rendimento do mês.
    - Nos meses seguintes, soma-se o aporte mensal antes de aplicar o
      rendimento do mês.
    - Se houver "checkins" (saldos reais informados pelo usuário) para um
      mês, o saldo real substitui o projetado a partir daquele ponto
      (recalibra a simulação com o valor real de mercado).

    Taxa mensal equivalente = ((1 + CDI a.a./100) ** (1/12) - 1) * (%CDI/100)
    """
    checkins = checkins or {}  # {(year, month): real_balance}

    monthly_cdi = (1 + annual_cdi_rate / 100.0) ** (1 / 12) - 1
    monthly_rate = monthly_cdi * (percent_cdi / 100.0)

    months = month_range(start_year, start_month, end_year, end_month)
    rows = []
    balance = 0.0
    total_contributed = 0.0

    for i, (y, m) in enumerate(months):
        contribution = initial_value if i == 0 else monthly_contribution
        total_contributed += contribution
        balance_before_interest = balance + contribution
        interest = balance_before_interest * monthly_rate
        balance = balance_before_interest + interest

        # recalibra com saldo real, se o usuário informou um check-in nesse mês
        if (y, m) in checkins:
            balance = checkins[(y, m)]

        rows.append({
            "year": y,
            "month": m,
            "contribution": contribution,
            "interest": interest,
            "balance": balance,
            "total_contributed": total_contributed,
            "is_checkin": (y, m) in checkins,
        })

    current_balance = rows[-1]["balance"] if rows else 0.0
    total_interest = current_balance - total_contributed

    return {
        "rows": rows,
        "monthly_rate": monthly_rate,
        "current_balance": current_balance,
        "total_contributed": total_contributed,
        "total_interest": total_interest,
    }


def compute_budget_streak(budget: dict) -> int:
    """
    Conta quantos dias seguidos (contando de trás para frente, a partir de
    hoje — ou do último dia, se o mês já acabou) o gasto ficou dentro da
    cota diária (diff >= 0). Para na primeira quebra.
    """
    rows = budget["rows"]
    last_day = budget["today_day"] if budget["is_current_month"] else budget["n_days"]
    if not last_day or not rows:
        return 0

    streak = 0
    for day in range(last_day, 0, -1):
        row = rows[day - 1]
        if row["diff"] >= -0.005:  # tolerância de arredondamento
            streak += 1
        else:
            break
    return streak


def month_ended_positive(budget: dict) -> bool:
    """True se o mês fechou (ou está, até hoje) com saldo acumulado >= 0."""
    return budget["balance_until_today"] >= -0.005


def project_debt_payoff(total_amount, paid_amount, monthly_payment, annual_interest_rate=0.0):
    """
    Projeta quantos meses faltam para quitar a dívida.
    Se houver taxa de juros anual (%), aplica juros compostos mensais simples
    sobre o saldo devedor antes de cada pagamento.
    """
    remaining = max(total_amount - paid_amount, 0.0)
    if remaining <= 0:
        return {"months": 0, "schedule": [], "total_interest": 0.0, "remaining": 0.0}

    monthly_rate = (annual_interest_rate / 100.0) / 12.0
    schedule = []
    balance = remaining
    months = 0
    total_interest = 0.0

    # proteção contra parcela menor que os juros (dívida nunca quitaria)
    if monthly_payment <= balance * monthly_rate and monthly_rate > 0:
        return {"months": None, "schedule": [], "total_interest": None, "remaining": remaining}

    while balance > 0.01 and months < 600:
        interest = balance * monthly_rate
        total_interest += interest
        balance += interest
        payment = min(monthly_payment, balance)
        balance -= payment
        months += 1
        schedule.append({
            "month": months,
            "interest": interest,
            "payment": payment,
            "balance": balance,
        })

    return {
        "months": months,
        "schedule": schedule,
        "total_interest": total_interest,
        "remaining": remaining,
    }
