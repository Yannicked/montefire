from dataclasses import dataclass
from enum import Enum

import numpy as np


class FundType(Enum):
    MEESMAN_WORLD = "meesman_world"
    MSCI_WORLD_EUR = "msci_world_eur"
    EUR_AGGREGATE_BONDS = "eur_aggregate_bonds"


@dataclass
class InvestmentPortfolio:
    current_balance: float
    stock_allocation: float
    fund_type: FundType = FundType.MEESMAN_WORLD
    hedged: bool = False
    stock_mean: float = 0.045
    stock_vol: float = 0.15
    bond_mean: float = 0.005
    bond_vol: float = 0.05
    stock_bond_correlation: float = 0.0

    def __post_init__(self):
        self._rng = np.random.default_rng(seed=None)

    def set_rng(self, seed: int):
        self._rng = np.random.default_rng(seed=seed)

    def get_returns(
        self,
        n_scenarios: int,
        years: int,
        return_distribution: str = "lognormal",
    ) -> np.ndarray:
        match return_distribution:
            case "lognormal":
                return self._lognormal_returns(n_scenarios, years)
            case "student_t":
                return self._student_t_returns(n_scenarios, years)
            case "bootstrap":
                return self._bootstrap_returns(n_scenarios, years)
            case _:
                return self._lognormal_returns(n_scenarios, years)

    def _lognormal_returns(self, n: int, years: int) -> np.ndarray:
        cov = np.array(
            [
                [
                    self.stock_vol**2,
                    self.stock_bond_correlation * self.stock_vol * self.bond_vol,
                ],
                [
                    self.stock_bond_correlation * self.stock_vol * self.bond_vol,
                    self.bond_vol**2,
                ],
            ]
        )
        L = np.linalg.cholesky(cov)
        z = self._rng.standard_normal((n, years, 2))
        z = z @ L.T

        stock_ret = np.exp(self.stock_mean + z[:, :, 0]) - 1
        bond_ret = np.exp(self.bond_mean + z[:, :, 1]) - 1

        return np.stack([stock_ret, bond_ret], axis=-1)

    def _student_t_returns(self, n: int, years: int) -> np.ndarray:
        df = 5
        z = self._rng.standard_normal((n, years, 2))
        chi2 = self._rng.chisquare(df, (n, years))[:, :, np.newaxis] / df
        t_samples = z / np.sqrt(chi2)

        stock_ret = np.exp(self.stock_mean + t_samples[:, :, 0] * self.stock_vol) - 1
        bond_ret = np.exp(self.bond_mean + t_samples[:, :, 1] * self.bond_vol) - 1

        return np.stack([stock_ret, bond_ret], axis=-1)

    def _bootstrap_returns(self, n: int, years: int) -> np.ndarray:
        returns = np.zeros((n, years, 2))
        for t in range(years):
            returns[:, t, 0] = self._rng.normal(self.stock_mean, self.stock_vol)
            returns[:, t, 1] = self._rng.normal(self.bond_mean, self.bond_vol)
        return returns

    def get_portfolio_return(self, returns: np.ndarray) -> np.ndarray:
        stock_ret = returns[:, :, 0]
        bond_ret = returns[:, :, 1]
        return stock_ret * self.stock_allocation + bond_ret * (
            1 - self.stock_allocation
        )

    def apply_glide_path(self, age: int, base_allocation: float) -> float:
        if age < 50:
            return min(base_allocation, 0.80)
        elif age < 60:
            return min(base_allocation, 0.60)
        elif age < 67:
            return min(base_allocation, 0.40)
        else:
            return min(base_allocation, 0.30)

    def calculate_box3_tax_drag(
        self,
        portfolio_value: float,
        is_investment: bool,
        exemption: float = 59_357.0,
        rate: float = 0.36,
        fictitious_return: float = 0.06,
    ) -> float:
        taxable = max(0, portfolio_value - exemption)
        return taxable * fictitious_return * rate
