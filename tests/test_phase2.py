import numpy as np
import pytest

from models.lijfrente import LijfrenteProduct, LijfrenteTracker, PayoutOption
from models.pensioen import PensioenProduct, PensioenTracker
from models.house import House, MortgageAmortization
from scenarios.spending import (
    FixedSpending,
    GeometricSpending,
    GuardrailsSpending,
    simulate_spending_paths,
)


class TestLijfrenteProduct:
    def test_growth_without_contributions(self):
        p = LijfrenteProduct(
            current_balance=100_000, growth_rate=0.07, contribution_per_year=0
        )
        result = p.simulate_growth(10)
        assert result == pytest.approx(100_000 * (1.07**10), rel=1e-2)

    def test_growth_with_contributions(self):
        p = LijfrenteProduct(
            current_balance=50_000, growth_rate=0.05, contribution_per_year=5_000
        )
        result = p.simulate_growth(10)
        assert result > 50_000

    def test_tijdelijke_payout_respects_cap(self):
        p = LijfrenteProduct(payout_option=PayoutOption.TIJDELIJKE, payout_duration=5)
        annual, duration = p.get_payout(pot_value=200_000, aow_age=67)
        assert annual <= 27_192.0
        assert duration >= 5

    def test_tijdelijke_duration_extends_to_respect_cap(self):
        p = LijfrenteProduct(payout_option=PayoutOption.TIJDELIJKE, payout_duration=5)
        annual, duration = p.get_payout(pot_value=200_000, aow_age=67)
        assert annual <= 27_192.0
        assert duration >= 7

    def test_levenslange_min_duration(self):
        p = LijfrenteProduct(payout_option=PayoutOption.LEVENSLANG, payout_start_age=63)
        _, duration = p.get_payout(pot_value=200_000, aow_age=67)
        assert duration >= 24

    def test_afkoop_klein_bedrag_no_penalty(self):
        p = LijfrenteProduct(payout_option=PayoutOption.AFKOOP)
        tax, revisierente = p.get_afkoop_tax(5_000)
        assert tax == 0.0
        assert revisierente == 0.0

    def test_afkoop_large_pot_penalized(self):
        p = LijfrenteProduct(payout_option=PayoutOption.AFKOOP)
        net, tax = p.get_afkoop_tax(100_000)
        assert tax > 0
        assert net < 100_000

    def test_min_duration_for_cap(self):
        p = LijfrenteProduct()
        dur = p.get_min_duration_for_cap(pot_value=100_000, annual_target=20_000)
        assert dur >= 5


class TestLijfrenteTracker:
    def test_add_product(self):
        t = LijfrenteTracker()
        t.add_product(LijfrenteProduct(current_balance=50_000))
        assert t.get_total_balance() == 50_000

    def test_contribute(self):
        t = LijfrenteTracker()
        t.contribute(10_000)
        assert t.get_total_balance() == 10_000

    def test_combined_payout(self):
        t = LijfrenteTracker()
        p1 = LijfrenteProduct(
            current_balance=100_000,
            payout_option=PayoutOption.TIJDELIJKE,
            payout_duration=10,
        )
        t.add_product(p1)
        annual, duration = t.get_combined_payout(aow_age=67)
        assert annual > 0
        assert duration == 10


class TestPensioenProduct:
    def test_accrued_capital_pre_retirement(self):
        p = PensioenProduct(
            current_balance=200_000,
            accrual_rate=0.025,
            expected_indexation=0.80,
            retirement_age=67,
        )
        result = p.get_accrued_capital_at_age(age=55, salary=75_000)
        assert result > 200_000

    def test_accrued_capital_post_retirement(self):
        p = PensioenProduct(current_balance=200_000, retirement_age=67)
        result = p.get_accrued_capital_at_age(age=67, salary=75_000)
        assert result == 200_000

    def test_bedrag_ineens(self):
        p = PensioenProduct(bedrag_ineens_rate=0.10)
        result = p.get_bedrag_ineens(500_000)
        assert result == 50_000

    def test_bedrag_ineens_capped_at_capital(self):
        p = PensioenProduct(bedrag_ineens_rate=0.10)
        result = p.get_bedrag_ineens(100_000)
        assert result == 10_000

    def test_simulate_to_retirement(self):
        p = PensioenProduct(
            current_balance=100_000,
            accrual_rate=0.025,
            expected_indexation=0.80,
            retirement_age=67,
        )
        result = p.simulate_to_retirement(
            current_age=55, salary_at_retirement=75_000, years=12
        )
        assert result > 100_000

    def test_jaarruimte(self):
        p = PensioenProduct(factor_a_per_year=5_000)
        space = p.get_jaarruimte(bruto_inkomen=75_000)
        assert space >= 0


class TestPensioenTracker:
    def test_add_and_total(self):
        t = PensioenTracker()
        t.add_product(PensioenProduct(current_balance=200_000))
        assert t.get_total_balance() == 200_000

    def test_total_factor_a(self):
        t = PensioenTracker()
        t.add_product(PensioenProduct(factor_a_per_year=5_000))
        assert t.get_total_factor_a() == 5_000


class TestHouse:
    def test_eigenwoningforfait(self):
        h = House(woz=350_000)
        forfait = h.get_eigenwoningforfait()
        assert forfait == pytest.approx(350_000 * 0.0035, rel=1e-3)

    def test_hra_cap(self):
        h = House(interest_rate=0.035, hra_cap_rate=0.3748)
        cap = h.get_hra_cap(interest_paid=10_000)
        assert cap <= 10_000 * h.hra_cap_rate
        assert cap <= 10_000 * h.interest_rate

    def test_amortization_schedule_annuitair(self):
        h = House(
            mortgage=200_000,
            remaining_term=10,
            amortization="annuitair",
            interest_rate=0.04,
        )
        sched = h.get_amortization_schedule(10)
        assert len(sched) == 10
        assert sum(sched) > 0

    def test_amortization_schedule_aflossingsvrij(self):
        h = House(
            mortgage=200_000,
            remaining_term=10,
            amortization="aflossingsvrij",
            interest_rate=0.04,
        )
        sched = h.get_amortization_schedule(10)
        assert all(s == 0.0 for s in sched)

    def test_remaining_hra_years(self):
        h = House(origination_year=2015)
        remaining = h.get_remaining_hra_years(2026)
        assert remaining == 30 - 11

    def test_bijleenregeling(self):
        h = House()
        new_mortgage = h.apply_bijleenregeling(
            equity_from_sale=50_000, new_mortgage=200_000
        )
        assert new_mortgage == 150_000


class TestMortgageAmortization:
    def test_annuity_monthly_payment(self):
        m = MortgageAmortization(
            principal=200_000,
            interest_rate=0.04,
            term_months=240,
            payment_type="annuitair",
        )
        payment = m.monthly_payment()
        assert payment > 0
        assert payment == pytest.approx(
            200_000
            * (0.04 / 12 * (1 + 0.04 / 12) ** 240)
            / ((1 + 0.04 / 12) ** 240 - 1),
            rel=1e-2,
        )

    def test_schedule_length(self):
        m = MortgageAmortization(
            principal=100_000,
            interest_rate=0.04,
            term_months=60,
            payment_type="lineair",
        )
        sched = m.get_schedule()
        assert len(sched) == 60


class TestSpendingModels:
    def test_fixed_spending(self):
        model = FixedSpending()
        result = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000
        )
        assert result == 30_000

    def test_geometric_spending(self):
        model = GeometricSpending(inflation_rate=0.02)
        result = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000
        )
        assert result > 30_000

    def test_guardrails_spending_respects_change_limit_when_above_ceiling(self):
        model = GuardrailsSpending(
            floor=0.8, ceiling=1.2, max_change=0.1, target_portfolio_pct=0.04
        )
        result = model.get_spending(
            age=65, portfolio_value=200_000, base_spending=30_000, prior_spending=30_000
        )
        assert result == 27_000

    def test_simulate_spending_paths(self):
        model = FixedSpending()
        portfolio = np.array([[500_000, 490_000, 480_000], [500_000, 510_000, 520_000]])
        spending = simulate_spending_paths(
            model, base_spending=30_000, portfolio_paths=portfolio, start_age=65
        )
        assert spending.shape == (2, 2)
        assert np.all(spending == 30_000)
