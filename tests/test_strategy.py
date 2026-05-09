import numpy as np
import pandas as pd
import pytest

from autotrade.strategy import MaRsiStrategy
from autotrade.types import Side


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


def test_warmup_returns_no_signal():
    s = MaRsiStrategy(fast=5, slow=10)
    bars = _bars([100.0] * 5)
    sig = s.on_bars(bars, in_position=False)
    assert sig.side is None


def _scan(strategy, bars, in_position=False):
    """Walk bar-by-bar and return the list of (i, signal) where signal is non-None."""
    out = []
    pos = in_position
    for i in range(len(bars)):
        sig = strategy.on_bars(bars.iloc[: i + 1], pos)
        if sig.side is not None:
            out.append((i, sig))
            # toggle position on the same logic the runner would
            pos = sig.side == Side.BUY
    return out


def test_buy_signal_on_cross_up_with_rsi_filter():
    # Long downtrend then sharp recovery → at some point fast crosses above slow.
    down = list(np.linspace(110, 90, 60))
    up = list(np.linspace(90, 110, 60))
    bars = _bars(down + up)
    s = MaRsiStrategy(fast=5, slow=20, rsi_buy_max=90)
    signals = _scan(s, bars, in_position=False)
    assert any(sig.side == Side.BUY for _, sig in signals)


def test_no_buy_when_rsi_overbought():
    # Steady ramp keeps RSI very high; even with cross up, filter blocks entry.
    closes = list(np.linspace(100, 200, 120))
    s = MaRsiStrategy(fast=5, slow=20, rsi_buy_max=60)
    bars = _bars(closes)
    sig = s.on_bars(bars, in_position=False)
    assert sig.side is None


def test_exit_on_cross_down():
    # Long uptrend then a fade → fast crosses below slow.
    up = list(np.linspace(90, 120, 60))
    down = list(np.linspace(120, 95, 60))
    bars = _bars(up + down)
    s = MaRsiStrategy(fast=5, slow=20, rsi_sell_overbought=95)
    sells = [
        sig for i in range(len(bars))
        for sig in [s.on_bars(bars.iloc[: i + 1], True)]
        if sig.side == Side.SELL
    ]
    assert len(sells) >= 1


def test_invalid_periods_rejected():
    with pytest.raises(ValueError):
        MaRsiStrategy(fast=20, slow=20)
