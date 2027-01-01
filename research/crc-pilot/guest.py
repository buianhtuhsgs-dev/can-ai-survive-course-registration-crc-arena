"""Protect scarce courses while retaining alternatives for the rest.

Represent all clash-free timetables by a bit set. Infer which block is
popular from the first arrivals, then adjust with recent demand. Price
each add by the seats it protects and the choices it removes elsewhere.
Only break a holding for a currently feasible route to nine courses.
"""

from math import log, prod


def _index(groups, slots):
    # One mixed-radix digit per course. A bit denotes a complete assignment.
    size = prod(map(len, groups.values()))
    board = legal = (1 << size) - 1
    bits = {}
    busy = {}
    step = 1
    for ids in groups.values():
        stride = step * len(ids)
        stripe = (board // ((1 << stride) - 1)) * ((1 << step) - 1)
        for digit, sid in enumerate(ids):
            mask = bits[sid] = stripe << (digit * step)
            for period in slots[sid]:
                seen = busy.get(period, 0)
                legal &= ~(seen & mask)
                busy[period] = seen | mask
        step = stride
    return bits, legal


def _best_match(routes, wishes):
    """Return all routes missing the fewest desired conditions."""
    layers = [routes]
    for wish in wishes:
        new = [0] * (len(layers) + 1)
        for i, mask in enumerate(layers):
            keep = mask & wish
            new[i] |= keep
            new[i + 1] |= mask ^ keep
        layers = new
    return next((mask for mask in layers if mask), 0)


def make():
    groups, course, slots, cap = {}, {}, {}, {}
    bits = legal = None
    previous = {}
    trend = {}
    tilt = 0.0
    last_snapshot = None
    pending = None

    def act(obs):
        nonlocal bits, legal, previous, tilt, last_snapshot, pending
        if not obs["online"]:
            pending = None
            return {"op": "login"}

        sections = obs["sections"]
        if bits is None:
            for row in sections:
                s, c = row["id"], row["course"]
                course[s] = c
                slots[s] = frozenset(row["slots"])
                cap[s] = row["cap"]
                groups.setdefault(c, []).append(s)
            bits, legal = _index(groups, slots)

        held = sorted(obs["held"])
        if len(held) == len(groups):
            return {"op": "finish"}
        if pending is not None and last_snapshot == obs["snapshot_at"]:
            pending = None
            return {"op": "sync"}
        pending = None

        free = {row["id"]: row["free"] for row in sections}
        taken = {s: cap[s] - free[s] - int(s in held) for s in course}
        counts = {c: sum(taken[s] for s in ids) for c, ids in groups.items()}
        early = {"BIO", "MAT", "ORG"}
        first = sum(n for c, n in counts.items() if c in early)
        total = sum(counts.values()) - counts.get("AI", 0)
        if obs["snapshot_at"] != last_snapshot:
            # Once the two crowds start moving to their second block,
            # keep the stronger evidence collected near the opening.
            if 0 < total < 117:
                contrast = (first - 1.12 * (total - first)) / (4 + 0.46 * total)
                gain = 0.75 if total < 65 else 0.36
                tilt += gain * (max(-1.0, min(1.0, contrast)) - tilt)
            for c, n in counts.items():
                growth = max(0, n - previous.get(c, 0))
                trend[c] = 0.48 * trend.get(c, 0.0) + 0.52 * growth
            previous = counts
            last_snapshot = obs["snapshot_at"]

        base = {"BIO": 1.56, "MAT": 1.24, "ORG": 1.34, "ANA": 1.18,
                "DATA": 1.04, "POL": 0.96, "HCM": 0.88, "SKILL": 0.84, "AI": 0.07}
        average = sum(trend.values()) / max(1, len(groups) - 1)
        demand = {}
        supply = {}
        available = legal
        fixed = legal
        allowed = []
        for c, ids in groups.items():
            momentum = (1.5 + trend[c]) / (1.5 + average)
            bias = 1 + (0.47 if c in early else -0.46) * tilt
            demand[c] = base.get(c, 1) * bias * momentum ** 0.42
            options = 0
            for s in ids:
                if free[s] > 0 or s in held:
                    options |= bits[s]
                heat = (taken[s] + 3) / (counts[c] / len(ids) + 3)
                supply[s] = free[s] / heat ** 0.40
            available &= options
            allowed.append(options)
        for s in held:
            fixed &= bits[s]

        routes = fixed & available
        repair = False
        if not routes:
            if available and obs["deadline"] - obs["t"] > 1800:
                routes = _best_match(available, (bits[s] for s in held))
                repair = True
            else:
                # Keep registering useful sections while awaiting releases.
                routes = _best_match(fixed, allowed)

        locked = {course[s] for s in held}
        occupied = frozenset().union(*(slots[s] for s in held))
        options = {}
        for c, ids in groups.items():
            if c in locked:
                continue
            live = [s for s in ids if free[s] and bits[s] & routes]
            if live:
                options[c] = live

        room = {c: sum(supply[s] for s in ids) for c, ids in options.items()}
        best = None
        for c, ids in options.items():
            urgency = log(demand[c] / (room[c] + 1))
            largest = max((bits[s] & routes).bit_count() for s in ids)
            for s in ids:
                if occupied & slots[s]:
                    continue
                after = bits[s] & routes
                cost = 0.0
                for other, choices in options.items():
                    if other == c:
                        continue
                    left = sum(supply[j] for j in choices if bits[j] & after)
                    cost += log((room[other] + 1) / (left + 1))
                # Penalize an about-to-fill section when an alternative
                # leaves roughly the same choice set for later requests.
                margin = supply[s] / (supply[s] + 1.6 * demand[c])
                score = (urgency - 0.65 * cost + 0.28 * log(margin)
                         + 0.22 * log(after.bit_count() / largest))
                candidate = (score, free[s], s)
                if best is None or candidate > best:
                    best = candidate
        if best is not None:
            pending = best[2]
            return {"op": "add", "id": pending}
        if repair and held:
            pending = min(held, key=lambda s: (bits[s] & routes).bit_count())
            return {"op": "drop", "id": pending}
        return {"op": "sync"}

    return act
