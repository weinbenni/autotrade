import numpy as np
import pandas as pd

from autotrade.backtest import run_backtest
from autotrade.risk import RiskConfig
from autotrade.strategy import MaRsiStrategy


def _bars(closes):
    n = len(closes)
    ts = pd.date_range("2024-01-01", periods=n, freq="1h", tz="UTC")
    return pd.DataFrame({
        "open_time": ts,
        "open": closes,
        "high": closes,
        "low": closes,
        "close": closes,
        "volume": [1.0] * n,
    })


def test_backtest_runs_and_profits_on_clean_uptrend():
    # construct: dip then strong steady uptrend so MA crosses up early and rides it
    rng = np.random.default_rng(42)
    base = np.concatenate([
        np.linspace(110, 90, 80),
        np.linspace(90, 200, 300),
    ])
    noise = rng.normal(0, 0.5, len(base))
    closes = base + noise
    bars = _bars(closes.tolist())
    strat = MaRsiStrategy(fast=10, slow=30, rsi_buy_max=80, rsi_sell_overbought=85)
    res = run_backtest(
        bars, strat,
        starting_equity=10_000,
        risk=RiskConfig(risk_per_trade=0.5, stop_loss_pct=0.10),
        fee_rate=0.0,
    )
    assert len(res.trades) >= 1
    assert res.final_equity > 10_000


def test_backtest_handles_no_signals():
    closes = [100.0] * 200  # flat → no crosses
    bars = _bars(closes)
    strat = MaRsiStrategy(fast=10, slow=30)
    res = run_backtest(bars, strat, starting_equity=10_000)
    assert len(res.trades) == 0
    assert res.final_equity == 10_000


def test_equity_curve_length_matches_bars():
    closes = list(np.linspace(100, 120, 100))
    bars = _bars(closes)
    strat = MaRsiStrategy(fast=5, slow=20)
    res = run_backtest(bars, strat, starting_equity=10_000)
    assert len(res.equity_curve) == len(bars)
