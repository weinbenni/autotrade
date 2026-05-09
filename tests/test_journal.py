from datetime import datetime, timezone

from autotrade.journal import Journal
from autotrade.types import Fill, Side


def _fill(side, qty, price, cid):
    return Fill(
        order_id="x",
        client_order_id=cid,
        symbol="BTCUSDT",
        side=side,
        quantity=qty,
        price=price,
        timestamp=datetime.now(tz=timezone.utc),
    )


def test_open_position_none_when_empty():
    j = Journal(":memory:")
    assert j.open_position("BTCUSDT") is None


def test_open_position_after_buy():
    j = Journal(":memory:")
    j.record_fill(_fill(Side.BUY, 1.0, 100.0, "a"))
    pos = j.open_position("BTCUSDT")
    assert pos is not None
    assert pos["quantity"] == 1.0
    assert pos["entry_price"] == 100.0


def test_position_flat_after_full_sell():
    j = Journal(":memory:")
    j.record_fill(_fill(Side.BUY, 1.0, 100.0, "a"))
    j.record_fill(_fill(Side.SELL, 1.0, 110.0, "b"))
    assert j.open_position("BTCUSDT") is None


def test_partial_exit_keeps_entry_price():
    j = Journal(":memory:")
    j.record_fill(_fill(Side.BUY, 2.0, 100.0, "a"))
    j.record_fill(_fill(Side.SELL, 1.0, 120.0, "b"))
    pos = j.open_position("BTCUSDT")
    assert pos is not None
    assert pos["quantity"] == 1.0
    # entry price should still reflect the original cost basis (avg)
    assert abs(pos["entry_price"] - 100.0) < 1e-9


def test_idempotent_fill_by_client_order_id():
    j = Journal(":memory:")
    j.record_fill(_fill(Side.BUY, 1.0, 100.0, "dup"))
    j.record_fill(_fill(Side.BUY, 1.0, 100.0, "dup"))  # ignored
    pos = j.open_position("BTCUSDT")
    assert pos["quantity"] == 1.0
