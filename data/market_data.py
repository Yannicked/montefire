from dataclasses import dataclass
import numpy as np

try:
    import yfinance  # noqa: F401

    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False


@dataclass
class HistoricalReturns:
    year: np.ndarray
    stock_returns: np.ndarray
    bond_returns: np.ndarray
    cpi: np.ndarray

    @classmethod
    def from_yahoo(
        cls,
        tickers: list[str] = None,
        start_year: int = 1970,
        end_year: int = 2024,
    ) -> "HistoricalReturns":
        if not HAS_YFINANCE:
            return cls._synthetic(start_year, end_year)
        tickers = tickers or ["^MSCIWORLD", "BND"]
        raise NotImplementedError("Yahoo fetch not yet wired — use ._synthetic()")

    @classmethod
    def _synthetic(cls, start_year: int, end_year: int) -> "HistoricalReturns":
        years = np.arange(start_year, end_year + 1)
        n = len(years)
        rng = np.random.default_rng(seed=42)
        stock = rng.normal(0.075, 0.15, n)
        bond = rng.normal(0.025, 0.05, n)
        cpi = rng.normal(0.02, 0.01, n)
        return cls(year=years, stock_returns=stock, bond_returns=bond, cpi=cpi)


@dataclass
class MarketDataService:
    cache_dir: str = "data/market"
    use_cache: bool = True

    def fetch_msci_world(self) -> HistoricalReturns:
        return HistoricalReturns._synthetic(1970, 2024)

    def fetch_bond_returns(self) -> HistoricalReturns:
        return HistoricalReturns._synthetic(1970, 2024)

    def fetch_cpi(self) -> HistoricalReturns:
        return HistoricalReturns._synthetic(1970, 2024)
