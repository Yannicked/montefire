from data.market_data import HistoricalReturns
from monte_carlo import MonteCarloSimulator, SimulationParams, IncomeStreams, AccumulationPhaseParams
import pytest
import numpy as np

class TestMonteCarloPhase3:
    def test_income_streams_total(self):
        aow = np.ones((100, 25)) * 10_000
        pen = np.ones((100, 25)) * 5_000
        lijf = np.ones((100, 25)) * 2_000
        streams = IncomeStreams(aow=aow, pensioen=pen, lijfrente=lijf)
        total = streams.total()
        assert total.shape == (100, 25)
        assert np.all(total == 17_000)

    def test_income_streams_partial_none(self):
        aow = np.ones((100, 25)) * 10_000
        streams = IncomeStreams(aow=aow)
        total = streams.total()
        assert total.shape == (100, 25)
        assert np.all(total == 10_000)

    def test_income_streams_numpy_array_backward_compat(self):
        params = SimulationParams(n_iterations=50)
        sim = MonteCarloSimulator(params)
        n = params.n_iterations
        years = 25
        income = np.zeros((n, years))
        income[:, 10:] = 10_000
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
            income_streams=income,
        )
        assert result.success_rate > 0

    def test_run_with_income_streams_object(self):
        params = SimulationParams(n_iterations=50)
        sim = MonteCarloSimulator(params)
        streams = IncomeStreams(aow=np.ones((50, 25)) * 9_000)
        result = sim.run(65, 90, 25_000, 300_000, streams)
        assert 0 <= result.success_rate <= 1

    def test_run_historical_simple(self):
        params = SimulationParams(n_iterations=100, stock_allocation=0.7)
        sim = MonteCarloSimulator(params)
        hist = HistoricalReturns._synthetic(1970, 2024)
        result = sim.run_historical(
            hist,
            retirement_age=65,
            life_expectancy=90,
            annual_spending=25_000,
            initial_portfolio=300_000,
        )
        assert 0 <= result.success_rate <= 1
        assert result.n_periods > 0

    def test_run_historical_with_income_streams(self):
        params = SimulationParams(n_iterations=100, stock_allocation=0.7)
        sim = MonteCarloSimulator(params)
        hist = HistoricalReturns._synthetic(1970, 2024)
        streams = IncomeStreams(aow=np.ones((1, 25)) * 9_000)
        result = sim.run_historical(
            hist,
            retirement_age=65,
            life_expectancy=90,
            annual_spending=25_000,
            initial_portfolio=300_000,
            income_streams=streams,
        )
        assert 0 <= result.success_rate <= 1

    def test_run_historical_no_periods(self):
        params = SimulationParams(n_iterations=100, stock_allocation=0.7)
        sim = MonteCarloSimulator(params)
        hist = HistoricalReturns._synthetic(2000, 2005)
        result = sim.run_historical(
            hist,
            retirement_age=65,
            life_expectancy=90,
            annual_spending=25_000,
            initial_portfolio=300_000,
        )
        assert result.n_periods == 0
        assert result.success_rate == 0.0

    def test_run_with_accumulation_phase(self):
        params = SimulationParams(n_iterations=50)
        sim = MonteCarloSimulator(params)
        accum = AccumulationPhaseParams(
            current_age=35,
            retirement_age=62,
            contribution_per_year=10_000,
            employer_pension_contribution=3_000,
            lijfrente_contribution=5_000,
            salary_growth_rate=0.02,
        )
        streams = IncomeStreams(aow=np.ones((50, 30)) * 9_000)
        result = sim.run_with_accumulation(
            retirement_age=62,
            life_expectancy=92,
            annual_spending=25_000,
            initial_portfolio=200_000,
            income_streams=streams,
            accumulation=accum,
        )
        assert result.median_terminal_wealth is not None

    def test_income_streams_shape_validation(self):
        params = SimulationParams(n_iterations=10)
        sim = MonteCarloSimulator(params)
        with pytest.raises(ValueError, match="income_streams must be shape"):
            sim.run(65, 90, 40_000, income_streams=np.zeros((5, 5)))

    def test_async_simulate_returns_result(self):
        params = SimulationParams(n_iterations=50)
        sim = MonteCarloSimulator(params)
        import asyncio

        result = asyncio.run(
            sim.simulate_async(
                retirement_age=65,
                life_expectancy=90,
                annual_spending=40_000,
                initial_portfolio=500_000,
            )
        )
        assert 0 <= result.success_rate <= 1

    def test_success_rate_with_high_spending_low_portfolio(self):
        params = SimulationParams(n_iterations=200)
        sim = MonteCarloSimulator(params)
        result = sim.run(65, 90, 60_000, 200_000)
        assert result.success_rate < 1.0

    def test_success_rate_with_low_spending_high_portfolio(self):
        params = SimulationParams(n_iterations=200)
        sim = MonteCarloSimulator(params)
        result = sim.run(65, 90, 20_000, 1_000_000)
        assert result.success_rate > 0.9

    def test_portfolio_never_negative(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        result = sim.run(65, 90, 40_000, 500_000)
        if result.portfolio_paths is not None:
            assert np.all(result.portfolio_paths >= 0)

    def test_time_to_ruin_percentiles(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        result = sim.run(65, 90, 40_000, 500_000)
        assert "p10" in result.time_to_ruin_percentiles
        assert "p50" in result.time_to_ruin_percentiles

    def test_optimal_retirement_age_boundaries(self):
        params = SimulationParams(n_iterations=50)
        sim = MonteCarloSimulator(params)
        age = sim.find_optimal_retirement_age(
            current_age=30,
            life_expectancy=90,
            annual_spending=20_000,
            target_success_rate=0.99,
        )
        assert 30 <= age <= 90

    def test_bootstrap_returns_produces_result(self):
        params_boot = SimulationParams(
            n_iterations=100, return_distribution="bootstrap"
        )
        sim_boot = MonteCarloSimulator(params_boot)
        r_boot = sim_boot.run(65, 90, 40_000, 500_000)
        assert r_boot.median_terminal_wealth is not None
        assert "p10" in r_boot.time_to_ruin_percentiles




class TestIncomeStreamsIntegration:
    def test_aow_pensioen_lijfrente_combined_income(self):
        aow = np.array([[0, 0, 9000, 9000, 9000]])
        pen = np.array([[0, 5000, 5000, 5000, 5000]])
        lijf = np.array([[0, 0, 0, 3000, 3000]])
        streams = IncomeStreams(aow=aow, pensioen=pen, lijfrente=lijf)
        total = streams.total()
        expected = np.array([[0, 5000, 14000, 17000, 17000]])
        np.testing.assert_array_equal(total, expected)

    def test_box3_tax_drag_nonzero_above_exemption(self):
        params = SimulationParams(
            n_iterations=100,
            box3_exemption=59_357,
            box3_rate=0.36,
            box3_fictitious_return_investments=0.06,
            box3_fictitious_return_cash=0.0128,
        )
        sim = MonteCarloSimulator(params)
        cash = 20_000.0
        investments = 100_000.0
        drag = sim._calculate_box3_tax_drag(cash, investments, params.box3_exemption)
        assert drag > 0

    def test_box3_tax_drag_zero_below_exemption(self):
        params = SimulationParams(
            n_iterations=100,
            box3_exemption=59_357,
            box3_rate=0.36,
            box3_fictitious_return_investments=0.06,
            box3_fictitious_return_cash=0.0128,
        )
        sim = MonteCarloSimulator(params)
        cash = 10_000.0
        investments = 30_000.0
        drag = sim._calculate_box3_tax_drag(cash, investments, params.box3_exemption)
        assert drag == 0.0


class TestMonteCarlo:
    def test_simulation_run_basic(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
        )
        assert 0 <= result.success_rate <= 1
        assert result.median_terminal_wealth is not None

    def test_simulation_with_income_stream(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        n = params.n_iterations
        years = 25
        income = np.zeros((n, years))
        income[:, 10:] = 10_000
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
            income_streams=income,
        )
        assert result.success_rate >= 0

    def test_simulation_portfolio_never_negative(self):
        params = SimulationParams(n_iterations=50, stock_vol=0.4)
        sim = MonteCarloSimulator(params)
        result = sim.run(
            retirement_age=65,
            life_expectancy=70,
            annual_spending=50_000,
            initial_portfolio=100_000,
        )
        if result.portfolio_paths is not None:
            assert np.all(result.portfolio_paths >= 0)

    def test_optimal_retirement_age(self):
        params = SimulationParams(n_iterations=50)
        sim = MonteCarloSimulator(params)
        age = sim.find_optimal_retirement_age(
            current_age=30,
            life_expectancy=90,
            annual_spending=40_000,
            target_success_rate=0.95,
        )
        assert 30 <= age <= 90

    def test_income_streams_shape_validation(self):
        params = SimulationParams(n_iterations=10)
        sim = MonteCarloSimulator(params)
        with pytest.raises(ValueError, match="income_streams must be shape"):
            sim.run(65, 90, 40_000, income_streams=np.zeros((5, 5)))

    def test_aow_income_stream_zero_before_aow_age(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        n = params.n_iterations
        years = 25
        income = np.zeros((n, years))
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
            income_streams=income,
        )
        assert result.success_rate < 1.0

    def test_aow_income_stream_boosts_success(self):
        params = SimulationParams(n_iterations=100)
        sim = MonteCarloSimulator(params)
        n = params.n_iterations
        years = 25
        income = np.zeros((n, years))
        income[:, 2:] = 10_000
        result = sim.run(
            retirement_age=65,
            life_expectancy=90,
            annual_spending=40_000,
            initial_portfolio=500_000,
            income_streams=income,
        )
        assert result.success_rate > 0
