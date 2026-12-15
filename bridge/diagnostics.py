"""Scheduled events, descriptive tags and independent paired OHLC counterfactuals."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import TYPE_CHECKING
from bisect import bisect_left, bisect_right

import paper
from regime import RegimeSnapshot

if TYPE_CHECKING:
    from walkforward import MarketData

HIGH_PENALTY = 10.
HIGH_COST = .20
LATE_TR = 18
REVERSAL_BARS = 6
OPEN_SECONDS = 3600
TAGS = ('COUNTERTREND_LOSS', 'OVEREXTENDED_ENTRY', 'REGIME_MISMATCH',
        'HIGH_COST_DRAG', 'LATE_SESSION_DECAY', 'NEWS_SHOCK',
        'PREMATURE_STOP_REVERSAL', 'NORMAL_EDGE_VARIANCE')
POLICIES = ('BASELINE_2R', 'BE_1R', 'BE_1_5R', 'PARTIAL_1R_50_BE', 'EXTENDED_TIME_4H')
ORDERS = ('adverse_first', 'favorable_first')
EPS = 1e-10


@dataclass(frozen=True, order=True)
class Event:
    t: int
    label: str


@dataclass(frozen=True)
class NewsMatch:
    near_news: bool = False
    news_label: str = ''


def load_events(path: Path) -> tuple[Event, ...]:
    """Two columns mean a preselected list. When supplied, impact must be high."""
    events = set()
    with Path(path).open('r', encoding='utf-8-sig', newline='') as stream:
        rows = csv.DictReader(stream)
        if not {'utc', 'event'} <= set(rows.fieldnames or ()):
            raise ValueError('Takvim utc,event ve isteğe bağlı impact içermeli.')
        for row in rows:
            if 'impact' in row and (row['impact'] or '').strip().lower() not in (
                    'high', 'yüksek', 'yuksek'):
                continue
            stamp = datetime.fromisoformat((row['utc'] or '').strip().replace('Z', '+00:00'))
            label = (row['event'] or '').strip()
            if stamp.utcoffset() != timedelta(0) or not label or stamp.microsecond:
                raise ValueError('Takvimde tam UTC saniyesi ve olay adı gerekli.')
            events.add(Event(int(stamp.timestamp()), label))
    return tuple(sorted(events))


def news_at(t: int, events: tuple[Event, ...], *, radius_sec: int = 1800) -> NewsMatch:
    """Only scheduled times known in advance are admissible. Events are sorted."""
    if radius_sec < 0:
        raise ValueError('Negatif haber penceresi.')
    lo = bisect_left(events, t-radius_sec, key=lambda e: e.t)
    hi = bisect_right(events, t+radius_sec, key=lambda e: e.t)
    return NewsMatch(hi > lo, ' | '.join(e.label for e in events[lo:hi]))


def _sunday(year, month, occurrence, hour):
    start = datetime(year, month, 1, hour, tzinfo=timezone.utc)
    if occurrence == -1:
        last = start.replace(month=month+1) - timedelta(days=1)
        return last - timedelta(days=(last.weekday()+1) % 7)
    return start + timedelta(days=(6-start.weekday()) % 7 + 7*(occurrence-1))


def utc_offsets(t: int) -> tuple[int, int]:
    """Modern rules, London at 01 UTC, US at 02 local (07/06 UTC). No OS data."""
    at = datetime.fromtimestamp(t, timezone.utc)
    y = at.year
    uk = _sunday(y, 3, -1, 1) <= at < _sunday(y, 10, -1, 1)
    us = _sunday(y, 3, 2, 7) <= at < _sunday(y, 11, 1, 6)
    return int(uk), -5 + int(us)


def session_at(t: int) -> str:
    if datetime.fromtimestamp(t, timezone.utc).weekday() >= 5:
        return 'WEEKEND'
    uk, us = utc_offsets(t)
    if 0 <= (t+3600*uk) % 86400 - 8*3600 < OPEN_SECONDS:
        return 'LONDON_OPEN'
    if 0 <= (t+3600*us) % 86400 - (9*3600+1800) < OPEN_SECONDS:
        return 'NY_OPEN'
    return 'OTHER'


def cost_ratio(trade):
    return sum(trade[k] for k in ('spread_cost', 'slippage', 'commission')) / trade['risk']


def classify_trade_errors(trade: dict, telemetry: dict, regime: RegimeSnapshot,
                          entry_news: NewsMatch, exit_news: NewsMatch, *,
                          post_stop_bars: tuple = ()) -> tuple[str, ...]:
    """Post-close descriptors only. post_stop_bars contain bid OHLC + executable spread."""
    loss = trade['net'] < 0
    k, d = trade['k'], trade['d']
    tags = []
    if loss and (k == 3 or telemetry.get('countertrend') or d*regime.trend_dir < 0):
        tags.append('COUNTERTREND_LOSS')
    if telemetry.get('hard_veto') or (telemetry.get('penalty') or 0) >= HIGH_PENALTY:
        tags.append('OVEREXTENDED_ENTRY')
    if (regime.regime == 'CHAOS' or entry_news.near_news or
            (k in (1, 2, 5) and regime.regime == 'RANGE') or
            (k == 4 and regime.regime in ('TREND_UP', 'TREND_DOWN'))):
        tags.append('REGIME_MISMATCH')
    if cost_ratio(trade) >= HIGH_COST:
        tags.append('HIGH_COST_DRAG')
    if (loss and trade['reason'] == 'Süre sonu' and
            (trade['ms']//1000 + paper.TR_OFFSET_SECONDS) % 86400 >= LATE_TR*3600):
        tags.append('LATE_SESSION_DECAY')
    if trade['reason'] == 'Stop':
        if exit_news.near_news:
            tags.append('NEWS_SHOCK')
        # A complete subsequent M5 only. Stop-bar highs/lows do not count.
        first = (trade['end']//300000 + 1)*300
        for j, bar in enumerate(post_stop_bars[:REVERSAL_BARS]):
            if bar[0] != first+j*300:
                break
            best = bar[2] if d == 1 else bar[3]+bar[5]
            if d*(best-trade['tp']) >= 0:
                tags.append('PREMATURE_STOP_REVERSAL')
                break
    if loss and not tags:
        tags.append('NORMAL_EDGE_VARIANCE')
    return tuple(tags)


@dataclass(frozen=True)
class Entry:
    trade_id: int
    index: int
    position: dict
    cfg: dict


@dataclass(frozen=True)
class ExitResult:
    trade_id: int
    order: str
    policy: str
    size_model: str
    r: float | None
    net_usd: float | None
    reason: str
    end_ms: int | None
    gap: bool
    armed: bool
    partial_oz: float
    hit_trigger: bool


def vertices(bar, d, favorable=False):
    """Yield (ms, executable mark, is_open) in the two explicit synthetic orders."""
    t, o, high, low, close, spread = bar
    a, b = (low, high) if d == 1 else (high, low)
    if favorable:
        a, b = b, a
    for delta, bid in ((0, o), (100000, a), (200000, b), (299999, close)):
        yield t*1000+delta, (bid if d == 1 else bid+spread), delta == 0


def quote(mark, d, spread):
    return (mark, mark+spread) if d == 1 else (mark-spread, mark)


def deadline(ms, hours):
    cap = (paper.tr_day(ms)*86400 + paper.SESSION_END_TR_SECONDS
           - paper.TR_OFFSET_SECONDS)*1000
    return min(ms+hours*3600000, cap)


def simulate_exit(entry: Entry, data: MarketData, policy: str, order: str,
                  size_model: str = 'full') -> ExitResult:
    """Barrier order on continuous segments, first actual quote on opening jumps.

    Each virtual leg pays exactly its proportional fees. Both legs use the same
    original risk denominator. A 1 oz whole-unit position cannot be split.
    """
    partial = policy == 'PARTIAL_1R_50_BE'
    if policy not in POLICIES or order not in ORDERS or size_model not in (
            ('half', 'whole') if partial else ('full',)):
        raise ValueError('Geçersiz çıkış modeli.')
    p, cfg = entry.position, entry.cfg
    d, oz = p['d'], p['oz']
    be = paper.break_even_mark(p, cfg)
    unit = p['risk']/oz
    trigger = {'BE_1R': 1., 'BE_1_5R': 1.5, 'PARTIAL_1R_50_BE': 1.}.get(policy)
    limit = deadline(p['ms'], 4 if policy == 'EXTENDED_TIME_4H' else 2)
    hit = armed = gap = False
    cut = cash = 0.
    prev = p['ms']//1000
    if data.bars[entry.index][0] != prev:
        raise ValueError('Giriş ile M5 zamanı farklı.')
    for i in range(entry.index, len(data.bars)):
        bar = data.bars[i]
        spread = bar[5]
        gap |= bar[0]-prev > 300
        prev = bar[0]
        for ms, mark, opening in vertices(bar, d, order == ORDERS[1]):
            if ms <= p['ms']:
                continue
            reason = None
            fill = mark
            # Armed BE is the first adverse barrier encountered, before SL.
            if armed and d*(mark-be) <= EPS:
                reason = 'BE'
                if not opening:
                    fill = be
            elif d*(mark-p['sl']) <= 0:
                reason = 'Stop'
                if not opening:
                    fill = p['sl']
            else:
                at_tp = d*(mark-p['tp']) >= 0
                if at_tp and not opening:
                    fill = p['tp']
                # Favourable segment passes the threshold before it reaches TP.
                if trigger is not None and not hit and d*(fill-be)/unit >= trigger-EPS:
                    hit = True
                    if partial:
                        cut = oz/2 if size_model == 'half' else oz//2
                        leg_mark = fill if opening else be+d*trigger*unit
                        cash = cut*d*(leg_mark-be)
                    armed = not partial or cut > 0
                if at_tp:
                    reason = 'Hedef'
            if reason is None and ms >= limit:
                reason = 'Süre sonu'
            if reason is not None:
                if cut:
                    total = cash + (oz-cut)*d*(fill-be)
                    net, r = round(total, 6), round(total/p['risk'], 6)
                else:
                    result = paper.settle(p, cfg, *quote(fill, d, spread))
                    net, r = result['net'], result['r']
                return ExitResult(entry.trade_id, order, policy, size_model, r or 0.,
                                  net or 0., reason, ms, gap, armed, cut, hit)
    return ExitResult(entry.trade_id, order, policy, size_model, None, None,
                      'INCOMPLETE', None, gap, armed, cut, hit)


def compare_exits(entries: list[Entry], data: MarketData) -> list[ExitResult]:
    return [simulate_exit(e, data, policy, order, size)
            for order in ORDERS for policy in POLICIES
            for size in (('half', 'whole') if policy == 'PARTIAL_1R_50_BE' else ('full',))
            for e in entries]
