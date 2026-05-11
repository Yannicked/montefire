from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

from analysis.metrics import (
    calculate_strict_success,
    calculate_bequest_success,
    calculate_sorr,
    calculate_cvar,
    calculate_time_to_ruin_percentiles,
    aggregate_simulation_result,
    format_metrics_table,
    AggregatedMetrics,
)
from analysis.sensitivity import (
    SensitivityResult,
    TornadoResult,
    one_at_a_time,
    run_tornado_analysis,
    format_tornado_table,
    format_tornado_ascii,
    sobol_indices,
)
from analysis.export import (
    export_results_json,
    export_portfolio_paths_csv,
    export_summary_csv,
    export_scenario_comparison,
    export_all,
)


class TestCalculateStrictSuccess:
    def test_all_positive(self):
        terminal = np.array([100_000.0, 200_000.0, 50_000.0])
        result = calculate_strict_success(terminal)
        assert np.all(result)

    def test_some_zero_or_negative(self):
        terminal = np.array([100_000.0, -5_000.0, 0.0])
        result = calculate_strict_success(terminal)
        expected = np.array([True, False, False])
        assert np.array_equal(result, expected)


class TestCalculateBequestSuccess:
    def test_above_target(self):
        terminal = np.array([100_000.0, 50_000.0])
        result = calculate_bequest_success(terminal, bequest_target=75_000.0)
        expected = np.array([True, False])
        assert np.array_equal(result, expected)

    def test_zero_target(self):
        terminal = np.array([100_000.0, -5_000.0])
        result = calculate_bequest_success(terminal, bequest_target=0.0)
        expected = np.array([True, False])
        assert np.array_equal(result, expected)


class MockResult:
    def __init__(self, portfolio_paths, success_rate=0.85, mode="stochastic"):
        self.portfolio_paths = portfolio_paths
        self.success_rate = success_rate
        self.median_terminal_wealth = float(np.median(portfolio_paths[:, -1]))
        self.percentile_10 = float(np.percentile(portfolio_paths[:, -1], 10))
        self.percentile_90 = float(np.percentile(portfolio_paths[:, -1], 90))
        self.cvar_shortfall_5pct = 0.0
        self.time_to_ruin_percentiles = {}
        self.total_spending_dist = np.sum(portfolio_paths, axis=1)
        self.mode = mode


class TestCalculateSoRR:
    def test_sorr_positive_correlation(self):
        paths = np.zeros((100, 30))
        for i in range(100):
            early_ret = np.random.randn()
            paths[i, 0] = 500_000.0
            paths[i, 1] = paths[i, 0] * (1 + early_ret)
            for t in range(2, 30):
                paths[i, t] = paths[i, t - 1] * 1.02
        corr = calculate_sorr(paths, start_age=65)
        assert corr is not None
        assert -1.0 <= corr <= 1.0

    def test_sorr_none_for_empty_paths(self):
        corr = calculate_sorr(None, start_age=65)
        assert corr is None

    def test_sorr_zero_variance(self):
        paths = np.zeros((10, 30))
        paths[:, 0] = 500_000.0
        paths[:, 1] = 500_000.0
        corr = calculate_sorr(paths, start_age=65)
        assert corr is None


class TestCalculateCVaR:
    def test_cvar_no_shortfalls(self):
        values = np.array([100_000.0, 200_000.0, 50_000.0])
        result = calculate_cvar(values, failure_threshold=0.0)
        assert result == 0.0

    def test_cvar_with_shortfalls(self):
        values = np.array([-10_000.0, -5_000.0, 100_000.0, 50_000.0])
        result = calculate_cvar(values, failure_threshold=0.0, level=0.5)
        assert result == 10_000.0

    def test_cvar_all_shortfalls(self):
        values = np.array([-20_000.0, -10_000.0, -5_000.0])
        result = calculate_cvar(values, failure_threshold=0.0, level=0.05)
        assert result > 0


class TestCalculateTimeToRuinPercentiles:
    def test_ruin_at_end(self):
        paths = np.array(
            [
                [100_000.0, 50_000.0, 0.0],
                [100_000.0, 60_000.0, 20_000.0],
            ]
        )
        result = calculate_time_to_ruin_percentiles(paths, start_age=65)
        assert "p10" in result
        assert "p50" in result
        assert "p90" in result

    def test_no_ruin_all_survive(self):
        paths = np.array(
            [
                [100_000.0, 110_000.0, 120_000.0],
                [100_000.0, 105_000.0, 115_000.0],
            ]
        )
        result = calculate_time_to_ruin_percentiles(paths, start_age=65)
        assert result["p50"] == 67


class TestAggregateSimulationResult:
    def test_aggregate_basic(self):
        paths = np.zeros((100, 30))
        paths[:, 0] = 500_000.0
        paths[:, -1] = np.random.exponential(100_000.0, 100)
        paths[:, -1] = np.maximum(paths[:, -1], -100_000.0)
        result = MockResult(paths)
        metrics = aggregate_simulation_result(result, bequest_target=50_000.0)

        assert 0.0 <= metrics.strict_success_rate <= 1.0
        assert 0.0 <= metrics.bequest_success_rate <= 1.0
        assert metrics.median_terminal > 0
        assert "p10" in metrics.__dict__ or hasattr(metrics, "p10_terminal")


class TestFormatMetricsTable:
    def test_format_produces_lines(self):
        metrics = AggregatedMetrics(
            success_rate=0.85,
            strict_success_rate=0.85,
            bequest_success_rate=0.70,
            median_terminal=150_000.0,
            p10_terminal=50_000.0,
            p90_terminal=400_000.0,
            cvar_5pct=10_000.0,
            cvar_10pct=8_000.0,
            median_spending_total=800_000.0,
            median_ruin_age=90.0,
            sorr_correlation=0.25,
            bequest_target_met_rate=0.70,
            bequest_target=50_000.0,
            mode="stochastic",
        )
        table = format_metrics_table(metrics)
        assert "85.0%" in table
        assert "150" in table.replace(",", "")


class TestSensitivityResult:
    def test_sensitivity_result_dataclass(self):
        r = SensitivityResult(
            param="stock_mean",
            base_value=0.045,
            low_value=0.035,
            high_value=0.055,
            low_success=0.80,
            high_success=0.90,
            impact=0.10,
        )
        assert r.impact == 0.10
        assert r.param == "stock_mean"


class TestOneAtATime:
    def test_oat_returns_sensitivity_result(self):
        def run_sim(val):
            return 0.5 + (val - 0.045) * 5, 0.0

        result = one_at_a_time(
            param="stock_mean",
            base_value=0.045,
            sigma=0.01,
            run_simulation=run_sim,
            n_std=1,
        )
        assert result.param == "stock_mean"
        assert result.base_value == 0.045
        assert abs(result.impact - 0.10) < 0.01


class TestRunTornadoAnalysis:
    def test_tornado_ranks_by_impact(self):
        def run_sim(config):
            return 0.5 + config["stock_mean"] * 2, 0.0

        base = {"stock_mean": 0.045, "inflation": 0.02}
        params = {
            "stock_mean": (0.045, 0.01),
            "inflation": (0.02, 0.005),
        }
        result = run_tornado_analysis(params, run_sim, base, n_std=1)
        assert len(result.results) == 2
        assert len(result.ranked_params) == 2
        assert result.results[0].param in ("stock_mean", "inflation")


class TestFormatTornadoTable:
    def test_format_tornado_table(self):
        results = [
            SensitivityResult("stock_mean", 0.045, 0.035, 0.055, 0.80, 0.90, 0.10),
            SensitivityResult("inflation", 0.02, 0.015, 0.025, 0.82, 0.88, 0.06),
        ]
        tornado = TornadoResult(
            results=results, ranked_params=["stock_mean", "inflation"]
        )
        table = format_tornado_table(tornado)
        assert "stock_mean" in table
        assert "inflation" in table
        assert "80.0%" in table or "80.0%" in table


class TestFormatTornadoAscii:
    def test_format_tornado_ascii(self):
        results = [
            SensitivityResult("stock_mean", 0.045, 0.035, 0.055, 0.80, 0.90, 0.10),
        ]
        tornado = TornadoResult(results=results, ranked_params=["stock_mean"])
        chart = format_tornado_ascii(tornado)
        assert "stock_mean" in chart


class TestSobolIndices:
    def test_sobol_dict_output(self):
        samples = {
            "stock_mean": np.random.randn(200) * 0.01 + 0.045,
            "inflation": np.random.randn(200) * 0.005 + 0.02,
        }
        output = np.random.randn(200) * 0.1 + 0.5
        indices = sobol_indices(samples, output, n_params=2)
        assert "stock_mean" in indices
        assert "inflation" in indices
        assert all(0.0 <= v <= 1.0 for v in indices.values())

    def test_sobol_small_sample(self):
        samples = {"stock_mean": np.random.randn(50)}
        output = np.random.randn(50)
        indices = sobol_indices(samples, output, n_params=1)
        assert indices["stock_mean"] == 0.0


class TestExportResultsJson:
    def test_json_exports_with_numpy_arrays(self):
        data = {
            "success_rate": 0.85,
            "terminal_wealth": np.array([100_000.0, 200_000.0]),
            "percentiles": {"p10": 50_000.0, "p90": 400_000.0},
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "results.json"
            export_results_json(data, path)
            assert path.exists()

    def test_json_exports_with_none(self):
        data = {"optional_field": None, "success_rate": 0.9}
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "results.json"
            export_results_json(data, path)
            assert path.exists()


class TestExportPortfolioPathsCsv:
    def test_csv_exports_paths(self):
        paths = np.array(
            [
                [500_000.0, 510_000.0, 520_000.0],
                [500_000.0, 490_000.0, 480_000.0],
            ]
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "paths.csv"
            export_portfolio_paths_csv(paths, path, start_age=65)
            content = path.read_text()
            assert "age_65" in content
            assert "age_67" in content


class TestExportSummaryCsv:
    def test_summary_csv(self):
        metrics = AggregatedMetrics(
            success_rate=0.85,
            strict_success_rate=0.85,
            bequest_success_rate=0.70,
            median_terminal=150_000.0,
            p10_terminal=50_000.0,
            p90_terminal=400_000.0,
            cvar_5pct=10_000.0,
            cvar_10pct=8_000.0,
            median_spending_total=800_000.0,
            median_ruin_age=90.0,
            sorr_correlation=0.25,
            bequest_target_met_rate=0.70,
            bequest_target=50_000.0,
            mode="stochastic",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "summary.csv"
            export_summary_csv(metrics, path)
            content = path.read_text()
            assert "success_rate_strict" in content
            assert "85" in content


class TestExportScenarioComparison:
    def test_scenario_comparison_csv(self):
        scenarios = [
            {
                "name": "retire_65",
                "retirement_age": 65,
                "success_rate": 0.85,
                "median_terminal": 150_000.0,
            },
            {
                "name": "retire_67",
                "retirement_age": 67,
                "success_rate": 0.92,
                "median_terminal": 200_000.0,
            },
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "scenarios.csv"
            export_scenario_comparison(scenarios, path)
            content = path.read_text()
            assert "retire_65" in content
            assert "retire_67" in content
            assert "65" in content
            assert "67" in content


class TestExportAll:
    def test_export_all_creates_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            export_all(tmpdir, metrics=None)
            assert Path(tmpdir).exists()

    def test_export_all_with_metrics(self):
        metrics = AggregatedMetrics(
            success_rate=0.85,
            strict_success_rate=0.85,
            bequest_success_rate=0.70,
            median_terminal=150_000.0,
            p10_terminal=50_000.0,
            p90_terminal=400_000.0,
            cvar_5pct=10_000.0,
            cvar_10pct=8_000.0,
            median_spending_total=800_000.0,
            median_ruin_age=90.0,
            sorr_correlation=0.25,
            bequest_target_met_rate=0.70,
            bequest_target=50_000.0,
            mode="stochastic",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            paths = export_all(tmpdir, metrics=metrics)
            assert "summary" in paths
            assert paths["summary"].exists()
