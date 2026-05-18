from scenarios.spending import FixedSpending, GeometricSpending, GuardrailsSpending, simulate_spending_paths
import numpy as np

class TestSpendingModels:
    def test_fixed_spending(self):
        model = FixedSpending()
        result = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000
        )
        assert result == 30_000

    def test_geometric_spending(self):
        model = GeometricSpending(inflation_rate=0.02)
        result = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000
        )
        assert result > 30_000

    def test_guardrails_spending_respects_change_limit_when_above_ceiling(self):
        model = GuardrailsSpending(
            floor=0.8, ceiling=1.2, max_change=0.1, target_portfolio_pct=0.04
        )
        result = model.get_spending(
            age=65, portfolio_value=200_000, base_spending=30_000, prior_spending=30_000
        )
        assert result == 27_000

    def test_simulate_spending_paths(self):
        model = FixedSpending()
        portfolio = np.array([[500_000, 490_000, 480_000], [500_000, 510_000, 520_000]])
        spending = simulate_spending_paths(
            model, base_spending=30_000, portfolio_paths=portfolio, start_age=65
        )
        assert spending.shape == (2, 2)
        assert np.all(spending == 30_000)


class TestSpendingModelsPhase4:
    def test_fixed_spending_infinite_loop_compatibility(self):
        model = FixedSpending()
        result = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000, prior_spending=None
        )
        assert result == 30_000

    def test_geometric_spending_grows_with_age(self):
        model = GeometricSpending(inflation_rate=0.02)
        at_65 = model.get_spending(
            age=65, portfolio_value=500_000, base_spending=30_000, prior_spending=None
        )
        at_70 = model.get_spending(
            age=70, portfolio_value=500_000, base_spending=30_000, prior_spending=None
        )
        assert at_70 > at_65

    def test_guardrails_spending_at_retirement_floor(self):
        model = GuardrailsSpending(
            floor=0.8, ceiling=1.2, max_change=0.1, target_portfolio_pct=0.04
        )
        result = model.get_spending(
            age=65, portfolio_value=100_000, base_spending=4_000, prior_spending=10_000
        )
        assert result == 9_000.0

    def test_guardrails_spending_capped_at_ceiling_then_changed(self):
        model = GuardrailsSpending(
            floor=0.8, ceiling=1.2, max_change=0.1, target_portfolio_pct=0.04
        )
        result = model.get_spending(
            age=65, portfolio_value=200_000, base_spending=30_000, prior_spending=30_000
        )
        assert result == 27_000.0
