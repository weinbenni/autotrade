from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Union

import yaml

from .risk import RiskConfig


@dataclass
class Config:
    symbol: str = "BTCUSDT"
    interval: str = "1h"
    mode: str = "testnet"  # paper | testnet
    poll_seconds: int = 30
    journal_path: str = "data/journal.sqlite"
    strategy: Dict[str, Any] = field(default_factory=dict)
    risk: RiskConfig = field(default_factory=RiskConfig)

    @classmethod
    def load(cls, path: Union[str, Path]) -> "Config":
        data = yaml.safe_load(Path(path).read_text()) or {}
        risk_data = data.pop("risk", {}) or {}
        risk = RiskConfig(**risk_data)
        return cls(**data, risk=risk)
