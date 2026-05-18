from models.lijfrente import LijfrenteProduct, LijfrenteTracker, PayoutOption
import pytest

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
