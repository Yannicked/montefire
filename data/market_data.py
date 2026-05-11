from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import yfinance as yf

    HAS_YFINANCE = True
except ImportError:
    yf = None
    HAS_YFINANCE = False

try:
    import pandas_datareader as pdr

    HAS_PDR = True
except ImportError:
    pdr = None
    HAS_PDR = False


@dataclass
class HistoricalReturns:
    year: np.ndarray
    stock_returns: np.ndarray
    bond_returns: np.ndarray
    cpi: np.ndarray

    @classmethod
    def from_yahoo(
        cls,
        stock_ticker: str = "^990100-USD-STRD",
        bond_ticker: str = "AGG",
        start_year: int = 1970,
        end_year: int = 2024,
        cache_dir: str | Path | None = "data/market",
    ) -> "HistoricalReturns":
        cache_path = None
        if cache_dir:
            cache_dir = Path(cache_dir)
            cache_dir.mkdir(parents=True, exist_ok=True)
            cache_path = cache_dir / f"returns_{stock_ticker}_{bond_ticker}_{start_year}_{end_year}.parquet"

        if cache_path and cache_path.exists():
            df = pd.read_parquet(cache_path)
            return cls(
                year=df["year"].to_numpy(),
                stock_returns=df["stock_returns"].to_numpy(),
                bond_returns=df["bond_returns"].to_numpy(),
                cpi=df["cpi"].to_numpy(),
            )

        if not HAS_YFINANCE:
            return cls._synthetic(start_year, end_year)

        start_date = f"{start_year}-01-01"
        end_date = f"{end_year + 1}-07-01"

        stock_data = _fetch_annual_returns(stock_ticker, start_date, end_date)
        bond_data = _fetch_annual_returns(bond_ticker, start_date, end_date)
        cpi_data = _fetch_cpi(start_year, end_year)

        valid_years = sorted(set(stock_data.keys()) & set(bond_data.keys()) & set(cpi_data.keys()))
        if len(valid_years) < 10:
            return cls._synthetic(start_year, end_year)

        years = np.array(valid_years, dtype=int)
        stocks = np.array([stock_data[y] for y in valid_years])
        bonds = np.array([bond_data[y] for y in valid_years])
        cpi_arr = np.array([cpi_data[y] for y in valid_years])

        df = pd.DataFrame(
            {"year": years, "stock_returns": stocks, "bond_returns": bonds, "cpi": cpi_arr}
        )
        if cache_path:
            try:
                df.to_parquet(cache_path, index=False)
            except Exception:
                pass

        return cls(year=years, stock_returns=stocks, bond_returns=bonds, cpi=cpi_arr)

    @classmethod
    def _synthetic(cls, start_year: int, end_year: int) -> "HistoricalReturns":
        years = np.arange(start_year, end_year + 1)
        n = len(years)
        rng = np.random.default_rng(seed=42)
        stock = rng.normal(0.075, 0.15, n)
        bond = rng.normal(0.025, 0.05, n)
        cpi = rng.normal(0.02, 0.01, n)
        return cls(year=years, stock_returns=stock, bond_returns=bond, cpi=cpi)


def _fetch_annual_returns(ticker: str, start_date: str, end_date: str) -> dict[int, float]:
    try:
        data = yf.download(ticker, start=start_date, end=end_date, auto_adjust=True, progress=False)
        if data is None or data.empty:
            return {}

        close = data["Close"]
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
        if isinstance(close.index, pd.MultiIndex):
            close = close.droplevel(1)

        closes = close.resample("YE").last()
        annual = closes.pct_change().dropna()
        return {int(dt.year): float(ret) for dt, ret in annual.items() if not pd.isna(ret)}
    except Exception:
        return {}


def _fetch_cpi(start_year: int, end_year: int) -> dict[int, float]:
    cpi_data: dict[int, float] = {}

    if HAS_PDR:
        try:
            fred_series = "CPIAUCSL"
            cpi = pdr.get_data_fred(fred_series, start=f"{start_year}-01-01", end=f"{end_year + 1}-12-31")
            if cpi is not None and not cpi.empty:
                cpi = cpi.resample("YE").last()
                cpi["inflation"] = cpi.pct_change()
                for dt, row in cpi["inflation"].dropna().items():
                    year = int(dt.year)
                    if start_year <= year <= end_year:
                        cpi_data[year] = float(row)
                if cpi_data:
                    return cpi_data
        except Exception:
            pass

    if HAS_YFINANCE:
        for ticker in ["TIP", "VTIP", "SCHP"]:
            try:
                tip = yf.download(ticker, start=f"{start_year}-01-01", end=f"{end_year + 1}-01-01", auto_adjust=True, progress=False)
                if tip is None or tip.empty or "Close" not in tip.columns:
                    continue
                tip_close = tip["Close"]
                if isinstance(tip_close, pd.DataFrame):
                    tip_close = tip_close.iloc[:, 0]
                if isinstance(tip_close.index, pd.MultiIndex):
                    tip_close = tip_close.droplevel(1)
                tip_closes = tip_close.resample("YE").last()
                tip_returns = tip_closes.pct_change().dropna()
                cpi_data = {int(dt.year): float(ret) for dt, ret in tip_returns.items()}
                if cpi_data:
                    return cpi_data
            except Exception:
                continue

    rng = np.random.default_rng(seed=123)
    for year in range(start_year, end_year + 1):
        cpi_data[year] = float(rng.normal(0.025, 0.01))
    return cpi_data


@dataclass
class MarketDataService:
    cache_dir: str = "data/market"
    use_cache: bool = True

    def fetch_msci_world(self) -> HistoricalReturns:
        return HistoricalReturns.from_yahoo(
            stock_ticker="^990100-USD-STRD",
            start_year=1970,
            end_year=datetime.now().year,
            cache_dir=self.cache_dir if self.use_cache else None,
        )

    def fetch_bond_returns(self) -> HistoricalReturns:
        return HistoricalReturns.from_yahoo(
            stock_ticker="AGG",
            start_year=1970,
            end_year=datetime.now().year,
            cache_dir=self.cache_dir if self.use_cache else None,
        )

    def fetch_cpi(self) -> HistoricalReturns:
        return HistoricalReturns(
            year=np.arange(1970, datetime.now().year + 1),
            stock_returns=np.array([]),
            bond_returns=np.array([]),
            cpi=np.array([0.02] * (datetime.now().year - 1970 + 1)),
        )
