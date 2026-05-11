from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np


def export_results_json(
    results: dict,
    path: str | Path,
) -> None:
    serializable = {}
    for key, value in results.items():
        if hasattr(value, "__dataclass_fields__"):
            serializable[key] = _dataclass_to_dict(value)
        elif isinstance(value, np.ndarray):
            serializable[key] = value.tolist()
        elif isinstance(value, dict):
            serializable[key] = {k: float(v) if isinstance(v, (np.floating, np.integer)) else v for k, v in value.items()}
        elif isinstance(value, (np.floating, np.integer)):
            serializable[key] = float(value)
        elif value is None:
            serializable[key] = None
        else:
            serializable[key] = value

    with open(path, "w") as f:
        json.dump(serializable, f, indent=2)


def _dataclass_to_dict(obj) -> dict:
    result = {}
    for field_name in obj.__dataclass_fields__:
        value = getattr(obj, field_name)
        if hasattr(value, "__dataclass_fields__"):
            result[field_name] = _dataclass_to_dict(value)
        elif isinstance(value, np.ndarray):
            result[field_name] = value.tolist()
        elif isinstance(value, (np.floating, np.integer)):
            result[field_name] = float(value)
        elif isinstance(value, dict):
            result[field_name] = {k: float(v) if isinstance(v, (np.floating, np.integer)) else v for k, v in value.items()}
        elif isinstance(value, list):
            result[field_name] = [
                float(x) if isinstance(x, (np.floating, np.integer)) else x
                for x in value
            ]
        elif value is None:
            result[field_name] = None
        else:
            result[field_name] = value
    return result


def export_portfolio_paths_csv(
    portfolio_paths: np.ndarray,
    path: str | Path,
    start_age: int = 65,
) -> None:
    n_paths = portfolio_paths.shape[0]
    years = portfolio_paths.shape[1]

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["scenario"] + [f"age_{start_age + t}" for t in range(years)])
        for i in range(n_paths):
            writer.writerow([i] + [f"{v:,.0f}" for v in portfolio_paths[i]])


def export_summary_csv(
    metrics,
    path: str | Path,
) -> None:
    rows = [
        ("metric", "value"),
        ("success_rate_strict", metrics.strict_success_rate),
        ("success_rate_bequest", metrics.bequest_success_rate),
        ("success_rate_default", metrics.success_rate),
        ("median_terminal_wealth", metrics.median_terminal),
        ("p10_terminal", metrics.p10_terminal),
        ("p90_terminal", metrics.p90_terminal),
        ("cvar_5pct", metrics.cvar_5pct),
        ("cvar_10pct", metrics.cvar_10pct),
        ("median_spending_total", metrics.median_spending_total),
        ("median_ruin_age", metrics.median_ruin_age),
        ("sorr_correlation", metrics.sorr_correlation),
        ("bequest_target_met_rate", metrics.bequest_target_met_rate),
        ("bequest_target", metrics.bequest_target),
        ("mode", metrics.mode),
    ]
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def export_scenario_comparison(
    scenarios: list[dict],
    path: str | Path,
) -> None:
    if not scenarios:
        return

    headers = list(scenarios[0].keys())
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for scenario in scenarios:
            row = []
            for h in headers:
                v = scenario[h]
                if isinstance(v, float):
                    row.append(f"{v:,.2f}")
                else:
                    row.append(str(v))
            writer.writerow(row)


def export_all(
    results_dir: str | Path,
    metrics=None,
    portfolio_paths=None,
    scenario_results=None,
    start_age: int = 65,
) -> dict[str, Path]:
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)

    paths = {}

    if metrics is not None:
        p = results_dir / "summary.csv"
        export_summary_csv(metrics, p)
        paths["summary"] = p

    if portfolio_paths is not None:
        p = results_dir / "portfolio_paths.csv"
        export_portfolio_paths_csv(portfolio_paths, p, start_age)
        paths["portfolio_paths"] = p

    if scenario_results is not None:
        p = results_dir / "scenarios.csv"
        export_scenario_comparison(scenario_results, p)
        paths["scenarios"] = p

    return paths
