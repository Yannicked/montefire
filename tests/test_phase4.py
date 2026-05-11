import numpy as np
import pytest

from models.benefits import (
    ZorgtoeslagEligibility,
    HuurtoeslagEligibility,
    ToeslagenCalculator,
)
from scenarios.spending import FixedSpending, GeometricSpending, GuardrailsSpending
from scenarios.early_retirement import (
    RetirementScenario,
    CoastFICalculator,
    SafeWithdrawalRateCalculator,
    RetirementScenarioRunner,
)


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


class TestCoastFICalculator:
    def test_coast_fi_number_calculation(self):
        c = CoastFICalculator(
            target_fire_number=1_000_000.0, target_spending=40_000.0, real_return=0.045
        )
        result = c.calculate_coast_number(
            current_age=35, coast_age=50, life_expectancy=95
        )
        assert result.coast_age == 50
        assert result.required_portfolio_at_coast > 0
        assert result.required_portfolio_at_coast < 1_000_000.0

    def test_coast_fi_younger_ages_higher_target(self):
        c = CoastFICalculator(
            target_fire_number=1_000_000.0, target_spending=40_000.0, real_return=0.045
        )
        coast_at_45 = c.calculate_coast_number(
            current_age=35, coast_age=45, life_expectancy=95
        )
        coast_at_55 = c.calculate_coast_number(
            current_age=35, coast_age=55, life_expectancy=95
        )
        assert (
            coast_at_45.required_portfolio_at_coast
            > coast_at_55.required_portfolio_at_coast
        )

    def test_find_coast_fi_age_returns_result(self):
        c = CoastFICalculator(
            target_fire_number=1_000_000.0, target_spending=40_000.0, real_return=0.045
        )
        result = c.find_coast_fi_age(
            current_age=35,
            current_portfolio=100_000.0,
            monthly_contribution=1_000.0,
            life_expectancy=95,
        )
        assert result is not None
        assert result.coast_age >= 35

    def test_find_coast_fi_not_reachable(self):
        c = CoastFICalculator(
            target_fire_number=10_000_000.0, target_spending=40_000.0, real_return=0.045
        )
        result = c.find_coast_fi_age(
            current_age=35,
            current_portfolio=10_000.0,
            monthly_contribution=100.0,
            life_expectancy=95,
        )
        assert result is None


class TestRetirementScenario:
    def test_scenario_creation(self):
        s = RetirementScenario(
            name="early", retirement_age=60, target_spending=35_000.0
        )
        assert s.name == "early"
        assert s.retirement_age == 60
        assert s.target_spending == 35_000.0

    def test_scenario_guardrails_defaults(self):
        s = RetirementScenario(spending_model="guardrails")
        assert s.guardrail_floor == 0.8
        assert s.guardrail_ceiling == 1.2
        assert s.guardrail_max_change == 0.1


class TestSpendingModelsPhase4:
    def test_fixed_spending_infinite_loop_compatibility(self):
        model = FixedSpending()
        result = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000, prior_spending=None
        )
        assert result == 30_000

    def test_geometric_spending_grows_with_age(self):
        model = GeometricSpending(inflation_rate=0.02)
        at_65 = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000, prior_spending=None
        )
        at_70 = model.get_spending(
            age=70, portfolio_value=500_000, base_spending=30_000, prior_spending=None
        )
        assert at_70 > at_65

    def test_guardrails_spending_at_retirement_floor(self):
        model = GuardrailsSpending(
            floor=0.8, ceiling=1.2, max_change=0.1, target_portfolio_pct=0.04
        )
        result = model.get_spending(
            age=65, portfolio_value=100_000, base_spending=4_000, prior_spending=10_000
        )
        assert result == 9_000.0

    def test_guardrails_spending_capped_at_ceiling_then_changed(self):
        model = GuardrailsSpending(
            floor=0.8, ceiling=1.2, max_change=0.1, target_portfolio_pct=0.04
        )
        result = model.get_spending(
            age=65, portfolio_value=200_000, base_spending=30_000, prior_spending=30_000
        )
        assert result == 27_000.0


class TestSafeWithdrawalRateCalculator:
    def test_swr_is_positive(self):
        from monte_carlo import SimulationParams

        params = SimulationParams(n_iterations=100)
        swr = SafeWithdrawalRateCalculator(success_target=0.90)
        rate = swr.calculate_swr(
            portfolio=500_000.0,
            retirement_age=65,
            life_expectancy=90,
            params=params,
        )
        assert rate > 0
        assert rate < 0.20


class TestRetirementScenarioRunner:
    def test_run_single_scenario(self):
        from monte_carlo import MonteCarloSimulator, SimulationParams, IncomeStreams
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        runner = RetirementScenarioRunner(
            simulator=sim,
            income_streams_builder=lambda ret_age: IncomeStreams(aow=np.ones((100, 25)) * 9_000),
            initial_portfolio=300_000.0,
        )
        scenario = RetirementScenario(name="baseline", retirement_age=65, target_spending=25_000.0)
        result = runner.run_scenario(scenario, life_expectancy=90, params=params)
        assert result["success_rate"] >= 0.0
        assert result["median_terminal"] is not None

    def test_compare_scenarios(self):
        from monte_carlo import MonteCarloSimulator, SimulationParams

        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)

        scenario_a = RetirementScenario(name="retire_65", retirement_age=65, target_spending=25_000.0)
        scenario_b = RetirementScenario(name="retire_67", retirement_age=67, target_spending=25_000.0)

        runner = RetirementScenarioRunner(
            simulator=sim,
            income_streams_builder=lambda ret_age: None,
            initial_portfolio=300_000.0,
        )

        scenarios = [scenario_a, scenario_b]
        results = runner.compare_scenarios(scenarios, life_expectancy=90, params=params)
        assert len(results) == 2
        assert results[0]["retirement_age"] == 65
        assert results[1]["retirement_age"] == 67

        scenarios = [scenario_a, scenario_b]
        results = runner.compare_scenarios(scenarios, life_expectancy=90, params=params)
        assert len(results) == 2
        assert results[0]["retirement_age"] == 65
        assert results[1]["retirement_age"] == 67
