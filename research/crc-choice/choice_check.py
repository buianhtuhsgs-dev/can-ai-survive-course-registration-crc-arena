"""Audit the revealed synthetic Early/Late comparison. SPDX-License-Identifier: MIT"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from math import fsum
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PLEDGE = "7baf9ade79118dae183e21f834a0dddc0236cc4b52ac95a57b7b87bd34ecc092"
E = "BIO MAT ORG ANA DATA POL HCM SKILL AI".split()
L = "ANA DATA POL HCM SKILL BIO MAT ORG AI".split()
ORDER = {"early": E, "late": L, "E": E, "L": L}


def check(condition, label):
    if not condition:
        raise ValueError(label)


def pack(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fit(slots, weights):
    """Compute penalties directly from a seven-day calendar, using binary64 ties."""
    days = [set() for _ in range(7)]
    for t in slots:
        days[t // 12].add(t % 12)
    active = [d for d in days if d]
    penalties = {
        "days": max(0, len(active) - 3) / 4,
        "early": sum(bool(d & {0, 1}) for d in active) / 3,
        "late": sum(bool(d & {10, 11}) for d in active) / 3,
        "gap": sum(len(set(range(min(d), max(d))) - d) for d in active) / 8,
        "overload": sum(len(d) - 6 for d in active if len(d) > 6) / 6,
    }
    return max(0., 1 - fsum(weights[k] * min(1, p) for k, p in penalties.items()))


def solve(obs):
    """Join two lists of internally compatible partial timetables."""
    rows = obs["sections"]
    domains = [[i for i, s in enumerate(rows) if s["course"] == c and s["free"]] for c in E]

    def halves(groups):
        for ids in product(*groups):
            slots = [t for i in ids for t in rows[i]["slots"]]
            times = set(slots)
            if len(times) == len(slots):
                yield ids, times

    right = list(halves(domains[5:]))
    schedules = [(-fit(a | b, obs["preferences"]), left_ids + right_ids)
                 for left_ids, a in halves(domains[:5])
                 for right_ids, b in right if a.isdisjoint(b)]
    best, indices = min(schedules)
    return ({c: rows[i]["id"] for c, i in zip(E, indices, strict=True)},
            len(schedules), sum(q == best for q, _ in schedules))


def expected(obs, plan):
    """Rank all legal additions together. Observation order breaks residual ties."""
    if not obs["online"]:
        return {"op": "login"}, "login"
    held = [r for r in obs["sections"] if r["id"] in obs["held"]]
    done = {s["course"] for s in held}
    if done == set(E):
        return {"op": "finish"}, "finish"
    busy = {t for s in held for t in s["slots"]}
    ranks = {}
    for i, s in enumerate(obs["sections"]):
        if s["course"] in done or s["free"] < 1 or busy.intersection(s["slots"]):
            continue
        sid = s["id"]
        if sid in plan:
            ranks[sid] = (0, plan.index(sid))
        else:
            q = fit(busy.union(s["slots"]), obs["preferences"])
            ranks[sid] = (1, E.index(s["course"]), -q, i)
    if not ranks:
        op = {"wait": "sync"}.get(obs["last"], "wait")
        return {"op": op}, op
    sid = min(ranks, key=ranks.get)
    return {"op": "add", "id": sid}, ("target_add", "fallback_add")[ranks[sid][0]]


def native_board(case, capacity_key):
    from crc_arena.engine import Arena
    group, seed = case
    a = Arena(group, 2**120 + seed)
    rng = Random(7903131 + capacity_key)
    for c in E:
        sections = [r for r in a.board.values() if r["course"] == c]
        n = 36 if c == "AI" else max(2, round(36 * .88 * rng.uniform(.91, 1.10) / len(sections)))
        for r in sections:
            r.update(cap=n, min_size=0)
            a.free[r["id"]] = n
    for st in a.students:
        st.view = (0, (), tuple(a.free.values()))
    return a


def intervention(arena, base, selected, pop, seat):
    """Check all initial state, including untreated actors and within-course ties."""
    check(arena.seat == seat and arena.private is None, "inventory or seat")
    for field, value in vars(base).items():
        if field != "students":
            check(getattr(arena, field) == value, "initial " + field)
    priorities = {}
    for i, st in enumerate(base.students):
        want = st
        if i in selected:
            rows = tuple(s for c in ORDER[pop] for s in st.priority if base.board[s]["course"] == c)
            priorities[i] = rows
            want = replace(st, style="fast" if st.style == "fast" else "first", priority=rows)
        check(arena.students[i] == want, f"intervention actor {i}")
    check(len(arena.students) == 36 and len(priorities) == 17, "actor counts")
    return priorities


def bg_check(arena, priorities, counts):
    original = arena.bg

    def observe(i, rng):
        op, sid, delay = original(i, rng)
        if i in priorities and op == "add":
            st = arena.students[i]
            free = dict(zip(arena.sids, st.view[2], strict=True))
            held = [arena.board[x] for x in st.held]
            used = {s["course"] for s in held}
            busy = {t for s in held for t in s["slots"]}
            first = next(x for x in priorities[i] if free[x] > 0
                         and arena.board[x]["course"] not in used
                         and busy.isdisjoint(arena.board[x]["slots"]))
            check(first == sid, f"background add {i}")
            counts["treated_adds"] += 1
        return op, sid, delay

    return observe


def audit(job):
    import blind
    from pilot import Controlled
    idx, case, state, capacity_key, selected, legs, archived = job
    base = native_board(case, capacity_key)
    opening = base.observation(0)
    optimal, n, ties = solve(opening)
    counts = Counter(worlds=1, feasible_plans=n, tied_worlds=int(ties > 1))
    original_run, new_agent = Controlled.run, blind.new_agent
    for policy in ("early", "late"):
        plan = tuple(optimal[c] for c in ORDER[policy])
        stream = Random(0)
        stream.setstate(state)
        order = iter(legs)
        static = []

        def record_agent(name):
            agent = new_agent(name)
            if name == "static":
                static.append(agent)
            return agent

        def checked_run(arena, agents, budget):
            pop, seat = next(order)
            key = (policy, pop, seat)
            row = archived[key]
            check(budget == 300 and arena.observation(seat) == opening, "matched opening")
            check(agents[1-seat].name == "planner", "opponent")
            priorities = intervention(arena, base, selected, pop, seat)
            actor = static.pop()
            call = agents[seat]
            history = sha256()
            decisions = 0

            def verify(obs):
                nonlocal decisions
                before = pack(obs)
                if not decisions:
                    check(obs == opening and sha256(before).hexdigest() == row["opening"], "opening")
                action, kind = expected(obs, plan)
                actual = call(obs)
                check(actor.planned == plan, f"opening plan {idx} {key}")
                check(actual == action, f"choice {idx} {key} turn {decisions}")
                history.update(before + b"\n" + pack(actual) + b"\n")
                counts[policy + "_" + kind] += 1
                counts[policy + "_actions"] += 1
                decisions += 1
                return actual

            agents[seat] = verify
            with patch.object(arena, "bg", bg_check(arena, priorities, counts)):
                result = original_run(arena, agents, budget)
            check(history.hexdigest() == row["history"] and decisions == row["decisions"],
                  f"history {idx} {key}")
            counts["legs"] += 1
            return result

        # Replay one world per worker. Supply its original draw and the auxiliary
        # RNG state just before this board. All intervention code runs in blind.
        with patch.object(blind.contest, "draw", return_value=[case]), \
                patch.object(blind, "Random", return_value=stream), \
                patch.object(blind, "new_agent", record_agent), \
                patch.object(Controlled, "run", checked_run):
            rows = blind.run(blind.factory(policy), 0, 16)
        check(len(rows) == 4 and not static, "leg count")
        for row, (pop, seat) in zip(rows, legs, strict=True):
            row.update(board=idx, policy=policy)
            saved = archived[policy, pop, seat]
            check(pack(row) == pack({k: v for k, v in saved.items()
                                    if k not in ("opening", "decisions", "history")}), "result")
            counts[policy + "_" + pop + "_complete"] += row["complete"]
    return counts


def jobs(pilot):
    import blind
    trial = pilot / "trial"
    manifest = json.loads((trial / "sealed.json").read_bytes())
    check(sha256(pack(manifest)).hexdigest() == PLEDGE, "trial manifest")
    check(manifest["python"] == sys.version.split()[0], "use archived Python version")
    check(blind.contest.frozen() == manifest["upstream_files"], "upstream source")
    for name, digest in manifest["supplement"].items():
        check(sha256((pilot / name).read_bytes()).hexdigest() == digest, name)
    rows = json.loads((trial / "legs.json").read_bytes())
    by_board = [{} for _ in range(96)]
    for r in rows:
        if r["policy"] in ("early", "late"):
            i = r["board"]
            key = r["policy"], r["population"], r["seat"]
            check(0 <= i < 96 and key not in by_board[i], "duplicate or out of range")
            by_board[i][key] = r
    seed = manifest["seed"]
    cases = blind.contest.draw(list(blind.CORE), 16, f"blind:cases:{seed}")
    aux = Random(f"blind:aux:{seed}")
    for idx, (case, archive) in enumerate(zip(cases, by_board, strict=True)):
        check(len(archive) == 8, "archive coverage")
        state = aux.getstate()
        capacity_key = 2**128 + aux.getrandbits(128)
        people = set(aux.sample(range(2, 36), 17))
        legs = list(product("EL", range(2)))
        aux.shuffle(legs)
        yield idx, case, state, capacity_key, people, legs, archive


def negative_controls(job):
    """Corrupt one input at a time in memory. Require the intended failure."""
    from copy import deepcopy

    def must_fail(modified, error):
        try:
            audit(modified)
        except ValueError as exc:
            if str(exc).startswith(error):
                return
            raise
        raise ValueError(f"missed control {error}")

    *_, people, legs, archived = deepcopy(job)
    changed = (people - {min(people)}) | {min(set(range(2, 36)) - people)}
    must_fail((*job[:4], changed, legs, archived), "intervention actor")
    pop, seat = legs[0]
    archived["early", pop, seat]["history"] = "0" * 64
    must_fail(job[:-1] + (archived,), "history")

    original = expected
    with patch.dict(globals(), {"expected": lambda obs, plan: original(obs, plan[::-1])}):
        must_fail(job, "choice")
    print("PASS: changed actor, altered history and reversed focal order were rejected.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, default=HERE.parent / "crc-pilot")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--negative-controls", action="store_true",
                        help="exercise three deliberate faults on the first board and exit")
    args = parser.parse_args()
    if not __debug__ or args.jobs < 1:
        parser.error("Use enabled assertions and a positive number of workers")
    sys.path[:0] = [str(Path.cwd()), str(args.pilot.resolve())]
    panel = list(jobs(args.pilot))
    if args.negative_controls:
        return negative_controls(panel[0])
    totals = Counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for result in pool.map(audit, panel):
            totals.update(result)
    check(totals["worlds"] == 96 and totals["legs"] == 768, "panel size")
    totals["focal_actions"] = totals["early_actions"] + totals["late_actions"]
    print(json.dumps(dict(totals, mismatches=0), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
