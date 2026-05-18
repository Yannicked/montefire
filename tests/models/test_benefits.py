from models.benefits import ZorgtoeslagEligibility, HuurtoeslagEligibility, ToeslagenCalculator
import pytest

class TestZorgtoeslagEligibility:
    def test_low_income_full_subsidy(self):
        z = ZorgtoeslagEligibility()
        subsidy = z.calculate_subsidy(taxable_income=5_000.0, premium=1_800.0)
        assert subsidy == pytest.approx(1_800.0 * 0.75, rel=0.01)

    def test_mid_income_partial_subsidy(self):
        z = ZorgtoeslagEligibility()
        subsidy = z.calculate_subsidy(taxable_income=20_000.0, premium=1_800.0)
        assert 0 < subsidy < 1_800.0

    def test_high_income_no_subsidy(self):
        z = ZorgtoeslagEligibility()
        subsidy = z.calculate_subsidy(taxable_income=50_000.0, premium=1_800.0)
        assert subsidy == 0.0

    def test_partner_threshold_higher(self):
        z = ZorgtoeslagEligibility()
        single = z.get_income_threshold(is_partner=False)
        partner = z.get_income_threshold(is_partner=True)
        assert partner > single

    def test_children_threshold_higher(self):
        z = ZorgtoeslagEligibility()
        no_kids = z.get_income_threshold(has_children=False)
        with_kids = z.get_income_threshold(has_children=True)
        assert with_kids > no_kids




class TestHuurtoeslagEligibility:
    def test_low_income_renter_eligible(self):
        h = HuurtoeslagEligibility()
        eligible = h.is_eligible(age=25, rent=600.0, taxable_income=20_000.0)
        assert eligible is True

    def test_high_income_renter_not_eligible(self):
        h = HuurtoeslagEligibility()
        eligible = h.is_eligible(age=25, rent=1_500.0, taxable_income=60_000.0)
        assert eligible is False

    def test_too_young(self):
        h = HuurtoeslagEligibility()
        eligible = h.is_eligible(age=17, rent=600.0, taxable_income=20_000.0)
        assert eligible is False

    def test_high_wealth_blocks_subsidy(self):
        h = HuurtoeslagEligibility()
        subsidy = h.calculate_subsidy(
            rent=600.0, taxable_income=15_000.0, wealth=30_000.0
        )
        assert subsidy == 0.0




class TestToeslagenCalculator:
    def test_combined_zorg_and_huur(self):
        t = ToeslagenCalculator()
        total = t.get_total_subsidy(
            age=30, taxable_income=10_000.0, rent=500.0, zorg_premium=1_800.0
        )
        assert total > 0
