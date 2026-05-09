from datetime import datetime, timezone

import pandas as pd
from binance.client import Client

from .types import Fill, Order

INTERVAL_MAP = {
    "1m": Client.KLINE_INTERVAL_1MINUTE,
    "3m": Client.KLINE_INTERVAL_3MINUTE,
    "5m": Client.KLINE_INTERVAL_5MINUTE,
    "15m": Client.KLINE_INTERVAL_15MINUTE,
    "30m": Client.KLINE_INTERVAL_30MINUTE,
    "1h": Client.KLINE_INTERVAL_1HOUR,
    "2h": Client.KLINE_INTERVAL_2HOUR,
    "4h": Client.KLINE_INTERVAL_4HOUR,
    "1d": Client.KLINE_INTERVAL_1DAY,
}


class BinanceExchange:
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        self.client = Client(api_key, api_secret, testnet=testnet)

    def fetch_klines(self, symbol: str, interval: str, limit: int = 500) -> pd.DataFrame:
        if interval not in INTERVAL_MAP:
            raise ValueError(f"Unsupported interval: {interval}")
        raw = self.client.get_klines(
            symbol=symbol, interval=INTERVAL_MAP[interval], limit=limit
        )
        df = pd.DataFrame(
            raw,
            columns=[
                "open_time", "open", "high", "low", "close", "volume",
                "close_time", "qav", "trades", "tbv", "tqv", "ignore",
            ],
        )
        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
        for c in ["open", "high", "low", "close", "volume"]:
            df[c] = df[c].astype(float)
        return df[["open_time", "open", "high", "low", "close", "volume"]]

    def get_quote_balance(self, asset: str = "USDT") -> float:
        info = self.client.get_account()
        for b in info["balances"]:
            if b["asset"] == asset:
                return float(b["free"]) + float(b["locked"])
        return 0.0

    def get_base_balance(self, symbol: str) -> float:
        # naive base extraction: BTCUSDT -> BTC. Works for USDT/BUSD/USDC quote pairs.
        for quote in ("USDT", "BUSD", "USDC", "FDUSD"):
            if symbol.endswith(quote):
                base = symbol[: -len(quote)]
                break
        else:
            base = symbol[:-3]
        info = self.client.get_account()
        for b in info["balances"]:
            if b["asset"] == base:
                return float(b["free"]) + float(b["locked"])
        return 0.0

    def get_price(self, symbol: str) -> float:
        return float(self.client.get_symbol_ticker(symbol=symbol)["price"])

    def market_order(self, order: Order) -> Fill:
        qty = self._round_qty(order.symbol, order.quantity)
        if qty <= 0:
            raise ValueError(f"Quantity rounds to zero for {order.symbol}: {order.quantity}")
        resp = self.client.create_order(
            symbol=order.symbol,
            side=order.side.value,
            type="MARKET",
            quantity=qty,
            newClientOrderId=order.client_order_id,
        )
        fills = resp.get("fills", []) or []
        if fills:
            total_q = sum(float(f["qty"]) for f in fills)
            avg_p = sum(float(f["qty"]) * float(f["price"]) for f in fills) / total_q
        else:
            total_q = float(resp.get("executedQty", qty))
            avg_p = self.get_price(order.symbol)
        return Fill(
            order_id=str(resp["orderId"]),
            client_order_id=resp.get("clientOrderId", order.client_order_id),
            symbol=order.symbol,
            side=order.side,
            quantity=total_q,
            price=avg_p,
            timestamp=datetime.now(tz=timezone.utc),
        )

    def _round_qty(self, symbol: str, qty: float) -> float:
        info = self.client.get_symbol_info(symbol)
        if not info:
            return qty
        for f in info.get("filters", []):
            if f.get("filterType") == "LOT_SIZE":
                step = float(f["stepSize"])
                if step > 0:
                    rounded = (qty // step) * step
                    return float(f"{rounded:.8f}")
        return qty
