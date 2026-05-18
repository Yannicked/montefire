from data.market_data import HistoricalReturns
import numpy as np

class TestHistoricalReturns:
    def test_synthetic_returns_shape(self):
        hr = HistoricalReturns._synthetic(1970, 2024)
        assert len(hr.year) == 55
        assert len(hr.stock_returns) == 55
        assert len(hr.bond_returns) == 55
        assert len(hr.cpi) == 55

    def test_synthetic_returns_year_range(self):
        hr = HistoricalReturns._synthetic(2000, 2020)
        assert hr.year[0] == 2000
        assert hr.year[-1] == 2020

    def test_synthetic_returns_mean_reasonable(self):
        hr = HistoricalReturns._synthetic(1970, 2024)
        assert -0.3 < np.mean(hr.stock_returns) < 0.3
        assert -0.2 < np.mean(hr.bond_returns) < 0.2
        assert -0.1 < np.mean(hr.cpi) < 0.1

    def test_year_alignment(self):
        hr = HistoricalReturns._synthetic(2000, 2020)
        assert (
            len(hr.year) == len(hr.stock_returns) == len(hr.bond_returns) == len(hr.cpi)
        )
