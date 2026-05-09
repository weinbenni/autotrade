import pandas as pd

from autotrade.indicators import rsi, sma


def test_sma_basic():
    s = pd.Series([1, 2, 3, 4, 5], dtype=float)
    out = sma(s, 3)
    assert out.iloc[-1] == 4.0  # mean of 3,4,5
    assert pd.isna(out.iloc[0])


def test_rsi_bounds():
    # strictly increasing series → RSI should approach 100
    s = pd.Series(range(1, 100), dtype=float)
    r = rsi(s, 14)
    assert r.iloc[-1] > 99

    # strictly decreasing → RSI approaches 0
    s2 = pd.Series(range(100, 1, -1), dtype=float)
    r2 = rsi(s2, 14)
    assert r2.iloc[-1] < 1


def test_rsi_range():
    # all RSI values must lie in [0, 100]
    import numpy as np
    rng = np.random.default_rng(0)
    s = pd.Series(rng.normal(100, 1, 500).cumsum())
    r = rsi(s, 14).dropna()
    assert (r >= 0).all() and (r <= 100).all()
