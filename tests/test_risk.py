from datetime import datetime, timezone

from autotrade.risk import RiskConfig, RiskManager
from autotrade.types import Position


def test_size_buy_uses_risk_per_trade():
    rm = RiskManager(RiskConfig(risk_per_trade=0.05))
    qty = rm.size_buy(equity=10_000, price=100.0)
    assert qty == 5.0  # 500 / 100


def test_size_buy_respects_cap():
    rm = RiskManager(RiskConfig(risk_per_trade=0.5, max_position_qty=2.0))
    qty = rm.size_buy(equity=10_000, price=100.0)
    assert qty == 2.0


def test_size_buy_zero_when_inputs_invalid():
    rm = RiskManager(RiskConfig())
    assert rm.size_buy(equity=0, price=100) == 0
    assert rm.size_buy(equity=1000, price=0) == 0


def test_daily_halt_triggers():
    rm = RiskManager(RiskConfig(max_daily_loss_pct=0.05))
    rm.on_new_day(equity=10_000)
    rm.update(9_700)  # -3% → not halted
    assert not rm.halted
    rm.update(9_400)  # -6% → halt
    assert rm.halted


def test_stop_out_check():
    rm = RiskManager(RiskConfig(stop_loss_pct=0.03))
    pos = Position(
        symbol="BTCUSDT",
        quantity=1.0,
        entry_price=100.0,
        entry_time=datetime.now(tz=timezone.utc),
    )
    assert not rm.should_stop_out(pos, 98.0)
    assert rm.should_stop_out(pos, 96.5)
