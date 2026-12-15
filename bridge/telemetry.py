"""Closed-candle observations and the side table. Never extend the ledger payload."""
from dataclasses import dataclass
from itertools import groupby
import json
import math

import overextension as oe
from recorder import FRAMES, Fault
from strategy import score

# The open position reserves n+1. Its ledger row appears only on real paper close.
SCHEMA = """
CREATE TABLE IF NOT EXISTS trade_telemetry(
 trade_id INTEGER PRIMARY KEY,
 raw_score REAL CHECK(raw_score BETWEEN 0 AND 100),
 final_score REAL CHECK(final_score BETWEEN 0 AND 100),
 hard_veto INTEGER CHECK(hard_veto IN (0,1)),
 veto_reasons TEXT,
 penalty REAL CHECK(penalty >= 0),
 m15_atr_dist REAL, h1_atr_dist REAL, m15_z REAL, h1_z REAL,
 m15_climax REAL, h1_climax REAL, spread_atr_pct REAL,
 countertrend INTEGER CHECK(countertrend IN (0,1)),
 mfe_r REAL, mae_r REAL, hit_1r INTEGER CHECK(hit_1r IN (0,1)), be_1r_r REAL,
 be_1r TEXT CHECK(be_1r IN ('idle','armed','virtual_closed')),
 be_closed_ms INTEGER
);
"""
PATH_KEYS = ('mfe_r', 'mae_r', 'hit_1r', 'be_1r_r', 'be_1r', 'be_closed_ms')
ENTRY_KEYS = ('raw_score', 'final_score', 'hard_veto', 'veto_reasons',
              'm15_atr_dist', 'h1_atr_dist', 'm15_z', 'h1_z', 'm15_climax',
              'h1_climax', 'spread_atr_pct', 'countertrend', 'penalty')
COLUMNS = ENTRY_KEYS + PATH_KEYS


@dataclass(frozen=True)
class Policy:
    enforce_veto: bool = False
    allow_k3: bool = True
    min_score: float = 80.0

    def __post_init__(self):
        if (type(self.enforce_veto) is not bool or type(self.allow_k3) is not bool
                or not 0 <= self.min_score <= 100):
            raise Fault('Gözlem filtresi ayarları geçersiz.')

    @classmethod
    def from_env(cls, env):
        def flag(key, default):
            value = env.get(key, default).strip().lower()
            if value not in ('1', '0', 'true', 'false'):
                raise Fault(key + ' 0 veya 1 olmalı.')
            return value in ('1', 'true')
        try:
            threshold = float(env.get('LAB_MIN_SCORE', '80'))
        except ValueError:
            raise Fault('LAB_MIN_SCORE 0–100 arasında olmalı.') from None
        return cls(flag('LAB_ENFORCE_VETO', '0'), flag('LAB_ALLOW_K3', '1'), threshold)

    def reject(self, observation):
        if not self.enforce_veto:
            return False
        return (observation['hard_veto'] or observation['final_score'] < self.min_score
                or (observation['countertrend'] and not self.allow_k3))


def frames_from_m5(rows, t, offset=0):
    """Legacy archive path. Never aggregate incomplete groups or use the current bar."""
    prefix = [r for r in rows if r[0] + 300 <= t]
    if not prefix or prefix[-1][0] != t - 300:
        raise ValueError('Karar M5 kapanışı yok.')

    def aggregate(size, count):
        def bucket(row):
            return (row[0] + offset) // size * size - offset
        result = []
        for start, items in groupby(prefix, bucket):
            batch = list(items)
            if (start + size > t or len(batch) != size // 300
                    or any(b[0] != start + i*300 for i, b in enumerate(batch))):
                continue
            result.append((start, batch[0][1], max(b[2] for b in batch),
                           min(b[3] for b in batch), batch[-1][4]))
        return result[-count:]
    return aggregate(14400, 6), aggregate(3600, oe.HISTORY), aggregate(900, oe.HISTORY), prefix[-1]


def load_frames(connection, t, offset):
    """Called for a candidate only, in the same transaction as the short signal query."""
    def closed(frame, n):
        return connection.execute(
            "SELECT t,o,h,l,c FROM bars WHERE symbol='XAUUSD' AND frame=? "
            "AND t<=? ORDER BY t DESC LIMIT ?", (frame, t - FRAMES[frame], n)
        ).fetchall()[::-1]
    h4, h1, m15 = closed('H4', 6), closed('H1', oe.HISTORY), closed('M15', oe.HISTORY)
    if not (h4 or h1 or m15):
        return frames_from_m5(closed('M5', 1600), t, offset)
    return h4, h1, m15, closed('M5', 1)[0]


def observe(t, hit, frames, bid, ask):
    h4, h1, m15, m5 = frames
    if (m5[0] + 300 != t or not m15 or m15[-1][0] + 900 != t
            or any(b[0] + size > t for rows, size in ((h4,14400),(h1,3600),(m15,900))
                   for b in rows)):
        raise ValueError('Gözlemde açık veya yanlış zamanlı mum.')
    metrics = oe.measure(m15, h1, hit['d'], bid, ask)
    metrics.update(score(t, hit, h4, h1, m5, bid, ask, metrics))
    return metrics


def new_path():
    return dict(mfe_r=0.0, mae_r=0.0, hit_1r=False, be_1r_r=None, be_1r='idle', be_closed_ms=None)


def insert(c, trade_id, metrics, path):
    row = dict(metrics, **path)
    row['veto_reasons'] = json.dumps(row['veto_reasons'], separators=(',', ':'))
    values = [row[k] for k in COLUMNS]
    if any(isinstance(v, float) and not math.isfinite(v) for v in values):
        raise Fault('Gözlemde sonlu olmayan değer.')
    c.execute('INSERT INTO trade_telemetry(trade_id,' + ','.join(COLUMNS) +
              ') VALUES (?,' + ','.join('?' for _ in COLUMNS) + ')', (trade_id, *values))


def load_path(c, trade_id):
    row = c.execute('SELECT ' + ','.join(PATH_KEYS) +
                    ' FROM trade_telemetry WHERE trade_id=?', (trade_id,)).fetchone()
    # A legacy position may have been open before the upgrade. Do not invent its path.
    return dict(zip(PATH_KEYS, row)) if row is not None else None


def save_path(c, trade_id, path):
    values = tuple(path[k] for k in PATH_KEYS)
    result = c.execute('UPDATE trade_telemetry SET ' + ','.join(k + '=?' for k in PATH_KEYS)
                       + ' WHERE trade_id=?', (*values, trade_id))
    if result.rowcount != 1:
        raise Fault('Sanal işlem gözlemi kaydedilemedi.')
