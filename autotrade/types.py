from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass
class Bar:
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class Signal:
    side: Optional[Side]
    reason: str = ""


@dataclass
class Order:
    symbol: str
    side: Side
    quantity: float
    client_order_id: str
    price: Optional[float] = None  # market order if None


@dataclass
class Fill:
    order_id: str
    client_order_id: str
    symbol: str
    side: Side
    quantity: float
    price: float
    timestamp: datetime


@dataclass
class Position:
    symbol: str
    quantity: float
    entry_price: float
    entry_time: datetime
