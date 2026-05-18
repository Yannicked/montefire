from analysis.metrics import calculate_strict_success, calculate_bequest_success, calculate_sorr, calculate_cvar, calculate_time_to_ruin_percentiles, aggregate_simulation_result, format_metrics_table, AggregatedMetrics
import numpy as np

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
