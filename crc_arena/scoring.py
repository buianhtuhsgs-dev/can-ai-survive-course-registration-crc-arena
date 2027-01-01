"""CRC scoring. All penalties and rewards are on [0,1]."""
from collections import Counter
from math import fsum

PROFILES = (
    dict(early=.22, late=.20, overload=.18, gap=.10, days=.30),
    dict(early=.08, late=.28, overload=.32, gap=.22, days=.10),
    dict(early=.35, late=.08, overload=.10, gap=.12, days=.35),
)


def penalties(slots):
    days = {}
    for slot in set(slots):
        days.setdefault(slot // 12, []).append(slot % 12 + 1)
    return dict(
        early=min(1., sum(min(p) <= 2 for p in days.values()) / 3),
        late=min(1., sum(max(p) >= 11 for p in days.values()) / 3),
        overload=min(1., sum(max(0, len(p)-6) for p in days.values()) / 6),
        gap=min(1., sum(max(p)-min(p)+1-len(p) for p in days.values()) / 8),
        days=min(1., max(0, len(days)-3) / 4),
    )


def quality(slots, preferences):
    p = penalties(slots)
    return max(0., min(1., 1 - fsum(w * p[k] for k, w in preferences.items())))


def evaluate(held, sections, courses, preferences):
    ids = Counter(sections[s]['course'] for s in held)
    slots = [p for s in held for p in sections[s]['slots']]
    assert all(n == 1 for n in ids.values()) and len(set(slots)) == len(slots)
    weight = sum(c['weight'] for c in courses)
    coverage = sum(c['weight'] for c in courses if c['id'] in ids) / weight
    complete = int(all(c['id'] in ids for c in courses))
    q = quality(slots, preferences)
    return dict(complete=complete, coverage=coverage, quality=q, earned=complete*q)
