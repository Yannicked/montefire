from dataclasses import dataclass
from typing import Literal


@dataclass
class RetirementScenario:
    name: str = "baseline"
    retirement_age: int = 67
    target_spending: float = 40_000.0
    spending_model: Literal["fixed", "geometric", "guardrails"] = "guardrails"
    guardrail_floor: float = 0.8
    guardrail_ceiling: float = 1.2
    guardrail_max_change: float = 0.1


@dataclass
class CoastFIResult:
    coast_age: int
    required_portfolio_at_coast: float
    total_accumulation_needed: float
    monthly_contribution_needed: float
    years_to_coast: int


class CoastFICalculator:
    def __init__(
        self,
        target_fire_number: float,
        target_spending: float,
        real_return: float = 0.045,
    ):
        self.target_fire_number = target_fire_number
        self.target_spending = target_spending
        self.real_return = real_return

    def calculate_coast_number(
        self, current_age: int, coast_age: int, life_expectancy: int = 95
    ) -> CoastFIResult:
        years_to_retire = coast_age - current_age
        years_in_retirement = life_expectancy - coast_age
        withdrawal_per_year = self.target_spending
        real_return = self.real_return

        portfolio_at_coast = 0.0
        for i in range(years_in_retirement):
            portfolio_at_coast = (portfolio_at_coast + withdrawal_per_year) / (
                1 + real_return
            )
        portfolio_at_coast = (
            withdrawal_per_year
            * (1 - (1 + real_return) ** (-years_in_retirement))
            / real_return
        )

        contribution_needed = portfolio_at_coast
        years = years_to_retire
        if years > 0:
            monthly = contribution_needed / years / 12
        else:
            monthly = 0.0

        return CoastFIResult(
            coast_age=coast_age,
            required_portfolio_at_coast=portfolio_at_coast,
            total_accumulation_needed=contribution_needed,
            monthly_contribution_needed=monthly,
            years_to_coast=years,
        )

    def find_coast_fi_age(
        self,
        current_age: int,
        current_portfolio: float,
        monthly_contribution: float,
        life_expectancy: int = 95,
    ) -> CoastFIResult | None:
        for age in range(current_age + 1, life_expectancy - 20):
            result = self.calculate_coast_number(current_age, age, life_expectancy)
            if (
                result.required_portfolio_at_coast
                <= current_portfolio + monthly_contribution * 12 * (age - current_age)
            ):
                return result
        return None


class SafeWithdrawalRateCalculator:
    def __init__(self, success_target: float = 0.95):
        self.success_target = success_target

    def calculate_swr(
        self,
        portfolio: float,
        retirement_age: int,
        life_expectancy: int,
        params,
    ) -> float:
        from monte_carlo import MonteCarloSimulator

        sim = MonteCarloSimulator(params)
        high = portfolio * 0.15
        low = portfolio * 0.01
        best_swr = low

        for _ in range(20):
            mid = (high + low) / 2
            result = sim.run(
                retirement_age=retirement_age,
                life_expectancy=life_expectancy,
                annual_spending=mid,
                initial_portfolio=portfolio,
            )
            if result.success_rate >= self.success_target:
                low = mid
                best_swr = mid
            else:
                high = mid

        return best_swr / portfolio


class RetirementScenarioRunner:
    def __init__(
        self,
        simulator,
        income_streams_builder,
        initial_portfolio: float,
        accumulation_builder=None,
    ):
        self.simulator = simulator
        self.income_streams_builder = income_streams_builder
        self.initial_portfolio = initial_portfolio
        self.accumulation_builder = accumulation_builder

    def run_scenario(
        self,
        scenario: RetirementScenario,
        life_expectancy: int,
        params,
    ) -> dict:
        income_streams = self.income_streams_builder(scenario.retirement_age)
        accumulation = (
            self.accumulation_builder(scenario.retirement_age)
            if self.accumulation_builder
            else None
        )
        result = self.simulator.run_with_accumulation(
            retirement_age=scenario.retirement_age,
            life_expectancy=life_expectancy,
            annual_spending=scenario.target_spending,
            initial_portfolio=self.initial_portfolio,
            income_streams=income_streams,
            accumulation=accumulation,
        )

        return {
            "name": scenario.name,
            "retirement_age": scenario.retirement_age,
            "target_spending": scenario.target_spending,
            "success_rate": result.success_rate,
            "median_terminal": result.median_terminal_wealth,
            "p10_terminal": result.percentile_10,
            "p90_terminal": result.percentile_90,
            "cvar_shortfall": result.cvar_shortfall_5pct,
            "result": result,
            "income_streams": income_streams,
        }

    def compare_scenarios(
        self,
        scenarios: list[RetirementScenario],
        life_expectancy: int,
        params,
    ) -> list[dict]:
        return [self.run_scenario(s, life_expectancy, params) for s in scenarios]
