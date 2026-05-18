from models.aow import AOWCalculator, PartnerGapCalculator
import pytest

class TestAOW:
    def test_aow_age_lookup_1990(self):
        calc = AOWCalculator(birth_year=1990, residence_years=30)
        assert calc.aow_age == (69, 6)

    def test_aow_age_lookup_1959(self):
        calc = AOWCalculator(birth_year=1959, residence_years=50)
        assert calc.aow_age == (67, 0)

    def test_aow_age_lookup_1958(self):
        calc = AOWCalculator(birth_year=1958, residence_years=50)
        assert calc.aow_age == (66, 10)

    def test_accrual_rate_full(self):
        calc = AOWCalculator(birth_year=1990, residence_years=50)
        assert calc.accrual_rate == 1.0

    def test_accrual_rate_partial(self):
        calc = AOWCalculator(birth_year=1990, residence_years=30)
        assert calc.accrual_rate == 0.6

    def test_aow_before_eligibility(self):
        calc = AOWCalculator(birth_year=1990, residence_years=30)
        assert calc.get_aow_at_age(66) == 0.0

    def test_aow_at_exact_aow_age(self):
        calc = AOWCalculator(birth_year=1959, residence_years=50)
        assert calc.get_aow_at_age(67) > 0

    def test_aow_at_age_68_full_accrual(self):
        calc = AOWCalculator(birth_year=1959, residence_years=50)
        result = calc.get_aow_at_age(68)
        assert result == pytest.approx(15000 * 1.02, rel=1e-2)

    def test_aow_indexation_compounds(self):
        calc = AOWCalculator(birth_year=1959, residence_years=50)
        at_67 = calc.get_aow_at_age(67)
        at_68 = calc.get_aow_at_age(68)
        assert at_68 > at_67
        assert at_68 == pytest.approx(at_67 * 1.02, rel=1e-6)




class TestPartnerGap:
    def test_partner_gap_years(self):
        older = AOWCalculator(birth_year=1956, residence_years=50)
        younger = AOWCalculator(birth_year=1990, residence_years=50)
        gap_calc = PartnerGapCalculator(older, younger)
        assert gap_calc.get_partner_gap_years() == 3

    def test_dual_aow_before_younger_reaches_aow(self):
        older = AOWCalculator(birth_year=1990, residence_years=50)
        younger = AOWCalculator(birth_year=1993, residence_years=50)
        gap_calc = PartnerGapCalculator(older, younger)
        older_inc, younger_inc = gap_calc.calculate_dual_aow_income(
            current_year=2025, older_age=35, younger_age=32, household_has_partner=True
        )
        assert older_inc == 0.0
        assert younger_inc == 0.0
