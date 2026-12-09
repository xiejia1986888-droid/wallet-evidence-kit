"""Surprise tests: the tool picks which wallets to test and on which days.

Letting the tool choose, with a secure random generator, stops the audit team's
own habits from becoming predictable. It also keeps a record of how fast each
wallet replied, so a reply that is much slower than usual stands out.
"""

import secrets
import statistics
from datetime import date, timedelta


def pick_surprise_tests(wallets, start, end, count):
    """Pick `count` (wallet, day) pairs between start and end (YYYY-MM-DD), no repeats."""
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    if d1 < d0:
        raise ValueError("end is before start")
    days = [(d0 + timedelta(n)).isoformat() for n in range((d1 - d0).days + 1)]
    pool = [(w, d) for w in wallets for d in days]
    if count > len(pool):
        raise ValueError("asked for more tests than there are wallet-day pairs")
    rng = secrets.SystemRandom()
    return sorted(rng.sample(pool, count), key=lambda x: (x[1], x[0]))


def slow_reply(previous_minutes, current_minutes, factor=3, floor_minutes=60):
    """True if this reply is much slower than this wallet usually is.

    Slow means more than `factor` times the median of earlier replies, and
    over `floor_minutes`. With no history there is nothing to compare, so False.
    """
    if not previous_minutes:
        return False
    usual = statistics.median(previous_minutes)
    return current_minutes > max(floor_minutes, factor * usual)
