from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


class SpendingModel(ABC):
    @abstractmethod
    def get_spending(
        self,
        age: int,
        portfolio_value: float,
        base_spending: float,
        prior_spending: float | None = None,
    ) -> float:
        raise NotImplementedError


@dataclass
class FixedSpending(SpendingModel):
    def get_spending(
        self,
        age: int,
        portfolio_value: float,
        base_spending: float,
        prior_spending: float | None = None,
    ) -> float:
        return base_spending


@dataclass
class GeometricSpending(SpendingModel):
    inflation_rate: float = 0.02

    def get_spending(
        self,
        age: int,
        portfolio_value: float,
        base_spending: float,
        prior_spending: float | None = None,
    ) -> float:
        return base_spending * (1 + self.inflation_rate) ** age


@dataclass
class GuardrailsSpending(SpendingModel):
    floor: float = 0.8
    ceiling: float = 1.2
    max_change: float = 0.1
    target_portfolio_pct: float = 0.04

    def get_spending(
        self,
        age: int,
        portfolio_value: float,
        base_spending: float,
        prior_spending: float | None = None,
    ) -> float:
        if prior_spending is None:
            return base_spending

        target = portfolio_value * self.target_portfolio_pct
        floor_spend = target * self.floor
        ceiling_spend = target * self.ceiling

        if prior_spending < floor_spend:
            new_spending = floor_spend
        elif prior_spending > ceiling_spend:
            new_spending = ceiling_spend
        else:
            new_spending = prior_spending

        change = new_spending / prior_spending - 1
        if change > self.max_change:
            new_spending = prior_spending * (1 + self.max_change)
        elif change < -self.max_change:
            new_spending = prior_spending * (1 - self.max_change)

        return max(new_spending, floor_spend)


def simulate_spending_paths(
    model: SpendingModel,
    base_spending: float,
    portfolio_paths: np.ndarray,
    start_age: int,
) -> np.ndarray:
    n, years = portfolio_paths.shape[0], portfolio_paths.shape[1] - 1
    spending = np.zeros((n, years))
    prior = None

    for t in range(years):
        age = start_age + t
        for i in range(n):
            port_val = portfolio_paths[i, t]
            spending[i, t] = model.get_spending(age, port_val, base_spending, prior)
        prior = spending[:, t].copy()

    return spending
