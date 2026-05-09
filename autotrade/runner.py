import logging
import time
from datetime import datetime, timezone

from .config import Config
from .exchange import BinanceExchange
from .executor import Executor
from .journal import Journal
from .risk import RiskManager
from .strategy import Strategy
from .types import Side

log = logging.getLogger(__name__)


class Runner:
    def __init__(
        self,
        cfg: Config,
        exchange: BinanceExchange,
        strategy: Strategy,
        executor: Executor,
        risk: RiskManager,
        journal: Journal,
    ):
        self.cfg = cfg
        self.exchange = exchange
        self.strategy = strategy
        self.executor = executor
        self.risk = risk
        self.journal = journal
        self._last_bar_time = None
        self._current_day: int | None = None

    def _equity(self) -> float:
        usdt = self.exchange.get_quote_balance("USDT")
        pos = self.journal.open_position(self.cfg.symbol)
        if pos:
            price = self.exchange.get_price(self.cfg.symbol)
            usdt += pos["quantity"] * price
        return usdt

    def _maybe_roll_day(self, equity: float) -> None:
        today = datetime.now(tz=timezone.utc).date().toordinal()
        if self._current_day != today:
            self.risk.on_new_day(equity)
            self._current_day = today

    def step(self) -> None:
        bars = self.exchange.fetch_klines(self.cfg.symbol, self.cfg.interval, limit=200)
        # last row is the still-forming bar; act only on closed bars
        closed = bars.iloc[:-1]
        if len(closed) == 0:
            return
        last_close_time = closed["open_time"].iloc[-1]
        if self._last_bar_time is not None and last_close_time == self._last_bar_time:
            return
        self._last_bar_time = last_close_time

        equity = self._equity()
        self._maybe_roll_day(equity)
        self.risk.update(equity)
        if self.risk.halted:
            log.warning("Risk halt active (daily loss). Skipping bar %s.", last_close_time)
            return

        pos = self.journal.open_position(self.cfg.symbol)
        in_pos = pos is not None
        last_price = float(closed["close"].iloc[-1])

        if in_pos:
            entry = pos["entry_price"]
            if last_price <= entry * (1 - self.risk.cfg.stop_loss_pct):
                log.info(
                    "Stop-loss: entry=%.2f last=%.2f drop=%.2f%%",
                    entry, last_price, (last_price / entry - 1) * 100,
                )
                self.executor.submit_market(self.cfg.symbol, Side.SELL, pos["quantity"])
                self.journal.record_event("stop_loss", {
                    "entry": entry, "last": last_price, "qty": pos["quantity"],
                })
                return

        signal = self.strategy.on_bars(closed, in_pos)
        log.info(
            "Bar %s close=%.2f in_pos=%s signal=%s reason=%s",
            last_close_time, last_price, in_pos, signal.side, signal.reason,
        )

        if signal.side == Side.BUY and not in_pos:
            qty = self.risk.size_buy(equity, last_price)
            if qty > 0:
                self.executor.submit_market(self.cfg.symbol, Side.BUY, qty)
        elif signal.side == Side.SELL and in_pos:
            self.executor.submit_market(self.cfg.symbol, Side.SELL, pos["quantity"])

    def run_forever(self) -> None:
        log.info(
            "Runner starting: symbol=%s interval=%s mode=%s poll=%ss",
            self.cfg.symbol, self.cfg.interval, self.cfg.mode, self.cfg.poll_seconds,
        )
        while True:
            try:
                self.step()
            except Exception as e:
                log.exception("step error: %s", e)
                self.journal.record_event("error", {"msg": str(e)})
            time.sleep(self.cfg.poll_seconds)
