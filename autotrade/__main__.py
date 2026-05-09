import argparse
import logging
import os
import sys

from .backtest import run_backtest
from .config import Config
from .exchange import BinanceExchange
from .executor import Executor
from .journal import Journal
from .risk import RiskManager
from .runner import Runner
from .strategy import MaRsiStrategy


def _load_cfg(path: str) -> Config:
    return Config.load(path)


def _make_strategy(cfg: Config) -> MaRsiStrategy:
    return MaRsiStrategy(**(cfg.strategy or {}))


def _make_exchange() -> BinanceExchange:
    key = os.environ.get("BINANCE_API_KEY")
    secret = os.environ.get("BINANCE_API_SECRET")
    if not key or not secret:
        sys.exit(
            "BINANCE_API_KEY / BINANCE_API_SECRET must be set. "
            "Get testnet keys at https://testnet.binance.vision/"
        )
    return BinanceExchange(key, secret, testnet=True)


def cmd_run(args: argparse.Namespace) -> None:
    cfg = _load_cfg(args.config)
    exchange = _make_exchange()
    strategy = _make_strategy(cfg)
    journal = Journal(cfg.journal_path)
    risk = RiskManager(cfg.risk)
    executor = Executor(exchange, journal, mode=cfg.mode)
    Runner(cfg, exchange, strategy, executor, risk, journal).run_forever()


def cmd_backtest(args: argparse.Namespace) -> None:
    cfg = _load_cfg(args.config)
    exchange = _make_exchange()
    bars = exchange.fetch_klines(cfg.symbol, cfg.interval, limit=args.limit)
    strategy = _make_strategy(cfg)
    res = run_backtest(bars, strategy, starting_equity=args.equity, risk=cfg.risk)
    print(
        f"Bars: {len(bars)}  Trades: {len(res.trades)}  "
        f"Final equity: {res.final_equity:.2f}  Return: {res.return_pct:.2f}%"
    )
    if args.trades and len(res.trades):
        print(res.trades.to_string(index=False))


def main(argv=None) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    p = argparse.ArgumentParser(prog="autotrade", description="Automated trading bot.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("run", help="Run the live loop against Binance testnet.")
    pr.add_argument("--config", default="config.yaml")
    pr.set_defaults(func=cmd_run)

    pb = sub.add_parser("backtest", help="Backtest the strategy on recent klines.")
    pb.add_argument("--config", default="config.yaml")
    pb.add_argument("--limit", type=int, default=1000)
    pb.add_argument("--equity", type=float, default=10_000.0)
    pb.add_argument("--trades", action="store_true", help="Print trade log.")
    pb.set_defaults(func=cmd_backtest)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
