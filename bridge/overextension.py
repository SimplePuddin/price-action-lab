"""Direction-aware measurements on closed (UTC time, open, high, low, close) bars."""
import math
import statistics

HISTORY = 128
Z_WINDOW = 100

# Research assumptions fixed before the archive run: soft start, veto, max deduction.
RULES = {
    'm15_atr_dist': (1.5, 3.0, 10),
    'h1_atr_dist': (1.5, 3.0, 10),
    'm15_z': (1.5, 3.0, 8),
    'h1_z': (1.5, 3.0, 8),
    'm15_climax': (1.5, 2.5, 6),
    'h1_climax': (1.5, 2.5, 6),
    'spread_atr_pct': (5.0, 12.0, 8),
}


def atr14(bars):
    """Simple average of 14 true ranges, each with an observed prior close."""
    if len(bars) < 15:
        return None
    tr = [max(b[2], prev[4]) - min(b[3], prev[4])
          for prev, b in zip(bars[-15:-1], bars[-14:])]
    atr = statistics.fmean(tr)
    return atr if math.isfinite(atr) and atr > 0 else None


def ema20(closes):
    if len(closes) < 20:
        return None
    ema = statistics.fmean(closes[:20])
    for close in closes[20:]:
        ema += (close - ema) * (2 / 21)
    return ema


def return_z(closes, lag, window=Z_WINDOW):
    """Compare the newest lagged return with the preceding 100 (ddof=0)."""
    if len(closes) < window + lag + 1:
        return None
    values = closes[-(window + lag + 1):]
    if not all(c > 0 and math.isfinite(c) for c in values):
        return None
    returns = [math.log(b) - math.log(a) for a, b in zip(values, values[lag:])]
    past = returns[:-1]
    sigma = statistics.pstdev(past)
    if sigma < 1e-12:
        return None
    return (returns[-1] - statistics.fmean(past)) / sigma


def _measure(bars, lag, d):
    bars = bars[-HISTORY:]
    closes = [b[4] for b in bars]
    atr = atr14(bars)
    ema = ema20(closes)
    z = return_z(closes, lag)
    distance = None if atr is None or ema is None else (closes[-1] - ema) * d / atr
    climax = None
    if atr is not None:
        _, o, h, low, c = bars[-1][:5]
        climax = (h - low) / atr if (c - o) * d > 0 else 0.0
    return atr, distance, None if z is None else z * d, climax


def penalties(values):
    """Null metrics carry neither a veto nor a deduction. Negative distances are benign."""
    penalty, reasons = 0.0, []
    for name, (start, veto, weight) in RULES.items():
        value = values.get(name)
        if value is None:
            continue
        if value >= veto:
            reasons.append(name)
        penalty += weight * min(1.0, max(0.0, (value - start) / (veto - start)))
    return round(penalty, 6), reasons


def measure(m15, h1, d, bid, ask):
    if d not in (-1, 1) or not (0 < bid <= ask and math.isfinite(ask)):
        raise ValueError('Geçersiz yön veya kotasyon.')
    atr, dist15, z15, climax15 = _measure(m15, 4, d)
    _, dist1, z1, climax1 = _measure(h1, 3, d)
    values = dict(m15_atr_dist=dist15, h1_atr_dist=dist1,
                  m15_z=z15, h1_z=z1, m15_climax=climax15, h1_climax=climax1,
                  spread_atr_pct=None if atr is None else (ask - bid) / atr * 100)
    penalty, reasons = penalties(values)
    return dict(**values, penalty=penalty, hard_veto=bool(reasons), veto_reasons=reasons)
