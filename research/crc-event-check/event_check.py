"""Cross-check CRC's online event engine with a batch reconstruction of all traffic.

Run from the pinned upstream CRC Arena checkout:
    python3 -B ../crc-event-check/event_check.py --jobs 4

The observer's schedule of chosen commands, decision times, actor delays, opening
configuration and world keys are inputs. The checker never calls engine transition
methods. It sorts arrivals in one batch, computes the entire serial service schedule,
uses explicit enrolment sets, then validates every actor's private history.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from argparse import ArgumentParser
from hashlib import blake2b
import json
import sys

sys.path.insert(0, str(Path.cwd()))
from crc_arena.engine import Arena
from crc_arena.new_agents import new_agent

LIMIT = 30_000
PANEL = Path("examples/study/hybrid-repair-300/reveal.json")


def stream_key(*fields):
    # Same documented seed layout and PRNG. No calls to the engine's key routine.
    message = "|".join(str(x) for x in fields).encode("utf-8")
    return int(blake2b(message, digest_size=8).hexdigest(), 16)


class Observer(Arena):
    """Record the engine's chosen action stream and actual transitions separately."""
    def __init__(self, *args):
        self.decisions = [[] for _ in range(36)]
        self.incoming = []
        self.processed = []
        self.replies = {}
        self.applications = {}
        super().__init__(*args)

    def push(self, t, kind, i, data=None):
        st = self.students[i]
        if kind == "send":
            self.decisions[i].append((self.t, t, data, st.online, st.last, st.view))
        if kind == "reply":
            assert (i, st.turn) not in self.replies
            self.replies[i, st.turn] = (t, *data)
        return super().push(t, kind, i, data)

    def arrive(self, i, data):
        self.incoming.append((self.t, i, self.students[i].turn, data))
        return super().arrive(i, data)

    def commit(self, i, data):
        self.processed.append((self.t, i, self.students[i].turn, data))
        return super().commit(i, data)

    def apply(self, i, op, sid):
        result = super().apply(i, op, sid)
        if self.t < LIMIT:
            key = (i, self.students[i].turn)
            assert key not in self.applications
            self.applications[key] = result
        return result


def reconstruct(a):
    totals = Counter(legs=1)
    arrivals = []
    replies = {}
    applications = {}
    processed = []
    cfg = a.cfg
    # First pass over the recorded intended sends. Actual arrival times and all
    # effective replies are withheld until the corresponding independent check.
    for i, history in enumerate(a.decisions):
        assert history and (i >= 2 or history[0][0] == 0)
        for turn, (start, sent, command, online, _, _) in enumerate(history, 1):
            op, sid = command
            assert 0 <= start < LIMIT and sent > start
            if i < 2:
                assert sent == start + 300
            totals["decisions"] += 1
            if sent >= LIMIT or op == "finish":
                continue
            if op in ("wait", "invalid") or online == (op == "login"):
                status = op if op in ("wait", "invalid") else ("invalid" if online else "offline")
                replies[i, turn] = (sent + (500 if status == "wait" else 250), status, None)
                continue
            r = Random(stream_key(a.root, "network", i, turn))
            when = sent + r.randint(40, 140)
            if op == "login":
                when += r.randint(650, 1800)
            if when < LIMIT:
                tie = stream_key(a.root, "tie", when, "arrive", i, turn)
                arrivals.append((when, tie, i, turn, command))
    arrivals.sort()
    # The original scheduler uses insertion order after its random tie key.
    # Refuse ambiguous exact key collisions rather than guessing that order.
    assert len({r[:2] for r in arrivals}) == len(arrivals)
    assert [(t, i, n, cmd) for t, _, i, n, cmd in arrivals] == a.incoming
    totals["arrivals"] = len(arrivals)
    totals["arrivals_sharing_a_millisecond"] = sum(n for n in Counter(x[0] for x in arrivals).values() if n > 1)

    sections = list(a.board)
    course = {s: a.board[s]["course"] for s in sections}
    periods = {s: set(a.board[s]["slots"]) for s in sections}
    caps = {s: a.board[s]["cap"] for s in sections}
    members = {s: set() for s in sections}

    def held(i):
        return {s for s in sections if i in members[s]}

    def snapshot(t, i):
        return (t, tuple(sorted(held(i))), tuple(caps[s] - len(members[s]) for s in sections))

    initial = snapshot(0, 0)

    def serve(i, op, s):
        if op == "drop":
            if i not in members[s]:
                return "invalid"
            members[s].remove(i)
        elif op == "add":
            current = held(i)
            if any(course[s] == course[v] for v in current):
                return "duplicate"
            if any(periods[s] & periods[v] for v in current):
                return "conflict"
            if len(members[s]) == caps[s]:
                return "full"
            members[s].add(i)
        else:
            assert op in ("sync", "login")
        return "ok"

    # A single serial server is equivalent to a prefix maximum over adjusted
    # arrival times. Request k (one-based) ends at k*d + max_j(t_j-(j-1)*d).
    prefix = 0
    for k, (when, _, i, turn, command) in enumerate(arrivals, 1):
        prefix = max(prefix, when - (k - 1) * cfg.service)
        end = k * cfg.service + prefix
        if end >= LIMIT:
            totals["missed_commit_deadline"] += 1
            continue
        totals["commits"] += 1
        processed.append((end, i, turn, command))
        op, sid = command
        rng = Random(stream_key(a.root, "outcome", i, turn))
        outage_draw, loss_draw, lag = rng.random(), rng.random(), rng.randint(50, 190)
        outage = outage_draw < cfg.down or any(lo <= end < hi for lo, hi in a.windows)
        lost = not outage and loss_draw < cfg.lost
        if outage:
            totals["outages"] += 1
        else:
            status = serve(i, op, sid)
            applications[i, turn] = status
            if lost:
                totals["lost_acknowledgements"] += 1
            if op in ("add", "drop") and status == "ok":
                totals["successful_writes"] += 1
                if lost:
                    totals["successful_writes_with_lost_ack"] += 1
            if status == "full":
                totals["full_attempts"] += 1
        if outage or lost:
            replies[i, turn] = (end + lag + 700, "timeout", None)
        else:
            replies[i, turn] = (end + lag, status, snapshot(end, i))
        if replies[i, turn][0] >= LIMIT:
            totals["server_replies_past_close"] += 1

    assert processed == a.processed
    assert applications == a.applications
    assert replies == a.replies
    # Verify each actor's entire dynamic decision cache, including stale
    # snapshots after waits and timeouts, against independently derived replies.
    for i, history in enumerate(a.decisions):
        expected = (history[0][0], True, "start", initial)
        for turn, (start, _, _, online, last, view) in enumerate(history, 1):
            assert (start, online, last, view) == expected
            reply = replies.get((i, turn))
            if reply is None or reply[0] >= LIMIT:
                expected = None
                continue
            received, status, snap = reply
            totals["delivered_replies"] += 1
            active = True if snap is not None else (online and status != "timeout")
            expected = (received, active, status, snap or view)
        assert expected is None

    cancelled = [s for s in sections if 0 < len(members[s]) < a.board[s]["min_size"]]
    assert cancelled == a.cancelled
    totals["cancelled_sections"] = len(cancelled)
    for s in cancelled:
        totals["lost_enrolments_at_close"] += len(members[s])
        members[s].clear()
    assert {s: caps[s] - len(members[s]) for s in sections} == a.free
    for i in range(36):
        assert held(i) == a.students[i].held
        totals["terminal_holdings_checked"] += 1
    return totals


def check_world(case):
    profile, seed = case
    count = Counter()
    for pair in (("hybrid", "repair"), ("repair", "hybrid")):
        a = Observer(profile, seed)
        a.run([new_agent(name) for name in pair], 300)
        count.update(reconstruct(a))
    return profile, count


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    if not __debug__ or args.jobs < 1:
        ap.error("Assertions and positive worker count required")
    meta = json.loads(PANEL.read_text())
    cases = meta["cases"]
    assert meta["entrants"] == ["hybrid", "repair"] and meta["step_ms"] == 300
    assert len({tuple(c) for c in cases}) == len(cases) == 225
    assert set(Counter(c[0] for c in cases).values()) == {25}
    totals = Counter()
    profiles = {}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for p, counts in pool.map(check_world, cases):
            profiles.setdefault(p, Counter()).update(counts)
            totals.update(counts)
    print(json.dumps(dict(worlds=len(cases), mismatches=0, panel=str(PANEL),
                          totals=totals, by_profile=profiles), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
