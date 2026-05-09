from abc import ABC, abstractmethod

import pandas as pd

from .indicators import rsi, sma
from .types import Side, Signal


class Strategy(ABC):
    @abstractmethod
    def on_bars(self, bars: pd.DataFrame, in_position: bool) -> Signal:
        ...


class MaRsiStrategy(Strategy):
    """Long-only spot strategy.

    Entry: fast SMA crosses above slow SMA AND RSI below `rsi_buy_max`
    (avoids buying into already-overbought rips).

    Exit: fast SMA crosses below slow SMA OR RSI above `rsi_sell_overbought`.
    """

    def __init__(
        self,
        fast: int = 20,
        slow: int = 50,
        rsi_period: int = 14,
        rsi_buy_max: float = 70.0,
        rsi_sell_overbought: float = 70.0,
    ):
        if fast >= slow:
            raise ValueError("fast period must be < slow period")
        self.fast = fast
        self.slow = slow
        self.rsi_period = rsi_period
        self.rsi_buy_max = rsi_buy_max
        self.rsi_sell_overbought = rsi_sell_overbought

    def on_bars(self, bars: pd.DataFrame, in_position: bool) -> Signal:
        if len(bars) < self.slow + 2:
            return Signal(None, "warmup")
        close = bars["close"]
        fast = sma(close, self.fast)
        slow = sma(close, self.slow)
        r = rsi(close, self.rsi_period)
        f_now, f_prev = fast.iloc[-1], fast.iloc[-2]
        s_now, s_prev = slow.iloc[-1], slow.iloc[-2]
        r_now = r.iloc[-1]
        cross_up = f_prev <= s_prev and f_now > s_now
        cross_down = f_prev >= s_prev and f_now < s_now

        if not in_position and cross_up and r_now < self.rsi_buy_max:
            return Signal(Side.BUY, f"MA cross up; RSI={r_now:.1f}")
        if in_position and (cross_down or r_now > self.rsi_sell_overbought):
            return Signal(Side.SELL, f"exit; RSI={r_now:.1f}")
        return Signal(None, "no signal")
