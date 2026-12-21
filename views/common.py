"""Funções compartilhadas entre as telas."""
import database as db
import finance_logic as fl


def invested_by_debt(year: int, month: int) -> dict:
    """{id_da_dívida: [(nome_do_investimento, saldo_projetado), ...]} dos investimentos vinculados."""
    result = {}
    for inv in db.list_investments(active_only=True):
        inv = dict(inv)
        if not inv.get("linked_debt_id"):
            continue
        checkins = {(c["year"], c["month"]): c["real_balance"]
                    for c in db.list_investment_checkins(inv["id"])}
        sim = fl.simulate_investment(
            inv["initial_value"], inv["monthly_contribution"], inv["percent_cdi"],
            inv["annual_cdi_rate"], inv["start_year"], inv["start_month"],
            year, month, checkins=checkins,
        )
        result.setdefault(inv["linked_debt_id"], []).append((inv["name"], sim["current_balance"]))
    return result


def due_label(expense: dict, ctx):
    """Texto e classe de cor do vencimento de uma conta (mês atual considera 'hoje')."""
    d = expense["due_day"]
    if expense["paid"]:
        return "Pago", "ok"
    if ctx.is_current:
        diff = d - ctx.today.day
        if diff < 0:
            return f"Atrasada · dia {d}", "late"
        if diff == 0:
            return "Vence hoje", "warn"
        if diff <= 3:
            return f"Vence em {diff} dia{'s' if diff != 1 else ''}", "warn"
    return f"Vence dia {d}", ""


def investments_total(year: int, month: int):
    """(saldo_atual, total_aportado, juros, quantidade) somando todos os investimentos ativos."""
    total = contributed = 0.0
    n = 0
    for inv in db.list_investments(active_only=True):
        inv = dict(inv)
        checkins = {(c["year"], c["month"]): c["real_balance"]
                    for c in db.list_investment_checkins(inv["id"])}
        sim = fl.simulate_investment(
            inv["initial_value"], inv["monthly_contribution"], inv["percent_cdi"],
            inv["annual_cdi_rate"], inv["start_year"], inv["start_month"],
            year, month, checkins=checkins,
        )
        total += sim["current_balance"]
        contributed += sim["total_contributed"]
        n += 1
    return total, contributed, total - contributed, n
