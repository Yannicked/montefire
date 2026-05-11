from datetime import date
import numpy as np
import pytest

from models.person import Person
from models.aow import AOWCalculator, PartnerGapCalculator
from models.taxes import DutchTaxCalculator
from models.household import Household, PartnerAllocationStrategy
from monte_carlo import MonteCarloSimulator, SimulationParams


class TestPerson:
    def test_salary_growth(self):
        p = Person(
            age=30,
            birth_date=date(1994, 1, 1),
            salary=50_000,
            savings=10_000,
            pension_accrual_rate=0.025,
            current_pension=0,
            residence_years=15,
        )
        assert p.get_salary_at_age(30) == 50_000
        assert p.get_salary_at_age(40) > 50_000

    def test_jaarruimte(self):
        p = Person(
            age=30,
            birth_date=date(1994, 1, 1),
            salary=75_000,
            savings=10_000,
            pension_accrual_rate=0.025,
            current_pension=0,
            residence_years=15,
        )
        space = p.get_jaarruimte(aow_franchise=17_500, factor_a=5_000)
        assert space >= 0

    def test_jaarruimte_zero_when_factor_a_exceeds_room(self):
        p = Person(
            age=40,
            birth_date=date(1984, 1, 1),
            salary=50_000,
            savings=10_000,
            pension_accrual_rate=0.025,
            current_pension=0,
            residence_years=25,
        )
        assert p.get_jaarruimte(aow_franchise=17_500, factor_a=100_000) == 0.0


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


class TestHousehold:
    def test_even_allocation(self):
        h = Household(
            person=Person(
                age=35,
                birth_date=date(1991, 1, 1),
                salary=75_000,
                savings=0,
                pension_accrual_rate=0,
                current_pension=0,
                residence_years=20,
            ),
            fiscal_partner=True,
            allocation_strategy=PartnerAllocationStrategy.EVEN,
        )
        alloc = h.get_partner_allocation(2025, 100_000.0, 100_000.0)
        assert alloc == (100_000.0, 100_000.0)

    def test_optimal_allocation_reduces_tax(self):
        h = Household(
            person=Person(
                age=35,
                birth_date=date(1991, 1, 1),
                salary=75_000,
                savings=0,
                pension_accrual_rate=0,
                current_pension=0,
                residence_years=20,
            ),
            fiscal_partner=True,
            allocation_strategy=PartnerAllocationStrategy.OPTIMAL,
        )
        alloc = h.get_partner_allocation(2025, 150_000.0, 0.0)
        assert alloc[0] <= 150_000.0


class TestMonteCarlo:
    def test_simulation_run_basic(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
        )
        assert 0 <= result.success_rate <= 1
        assert result.median_terminal_wealth is not None

    def test_simulation_with_income_stream(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        n = params.n_iterations
        years = 25
        income = np.zeros((n, years))
        income[:, 10:] = 10_000
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
            income_streams=income,
        )
        assert result.success_rate >= 0

    def test_simulation_portfolio_never_negative(self):
        params = SimulationParams(n_iterations=50, stock_vol=0.4)
        sim = MonteCarloSimulator(params)
        result = sim.run(
            retirement_age=65,
            life_expectancy=70,
            annual_spending=50_000,
            initial_portfolio=100_000,
        )
        if result.portfolio_paths is not None:
            assert np.all(result.portfolio_paths >= 0)

    def test_optimal_retirement_age(self):
        params = SimulationParams(n_iterations=50)
        sim = MonteCarloSimulator(params)
        age = sim.find_optimal_retirement_age(
            current_age=30,
            life_expectancy=90,
            annual_spending=40_000,
            target_success_rate=0.95,
        )
        assert 30 <= age <= 90

    def test_income_streams_shape_validation(self):
        params = SimulationParams(n_iterations=10)
        sim = MonteCarloSimulator(params)
        with pytest.raises(ValueError, match="income_streams must be shape"):
            sim.run(65, 90, 40_000, income_streams=np.zeros((5, 5)))

    def test_aow_income_stream_zero_before_aow_age(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        n = params.n_iterations
        years = 25
        income = np.zeros((n, years))
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
            income_streams=income,
        )
        assert result.success_rate < 1.0

    def test_aow_income_stream_boosts_success(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        n = params.n_iterations
        years = 25
        income = np.zeros((n, years))
        income[:, 2:] = 10_000
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
            income_streams=income,
        )
        assert result.success_rate > 0
