import numpy as np
import pandas as pd


def sma(series: pd.Series, period: int) -> pd.Series:
    return series.rolling(period).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    out = pd.Series(np.nan, index=series.index)
    both_zero = (avg_gain == 0) & (avg_loss == 0)
    only_gain = (avg_loss == 0) & (avg_gain > 0)
    normal = ~(both_zero | only_gain)
    out[both_zero] = 50.0
    out[only_gain] = 100.0
    rs = avg_gain[normal] / avg_loss[normal]
    out[normal] = 100 - (100 / (1 + rs))
    out.iloc[: period] = np.nan  # warmup
    return out
