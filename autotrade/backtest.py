from dataclasses import dataclass
from typing import Optional

import pandas as pd

from .risk import RiskConfig
from .strategy import Strategy
from .types import Side


@dataclass
class BacktestResult:
    equity_curve: pd.Series
    trades: pd.DataFrame
    final_equity: float
    return_pct: float


def run_backtest(
    bars: pd.DataFrame,
    strategy: Strategy,
    starting_equity: float = 10_000.0,
    risk: Optional[RiskConfig] = None,
    fee_rate: float = 0.001,
) -> BacktestResult:
    """Single-position long-only backtest.

    Decisions are made on bar close: at bar i we observe close_i and (if signaled)
    enter at close_i. This avoids look-ahead but slightly understates slippage.
    """
    risk = risk or RiskConfig()
    cash = starting_equity
    position_qty = 0.0
    entry_price = 0.0
    curve_ts = []
    curve_v = []
    trades = []

    for i in range(len(bars)):
        window = bars.iloc[: i + 1]
        price = float(window["close"].iloc[-1])
        ts = window["open_time"].iloc[-1]

        # stop-loss check first
        if position_qty > 0 and price <= entry_price * (1 - risk.stop_loss_pct):
            cash += position_qty * price * (1 - fee_rate)
            trades.append({
                "ts": ts, "side": "SELL", "qty": position_qty,
                "price": price, "reason": "stop_loss",
            })
            position_qty = 0.0
            entry_price = 0.0

        in_pos = position_qty > 0
        signal = strategy.on_bars(window, in_pos)

        if signal.side == Side.BUY and not in_pos:
            qty = (cash * risk.risk_per_trade) / price
            if risk.max_position_qty is not None:
                qty = min(qty, risk.max_position_qty)
            cost = qty * price * (1 + fee_rate)
            if qty > 0 and cost <= cash:
                cash -= cost
                position_qty = qty
                entry_price = price
                trades.append({
                    "ts": ts, "side": "BUY", "qty": qty,
                    "price": price, "reason": signal.reason,
                })
        elif signal.side == Side.SELL and in_pos:
            cash += position_qty * price * (1 - fee_rate)
            trades.append({
                "ts": ts, "side": "SELL", "qty": position_qty,
                "price": price, "reason": signal.reason,
            })
            position_qty = 0.0
            entry_price = 0.0

        mtm = cash + position_qty * price
        curve_ts.append(ts)
        curve_v.append(mtm)

    equity_curve = pd.Series(curve_v, index=curve_ts)
    final_equity = float(equity_curve.iloc[-1]) if len(equity_curve) else starting_equity
    trades_df = pd.DataFrame(trades, columns=["ts", "side", "qty", "price", "reason"])
    return BacktestResult(
        equity_curve=equity_curve,
        trades=trades_df,
        final_equity=final_equity,
        return_pct=(final_equity / starting_equity - 1) * 100.0,
    )
