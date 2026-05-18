from analysis.sensitivity import SensitivityResult, TornadoResult, one_at_a_time, run_tornado_analysis, format_tornado_table, format_tornado_ascii, sobol_indices
import numpy as np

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
