import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from .exchange import BinanceExchange
from .journal import Journal
from .types import Fill, Order, Side

log = logging.getLogger(__name__)


class Executor:
    """Submits market orders. In `paper` mode, fills are simulated at last price
    but still recorded in the journal so the runner can reason about position
    state identically to live mode."""

    def __init__(self, exchange: BinanceExchange, journal: Journal, mode: str = "testnet"):
        if mode not in ("paper", "testnet"):
            raise ValueError(f"Unknown executor mode: {mode}")
        self.exchange = exchange
        self.journal = journal
        self.mode = mode

    def submit_market(self, symbol: str, side: Side, quantity: float) -> Optional[Fill]:
        if quantity <= 0:
            log.warning("submit_market skipped: non-positive quantity %s", quantity)
            return None
        cid = f"at-{uuid.uuid4().hex[:16]}"
        order = Order(symbol=symbol, side=side, quantity=quantity, client_order_id=cid)
        if self.mode == "paper":
            price = self.exchange.get_price(symbol)
            fill = Fill(
                order_id="paper",
                client_order_id=cid,
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price,
                timestamp=datetime.now(tz=timezone.utc),
            )
        else:
            fill = self.exchange.market_order(order)
        self.journal.record_fill(fill)
        log.info(
            "FILL %s %s qty=%.8f price=%.2f mode=%s",
            side.value, symbol, fill.quantity, fill.price, self.mode,
        )
        return fill
