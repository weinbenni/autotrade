from dataclasses import dataclass
from typing import Optional

from .types import Position


@dataclass
class RiskConfig:
    risk_per_trade: float = 0.05
    stop_loss_pct: float = 0.03
    max_daily_loss_pct: float = 0.05
    max_position_qty: Optional[float] = None


class RiskManager:
    def __init__(self, cfg: RiskConfig):
        self.cfg = cfg
        self.day_start_equity: Optional[float] = None
        self.halted: bool = False

    def on_new_day(self, equity: float) -> None:
        self.day_start_equity = equity
        self.halted = False

    def update(self, equity: float) -> None:
        if self.day_start_equity is None:
            self.day_start_equity = equity
            return
        loss = (self.day_start_equity - equity) / self.day_start_equity
        if loss >= self.cfg.max_daily_loss_pct:
            self.halted = True

    def size_buy(self, equity: float, price: float) -> float:
        if equity <= 0 or price <= 0:
            return 0.0
        qty = (equity * self.cfg.risk_per_trade) / price
        if self.cfg.max_position_qty is not None:
            qty = min(qty, self.cfg.max_position_qty)
        return qty

    def should_stop_out(self, position: Position, last_price: float) -> bool:
        return last_price <= position.entry_price * (1 - self.cfg.stop_loss_pct)
