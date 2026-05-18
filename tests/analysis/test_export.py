from analysis.metrics import AggregatedMetrics
from analysis.export import export_results_json, export_portfolio_paths_csv, export_summary_csv, export_scenario_comparison, export_all
import numpy as np
import tempfile
from pathlib import Path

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
