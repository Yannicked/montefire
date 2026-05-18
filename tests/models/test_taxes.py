from models.taxes import DutchTaxCalculator
import pytest

class TestTaxCalculator:
    def test_box1_pre_aow(self):
        tc = DutchTaxCalculator(is_post_aow=False)
        tax = tc.calculate_box1_tax(50_000)
        assert tax > 0

    def test_box1_post_aow_lower_rates(self):
        tc_pre = DutchTaxCalculator(is_post_aow=False)
        tc_post = DutchTaxCalculator(is_post_aow=True)
        pre_tax = tc_pre.calculate_box1_tax(50_000)
        post_tax = tc_post.calculate_box1_tax(50_000)
        assert post_tax < pre_tax

    def test_zvw(self):
        tc = DutchTaxCalculator()
        zvw = tc.calculate_zvw(50_000)
        assert zvw == pytest.approx(50_000 * 0.0532, rel=1e-2)

    def test_box3_zero_when_below_exemption(self):
        tc = DutchTaxCalculator()
        tax = tc.calculate_box3_tax(cash=30_000, investments=20_000, exemption=59_357)
        assert tax == 0.0

    def test_box3_positive_when_above_exemption(self):
        tc = DutchTaxCalculator()
        tax = tc.calculate_box3_tax(cash=80_000, investments=80_000, exemption=59_357)
        assert tax > 0

    def test_tijdelijke_cap_duration_too_short(self):
        tc = DutchTaxCalculator()
        cap = tc.calculate_tijdelijke_lijfrente_cap(pot_value=100_000, duration_years=3)
        assert cap == 0.0

    def test_tijdelijke_cap_enforced(self):
        tc = DutchTaxCalculator()
        cap = tc.calculate_tijdelijke_lijfrente_cap(pot_value=200_000, duration_years=5)
        assert cap == min(200_000 / 5, 27_192.0)

    def test_levenslange_min_duration(self):
        tc = DutchTaxCalculator()
        dur = tc.calculate_levenslange_lijfrente_min_duration(start_age=63, aow_age=67)
        assert dur >= 24
