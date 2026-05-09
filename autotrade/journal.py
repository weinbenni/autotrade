import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .types import Fill

SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    client_order_id TEXT UNIQUE,
    order_id TEXT,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    quantity REAL NOT NULL,
    price REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    kind TEXT NOT NULL,
    payload TEXT
);
"""


class Journal:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def record_fill(self, fill: Fill) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO fills "
            "(ts, client_order_id, order_id, symbol, side, quantity, price) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                fill.timestamp.isoformat(),
                fill.client_order_id,
                fill.order_id,
                fill.symbol,
                fill.side.value,
                fill.quantity,
                fill.price,
            ),
        )
        self.conn.commit()

    def record_event(self, kind: str, payload: dict) -> None:
        self.conn.execute(
            "INSERT INTO events (ts, kind, payload) VALUES (?,?,?)",
            (datetime.now(tz=timezone.utc).isoformat(), kind, json.dumps(payload)),
        )
        self.conn.commit()

    def open_position(self, symbol: Optional[str] = None) -> Optional[dict]:
        """Reconstruct net long position from fills. Single-symbol bot only.

        Returns dict {quantity, entry_price, entry_time} or None.
        """
        q = "SELECT side, quantity, price, ts FROM fills"
        args: tuple = ()
        if symbol is not None:
            q += " WHERE symbol = ?"
            args = (symbol,)
        q += " ORDER BY id"
        rows = self.conn.execute(q, args).fetchall()
        qty = 0.0
        cost = 0.0
        entry_ts: Optional[str] = None
        for side, fq, fp, ts in rows:
            if side == "BUY":
                if qty == 0.0:
                    entry_ts = ts
                cost += fq * fp
                qty += fq
            else:  # SELL
                # proportional cost reduction
                if qty > 0:
                    cost -= (fq / qty) * cost
                qty -= fq
                if qty <= 1e-12:
                    qty = 0.0
                    cost = 0.0
                    entry_ts = None
        if qty <= 0:
            return None
        return {"quantity": qty, "entry_price": cost / qty, "entry_time": entry_ts}
