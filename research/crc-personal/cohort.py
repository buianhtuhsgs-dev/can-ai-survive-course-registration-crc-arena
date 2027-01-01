# SPDX-License-Identifier: MIT
"""Paired synthetic enrollment behaviors. Only population() consumes randomness."""


def population(rng, sections):
    """Draw requested courses and a strict preference order over their sections."""
    courses = sorted({s["course"] for s in sections.values()})
    loads = [k for k in (7, 8, 8, 9) if k <= len(courses)]
    if not loads:
        raise ValueError("at least seven distinct courses are required")
    intent = tuple(rng.sample(courses, rng.choice(loads)))
    urgency = {course: rng.random() for course in intent}

    center = rng.uniform(1, 10)
    time_weight = rng.uniform(0.5, 1.5)
    busy_days = set(rng.sample(range(7), rng.choice((1, 2))))
    day_weight = rng.uniform(0.4, 1.2)

    scores = {}
    for sid in sorted(sections):
        section = sections[sid]
        course = section["course"]
        if course not in urgency:
            continue
        slots = section["slots"]
        if not slots:
            raise ValueError("each section needs at least one period")
        cost = 0.0
        for slot in slots:
            day, period = divmod(slot, 12)
            cost += time_weight * abs(period - center) / 11
            if day in busy_days:
                cost += day_weight
        scores[sid] = urgency[course] - cost / len(slots) + rng.uniform(-0.1, 0.1)

    taste = tuple(sorted(scores, key=lambda sid: (-scores[sid], sid)))
    return intent, taste


def order(condition, intent, taste, sections):
    """Rank every requested section once, without using live seat information."""
    if condition == "A":
        return tuple(taste)
    if condition != "B":
        raise ValueError("condition must be 'A' or 'B'")

    # Each bit represents a section. The lowest set bit is the favorite.
    by_course = {course: 0 for course in intent}
    by_slot = {}
    for i, sid in enumerate(taste):
        section = sections[sid]
        bit = 1 << i
        by_course[section["course"]] |= bit
        for slot in section["slots"]:
            by_slot[slot] = by_slot.get(slot, 0) | bit

    blocked = []
    for sid in taste:
        section = sections[sid]
        mask = by_course[section["course"]]
        for slot in section["slots"]:
            mask |= by_slot[slot]
        blocked.append(mask)

    plan = []
    remaining = (1 << len(taste)) - 1
    while remaining:
        # Evaluate losses to *other* courses from reserving each candidate.
        options = {c: m & remaining for c, m in by_course.items() if m & remaining}
        best = None
        candidates = remaining
        while candidates:
            bit = candidates & -candidates
            candidates ^= bit
            i = bit.bit_length() - 1
            if best is not None and best[0] == 0 and i >= best[1]:
                break  # Subsequent candidates cannot beat this score.
            own = sections[taste[i]]["course"]
            lost = displacement = 0
            for course, choices in options.items():
                if course == own:
                    continue
                favorite = choices & -choices
                if favorite & blocked[i]:
                    alternatives = choices & ~blocked[i]
                    if alternatives:
                        replacement = alternatives & -alternatives
                        displacement += replacement.bit_length() - favorite.bit_length()
                    else:
                        lost += 1
            score = (lost, i + displacement, i)
            if best is None or score < best:
                best = score
        winner = best[2]
        plan.append(taste[winner])
        remaining &= ~blocked[winner]

    selected = set(plan)
    return tuple(plan) + tuple(sid for sid in taste if sid not in selected)
