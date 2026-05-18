from models.house import House, MortgageAmortization
import pytest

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
