from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass
class SensitivityResult:
    param: str
    base_value: float
    low_value: float
    high_value: float
    low_success: float
    high_success: float
    impact: float


@dataclass
class TornadoResult:
    results: list[SensitivityResult]
    ranked_params: list[str]


def one_at_a_time(
    param: str,
    base_value: float,
    sigma: float,
    run_simulation: Callable[[float], tuple[float, float]],
    n_std: int = 1,
) -> SensitivityResult:
    low = base_value - n_std * sigma
    high = base_value + n_std * sigma

    low_success, _ = run_simulation(low)
    high_success, _ = run_simulation(high)

    return SensitivityResult(
        param=param,
        base_value=base_value,
        low_value=low,
        high_value=high,
        low_success=low_success,
        high_success=high_success,
        impact=high_success - low_success,
    )


def run_tornado_analysis(
    params_to_vary: dict[str, tuple[float, float]],
    run_simulation: Callable[[dict], tuple[float, float]],
    base_config: dict,
    n_std: int = 1,
) -> TornadoResult:
    results = []
    for param, (base_value, sigma) in params_to_vary.items():
        config_low = base_config.copy()
        config_low[param] = base_value - n_std * sigma
        config_high = base_config.copy()
        config_high[param] = base_value + n_std * sigma

        low_success, _ = run_simulation(config_low)
        high_success, _ = run_simulation(config_high)

        results.append(
            SensitivityResult(
                param=param,
                base_value=base_value,
                low_value=config_low[param],
                high_value=config_high[param],
                low_success=low_success,
                high_success=high_success,
                impact=high_success - low_success,
            )
        )

    results.sort(key=lambda r: abs(r.impact), reverse=True)
    ranked = [r.param for r in results]

    return TornadoResult(results=results, ranked_params=ranked)


def format_tornado_table(tornado: TornadoResult) -> str:
    lines = ["=== Tornado Sensitivity (One-at-a-Time) ===", ""]
    lines.append(f"{'Parameter':<30} {'Low':>8} {'High':>8} {'Impact':>10}")
    lines.append("-" * 60)
    for r in tornado.results:
        lines.append(
            f"{r.param:<30} {r.low_success:>7.1%} {r.high_success:>7.1%} {r.impact:>+9.1%}"
        )
    return "\n".join(lines)


def format_tornado_ascii(tornado: TornadoResult) -> str:
    if not tornado.results:
        return "No sensitivity data."

    max_impact = max(abs(r.impact) for r in tornado.results)
    if max_impact == 0:
        max_impact = 0.01

    lines = ["=== Tornado Chart ===", ""]
    for r in tornado.results:
        bar_len = int(abs(r.impact) / max_impact * 30)
        sign = "+" if r.impact >= 0 else "-"
        bar = sign + "|" * bar_len
        lines.append(f"  {r.param:<28} {bar} {r.impact:+.1%}")
    return "\n".join(lines)


def sobol_indices(
    param_samples: dict[str, np.ndarray],
    output: np.ndarray,
    n_params: int,
) -> dict[str, float]:
    n = len(output)
    if n < 100:
        return {k: 0.0 for k in param_samples}

    total_var = np.var(output)
    if total_var == 0:
        return {k: 0.0 for k in param_samples}

    indices = {}
    for i, key in enumerate(param_samples):
        indices[key] = float(np.corrcoef(param_samples[key], output)[0, 1] ** 2)
    return indices
