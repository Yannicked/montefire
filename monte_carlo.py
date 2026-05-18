from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Literal

import numpy as np


@dataclass
class SimulationParams:
    n_iterations: int = 10_000
    start_year: int = 2026
    end_year: int = 2056
    stock_allocation: float = 0.7
    stock_mean: float = 0.045
    stock_vol: float = 0.15
    bond_mean: float = 0.005
    bond_vol: float = 0.05
    inflation_mean: float = 0.02
    inflation_vol: float = 0.01
    stock_bond_correlation: float = 0.0
    stock_inflation_correlation: float = -0.2
    return_distribution: Literal["lognormal", "student_t", "bootstrap"] = "lognormal"
    n_bootstrap_blocks: int = 10
    box3_exemption: float = 59_357.0
    box3_rate: float = 0.36
    box3_fictitious_return_investments: float = 0.06
    box3_fictitious_return_cash: float = 0.0128
    use_guardrails: bool = False
    guardrail_floor: float = 0.8
    guardrail_ceiling: float = 1.2
    guardrail_max_change: float = 0.1
    guardrail_target_pct: float = 0.04


@dataclass
class IncomeStreams:
    aow: np.ndarray | None = None
    pensioen: np.ndarray | None = None
    lijfrente: np.ndarray | None = None

    def total(self) -> np.ndarray:
        parts = []
        if self.aow is not None:
            parts.append(self.aow)
        if self.pensioen is not None:
            parts.append(self.pensioen)
        if self.lijfrente is not None:
            parts.append(self.lijfrente)
        if not parts:
            return np.zeros((1, 1))
        first = parts[0]
        result = np.zeros_like(first)
        for p in parts:
            result = result + p
        return result


@dataclass
class AccumulationPhaseParams:
    current_age: int
    retirement_age: int
    contribution_per_year: float
    employer_pension_contribution: float
    lijfrente_contribution: float
    salary_growth_rate: float
    box3_cash: float = 0.0
    box3_investments: float = 0.0
    contribution_pct_of_salary: float = 0.0
    lijfrente_contribution_pct_of_salary: float = 0.0
    salary_at_start: float = 0.0


@dataclass
class SimulationResult:
    success_rate: float
    median_terminal_wealth: float
    percentile_10: float
    percentile_90: float
    cvar_shortfall_5pct: float
    time_to_ruin_percentiles: dict[str, float]
    total_spending_dist: np.ndarray
    portfolio_paths: np.ndarray | None = None
    spending_paths: np.ndarray | None = None
    mode: Literal["stochastic", "historical"] = "stochastic"


@dataclass
class SpendingAnalysisResult:
    spending_levels: np.ndarray
    success_rates: np.ndarray
    median_terminal_wealths: np.ndarray
    cvar_5pct: np.ndarray
    cvar_10pct: np.ndarray
    ruin_ages_median: np.ndarray
    target_success_rate: float


@dataclass
class HistoricalSimResult:
    success_rate: float
    n_periods: int
    n_survived: int
    percentile_results: dict[str, float]
    failure_ages: np.ndarray | None = None


class MonteCarloSimulator:
    def __init__(self, params: SimulationParams):
        self.params = params
        self._rng = np.random.default_rng(seed=42)

    def run(
        self,
        retirement_age: int,
        life_expectancy: int,
        annual_spending: float,
        initial_portfolio: float = 0.0,
        income_streams: IncomeStreams | np.ndarray | None = None,
        accumulation: AccumulationPhaseParams | None = None,
        spending_model: Literal["fixed", "geometric", "guardrails"] = "fixed",
        prior_spending: np.ndarray | None = None,
    ) -> SimulationResult:
        params = self.params
        n = params.n_iterations
        years = life_expectancy - retirement_age

        if isinstance(income_streams, np.ndarray):
            if income_streams.shape != (n, years):
                raise ValueError(f"income_streams must be shape ({n}, {years})")
            income_arr = income_streams
        elif income_streams is not None:
            income_arr = income_streams.total()
        else:
            income_arr = np.zeros((n, years))

        returns = self._generate_returns(n, years)
        inflation = returns[:, :, 2]

        spending = self._generate_spending_paths(
            base_spending=annual_spending,
            years=years,
            inflation_paths=inflation,
            model=spending_model,
            prior_spending=prior_spending,
        )

        portfolio = np.zeros((n, years + 1))
        portfolio[:, 0] = initial_portfolio

        for t in range(years):
            stock_ret = returns[:, t, 0]
            bond_ret = returns[:, t, 1]

            portfolio_growth = portfolio[:, t] * (
                stock_ret * params.stock_allocation
                + bond_ret * (1 - params.stock_allocation)
            )
            portfolio[:, t + 1] = (
                portfolio[:, t] + portfolio_growth + income_arr[:, t] - spending[:, t]
            )
            portfolio[:, t + 1] = np.maximum(portfolio[:, t + 1], 0)

        success = portfolio[:, -1] > 0
        success_rate = np.mean(success)

        terminal = portfolio[:, -1]
        median_terminal = np.median(terminal)
        p10 = np.percentile(terminal, 10)
        p90 = np.percentile(terminal, 90)

        shortfalls = -terminal[~success]
        cvar_5pct = np.mean(shortfalls) if len(shortfalls) > 0 else 0.0

        ruin_ages = self._find_ruin_ages(portfolio, retirement_age)
        ruin_p10 = (
            np.percentile(ruin_ages[ruin_ages > 0], 10)
            if np.any(ruin_ages > 0)
            else life_expectancy
        )
        ruin_p50 = (
            np.percentile(ruin_ages[ruin_ages > 0], 50)
            if np.any(ruin_ages > 0)
            else life_expectancy
        )

        return SimulationResult(
            success_rate=success_rate,
            median_terminal_wealth=median_terminal,
            percentile_10=p10,
            percentile_90=p90,
            cvar_shortfall_5pct=cvar_5pct,
            time_to_ruin_percentiles={"p10": float(ruin_p10), "p50": float(ruin_p50)},
            total_spending_dist=np.sum(spending, axis=1),
            portfolio_paths=portfolio,
            spending_paths=spending,
            mode="stochastic",
        )

    def run_with_accumulation(
        self,
        retirement_age: int,
        life_expectancy: int,
        annual_spending: float,
        initial_portfolio: float = 0.0,
        income_streams: IncomeStreams | None = None,
        accumulation: AccumulationPhaseParams | None = None,
    ) -> SimulationResult:
        params = self.params
        n = params.n_iterations
        accumulation_years = (
            retirement_age - accumulation.current_age if accumulation else 0
        )
        retirement_years = life_expectancy - retirement_age
        total_years = accumulation_years + retirement_years

        returns = self._generate_returns(n, total_years)
        spending = self._generate_spending_paths(
            annual_spending, total_years, returns[:, :, 2]
        )
        if accumulation:
            spending[:, :accumulation_years] = 0

        portfolio = np.zeros((n, total_years + 1))
        portfolio[:, 0] = initial_portfolio

        for t in range(total_years):
            stock_ret = returns[:, t, 0]
            bond_ret = returns[:, t, 1]

            contrib = 0.0
            if accumulation and t < accumulation_years:
                if accumulation.contribution_pct_of_salary > 0:
                    salary_now = accumulation.salary_at_start * (
                        (1 + accumulation.salary_growth_rate) ** t
                    )
                    contrib += salary_now * accumulation.contribution_pct_of_salary
                    contrib += accumulation.employer_pension_contribution
                    if accumulation.lijfrente_contribution_pct_of_salary > 0:
                        contrib += salary_now * accumulation.lijfrente_contribution_pct_of_salary
                    elif accumulation.lijfrente_contribution > 0:
                        contrib += accumulation.lijfrente_contribution
                else:
                    contrib += accumulation.contribution_per_year
                    contrib += accumulation.employer_pension_contribution
                    contrib += accumulation.lijfrente_contribution

                actual_return = stock_ret * params.stock_allocation + bond_ret * (1 - params.stock_allocation)
                box3_drag = self._calculate_box3_tax_drag(0.0, portfolio[:, t], params.box3_exemption, actual_return=actual_return)
                contrib = contrib - np.maximum(box3_drag, 0)

            income = np.zeros(n)
            if income_streams and t >= accumulation_years:
                r_year = t - accumulation_years
                aow = (
                    income_streams.aow[:, r_year]
                    if income_streams.aow is not None
                    else np.zeros(n)
                )
                pen = (
                    income_streams.pensioen[:, r_year]
                    if income_streams.pensioen is not None
                    else np.zeros(n)
                )
                lijf = (
                    income_streams.lijfrente[:, r_year]
                    if income_streams.lijfrente is not None
                    else np.zeros(n)
                )
                income = aow + pen + lijf

            portfolio_growth = portfolio[:, t] * (
                stock_ret * params.stock_allocation
                + bond_ret * (1 - params.stock_allocation)
            )

            box3_drag_retirement = 0.0
            if t >= accumulation_years:
                actual_return = stock_ret * params.stock_allocation + bond_ret * (1 - params.stock_allocation)
                box3_drag_retirement = self._calculate_box3_tax_drag(0.0, portfolio[:, t], params.box3_exemption, actual_return=actual_return)
                box3_drag_retirement = np.maximum(box3_drag_retirement, 0)

            portfolio[:, t + 1] = (
                portfolio[:, t] + portfolio_growth + contrib + income - spending[:, t] - box3_drag_retirement
            )
            if accumulation and t < accumulation_years:
                portfolio[:, t + 1] = np.maximum(portfolio[:, t + 1], 0)

        success = portfolio[:, -1] > 0
        success_rate = np.mean(success)

        terminal = portfolio[:, -1]
        median_terminal = np.median(terminal)
        p10 = np.percentile(terminal, 10)
        p90 = np.percentile(terminal, 90)

        shortfalls = -terminal[~success]
        cvar_5pct = np.mean(shortfalls) if len(shortfalls) > 0 else 0.0

        ruin_ages = self._find_ruin_ages(
            portfolio, accumulation.current_age if accumulation else retirement_age
        )
        ruin_p10 = (
            np.percentile(ruin_ages[ruin_ages > 0], 10)
            if np.any(ruin_ages > 0)
            else life_expectancy
        )
        ruin_p50 = (
            np.percentile(ruin_ages[ruin_ages > 0], 50)
            if np.any(ruin_ages > 0)
            else life_expectancy
        )

        return SimulationResult(
            success_rate=success_rate,
            median_terminal_wealth=median_terminal,
            percentile_10=p10,
            percentile_90=p90,
            cvar_shortfall_5pct=cvar_5pct,
            time_to_ruin_percentiles={"p10": float(ruin_p10), "p50": float(ruin_p50)},
            total_spending_dist=np.sum(spending, axis=1),
            portfolio_paths=portfolio,
            spending_paths=spending,
            mode="stochastic",
        )

    def _calculate_box3_tax_drag(
        self, cash: float, investments: float, exemption: float, actual_return: float | np.ndarray = None
    ) -> float | np.ndarray:
        params = self.params
        total = cash + investments

        if actual_return is not None:
            if np.isscalar(total):
                if total == 0.0:
                    return 0.0
                taxable = max(0.0, total - exemption)
                if taxable == 0.0:
                    return 0.0
                return taxable * actual_return * params.box3_rate
            else:
                taxable = np.maximum(0.0, total - exemption)
                if np.all(taxable == 0.0):
                    return 0.0
                return taxable * actual_return * params.box3_rate

        if np.isscalar(total):
            if total == 0.0:
                return 0.0
            taxable = max(0.0, total - exemption)
            if taxable == 0.0:
                return 0.0
            weighted_return = (
                min(cash, exemption) * params.box3_fictitious_return_cash
                + max(0.0, cash - exemption) * params.box3_fictitious_return_cash
                + investments * params.box3_fictitious_return_investments
            ) / total
            return taxable * weighted_return * params.box3_rate
        taxable = np.maximum(0.0, total - exemption)
        if np.all(taxable == 0.0):
            return 0.0
        safe_total = np.where(total == 0, 1.0, total)
        weighted_return = (
            np.minimum(cash, exemption) * params.box3_fictitious_return_cash
            + np.maximum(0.0, cash - exemption) * params.box3_fictitious_return_cash
            + investments * params.box3_fictitious_return_investments
        ) / safe_total
        return taxable * weighted_return * params.box3_rate

    def _generate_returns(self, n: int, years: int) -> np.ndarray:
        params = self.params
        match params.return_distribution:
            case "lognormal":
                return self._lognormal_returns(n, years)
            case "student_t":
                return self._student_t_returns(n, years)
            case "bootstrap":
                return self._bootstrap_returns(n, years)
            case _:
                return self._lognormal_returns(n, years)

    def _lognormal_returns(self, n: int, years: int) -> np.ndarray:
        p = self.params
        cov = np.array(
            [
                [
                    p.stock_vol**2,
                    p.stock_bond_correlation * p.stock_vol * p.bond_vol,
                    p.stock_inflation_correlation * p.stock_vol * p.inflation_vol,
                ],
                [
                    p.stock_bond_correlation * p.stock_vol * p.bond_vol,
                    p.bond_vol**2,
                    0.0,
                ],
                [
                    p.stock_inflation_correlation * p.stock_vol * p.inflation_vol,
                    0.0,
                    p.inflation_vol**2,
                ],
            ]
        )

        L = np.linalg.cholesky(cov)
        z = self._rng.standard_normal((n, years, 3))
        z = z @ L.T

        stock_returns = np.exp(p.stock_mean + z[:, :, 0]) - 1
        bond_returns = np.exp(p.bond_mean + z[:, :, 1]) - 1
        inflation = np.exp(p.inflation_mean + z[:, :, 2]) - 1

        return np.stack([stock_returns, bond_returns, inflation], axis=-1)

    def _student_t_returns(self, n: int, years: int) -> np.ndarray:
        p = self.params
        df = 5
        z = self._rng.standard_normal((n, years, 3))
        chi2 = self._rng.chisquare(df, (n, years)) / df
        t_samples = z / np.sqrt(chi2[:, :, np.newaxis])

        stock_returns = np.exp(p.stock_mean + t_samples[:, :, 0] * p.stock_vol) - 1
        bond_returns = np.exp(p.bond_mean + t_samples[:, :, 1] * p.bond_vol) - 1
        inflation = np.exp(p.inflation_mean + t_samples[:, :, 2] * p.inflation_vol) - 1

        return np.stack([stock_returns, bond_returns, inflation], axis=-1)

    def _bootstrap_returns(self, n: int, years: int) -> np.ndarray:
        p = self.params
        block_size = max(years // p.n_bootstrap_blocks, 1)
        returns = np.zeros((n, years, 3))

        for i in range(n):
            for b in range(p.n_bootstrap_blocks):
                start = b * block_size
                end = min(start + block_size, years)
                for t in range(start, end):
                    returns[i, t, 0] = self._rng.normal(p.stock_mean, p.stock_vol)
                    returns[i, t, 1] = self._rng.normal(p.bond_mean, p.bond_vol)
                    returns[i, t, 2] = self._rng.normal(
                        p.inflation_mean, p.inflation_vol
                    )

        return returns

    def _generate_spending_paths(
        self,
        base_spending: float,
        years: int,
        inflation_paths: np.ndarray,
        model: Literal["fixed", "geometric", "guardrails"] = "fixed",
        prior_spending: np.ndarray | None = None,
    ) -> np.ndarray:
        n = self.params.n_iterations
        spending = np.zeros((n, years))

        if model == "fixed":
            cumulative_inflation = np.cumprod(1 + inflation_paths, axis=1)
            spending = base_spending * cumulative_inflation

        elif model == "geometric":
            cumulative_inflation = np.cumprod(1 + inflation_paths, axis=1)
            spending = base_spending * cumulative_inflation

        elif model == "guardrails":
            from scenarios.spending import GuardrailsSpending

            g = GuardrailsSpending(
                floor=self.params.guardrail_floor,
                ceiling=self.params.guardrail_ceiling,
                max_change=self.params.guardrail_max_change,
                target_portfolio_pct=self.params.guardrail_target_pct,
            )
            for t in range(years):
                age = t
                port_val = base_spending
                prior = prior_spending[:, t] if prior_spending is not None else None
                spending[:, t] = g.get_spending(age, port_val, base_spending, prior)
            if prior_spending is None:
                for t in range(years):
                    age = t
                    port_val = base_spending
                    for i in range(n):
                        prior_val = spending[i, t - 1] if t > 0 else None
                        spending[i, t] = g.get_spending(
                            age, port_val, base_spending, prior_val
                        )

        return spending

    def _find_ruin_ages(self, portfolio: np.ndarray, start_age: int) -> np.ndarray:
        ruin_ages = np.full(portfolio.shape[0], start_age + portfolio.shape[1] - 1)
        for i in range(portfolio.shape[0]):
            ruin_idx = np.where(portfolio[i] <= 0)[0]
            if len(ruin_idx) > 0:
                ruin_ages[i] = start_age + ruin_idx[0]
        return ruin_ages

    def find_optimal_retirement_age(
        self,
        current_age: int,
        life_expectancy: int,
        annual_spending: float,
        target_success_rate: float = 0.95,
    ) -> int:
        low = current_age
        high = life_expectancy - 5

        while low < high:
            mid = (low + high) // 2
            result = self.run(mid, life_expectancy, annual_spending)
            if result.success_rate >= target_success_rate:
                high = mid
            else:
                low = mid + 1

        return low

    async def simulate_async(self, **kwargs) -> SimulationResult:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: self.run(**kwargs))

    def run_spending_analysis(
        self,
        retirement_age: int,
        life_expectancy: int,
        min_spending: float = 10000,
        max_spending: float = 100000,
        n_levels: int = 50,
        initial_portfolio: float = 0.0,
        income_streams: IncomeStreams | None = None,
        accumulation: AccumulationPhaseParams | None = None,
        target_success_rate: float = 0.95,
    ) -> SpendingAnalysisResult:
        spending_levels = np.linspace(min_spending, max_spending, n_levels)
        n = len(spending_levels)
        success_rates = np.zeros(n)
        median_terminals = np.zeros(n)
        cvar_5pct = np.zeros(n)
        cvar_10pct = np.zeros(n)
        ruin_ages = np.zeros(n)

        for i, spending in enumerate(spending_levels):
            result = self.run_with_accumulation(
                retirement_age=retirement_age,
                life_expectancy=life_expectancy,
                annual_spending=spending,
                initial_portfolio=initial_portfolio,
                income_streams=income_streams,
                accumulation=accumulation,
            )
            success_rates[i] = result.success_rate
            median_terminals[i] = result.median_terminal_wealth
            cvar_5pct[i] = result.cvar_shortfall_5pct

            shortfalls_10 = -result.portfolio_paths[:, -1][result.portfolio_paths[:, -1] < 0] if np.any(result.portfolio_paths[:, -1] < 0) else np.array([0])
            cvar_10pct[i] = np.mean(shortfalls_10) if len(shortfalls_10) > 0 else 0

            if result.time_to_ruin_percentiles:
                ruin_ages[i] = result.time_to_ruin_percentiles.get("p50", life_expectancy)
            else:
                ruin_ages[i] = life_expectancy

        return SpendingAnalysisResult(
            spending_levels=spending_levels,
            success_rates=success_rates,
            median_terminal_wealths=median_terminals,
            cvar_5pct=cvar_5pct,
            cvar_10pct=cvar_10pct,
            ruin_ages_median=ruin_ages,
            target_success_rate=target_success_rate,
        )

    def run_historical(
        self,
        historical_returns,
        retirement_age: int,
        life_expectancy: int,
        annual_spending: float,
        initial_portfolio: float = 0.0,
        income_streams: IncomeStreams | None = None,
        start_year: int | None = None,
    ) -> HistoricalSimResult:
        years = life_expectancy - retirement_age
        n_periods = len(historical_returns.year) - years + 1

        if n_periods <= 0:
            return HistoricalSimResult(
                success_rate=0.0, n_periods=0, n_survived=0, percentile_results={}
            )

        survived = 0
        terminal_wealths = []
        failure_ages = []

        for start_idx in range(n_periods):
            stock = historical_returns.stock_returns[start_idx : start_idx + years]
            bond = historical_returns.bond_returns[start_idx : start_idx + years]
            cpi = historical_returns.cpi[start_idx : start_idx + years]

            portfolio_val = initial_portfolio

            for t in range(years):
                growth = portfolio_val * (
                    stock[t] * self.params.stock_allocation
                    + bond[t] * (1 - self.params.stock_allocation)
                )

                income = 0.0
                if income_streams:
                    r_idx = t
                    aow = (
                        income_streams.aow[0, r_idx]
                        if income_streams.aow is not None
                        else 0.0
                    )
                    pen = (
                        income_streams.pensioen[0, r_idx]
                        if income_streams.pensioen is not None
                        else 0.0
                    )
                    lijf = (
                        income_streams.lijfrente[0, r_idx]
                        if income_streams.lijfrente is not None
                        else 0.0
                    )
                    income = aow + pen + lijf

                spending = annual_spending * np.prod(1 + cpi[: t + 1])
                portfolio_val = max(portfolio_val + growth + income - spending, 0)

                if portfolio_val <= 0 and len(failure_ages) == start_idx:
                    failure_ages.append(retirement_age + t)

            terminal_wealths.append(portfolio_val)
            if portfolio_val > 0:
                survived += 1

        terminal_arr = np.array(terminal_wealths)
        return HistoricalSimResult(
            success_rate=survived / n_periods,
            n_periods=n_periods,
            n_survived=survived,
            percentile_results={
                "p10": float(np.percentile(terminal_arr, 10)),
                "p50": float(np.median(terminal_arr)),
                "p90": float(np.percentile(terminal_arr, 90)),
            },
            failure_ages=np.array(failure_ages) if failure_ages else None,
        )
