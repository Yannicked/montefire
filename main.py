from __future__ import annotations

from pathlib import Path
from typing import Optional, Literal
import numpy as np
import yaml
from pydantic import BaseModel, Field

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    _HAS_MATPLOTLIB = True
except ImportError:
    plt = None
    _HAS_MATPLOTLIB = False

from models import Person, AOWCalculator, PensioenProduct, PensioenTracker
from models.lijfrente import LijfrenteProduct, LijfrenteTracker, PayoutOption, calculate_income_tax
from models.person import SalaryGrowthParams
from monte_carlo import (
    MonteCarloSimulator,
    SimulationParams,
    IncomeStreams,
    AccumulationPhaseParams,
    SpendingAnalysisResult,
)
from data.market_data import HistoricalReturns
from analysis.metrics import aggregate_simulation_result
from analysis.export import export_all, export_results_json
from scenarios.early_retirement import (
    RetirementScenario,
    RetirementScenarioRunner,
    CoastFICalculator,
)
from utils import BOX3_EXEMPTION_2026, BOX3_RATE, BOX3_FICTITIOUS_RETURN_INVESTMENTS, BOX3_FICTITIOUS_RETURN_CASH


class PersonConfig(BaseModel):
    age: int
    salary: float
    savings: float
    pension_accrual_rate: float
    current_pension: float
    residence_years: int
    career_stage: str = "mid_career"


class HouseholdConfig(BaseModel):
    partner_age: Optional[int] = None
    combined_income: Optional[float] = None
    fiscal_partner: bool = False
    allocation_strategy: str = "optimal"
    children: int = 0


class IncomeGrowthConfig(BaseModel):
    early_career_years: int
    early_career_growth: float
    mid_career_growth: float
    late_career_growth: float


class PensionConfig(BaseModel):
    factor_a_per_year: float = 0.0
    aow_franchise: float = 17500.0
    expected_indexation: float = 0.80
    accrual_rate: float = 0.0


class LijfrenteConfig(BaseModel):
    current_balance: float = 0.0
    contribution_per_year: float = 0.0
    contribution_pct_of_salary: float = 0.0
    reserveringsruimte: float = 0.0
    growth_rate: float = 0.07
    payout_option: Literal["tijdelijk", "levenslang", "afkoop"] = "levenslang"
    payout_start_age: int = 67
    payout_duration: int = 20


class AOWConfig(BaseModel):
    birth_year: int
    residence_years: int


class HouseConfig(BaseModel):
    mortgage: float = 0.0
    woz: float = 0.0
    origination_year: int = 2023
    interest_rate: float = 0.04
    remaining_term: int = 30
    amortization: str = "annuitair"
    eigenwoningforfait_rate: float = 0.0035
    hra_max_deduction_rate: float = 0.3748


class InvestmentsConfig(BaseModel):
    current_balance: float = 0.0
    stock_allocation: float = 0.7
    fund: str = "meesman_world"
    hedged: bool = False
    stock_return_mean: float = 0.07
    stock_return_vol: float = 0.15
    bond_return_mean: float = 0.03
    bond_return_vol: float = 0.05
    stock_bond_correlation: float = 0.0
    contribution_per_year: float = 0.0
    contribution_pct_of_salary: float = 0.0


class GuardrailsConfig(BaseModel):
    floor: float = 0.8
    ceiling: float = 1.2
    max_change: float = 0.1


class SpendingAnalysisConfig(BaseModel):
    min_spending: float = 10000
    max_spending: float = 100000
    n_levels: int = 50
    target_success_rate: float = 0.95


class SimulationConfig(BaseModel):
    mode: Literal["stochastic", "historical", "both"] = "stochastic"
    n_iterations: int = 1000
    stock_bond_correlation: float = 0.0
    stock_inflation_correlation: float = -0.2
    return_distribution: Literal["lognormal", "historical"] = "lognormal"
    box3_exemption: float = 59357.0
    box3_rate: float = 0.36
    inflation_rate: float = 0.025


class RetirementConfig(BaseModel):
    retirement_age: int = 65
    life_expectancy: int = 92
    target_spending: float = 30000.0
    spending_model: Literal["guardrails", "fixed", "variable", "analysis"] = "guardrails"
    spending_analysis: SpendingAnalysisConfig = Field(default_factory=SpendingAnalysisConfig)
    guardrails: GuardrailsConfig = Field(default_factory=GuardrailsConfig)


class SuccessMetricConfig(BaseModel):
    primary: Literal["strict", "bequest"] = "strict"
    bequest_target: float = 0.0
    cvar_level: float = 0.05


class ScenarioCompareItem(BaseModel):
    name: str
    retirement_age: int
    target_spending: Optional[float] = None
    spending_model: Optional[str] = None


class ScenariosConfig(BaseModel):
    results_dir: Optional[str] = None
    compare: list[ScenarioCompareItem] = Field(default_factory=list)


class Config(BaseModel):
    person: PersonConfig
    household: HouseholdConfig
    income_growth: IncomeGrowthConfig
    pension: PensionConfig
    lijfrente: LijfrenteConfig
    aow: AOWConfig
    house: HouseConfig
    investments: InvestmentsConfig
    simulation: SimulationConfig
    retirement: RetirementConfig
    success_metric: SuccessMetricConfig
    scenarios: ScenariosConfig = Field(default_factory=ScenariosConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Config":
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data)


def build_person(cfg: Config) -> Person:
    ig = cfg.income_growth
    return Person(
        age=cfg.person.age,
        birth_date=None,
        salary=cfg.person.salary,
        savings=cfg.person.savings,
        pension_accrual_rate=cfg.person.pension_accrual_rate,
        current_pension=cfg.person.current_pension,
        residence_years=cfg.person.residence_years,
        career_stage=cfg.person.career_stage,
        growth_params=SalaryGrowthParams(
            early_career_years=ig.early_career_years,
            early_career_growth=ig.early_career_growth,
            mid_career_growth=ig.mid_career_growth,
            late_career_growth=ig.late_career_growth,
        ),
    )


def build_aow(cfg: Config) -> AOWCalculator:
    return AOWCalculator(
        birth_year=cfg.aow.birth_year,
        residence_years=cfg.aow.residence_years,
    )


def build_pensioen(cfg: Config, person: Person) -> PensioenTracker:
    tracker = PensioenTracker()
    product = PensioenProduct(
        current_balance=person.current_pension,
        accrual_rate=cfg.pension.accrual_rate,
        factor_a_per_year=cfg.pension.factor_a_per_year,
        retirement_age=cfg.retirement.retirement_age,
        expected_indexation=cfg.pension.expected_indexation,
    )
    tracker.add_product(product)
    return tracker


def build_lijfrente_tracker(cfg: Config) -> LijfrenteTracker:
    growth_rate = cfg.lijfrente.growth_rate
    tracker = LijfrenteTracker()
    tracker.add_product(
        LijfrenteProduct(
            current_balance=cfg.lijfrente.current_balance,
            contribution_per_year=cfg.lijfrente.contribution_per_year,
            growth_rate=growth_rate,
            payout_option=PayoutOption(cfg.lijfrente.payout_option),
            payout_start_age=cfg.lijfrente.payout_start_age,
            payout_duration=cfg.lijfrente.payout_duration,
            reserveringsruimte=cfg.lijfrente.reserveringsruimte,
        )
    )
    return tracker


def build_accumulation_params(
    cfg: Config,
    person: Person,
    retirement_age: int,
) -> AccumulationPhaseParams:
    return AccumulationPhaseParams(
        current_age=person.age,
        retirement_age=retirement_age,
        contribution_per_year=cfg.investments.contribution_per_year,
        contribution_pct_of_salary=cfg.investments.contribution_pct_of_salary,
        employer_pension_contribution=(
            person.salary * cfg.pension.accrual_rate
            if cfg.pension.accrual_rate > 0
            else 0.0
        ),
        lijfrente_contribution=cfg.lijfrente.contribution_per_year,
        lijfrente_contribution_pct_of_salary=cfg.lijfrente.contribution_pct_of_salary,
        salary_growth_rate=cfg.income_growth.late_career_growth,
        salary_at_start=person.salary,
        box3_cash=0.0,
        box3_investments=cfg.investments.current_balance,
    )


def _compute_stream_components(
    income_streams: IncomeStreams,
    inc_years: int,
    use_median: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    fetch = np.median if use_median else np.mean
    aow_vals = fetch(income_streams.aow[:, :inc_years], axis=0) if income_streams.aow is not None else np.zeros(inc_years)
    pen_vals = fetch(income_streams.pensioen[:, :inc_years], axis=0) if income_streams.pensioen is not None else np.zeros(inc_years)
    lijf_vals = fetch(income_streams.lijfrente[:, :inc_years], axis=0) if income_streams.lijfrente is not None else np.zeros(inc_years)
    gross = aow_vals + pen_vals + lijf_vals
    return aow_vals, pen_vals, lijf_vals, gross


def _compute_retirement_tax_series(
    gross_income: np.ndarray,
    ret_portfolios: np.ndarray,
    inc_ret_ages: np.ndarray,
    aow_age: int,
    box3_exemption_series: np.ndarray,
    expected_return: float | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    n = len(gross_income)
    income_tax = np.zeros(n)
    box3_tax = np.zeros(n)
    for i, age in enumerate(inc_ret_ages):
        income_tax[i] = calculate_income_tax(gross_income[i], aow_age, age)
    for i, age in enumerate(inc_ret_ages):
        port_val = np.median(ret_portfolios[:, i])
        exemption = box3_exemption_series[i] if i < len(box3_exemption_series) else box3_exemption_series[-1]
        if port_val > exemption:
            taxable = port_val - exemption
            if expected_return is not None:
                box3_tax[i] = taxable * expected_return * BOX3_RATE
            else:
                box3_tax[i] = taxable * BOX3_FICTITIOUS_RETURN_INVESTMENTS * BOX3_RATE
    return income_tax, box3_tax


def _plot_income_streams_subplot(
    ax,
    inc_ret_ages: np.ndarray,
    aow_vals: np.ndarray,
    pen_vals: np.ndarray,
    lijf_vals: np.ndarray,
    income_tax: np.ndarray,
    box3_tax: np.ndarray,
    target_spending: np.ndarray,
    net_income: np.ndarray,
    portfolio_withdrawal: np.ndarray,
) -> None:
    gross = aow_vals + pen_vals + lijf_vals
    tax_free_income = gross + portfolio_withdrawal
    ax.bar(inc_ret_ages, aow_vals / 1000, color="blue", alpha=0.7, label="AOW")
    ax.bar(inc_ret_ages, pen_vals / 1000, bottom=aow_vals / 1000, color="green", alpha=0.7, label="Pensioen")
    ax.bar(inc_ret_ages, lijf_vals / 1000, bottom=(aow_vals + pen_vals) / 1000, color="orange", alpha=0.7, label="Lijfrente")
    ax.bar(inc_ret_ages, portfolio_withdrawal / 1000, bottom=tax_free_income / 1000 - portfolio_withdrawal / 1000, color="purple", alpha=0.7, label="Portfolio Withdrawal")
    ax.bar(inc_ret_ages, -income_tax / 1000, color="red", alpha=0.7, label="Income Tax")
    ax.bar(inc_ret_ages, -box3_tax / 1000, bottom=(-income_tax / 1000), color="darkred", alpha=0.7, label="Box3 Tax")
    ax.plot(inc_ret_ages, (net_income + portfolio_withdrawal) / 1000, color="green", linewidth=2, label="Net after Tax")
    ax.set_xlabel("Age")
    ax.set_ylabel("Annual Amount (EUR thousands)")
    ax.legend(loc="upper right", fontsize=6)
    ax.grid(alpha=0.3)
    ax.axhline(0, color="black", linewidth=0.5)


def build_retirement_income_streams(
    aow: AOWCalculator,
    pensioen: PensioenTracker,
    lijfrente: LijfrenteTracker,
    n_iterations: int,
    retirement_age: int,
    life_expectancy: int,
    aow_age: int,
    accumulation: AccumulationPhaseParams | None = None,
) -> IncomeStreams:
    years = life_expectancy - retirement_age
    aow_arr = np.zeros((n_iterations, years))
    pensioen_arr = np.zeros((n_iterations, years))
    lijfrente_arr = np.zeros((n_iterations, years))

    lijfrente_annual = 0.0
    if lijfrente.products:
        p = lijfrente.products[0]
        effective_start_age = max(retirement_age, p.payout_start_age, aow_age - 10)
        if effective_start_age >= p.payout_start_age:
            years_to_payout = effective_start_age - p.payout_start_age

            if accumulation and accumulation.lijfrente_contribution_pct_of_salary > 0:
                years_accumulating = effective_start_age - accumulation.current_age
                balance = p.current_balance
                for t in range(years_accumulating):
                    salary = accumulation.salary_at_start * ((1 + accumulation.salary_growth_rate) ** t)
                    contrib = salary * accumulation.lijfrente_contribution_pct_of_salary
                    balance = balance * (1 + p.growth_rate) + contrib
                grown_balance = balance
            else:
                grown_balance = p.current_balance * (1 + p.growth_rate) ** years_to_payout

            lijfrente_annual, _ = p.get_payout(grown_balance, aow_age, current_age=effective_start_age)
            lijfrente_annual = max(lijfrente_annual, 0.0)

    for t in range(years):
        age = retirement_age + t
        aow_arr[:, t] = aow.get_aow_at_age(age, index_from_age=accumulation.current_age if accumulation else None)

        if pensioen.products:
            pen_product = pensioen.products[0]
            capital = pen_product.get_accrued_capital_at_age(age, salary=0)
            annual = pensioen.get_annual_pension_income(capital, age)
            if age >= pen_product.retirement_age:
                pensioen_arr[:, t] = annual

        if lijfrente.products and age >= lijfrente.products[0].payout_start_age:
            lijfrente_arr[:, t] = lijfrente_annual

    return IncomeStreams(aow=aow_arr, pensioen=pensioen_arr, lijfrente=lijfrente_arr)


def _save_charts(
    portfolio_paths: np.ndarray | None,
    current_age: int,
    retirement_age: int,
    results_dir: str,
    income_streams: IncomeStreams | None = None,
    spending_paths: np.ndarray | None = None,
    scenario_name: str = "default",
    box3_exemption: float = 59_357.0,
    inflation_rate: float = 0.025,
    expected_return: float = 0.0,
) -> None:
    if not _HAS_MATPLOTLIB or portfolio_paths is None:
        return
    out = Path(results_dir)
    out.mkdir(parents=True, exist_ok=True)

    total_years = portfolio_paths.shape[1] - 1
    start_age = current_age
    all_ages = np.arange(start_age, start_age + total_years + 1)

    p10 = np.percentile(portfolio_paths, 10, axis=0)
    p50 = np.median(portfolio_paths, axis=0)
    p90 = np.percentile(portfolio_paths, 90, axis=0)

    accumulation_years = retirement_age - current_age

    fig, axes = plt.subplots(2, 4, figsize=(24, 10))

    ax = axes[0, 0]
    ax.fill_between(all_ages, p10 / 1e6, p90 / 1e6, alpha=0.25, color="steelblue", label="10-90th pct")
    ax.plot(all_ages, p50 / 1e6, color="steelblue", linewidth=2, label="Median")
    ax.axvline(current_age, color="gray", linestyle="--", alpha=0.6, label="Today")
    ax.axvline(retirement_age, color="green", linestyle="--", alpha=0.6, label="Retirement")
    ax.set_xlabel("Age")
    ax.set_ylabel("Portfolio (EUR millions)")
    ax.set_title("Portfolio Projection to Retirement")
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[0, 1]
    n_paths = portfolio_paths.shape[0]
    sample_size = min(500, n_paths)
    sample_indices = np.random.choice(n_paths, sample_size, replace=False)
    for idx in sample_indices:
        ax.plot(all_ages, portfolio_paths[idx] / 1e6, alpha=0.05, color="steelblue", linewidth=0.3)
    ax.plot(all_ages, p50 / 1e6, color="orange", linewidth=2, label="Median")
    ax.axvline(current_age, color="gray", linestyle="--", alpha=0.6)
    ax.axvline(retirement_age, color="green", linestyle="--", alpha=0.6)
    ax.set_xlabel("Age")
    ax.set_ylabel("Portfolio (EUR millions)")
    ax.set_title(f"All {n_paths} Paths (sample of {sample_size})")
    ymin = min(p10.min() / 1e6, 0)
    ymax = p90.max() / 1e6 * 1.1
    ax.set_ylim(ymin, ymax)
    ax.grid(alpha=0.3)

    ax = axes[0, 2]
    ax.hist(portfolio_paths[:, -1] / 1000, bins=40, color="steelblue", alpha=0.7, edgecolor="white")
    median_tw = np.median(portfolio_paths[:, -1])
    ax.axvline(median_tw / 1000, color="orange", linewidth=2, label=f"Median €{median_tw/1e6:.1f}M")
    ax.set_xlabel("Terminal Wealth (EUR thousands)")
    ax.set_ylabel("Count")
    ax.set_title("Terminal Wealth Distribution")
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[0, 3]
    success = portfolio_paths[:, -1] > 0
    ruin_ages = np.zeros(n_paths)
    for i in range(n_paths):
        ruin_idx = np.where(portfolio_paths[i] <= 0)[0]
        if len(ruin_idx) > 0:
            ruin_ages[i] = start_age + ruin_idx[0]
        else:
            ruin_ages[i] = np.nan
    valid_ruin = ruin_ages[~np.isnan(ruin_ages)]
    ax.hist(valid_ruin, bins=30, color="red", alpha=0.7, edgecolor="white")
    ax.set_xlabel("Age of Ruin")
    ax.set_ylabel("Count")
    ax.set_title(f"Ruin Ages ({len(valid_ruin)}/{n_paths} ruined)")
    ax.grid(alpha=0.3)

    ax = axes[1, 0]
    acc_ages = all_ages[:accumulation_years + 1]
    acc_p10 = p10[:accumulation_years + 1]
    acc_p50 = p50[:accumulation_years + 1]
    acc_p90 = p90[:accumulation_years + 1]
    ax.fill_between(acc_ages, acc_p10 / 1e6, acc_p90 / 1e6, alpha=0.3, color="green", label="10-90th pct")
    ax.plot(acc_ages, acc_p50 / 1e6, color="green", linewidth=2, label="Median")
    ax.axvline(current_age, color="gray", linestyle="--", alpha=0.6, label="Today")
    ax.set_xlabel("Age")
    ax.set_ylabel("Portfolio (EUR millions)")
    ax.set_title(f"Accumulation Phase (Age {current_age} → {retirement_age})")
    ax.legend()
    ax.grid(alpha=0.3)
    ymax = max(acc_p90.max() / 1e6, 1)
    ax.set_ylim(0, ymax * 1.1)

    ret_ages = all_ages[accumulation_years:]
    ret_years = len(ret_ages)

    inc_years = min(ret_years, income_streams.aow.shape[1]) if income_streams.aow is not None else 0
    inc_ret_ages = ret_ages[:inc_years]

    if income_streams is not None and inc_years > 0:
        aow_age_val = 70
        ret_portfolios = portfolio_paths[:, accumulation_years:accumulation_years + inc_years]
        target_spending_arr = np.median(spending_paths[:, accumulation_years:accumulation_years + inc_years], axis=0) if spending_paths is not None else np.zeros(inc_years)
        box3_exemption_series = np.array([box3_exemption * (1 + inflation_rate) ** i for i in range(inc_years)])

        for ax, use_median, title in [
            (axes[1, 1], False, "Income Streams (Mean)"),
            (axes[1, 2], True, "Income Streams (Median)"),
        ]:
            aow_vals, pen_vals, lijf_vals, gross = _compute_stream_components(income_streams, inc_years, use_median)
            income_tax, box3_tax = _compute_retirement_tax_series(gross, ret_portfolios, inc_ret_ages, aow_age_val, box3_exemption_series, expected_return=expected_return)
            net_income = gross - income_tax - box3_tax
            portfolio_withdrawal = np.maximum(target_spending_arr - net_income, 0)
            _plot_income_streams_subplot(ax, inc_ret_ages, aow_vals, pen_vals, lijf_vals, income_tax, box3_tax, target_spending_arr, net_income, portfolio_withdrawal)
            ax.set_title(title)
    else:
        ax = axes[1, 1]
        ax.text(0.5, 0.5, "Income stream data\nnot available", ha="center", va="center", transform=ax.transAxes)
        ax.set_title("Income Streams in Retirement")
        axes[1, 2].axis("off")

    if spending_paths is not None and inc_years > 0:
        ax = axes[1, 3]
        ret_start = accumulation_years
        ret_spending = spending_paths[:, ret_start:ret_start + inc_years]

        spend_p10 = np.percentile(ret_spending, 10, axis=0)
        spend_p50 = np.median(ret_spending, axis=0)
        spend_p90 = np.percentile(ret_spending, 90, axis=0)

        ax.fill_between(inc_ret_ages, spend_p10 / 1000, spend_p90 / 1000, alpha=0.3, color="red", label="10-90th pct")
        ax.plot(inc_ret_ages, spend_p50 / 1000, color="red", linewidth=2, label="Median")
        ax.set_xlabel("Age")
        ax.set_ylabel("Annual Spending (EUR thousands)")
        ax.set_title("Spending in Retirement")
        ax.legend()
        ax.grid(alpha=0.3)
    else:
        ax = axes[1, 3]
        ax.text(0.5, 0.5, "Spending data\nnot available", ha="center", va="center", transform=ax.transAxes)
        ax.set_title("Spending in Retirement")

    fig.suptitle(f"Scenario: {scenario_name}", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / f"portfolio_projection_{scenario_name}.png", dpi=150)
    plt.close(fig)
    print(f"  Saved chart: {out / f'portfolio_projection_{scenario_name}.png'}")


def _save_accumulation_charts(
    current_age: int,
    retirement_age: int,
    results_dir: str,
    accumulation: AccumulationPhaseParams | None = None,
    scenario_name: str = "default",
    box3_exemption: float = 59_357.0,
    box3_rate: float = 0.36,
    box3_fictitious_return_investments: float = 0.06,
    box3_fictitious_return_cash: float = 0.0128,
    stock_allocation: float = 0.7,
    initial_portfolio: float = 0.0,
    initial_lijfrente: float = 0.0,
    inflation_rate: float = 0.025,
    expected_return: float | None = None,
) -> None:
    if not _HAS_MATPLOTLIB:
        return
    if accumulation is None:
        return

    out = Path(results_dir)
    out.mkdir(parents=True, exist_ok=True)

    accumulation_years = retirement_age - current_age
    acc_ages = np.arange(current_age, retirement_age + 1)
    t_values = np.arange(accumulation_years + 1)

    salary_at_year = np.array([
        accumulation.salary_at_start * ((1 + accumulation.salary_growth_rate) ** t)
        for t in t_values
    ])

    personal_inv = np.array([
        salary_at_year[t] * accumulation.contribution_pct_of_salary if accumulation.contribution_pct_of_salary > 0 else accumulation.contribution_per_year
        for t in t_values
    ])

    employer_pens = np.full(len(t_values), accumulation.employer_pension_contribution)

    lijfrente = np.array([
        salary_at_year[t] * accumulation.lijfrente_contribution_pct_of_salary if accumulation.lijfrente_contribution_pct_of_salary > 0 else accumulation.lijfrente_contribution
        for t in t_values
    ])

    gross_contrib = personal_inv + employer_pens + lijfrente

    if expected_return is None:
        expected_return = stock_allocation * 0.07 + (1 - stock_allocation) * 0.03

    inv_portfolio_vals = np.zeros(len(t_values))
    inv_portfolio_no_box3 = np.zeros(len(t_values))
    lijf_portfolio_vals = np.zeros(len(t_values))
    total_portfolio_vals = np.zeros(len(t_values))
    total_portfolio_no_box3 = np.zeros(len(t_values))

    inv_portfolio_vals[0] = accumulation.box3_investments
    inv_portfolio_no_box3[0] = accumulation.box3_investments
    lijf_portfolio_vals[0] = initial_lijfrente

    total_portfolio_vals[0] = inv_portfolio_vals[0] + lijf_portfolio_vals[0]
    total_portfolio_no_box3[0] = total_portfolio_vals[0]

    for t in range(1, len(t_values)):
        salary = salary_at_year[t]
        yearly_personal = salary * accumulation.contribution_pct_of_salary if accumulation.contribution_pct_of_salary > 0 else accumulation.contribution_per_year
        yearly_lijf = salary * accumulation.lijfrente_contribution_pct_of_salary if accumulation.lijfrente_contribution_pct_of_salary > 0 else accumulation.lijfrente_contribution

        inv_growth = inv_portfolio_vals[t-1] * expected_return
        inv_growth_no_box3 = inv_portfolio_no_box3[t-1] * expected_return
        lijf_growth = lijf_portfolio_vals[t-1] * expected_return

        inv_box3_taxable = max(0, inv_portfolio_vals[t-1] - box3_exemption * (1 + inflation_rate) ** t)
        if inv_box3_taxable > 0:
            if expected_return is not None:
                inv_box3_drag = inv_box3_taxable * expected_return * box3_rate
            else:
                inv_box3_drag = inv_box3_taxable * (stock_allocation * 0.07 + (1 - stock_allocation) * 0.03) * box3_rate
        else:
            inv_box3_drag = 0

        inv_portfolio_vals[t] = inv_portfolio_vals[t-1] + inv_growth + yearly_personal - inv_box3_drag
        inv_portfolio_no_box3[t] = inv_portfolio_no_box3[t-1] + inv_growth_no_box3 + yearly_personal
        lijf_portfolio_vals[t] = lijf_portfolio_vals[t-1] + lijf_growth + yearly_lijf

        total_portfolio_vals[t] = inv_portfolio_vals[t] + lijf_portfolio_vals[t]
        total_portfolio_no_box3[t] = inv_portfolio_no_box3[t] + lijf_portfolio_vals[t]

    box3_impact = total_portfolio_no_box3 - total_portfolio_vals

    fig, axes = plt.subplots(2, 3, figsize=(21, 10))

    ax = axes[0, 0]
    ax.stackplot(acc_ages,
                 inv_portfolio_vals / 1e6, lijf_portfolio_vals / 1e6,
                 labels=["Personal Investments", "Lijfrente"],
                 colors=["blue", "orange"],
                 alpha=0.7)
    ax.set_xlabel("Age")
    ax.set_ylabel("Portfolio (EUR millions)")
    ax.set_title("Portfolio Growth (Stacked by Source)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)

    ax = axes[0, 1]
    ax.plot(acc_ages, total_portfolio_no_box3 / 1e6, color="blue", linewidth=2, label="Without Box3")
    ax.plot(acc_ages, total_portfolio_vals / 1e6, color="green", linewidth=2, label="With Box3")
    ax.fill_between(acc_ages, total_portfolio_vals / 1e6, total_portfolio_no_box3 / 1e6, alpha=0.3, color="red", label="Box3 Impact")
    ax.set_xlabel("Age")
    ax.set_ylabel("Portfolio (EUR millions)")
    ax.set_title("Portfolio With vs Without Box3 Tax")
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[0, 2]
    ax.plot(acc_ages, box3_impact / 1000, color="red", linewidth=2, label="Box3 Impact")
    ax.fill_between(acc_ages, 0, box3_impact / 1000, alpha=0.3, color="red")
    ax.set_xlabel("Age")
    ax.set_ylabel("EUR thousands")
    ax.set_title("Cumulative Box3 Tax Drag on Portfolio")
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[1, 0]
    ax.stackplot(acc_ages,
                 personal_inv / 1000, lijfrente / 1000, employer_pens / 1000,
                 labels=["Personal", "Lijfrente", "Employer"],
                 colors=["blue", "orange", "green"],
                 alpha=0.7)
    ax.set_xlabel("Age")
    ax.set_ylabel("Annual Amount (EUR thousands)")
    ax.set_title("Annual Contributions")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)

    ax = axes[1, 1]
    ax.plot(acc_ages, salary_at_year / 1000, color="purple", linewidth=2, label="Salary")
    ax.set_xlabel("Age")
    ax.set_ylabel("Salary (EUR thousands)")
    ax.set_title("Salary Growth During Accumulation")
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[1, 2]
    cum_personal = np.cumsum(personal_inv)
    cum_lijfrente = np.cumsum(lijfrente)
    cum_employer = np.cumsum(employer_pens)
    ax.plot(acc_ages, cum_personal / 1000, color="blue", linewidth=2, label="Personal (Cumulative)")
    ax.plot(acc_ages, cum_lijfrente / 1000, color="orange", linewidth=2, label="Lijfrente (Cumulative)")
    ax.plot(acc_ages, cum_employer / 1000, color="green", linewidth=2, label="Employer (Cumulative)")
    ax.plot(acc_ages, (cum_personal + cum_lijfrente + cum_employer) / 1000, color="purple", linewidth=2.5, linestyle="--", label="Total")
    ax.set_xlabel("Age")
    ax.set_ylabel("EUR thousands")
    ax.set_title("Cumulative Contributions by Source")
    ax.legend()
    ax.grid(alpha=0.3)

    fig.suptitle(f"Accumulation Phase: {scenario_name}", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / f"accumulation_{scenario_name}.png", dpi=150)
    plt.close(fig)
    print(f"  Saved chart: {out / f'accumulation_{scenario_name}.png'}")


def _save_spending_analysis_chart(
    analysis: SpendingAnalysisResult,
    results_dir: str,
    scenario_name: str = "default",
) -> None:
    if not _HAS_MATPLOTLIB:
        return
    out = Path(results_dir)
    out.mkdir(parents=True, exist_ok=True)

    spending_k = analysis.spending_levels / 1000

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    ax = axes[0]
    ax.plot(spending_k, analysis.success_rates * 100, color="steelblue", linewidth=2)
    ax.axhline(analysis.target_success_rate * 100, color="green", linestyle="--", alpha=0.7, label=f"Target {analysis.target_success_rate:.0%}")
    idx_95 = np.argmin(np.abs(analysis.success_rates - 0.95))
    idx_90 = np.argmin(np.abs(analysis.success_rates - 0.90))
    idx_80 = np.argmin(np.abs(analysis.success_rates - 0.80))
    ax.scatter([spending_k[idx_95]], [analysis.success_rates[idx_95] * 100], color="green", s=100, zorder=5)
    ax.scatter([spending_k[idx_90]], [analysis.success_rates[idx_90] * 100], color="orange", s=100, zorder=5)
    ax.scatter([spending_k[idx_80]], [analysis.success_rates[idx_80] * 100], color="red", s=100, zorder=5)
    ax.annotate(f"95%: €{analysis.spending_levels[idx_95]/1000:.0f}k", xy=(spending_k[idx_95], analysis.success_rates[idx_95] * 100), xytext=(5, 10), textcoords="offset points", fontsize=8)
    ax.annotate(f"90%: €{analysis.spending_levels[idx_90]/1000:.0f}k", xy=(spending_k[idx_90], analysis.success_rates[idx_90] * 100), xytext=(5, -15), textcoords="offset points", fontsize=8)
    ax.annotate(f"80%: €{analysis.spending_levels[idx_80]/1000:.0f}k", xy=(spending_k[idx_80], analysis.success_rates[idx_80] * 100), xytext=(5, 10), textcoords="offset points", fontsize=8)
    ax.set_xlabel("Annual Spending (EUR thousands)")
    ax.set_ylabel("Success Rate (%)")
    ax.set_title("Success Rate by Spending Level")
    ax.set_ylim(0, 105)
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[1]
    ax_twin = ax.twinx()
    ax.plot(spending_k, analysis.median_terminal_wealths / 1000, color="blue", linewidth=2, label="Median Terminal Wealth")
    ax_twin.plot(spending_k, analysis.ruin_ages_median, color="red", linewidth=2, linestyle="--", label="Median Ruin Age")
    ax.set_xlabel("Annual Spending (EUR thousands)")
    ax.set_ylabel("Median Terminal Wealth (EUR thousands)", color="blue")
    ax_twin.set_ylabel("Median Ruin Age", color="red")
    ax.set_title("Terminal Wealth & Ruin Age by Spending")
    ax.grid(alpha=0.3)
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax_twin.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper right")

    fig.suptitle(f"Spending Analysis: {scenario_name}", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / f"spending_analysis_{scenario_name}.png", dpi=150)
    plt.close(fig)
    print(f"  Saved chart: {out / f'spending_analysis_{scenario_name}.png'}")


def run(cfg_path: str = "config.yaml") -> None:
    cfg = Config.from_yaml(cfg_path)
    person = build_person(cfg)
    aow = build_aow(cfg)
    pensioen = build_pensioen(cfg, person)
    lijfrente = build_lijfrente_tracker(cfg)

    n_iter = cfg.simulation.n_iterations
    retirement_age = cfg.retirement.retirement_age
    life_expectancy = cfg.retirement.life_expectancy
    aow_age_tuple = aow.aow_age
    aow_age = aow_age_tuple[0]

    print(f"Person: age={person.age}, salary={person.salary:,.0f}")
    print(
        f"AOW age: {aow_age_tuple[0]}y{aow_age_tuple[1]}m, accrual={aow.accrual_rate:.0%}"
    )
    print(f"AOW benefit at age {aow_age}: {aow.get_aow_at_age(aow_age):,.0f}/yr")

    params = SimulationParams(
        n_iterations=n_iter,
        stock_allocation=cfg.investments.stock_allocation,
        stock_mean=cfg.investments.stock_return_mean,
        stock_vol=cfg.investments.stock_return_vol,
        bond_mean=cfg.investments.bond_return_mean,
        bond_vol=cfg.investments.bond_return_vol,
        stock_bond_correlation=cfg.simulation.stock_bond_correlation,
        stock_inflation_correlation=cfg.simulation.stock_inflation_correlation,
        return_distribution=cfg.simulation.return_distribution,
        box3_exemption=cfg.simulation.box3_exemption,
        box3_rate=cfg.simulation.box3_rate,
    )

    sim = MonteCarloSimulator(params)

    accumulation = build_accumulation_params(cfg, person, retirement_age)

    income_streams = build_retirement_income_streams(
        aow, pensioen, lijfrente, n_iter, retirement_age, life_expectancy, aow_age,
        accumulation=accumulation
    )

    total_portfolio = cfg.investments.current_balance + cfg.lijfrente.current_balance
    if pensioen.products:
        total_portfolio += pensioen.products[0].current_balance

    if cfg.retirement.spending_model == "analysis":
        analysis = sim.run_spending_analysis(
            retirement_age=retirement_age,
            life_expectancy=life_expectancy,
            min_spending=cfg.retirement.spending_analysis.min_spending,
            max_spending=cfg.retirement.spending_analysis.max_spending,
            n_levels=cfg.retirement.spending_analysis.n_levels,
            initial_portfolio=total_portfolio,
            income_streams=income_streams,
            accumulation=accumulation,
            target_success_rate=cfg.retirement.spending_analysis.target_success_rate,
        )

        idx_95 = np.argmin(np.abs(analysis.success_rates - 0.95))
        idx_90 = np.argmin(np.abs(analysis.success_rates - 0.90))
        idx_80 = np.argmin(np.abs(analysis.success_rates - 0.80))
        idx_target = np.argmin(np.abs(analysis.success_rates - cfg.retirement.spending_analysis.target_success_rate))

        print(f"\n=== Spending Analysis (Mode: {cfg.retirement.spending_model}) ===")
        print(f"Retirement age: {retirement_age}, Life expectancy: {life_expectancy}")
        print(f"\nSustainable spending levels:")
        print(f"  95% success rate: €{analysis.spending_levels[idx_95]:,.0f}/year")
        print(f"  90% success rate: €{analysis.spending_levels[idx_90]:,.0f}/year")
        print(f"  80% success rate: €{analysis.spending_levels[idx_80]:,.0f}/year")
        print(f"  {cfg.retirement.spending_analysis.target_success_rate:.0%} success rate: €{analysis.spending_levels[idx_target]:,.0f}/year")

        scenario_results_dir = cfg.scenarios.results_dir
        if scenario_results_dir:
            _save_spending_analysis_chart(analysis, scenario_results_dir, "default")
        return

    result = sim.run_with_accumulation(
        retirement_age=retirement_age,
        life_expectancy=life_expectancy,
        annual_spending=cfg.retirement.target_spending,
        initial_portfolio=total_portfolio,
        income_streams=income_streams,
        accumulation=accumulation,
    )

    bequest_target = float(cfg.success_metric.bequest_target)
    metrics = aggregate_simulation_result(result, bequest_target=bequest_target)

    fire_target = cfg.retirement.target_spending / cfg.investments.stock_return_mean
    calc = CoastFICalculator(target_fire_number=fire_target, target_spending=cfg.retirement.target_spending)
    monthly_contrib = cfg.investments.contribution_per_year / 12
    current_portfolio = total_portfolio
    coast_result = calc.find_coast_fi_age(
        current_age=person.age,
        current_portfolio=current_portfolio,
        monthly_contribution=monthly_contrib,
        life_expectancy=life_expectancy,
    )

    print(f"\nStochastic Simulation ({n_iter} iterations):")
    print(f"  Success rate (strict):  {metrics.strict_success_rate:.1%}")
    print(f"  Success rate (bequest):  {metrics.bequest_success_rate:.1%}")
    print(f"  Median terminal wealth:   €{metrics.median_terminal:>12,.0f}")
    print(f"  Terminal wealth — p10:   €{metrics.p10_terminal:>12,.0f}")
    print(f"  Terminal wealth — p90:   €{metrics.p90_terminal:>12,.0f}")
    print(f"  CVaR (5% shortfall):     €{metrics.cvar_5pct:>12,.0f}")
    print(f"  CVaR (10% shortfall):    €{metrics.cvar_10pct:>12,.0f}")
    print(f"  Median ruin age:         {metrics.median_ruin_age:.0f}")
    if metrics.sorr_correlation is not None:
        print(f"  SoRR correlation:         {metrics.sorr_correlation:>12.3f}")

    if coast_result:
        print(f"\nCoastFI: stop contributions at age {coast_result.coast_age}")
        print(f"  Portfolio at coast age: €{coast_result.required_portfolio_at_coast:,.0f}")
        print(f"  (monthly until then: €{coast_result.monthly_contribution_needed:,.0f})")

    scenario_results_dir = cfg.scenarios.results_dir
    if scenario_results_dir:
        export_all(
            scenario_results_dir,
            metrics=metrics,
            portfolio_paths=result.portfolio_paths,
            start_age=retirement_age,
        )
        print(f"\nExported results to: {scenario_results_dir}")
        _save_charts(
            portfolio_paths=result.portfolio_paths,
            current_age=person.age,
            retirement_age=retirement_age,
            results_dir=scenario_results_dir,
            income_streams=income_streams,
            spending_paths=result.spending_paths,
            scenario_name="default",
            box3_exemption=cfg.simulation.box3_exemption,
            inflation_rate=cfg.simulation.inflation_rate,
            expected_return=cfg.investments.stock_return_mean * cfg.investments.stock_allocation + cfg.investments.bond_return_mean * (1 - cfg.investments.stock_allocation)
        )
        _save_accumulation_charts(
            current_age=person.age,
            retirement_age=retirement_age,
            results_dir=scenario_results_dir,
            accumulation=accumulation,
            scenario_name="default",
            box3_exemption=cfg.simulation.box3_exemption,
            box3_rate=cfg.simulation.box3_rate,
            box3_fictitious_return_investments=BOX3_FICTITIOUS_RETURN_INVESTMENTS,
            box3_fictitious_return_cash=BOX3_FICTITIOUS_RETURN_CASH,
            stock_allocation=cfg.investments.stock_allocation,
            initial_portfolio=total_portfolio,
            initial_lijfrente=cfg.lijfrente.current_balance,
            inflation_rate=cfg.simulation.inflation_rate,
            expected_return=cfg.investments.stock_return_mean * cfg.investments.stock_allocation + cfg.investments.bond_return_mean * (1 - cfg.investments.stock_allocation)
        )

    mode = cfg.simulation.mode
    if mode in ("both", "historical"):
        hist_data = HistoricalReturns._synthetic(
            1970, 2024
        )
        hist_result = sim.run_historical(
            hist_data,
            retirement_age=retirement_age,
            life_expectancy=life_expectancy,
            annual_spending=cfg.retirement.target_spending,
            initial_portfolio=total_portfolio,
            income_streams=income_streams,
        )
        print(f"\nHistorical Simulation ({hist_result.n_periods} periods):")
        print(f"  Success rate: {hist_result.success_rate:.1%}")
        print(f"  Survived: {hist_result.n_survived}/{hist_result.n_periods}")
        print(
            f"  10th percentile wealth: {hist_result.percentile_results.get('p10', 0):,.0f}"
        )
        print(
            f"  50th percentile wealth: {hist_result.percentile_results.get('p50', 0):,.0f}"
        )
        print(
            f"  90th percentile wealth: {hist_result.percentile_results.get('p90', 0):,.0f}"
        )

    scenario_configs = cfg.scenarios.compare
    scenario_comparison_results = None
    if scenario_configs:
        print("\n=== Scenario Comparison ===")
        runner = RetirementScenarioRunner(
            simulator=sim,
            income_streams_builder=lambda ret_age: build_retirement_income_streams(
                aow, pensioen, lijfrente, n_iter, ret_age, life_expectancy, aow_age,
                accumulation=build_accumulation_params(cfg, person, ret_age)
            ),
            initial_portfolio=total_portfolio,
            accumulation_builder=lambda ret_age: build_accumulation_params(cfg, person, ret_age),
        )
        scenarios = [
            RetirementScenario(
                name=sc.name if hasattr(sc, 'name') else f"age_{sc.retirement_age}",
                retirement_age=sc.retirement_age,
                target_spending=sc.target_spending if sc.target_spending is not None else cfg.retirement.target_spending,
                spending_model=sc.spending_model if sc.spending_model is not None else cfg.retirement.spending_model,
            )
            for sc in scenario_configs
        ]
        scenario_comparison_results = runner.compare_scenarios(
            scenarios, life_expectancy=life_expectancy, params=params
        )
        print(
            f"{'Scenario':<20} {'Ret.Age':>8} {'Spending':>10} {'Success':>8} {'Median TW':>12}"
        )
        print("-" * 62)
        for r in scenario_comparison_results:
            print(
                f"{r['name']:<20} {r['retirement_age']:>8} €{r['target_spending']:>9,.0f} {r['success_rate']:>7.1%} €{r['median_terminal']:>11,.0f}"
            )
            if scenario_results_dir and "result" in r:
                _save_charts(
                    portfolio_paths=r["result"].portfolio_paths,
                    current_age=person.age,
                    retirement_age=r["retirement_age"],
                    results_dir=scenario_results_dir,
                    income_streams=r.get("income_streams"),
                    spending_paths=r["result"].spending_paths,
                    scenario_name=r["name"],
                    box3_exemption=cfg.simulation.box3_exemption,
                    inflation_rate=cfg.simulation.inflation_rate,
                    expected_return=cfg.investments.stock_return_mean * cfg.investments.stock_allocation + cfg.investments.bond_return_mean * (1 - cfg.investments.stock_allocation)
                )
                _save_accumulation_charts(
                    current_age=person.age,
                    retirement_age=r["retirement_age"],
                    results_dir=scenario_results_dir,
                    accumulation=build_accumulation_params(cfg, person, r["retirement_age"]),
                    scenario_name=r["name"],
                    box3_exemption=cfg.simulation.box3_exemption,
                    box3_rate=cfg.simulation.box3_rate,
                    box3_fictitious_return_investments=BOX3_FICTITIOUS_RETURN_INVESTMENTS,
                    box3_fictitious_return_cash=BOX3_FICTITIOUS_RETURN_CASH,
                    stock_allocation=cfg.investments.stock_allocation,
                    initial_portfolio=total_portfolio,
                    initial_lijfrente=cfg.lijfrente.current_balance,
                    inflation_rate=cfg.simulation.inflation_rate,
                    expected_return=cfg.investments.stock_return_mean * cfg.investments.stock_allocation + cfg.investments.bond_return_mean * (1 - cfg.investments.stock_allocation)
                )

    if scenario_results_dir:
        export_data = {
            "metrics": metrics,
            "scenario_results": [
                {k: v for k, v in r.items() if k not in ("result", "income_streams")}
                for r in (scenario_comparison_results or [])
            ],
        }
        json_path = Path(scenario_results_dir) / "simulation_results.json"
        export_results_json(export_data, json_path)
        print(f"Exported JSON to: {json_path}")


async def run_async(cfg_path: str = "config.yaml") -> None:
    cfg = Config.from_yaml(cfg_path)
    n_iter = cfg.simulation.n_iterations
    retirement_age = cfg.retirement.retirement_age
    life_expectancy = cfg.retirement.life_expectancy

    person = build_person(cfg)
    aow = build_aow(cfg)
    pensioen = build_pensioen(cfg, person)
    lijfrente = build_lijfrente_tracker(cfg)

    params = SimulationParams(
        n_iterations=n_iter,
        stock_allocation=cfg.investments.stock_allocation,
        stock_mean=cfg.investments.stock_return_mean,
        stock_vol=cfg.investments.stock_return_vol,
        bond_mean=cfg.investments.bond_return_mean,
        bond_vol=cfg.investments.bond_return_vol,
        stock_bond_correlation=cfg.simulation.stock_bond_correlation,
        stock_inflation_correlation=cfg.simulation.stock_inflation_correlation,
        return_distribution=cfg.simulation.return_distribution,
        box3_exemption=cfg.simulation.box3_exemption,
        box3_rate=cfg.simulation.box3_rate,
    )

    total_portfolio = cfg.investments.current_balance + cfg.lijfrente.current_balance

    sim = MonteCarloSimulator(params)
    aow_age_tuple = aow.aow_age
    aow_age = aow_age_tuple[0]

    income_streams = build_retirement_income_streams(
        aow, pensioen, lijfrente, n_iter, retirement_age, life_expectancy, aow_age,
        accumulation=None
    )

    result = await sim.simulate_async(
        retirement_age=retirement_age,
        life_expectancy=life_expectancy,
        annual_spending=cfg.retirement.target_spending,
        initial_portfolio=total_portfolio,
        income_streams=income_streams,
    )
    print(f"[async] Success rate: {result.success_rate:.1%}")


if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "config.yaml"
    run(path)