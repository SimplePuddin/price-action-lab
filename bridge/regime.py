"""Deterministic, causal H4/H1/M15 regime measurements. All times UTC seconds."""
from dataclasses import dataclass
import math
from statistics import median

import overextension as oe
import strategy

ER_PERIOD = 20
ATR_HISTORY = 60
TREND_MIN = .35
RANGE_MAX = .25
MIN_CROSSES = 2
VOL_SHOCK = 2.
SPREAD_SHOCK_PCT = 12.
REGIMES = ('TREND_UP', 'TREND_DOWN', 'RANGE', 'CHAOS', None)
Frames = tuple[list, list, list, tuple]


@dataclass(frozen=True)
class RegimeSnapshot:
    regime: str | None
    efficiency_h1: float | None
    atr_ratio_m15: float | None
    trend_dir: int
    reasons: tuple[str, ...]


def check_frames(frames: Frames, t: int) -> None:
    """Fail closed on an unordered series or even one unclosed observation."""
    h4, h1, m15, m5 = frames
    if m5 is not None and m5[0] + 300 != t:
        raise ValueError('M5 karar anında kapanmalı.')
    for rows, span in ((h4, 14400), (h1, 3600), (m15, 900)):
        if rows and (rows[-1][0] + span > t or
                     any(a[0] + span > b[0] for a, b in zip(rows, rows[1:]))):
            raise ValueError('Açık, sırasız veya örtüşen mum.')


def efficiency_ratio(bars: list, period: int = ER_PERIOD) -> float | None:
    if period <= 0:
        raise ValueError('ER dönemi pozitif olmalı.')
    if len(bars) <= period:
        return None
    prices = [b[4] for b in bars[-period-1:]]
    path = math.fsum(abs(a-b) for a, b in zip(prices, prices[1:]))
    return abs(prices[-1]-prices[0])/path if path else 0.


def atr_ratio(bars: list, period: int = ATR_HISTORY) -> float | None:
    """ATR14 / median of *previous* ATR14s. Need 60 + 14 + 1 rows."""
    if period <= 0:
        raise ValueError('ATR dönemi pozitif olmalı.')
    if len(bars) < period + 15:
        return None
    rows = bars[-period-15:]
    current = oe.atr14(rows)
    ranges = [max(b[2],a[4])-min(b[3],a[4]) for a,b in zip(rows,rows[1:])]
    past = [math.fsum(ranges[i:i+14])/14 or None for i in range(period)]
    if current is None or None in past:
        return None
    return current / median(past)


def _crossings(rows):
    mid = (max(b[2] for b in rows) + min(b[3] for b in rows)) / 2
    sides = [b[4] > mid for b in rows if b[4] != mid]
    return sum(a != b for a, b in zip(sides, sides[1:]))


def classify_regime(frames: Frames, bid: float, ask: float, t: int, *,
                    near_news: bool = False, apply_chaos: bool = True) -> RegimeSnapshot:
    check_frames(frames, t)
    if not 0 < bid <= ask or not math.isfinite(ask):
        raise ValueError('Geçersiz kotasyon.')
    h4, h1, m15, _ = frames
    er = efficiency_ratio(h1)
    ratio = atr_ratio(m15)
    atr = oe.atr14(m15)
    reasons = []
    if ratio is not None and ratio >= VOL_SHOCK:
        reasons.append('ATR_SHOCK')
    if atr and (ask-bid)*100/atr >= SPREAD_SHOCK_PCT - 1e-10:
        reasons.append('SPREAD_SHOCK')
    if near_news:
        reasons.append('NEWS')
    d = 0
    if min(len(h4), len(h1)) >= 6:
        s = strategy.structure(h4[-6:])
        d = s if s == strategy.structure(h1[-6:]) else 0
    if reasons and apply_chaos:
        return RegimeSnapshot('CHAOS', er, ratio, d, tuple(reasons))
    label = None
    if (er is None or ratio is None or len(h4) < 6 or m15[-1][0]+900 != t
            or t-h4[-1][0] >= 3*14400 or t-h1[-1][0] >= 3*3600):
        reasons.append('WARMUP_OR_STALE')
    else:
        closes = [b[4] for b in h1[-oe.HISTORY:]]
        slope = oe.ema20(closes) - oe.ema20(closes[:-1])
        if d and er >= TREND_MIN and d*slope > 0:
            label = 'TREND_UP' if d == 1 else 'TREND_DOWN'
            reasons.append('STRUCTURE_ER_EMA')
        elif er <= RANGE_MAX and _crossings(h1[-ER_PERIOD:]) >= MIN_CROSSES:
            label = 'RANGE'
            reasons.append('LOW_ER_CROSSES')
        else:
            reasons.append('TRANSITION')
    return RegimeSnapshot(label, er, ratio, d, tuple(reasons))
