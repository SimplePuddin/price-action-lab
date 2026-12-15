"""Uncoupled virtual candidates. No database connection and no terminal adapter."""
from dataclasses import dataclass
import math

import paper
import strategy
import overextension as oe
from diagnostics import session_at
from regime import Frames, RegimeSnapshot, atr_ratio, check_frames

CHANNEL = 20
WICK_BUFFER = .15
COMPRESSED = .85
MIN_BODY = .60
TARGETS = {4: 1.5, 5: 2.}
NAMES = ('V8_TAM', 'V8_K12', 'ELMA_TREND', 'LIMON_KIRILIM')
AIMS = ('K1+K2+K3', 'K1+K2', 'TREND_UP/DOWN', 'LONDON/NY')
EPS = 1e-9


@dataclass(frozen=True)
class Signal:
    name: str
    t: int
    hit: dict


@dataclass(frozen=True)
class Candidate:
    name: str

    def __post_init__(self):
        if self.name not in NAMES:
            raise ValueError('Bilinmeyen aday.')

    def evaluate(self, frames: Frames, regime: RegimeSnapshot,
                 bid: float, ask: float, t: int) -> Signal | None:
        check_frames(frames, t)
        h4, h1, m15, m5 = frames
        if (not m5 or not m15 or m15[-1][0]+900 != t or t % 900 or
                not strategy.window(t) or not 0 < bid < ask or not math.isfinite(ask)):
            return None
        if regime.regime == 'CHAOS' and self.name != 'V8_K12':
            return None
        if self.name in NAMES[:3]:
            hit = strategy.evaluate_frames(h4, h1, m15, m5)
            if not hit or (self.name != 'V8_TAM' and hit['k'] == 3):
                return None
            if self.name == 'ELMA_TREND':
                required = 'TREND_UP' if hit['d'] == 1 else 'TREND_DOWN'
                if regime.regime != required or regime.trend_dir != hit['d']:
                    return None
            return Signal(self.name, t, hit)

        if len(m15) <= CHANNEL:
            return None
        prior = m15[-CHANNEL-1:-1]
        hi = max(r[2] for r in prior)
        lo = min(r[3] for r in prior)
        _, o, h, low, c = m15[-1][:5]
        atr = oe.atr14(m15)
        if not atr or hi <= lo or h <= low:
            return None
        if session_at(t) not in ('LONDON_OPEN', 'NY_OPEN'):
            return None
        # Both the compression numerator and its entire reference sample
        # precede the trigger. Only risk scaling may use the completed trigger.
        ratio = atr_ratio(m15[:-1])
        if ratio is None or ratio >= COMPRESSED or abs(c-o) < MIN_BODY*(h-low):
            return None
        if o <= hi < c:
            d, edge = 1, hi
        elif c < lo <= o:
            d, edge = -1, lo
        else:
            return None
        k = 5
        return Signal(self.name, t, dict(d=d, k=k, amp=atr, edge=edge, close=c,
                                         pivot=low if d == 1 else h))


def get_candidates() -> tuple[Candidate, ...]:
    return tuple(Candidate(name) for name in NAMES)


def custom_levels(hit, bid, ask):
    """Same executable-side price grid, spread, drift and distance limits as V8."""
    d, atr = hit['d'], hit['amp']
    spread = ask-bid
    if not 0 < spread <= min(.50, .10*atr)+EPS:
        return None, 'Makas uygun değil'
    if abs(bid-hit['close']) > .15*atr or d*(bid-hit['edge']) <= 0:
        return None, 'Fiyat yapıdan uzaklaştı'
    ref = ask if d == 1 else bid
    raw_sl = hit['pivot']-d*WICK_BUFFER*atr+(spread if d < 0 else 0)
    stop = (math.floor(raw_sl*100+EPS) if d == 1 else math.ceil(raw_sl*100-EPS))/100
    dist = d*(ref-stop)
    if (stop <= 0 or dist < .50*atr-EPS or dist > 2.50*atr+EPS
            or dist < 5*spread-EPS):
        return None, 'Stop mesafesi uygun değil'
    raw_tp = 100*(ref + d*TARGETS[hit['k']]*dist)
    target = (math.ceil(raw_tp-EPS) if d == 1 else math.floor(raw_tp+EPS))/100
    if target <= 0:
        return None, 'Hedef geçersiz'
    return (ref, stop, target), ''


def open_position(state: dict, signal: Signal, ms: int, bid: float, ask: float) -> str:
    """Keep V8 on the original enter function. Custom candidates use their own levels."""
    hit, t = signal.hit, signal.t
    k, d = hit['k'], hit['d']
    if signal.name not in NAMES or (k==4) or (k==5)!=(signal.name=="LIMON_KIRILIM"):
        return "İzinsiz strateji"
    if k in (1, 2, 3):
        return paper.enter(state, t, hit, ms, bid, ask)
    day = paper.tr_day(ms)
    if day != state['day']:
        state.update(day=day, day_base=state['balance'])
    if state['pos'] or not state['run'] or ms < max(state['started'], state['cool']):
        return 'Pozisyon veya kayıp sonrası bekleme'
    levels, why = custom_levels(hit, bid, ask)
    if not levels:
        return why
    ref, stop, target = levels
    cfg = state['cfg']
    entry = ref+d*cfg['slip']
    if min(entry, target) <= 0 or (target-entry)*d <= 0:
        return 'Kayma hedefi aşıyor'
    state['history'].setdefault(str(k), [])
    learn = paper.model(state, k)
    budget = min(.0025*state['balance']*learn['factor'],
                 state['balance']-.995*state['day_base'])
    if budget <= 0:
        return 'Günlük sanal zarar bütçesi doldu'
    unit = abs(entry-stop)+cfg['slip']+cfg['fee']/100
    oz = math.floor(min(budget/unit, 10*state['balance']/entry)+1e-10)
    if oz < 1:
        return 'Bütçe 0,01 lot için yetersiz'
    state['pos'] = dict(t=t, ms=ms, d=d, k=k, entry=entry, sl=stop, tp=target, oz=oz,
                        risk=oz*unit, spread=ask-bid, deadline=paper.session_deadline(ms),
                        learn=learn['factor'], samples=learn['n'], gap=False,
                        edge=hit['edge'], amp=hit['amp'])
    return 'Sanal işlem açık'
