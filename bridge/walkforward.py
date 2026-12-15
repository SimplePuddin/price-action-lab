"""Read-only history, sequential wallets, fixed chronological tests and resampling."""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from contextlib import closing
import csv
from dataclasses import dataclass, field
from datetime import datetime, timezone
import gzip
import math
from pathlib import Path
import random
import sqlite3

import candidates as ca
from candidates import Candidate
import diagnostics as diag
from diagnostics import Entry, Event, NewsMatch
import overextension as oe
import paper
import regime as rg
import strategy
import telemetry

FALLBACK = .20
M5_HISTORY = 1600
MIN_N = 30
WARNING = 'YETERSİZ ÖRNEKLEM (N<30)'
SIZES = {'M5': 300, 'M15': 900, 'H1': 3600, 'H4': 14400}
UPPER = ('H4', 'H1', 'M15')


@dataclass
class MarketData:
    # Last field = spread available as of the bar's OPEN (not its eventual close).
    bars: list[tuple]
    native: dict = field(default_factory=dict)
    source: str = 'memory'
    real_count: int = 0
    used_real: int = 0
    closed_spreads: list = field(default_factory=list)

    def describe(self):
        return dict(source=self.source, symbol='XAUUSD', m5=len(self.bars),
                    first_utc=iso(self.bars[0][0]), last_utc=iso(self.bars[-1][0]),
                    native={f: len(self.native.get(f, ())) for f in UPPER},
                    positive_m5_spreads=self.real_count, applied_real=self.used_real,
                    applied_fallback=len(self.bars)-self.used_real, fallback=FALLBACK,
                    spread_rule='Önceki kapanmış bitişik M5 makası pozitifse kullanılır, yoksa 0,20.',
                    discontinuities=sum(b[0] != a[0]+300 for a, b in zip(self.bars, self.bars[1:])))


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat().replace('+00:00', 'Z')


def _sqlite_rows(path):
    # Only the normalized price table. A view cannot redirect reads to other tables.
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)) as c:
        c.execute('PRAGMA query_only=ON')
        c.execute('PRAGMA trusted_schema=OFF')

        def allow(op, table, column, db, caller):
            if op == sqlite3.SQLITE_SELECT or (
                    op == sqlite3.SQLITE_READ and table == 'bars' and db == 'main' and not caller):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        c.set_authorizer(allow)
        columns = {r[0] for r in c.execute('SELECT * FROM bars LIMIT 0').description}
        field_name = 'spread' if 'spread' in columns else 'NULL'
        sql = ("SELECT frame,t,o,h,l,c," + field_name + " FROM bars WHERE symbol='XAUUSD' "
               "AND frame IN ('H4','H1','M15','M5') ORDER BY frame,t")
        yield from c.execute(sql)


def _csv_rows(path):
    opener = gzip.open if path.suffix.lower() == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            stamp = datetime.fromisoformat(row['clock'].replace('Z', '+00:00'))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
            yield ('M5', stamp.timestamp(), row['open'], row['high'], row['low'],
                   row['close'], row.get('spread'))


def load_market(path: Path) -> MarketData:
    path = Path(path)
    sql = path.suffix.lower() in ('.db', '.sqlite', '.sqlite3')
    out = MarketData([], {f: [] for f in UPPER}, 'SQLite bars' if sql else 'CSV UTC')
    last, prev_spread = {}, None
    with closing((_sqlite_rows if sql else _csv_rows)(path)) as rows:
        for frame, stamp, o, h, low, c, spread in rows:
            t = int(stamp)
            o, h, low, c = map(float, (o, h, low, c))
            if (t != stamp or t % 300 or t < last.get(frame, t-SIZES[frame])+SIZES[frame]
                    or not math.isfinite(h) or not 0 < low <= min(o, c) <= max(o, c) <= h
                    or not math.isfinite(c)):
                raise ValueError(f'Geçersiz/örtüşen {frame} mumu {t}')
            row = (t, o, h, low, c)
            if frame == 'M5':
                available = prev_spread if last.get(frame) == t-300 else None
                out.bars.append((*row, available or FALLBACK))
                out.used_real += int(available is not None)
                value = float(spread or 0.)
                prev_spread = value if math.isfinite(value) and value > 0 else None
                out.real_count += int(prev_spread is not None)
                out.closed_spreads.append(prev_spread or FALLBACK)
            else:
                out.native[frame].append(row)
            last[frame] = t
    if not out.bars:
        raise ValueError('Doğrulanmış XAUUSD M5 verisi yok.')
    return out


@dataclass(frozen=True)
class Decision:
    frames: rg.Frames
    news: NewsMatch
    detected: rg.RegimeSnapshot
    underlying: rg.RegimeSnapshot
    ready: bool


class FrameStream:
    """Incremental closed prefix. Never substitute synthetic bars for a partial native set."""
    def __init__(self, data):
        self.data = data
        self.built = {f: [] for f in UPPER}
        self.count = {f: 0 for f in UPPER}

    def step(self, i, events):
        bars = self.data.bars
        if i == 0:
            return None
        # Complete higher intervals can only end at a multiple of 900 s.
        # Form the previous group using its actual end even if a break follows it.
        t = bars[i-1][0]+300
        if t % 900:
            return None
        self._aggregate(i, t)
        if not strategy.window(t):
            return None
        # Count even decisions with no contiguous next quote. Their regime
        # depends only on the completed M5. They can never start a trade.
        bid = bars[i-1][4]
        spread = self.data.closed_spreads[i-1] if self.data.closed_spreads else FALLBACK
        for f in UPPER:
            native = self.data.native.get(f, ())
            while self.count[f] < len(native) and native[self.count[f]][0]+SIZES[f] <= t:
                self.count[f] += 1
        is_native = any(self.count.values())
        series = []
        for f in UPPER:
            length = 6 if f == 'H4' else oe.HISTORY
            if is_native:
                n = self.count[f]
                series.append(self.data.native.get(f, [])[max(0, n-length):n])
            else:
                # Match the original M5-only telemetry reader exactly. A gap
                # can leave fewer than 128 complete H1s in the last 1600 M5s.
                # Earlier closes must not alter the EMA seed in that case.
                first = bars[max(0, i-M5_HISTORY)][0]
                recent = self.built[f][-length:]
                begin = 0
                while begin < len(recent) and recent[begin][0] < first:
                    begin += 1
                series.append(recent[begin:] if begin else recent)
        h4, h1, m15 = series
        frames = h4, h1, m15, bars[i-1][:5]
        ready = (len(h4) >= 6 and len(h1) >= 6 and len(m15) >= 10
                 and all(b[0] == t-(10-j)*900 for j, b in enumerate(m15[-10:]))
                 and all(t-rows[-1][0] < size*(3 if is_native else 2)
                         for rows, size in ((h4, 14400), (h1, 3600))))
        event = diag.news_at(t, events)
        detected = rg.classify_regime(frames, bid, bid+spread, t, near_news=event.near_news)
        base = (rg.classify_regime(frames, bid, bid+spread, t, near_news=event.near_news,
                                   apply_chaos=False) if detected.regime == 'CHAOS' else detected)
        return Decision(frames, event, detected, base, ready)

    def _aggregate(self, i, end):
        for f in UPPER:
            size = SIZES[f]
            n = size//300
            if end % size or i < n or self.data.bars[i-n][0] != end-size:
                continue
            group = self.data.bars[i-n:i]
            self.built[f].append((end-size, group[0][1], max(b[2] for b in group),
                                  min(b[3] for b in group), group[-1][4]))
            if len(self.built[f]) > oe.HISTORY:
                del self.built[f][0]


@dataclass
class Trade:
    ledger: dict
    metrics: dict
    regime: rg.RegimeSnapshot
    news: NewsMatch
    entry: Entry
    exit_index: int


@dataclass
class Run:
    candidate: Candidate
    lock: bool
    state: dict = field(default_factory=lambda: paper.initial(paper.DEFAULT.copy()))
    trades: list[Trade] = field(default_factory=list)
    rejected: Counter = field(default_factory=Counter)
    current: tuple | None = None

    def __post_init__(self):
        self.state['run'] = True
        if self.candidate.name == 'V8_K12':
            self.lock = False

    def advance(self, i, bar, decision, gap):
        s = self.state
        t, bid, _, _, _, spread = bar
        ask = bid+spread
        if s['pos'] is not None:
            if gap:
                s['pos']['gap'] = True
        elif decision and decision.ready:
            regime = decision.detected if self.lock else decision.underlying
            signal = self.candidate.evaluate(decision.frames, regime, bid, ask, t)
            if signal:
                why = ca.open_position(s, signal, t*1000, bid, ask)
                if s['pos'] is None:
                    self.rejected[why] += 1
                    return
                p = s['pos']
                if p['k'] <= 3:
                    obs = telemetry.observe(t, signal.hit, decision.frames, bid, ask)
                else:
                    obs = oe.measure(decision.frames[2], decision.frames[1], p['d'], bid, ask)
                self.current = (obs, decision.detected, decision.news,
                                Entry(s['n']+1, i, p.copy(), s['cfg'].copy()))
        p = s['pos']
        if p is None:
            return
        d = p['d']
        for ms, mark, opening in diag.vertices(bar, d):
            if ms <= p['ms']:
                continue
            if opening:
                q = bid, ask
            else:
                if d*(mark-p['sl']) <= 0:
                    mark = p['sl']
                elif d*(mark-p['tp']) >= 0:
                    mark = p['tp']
                q = diag.quote(mark, d, spread)
            row = paper.exit_tick(s, ms, *q)
            if row:
                self.trades.append(Trade(row, *self.current, i))
                self.current = None
                break


@dataclass
class Experiment:
    runs: list[Run]
    regimes: Counter = field(default_factory=Counter)
    ready_regimes: Counter = field(default_factory=Counter)
    tradable_regimes: Counter = field(default_factory=Counter)
    k12_audit: Counter = field(default_factory=Counter)
    k12_reasons: Counter = field(default_factory=Counter)


def replay(data, runs, events=()):
    experiment = Experiment(runs)
    stream = FrameStream(data)
    for i in range(len(data.bars)+1):
        decision = stream.step(i, events)
        if decision:
            experiment.regimes[decision.detected.regime] += 1
            if decision.ready:
                experiment.ready_regimes[decision.detected.regime] += 1
                if i < len(data.bars) and data.bars[i][0] == data.bars[i-1][0]+300:
                    experiment.tradable_regimes[decision.detected.regime] += 1
                hit = strategy.evaluate_frames(*decision.frames)
                if hit and hit['k'] in (1, 2):
                    r = decision.underlying
                    experiment.k12_audit[r.regime] += 1
                    if r.regime not in ('TREND_UP', 'TREND_DOWN'):
                        reason = ('WARMUP' if r.efficiency_h1 is None or 'WARMUP_OR_STALE' in r.reasons
                                  else 'ER_LT_035' if r.efficiency_h1 < rg.TREND_MIN else 'EMA')
                        experiment.k12_reasons[reason] += 1
        if i == len(data.bars):
            break
        bar = data.bars[i]
        gap = i > 0 and bar[0]-data.bars[i-1][0] > 300
        if gap:
            decision = None
        for run in runs:
            run.advance(i, bar, decision, gap)
    return experiment


def replay_candidate(data: MarketData, candidate: Candidate,
                     events: tuple[Event, ...] = (), *, chaos_lock: bool = True) -> list[Trade]:
    return replay(data, [Run(candidate, chaos_lock)], events).runs[0].trades


@dataclass(frozen=True)
class Window:
    start: int
    end: int
    warmup: bool


def split_windows(data: MarketData, *, scheme: str = 'auto') -> list[Window]:
    """Half-open UTC intervals. Only the first interval is a warm-up."""
    first, end = data.bars[0][0], data.bars[-1][0]+300
    if scheme == 'auto':
        days = (end-first)/86400
        scheme = 'equal' if days < 270 else 'month' if days < 730 else 'quarter'
    if scheme == 'equal':
        # Round edges to real M5 boundaries. Missing days are not compressed.
        count = (end-first)//300
        edges = sorted({first + 300*(count*j//4) for j in range(5)})
    elif scheme in ('month', 'quarter'):
        width = 1 if scheme == 'month' else 3
        stamp = datetime.fromtimestamp(first, timezone.utc)
        m = (stamp.year*12 + stamp.month-1)//width*width
        edges = [first]
        while True:
            m += width
            t = int(datetime(m//12, m%12+1, 1, tzinfo=timezone.utc).timestamp())
            if t >= end:
                break
            edges.append(t)
        edges.append(end)
    else:
        raise ValueError('Bilinmeyen dönem tipi.')
    return [Window(a, b, j == 0) for j, (a, b) in enumerate(zip(edges, edges[1:]))]


def _quantiles(values):
    """Empirical 2.5%, 50%, 97.5%, linearly interpolated."""
    values = sorted(values)
    result = {}
    for name, p in (('p025', .025), ('p50', .5), ('p975', .975)):
        x = p*(len(values)-1)
        i = int(x)
        result[name] = round(values[i]+(x-i)*(values[math.ceil(x)]-values[i]), 6)
    return result


@dataclass(frozen=True)
class MonteCarloResult:
    n: int
    rounds: int
    seed: int
    total_r: dict | None
    max_drawdown_pct: dict | None
    max_drawdown_r: dict | None
    loss_streak: dict | None
    prob_non_positive: float | None
    warning: str


def monte_carlo(returns: list[float], *, rounds: int = 1000, seed: int = 42,
                equity_returns: list[float] | None = None) -> MonteCarloResult:
    """IID paired bootstrap. A sampled pair contains net R and the actual wallet return."""
    n = len(returns)
    if rounds < 1 or (equity_returns is not None and len(equity_returns) != n):
        raise ValueError('Hatalı örnekleme boyutu.')
    if not n:
        return MonteCarloResult(0, 0, seed, None, None, None, None, None, WARNING)
    if equity_returns is None:
        equity_returns = [.0025*r for r in returns]  # standalone unit-risk approximation
    if not all(math.isfinite(x) for x in [*returns, *equity_returns]):
        raise ValueError('Sonlu getiriler gerekli.')
    rng = random.Random(seed)
    totals, drawdowns, r_drawdowns, streaks = [], [], [], []
    for _ in range(rounds):
        peak = balance = 1.
        cum = high = dd = dd_r = 0.
        loss = longest = 0
        sample = []
        for _ in range(n):
            k = rng.randrange(n)
            r = returns[k]
            sample.append(r)
            balance *= 1+equity_returns[k]
            peak = max(peak, balance)
            dd = max(dd, 1-balance/peak)
            cum += r
            high = max(high, cum)
            dd_r = max(dd_r, high-cum)
            loss = loss+1 if r < 0 else 0
            longest = max(longest, loss)
        totals.append(round(math.fsum(sample), 10))
        drawdowns.append(100*dd)
        r_drawdowns.append(dd_r)
        streaks.append(longest)
    return MonteCarloResult(n, rounds, seed, _quantiles(totals), _quantiles(drawdowns),
                            _quantiles(r_drawdowns), _quantiles(streaks),
                            sum(x <= 0 for x in totals)/rounds, WARNING if n < MIN_N else '')


def summarize(rows):
    n = len(rows)
    pos = math.fsum(r['net'] for r in rows if r['net'] > 0)
    neg = -math.fsum(r['net'] for r in rows if r['net'] < 0)
    total = math.fsum(r['r'] for r in rows)
    peak = cash = rows[0]['balance']-rows[0]['net'] if rows else paper.DEFAULT['initial']
    dd = 0.
    for r in rows:
        cash += r['net']
        peak = max(peak, cash)
        dd = max(dd, 1-cash/peak)
    return dict(n=n, wins=sum(r['net'] > 0 for r in rows),
                win_pct=round(100*sum(r['net'] > 0 for r in rows)/n, 6) if n else None,
                mean_r=round(total/n, 6) if n else None, total_r=round(total, 6),
                net_usd=round(pos-neg, 6), pf=round(pos/neg, 6) if neg else None,
                max_drawdown_pct=round(100*dd, 6) if n else None,
                gaps=sum(bool(r['gap']) for r in rows), decision=(
                    WARNING if n < MIN_N else 'ELE' if total <= 0 or pos <= neg
                    else 'YENİ VERİDE SINANMALI'))


@dataclass
class Evaluation:
    name: str
    target: str
    chaos_lock: bool
    full: dict
    oos: dict
    folds: list[dict]
    mc: MonteCarloResult
    pending: bool
    rejections: dict


def evaluate_run(run: Run, windows: list[Window]) -> Evaluation:
    """Carry state causally. Exclude any warm-up entry, book each test result once on close."""
    rows = [tr.ledger for tr in run.trades]
    start = windows[0].end
    groups = [[] for _ in windows]
    boundaries = [w.start for w in windows]
    test = []
    for r in rows:
        j = bisect_right(boundaries, r['end']//1000)-1
        if r['ms'] >= start*1000 and j > 0 and r['end'] < windows[j].end*1000:
            groups[j].append(r)
            test.append(r)
    folds = [dict(start=iso(w.start), end_exclusive=iso(w.end), **summarize(group))
             for w, group in zip(windows[1:], groups[1:])]
    oos = summarize(test)
    oos.update(positive_windows=sum(g['total_r'] > 0 for g in folds), windows=len(folds),
               active_windows=sum(g['n'] > 0 for g in folds))
    oos['positive_window_pct'] = (round(100*oos['positive_windows']/len(folds), 6)
                                  if folds else None)
    mc = monte_carlo([r['r'] for r in test],
                     equity_returns=[r['net']/(r['balance']-r['net']) for r in test])
    name = run.candidate.name
    return Evaluation(name, ca.AIMS[ca.NAMES.index(name)], run.lock, summarize(rows), oos,
                      folds, mc, run.state['pos'] is not None, dict(run.rejected))


def walk_forward(data: MarketData, events: tuple[Event, ...] = (), *,
                 scheme: str = 'auto', chaos_lock: bool = True) -> list[Evaluation]:
    windows = split_windows(data, scheme=scheme)
    runs = [Run(c, chaos_lock) for c in ca.get_candidates()]
    return [evaluate_run(r, windows) for r in replay(data, runs, events).runs]


def research(data: MarketData, events: tuple[Event, ...] = (), *, scheme: str = 'auto'):
    """One pass through the same sequence for all nine independent wallet scenarios."""
    runs = [Run(c, lock) for lock in (True, False) for c in ca.get_candidates()
            if not (lock and c.name == 'V8_K12')]
    experiment = replay(data, runs, events)
    windows = split_windows(data, scheme=scheme)
    return experiment, windows, [evaluate_run(r, windows) for r in runs]
