from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np


@dataclass
class SuccessMetrics:
    strict_success: bool
    bequest_success: bool
    terminal_wealth: float
    spending_total: float
    ruin_age: int | None
    shortfall: float


@dataclass
class AggregatedMetrics:
    success_rate: float
    strict_success_rate: float
    bequest_success_rate: float
    median_terminal: float
    p10_terminal: float
    p90_terminal: float
    cvar_5pct: float
    cvar_10pct: float
    median_spending_total: float
    median_ruin_age: float
    sorr_correlation: float | None
    bequest_target_met_rate: float
    bequest_target: float = 0.0
    mode: Literal["stochastic", "historical"] = "stochastic"


def calculate_strict_success(portfolio_final: np.ndarray) -> np.ndarray:
    return portfolio_final > 0


def calculate_bequest_success(
    portfolio_final: np.ndarray, bequest_target: float
) -> np.ndarray:
    return portfolio_final >= bequest_target


def calculate_sorr(portfolio_paths: np.ndarray, start_age: int) -> float | None:
    if portfolio_paths is None:
        return None
    early_returns = portfolio_paths[:, 1] - portfolio_paths[:, 0]
    terminal = portfolio_paths[:, -1]
    if np.std(terminal) == 0 or np.std(early_returns) == 0:
        return None
    corr = np.corrcoef(early_returns, terminal)[0, 1]
    return float(corr)


def calculate_cvar(
    terminal_values: np.ndarray, failure_threshold: float = 0.0, level: float = 0.05
) -> float:
    shortfalls = (
        failure_threshold - terminal_values[terminal_values < failure_threshold]
    )
    if len(shortfalls) == 0:
        return 0.0
    cutoff = int(len(shortfalls) * level)
    sorted_shortfalls = np.sort(shortfalls)[::-1]
    if cutoff == 0:
        return float(np.mean(shortfalls))
    return float(np.mean(sorted_shortfalls[:cutoff]))


def calculate_time_to_ruin_percentiles(
    portfolio_paths: np.ndarray, start_age: int
) -> dict[str, float]:
    ruin_ages = []
    for path in portfolio_paths:
        ruin_idx = np.where(path <= 0)[0]
        if len(ruin_idx) > 0:
            ruin_ages.append(start_age + ruin_idx[0])
        else:
            ruin_ages.append(start_age + len(path) - 1)
    ruin_arr = np.array(ruin_ages)
    return {
        "p10": float(np.percentile(ruin_arr, 10)),
        "p25": float(np.percentile(ruin_arr, 25)),
        "p50": float(np.percentile(ruin_arr, 50)),
        "p75": float(np.percentile(ruin_arr, 75)),
        "p90": float(np.percentile(ruin_arr, 90)),
    }


def aggregate_simulation_result(
    result, bequest_target: float = 0.0
) -> AggregatedMetrics:
    paths = result.portfolio_paths
    terminal = paths[:, -1] if paths is not None else np.array([0.0])
    spending = result.total_spending_dist

    strict = calculate_strict_success(terminal)
    bequest = calculate_bequest_success(terminal, bequest_target)

    sorr = calculate_sorr(paths, 65)
    cvar5 = calculate_cvar(terminal, 0.0, 0.05)
    cvar10 = calculate_cvar(terminal, 0.0, 0.10)

    ruin_ages = []
    if paths is not None:
        for path in paths:
            ruin_idx = np.where(path <= 0)[0]
            ruin_ages.append(ruin_idx[0] + 65 if len(ruin_idx) > 0 else 95)

    ruin_arr = np.array(ruin_ages) if ruin_ages else np.array([95.0])

    return AggregatedMetrics(
        success_rate=result.success_rate,
        strict_success_rate=float(np.mean(strict)),
        bequest_success_rate=float(np.mean(bequest)),
        median_terminal=float(np.median(terminal)),
        p10_terminal=float(np.percentile(terminal, 10)),
        p90_terminal=float(np.percentile(terminal, 90)),
        cvar_5pct=cvar5,
        cvar_10pct=cvar10,
        median_spending_total=float(np.median(spending)),
        median_ruin_age=float(np.median(ruin_arr)),
        sorr_correlation=sorr,
        bequest_target_met_rate=float(np.mean(bequest)),
        bequest_target=bequest_target,
        mode=getattr(result, "mode", "stochastic"),
    )


def format_metrics_table(metrics: AggregatedMetrics) -> str:
    lines = [
        f"=== Simulation Metrics ({metrics.mode}) ===",
        f"Success rate (strict):    {metrics.strict_success_rate:.1%}",
        f"Success rate (bequest):   {metrics.bequest_success_rate:.1%}  [target: €{metrics.bequest_target:,.0f}]",
        f"Terminal wealth — median: €{metrics.median_terminal:>12,.0f}",
        f"Terminal wealth — p10:    €{metrics.p10_terminal:>12,.0f}",
        f"Terminal wealth — p90:    €{metrics.p90_terminal:>12,.0f}",
        f"CVaR (5%):                €{metrics.cvar_5pct:>12,.0f}",
        f"CVaR (10%):               €{metrics.cvar_10pct:>12,.0f}",
        f"Median total spending:    €{metrics.median_spending_total:>12,.0f}",
        f"Median ruin age:         {metrics.median_ruin_age:.0f}",
    ]
    if metrics.sorr_correlation is not None:
        lines.append(f"SoRR correlation:         {metrics.sorr_correlation:>12.3f}")
    return "\n".join(lines)
