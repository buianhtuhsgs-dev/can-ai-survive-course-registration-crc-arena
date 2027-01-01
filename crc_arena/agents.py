"""Six reference policies. Each uses only its current observation and private memory."""
import random

from .scoring import quality

NAMES = ("random", "first", "anchor", "adaptive", "planner", "static")
ORDER = ("BIO", "MAT", "ORG", "ANA", "DATA", "POL", "HCM", "SKILL", "AI")
WIDTH = 16


def make_agent(name):
    """Create a fresh callable for one episode."""
    if name not in NAMES:
        raise ValueError(f"Expected one of {NAMES}, got {name!r}")
    return _Policy(name)


def _unsafe(s):
    """An underfilled class might still reach its minimum by closing time."""
    return s["cap"] - s["free"] < s["min_size"]


class _Policy:
    def __init__(self, name):
        self.name = name
        self.rng = random.Random(7493)
        self.masks = {}
        self.planned = ()
        self.stuck = None
        self.drops = 0

    def __call__(self, obs):
        if not obs["online"]:
            return {"op": "login"}
        rows = obs["sections"]
        if not self.masks:
            self.masks = {s["id"]: sum(1 << i for i in set(s["slots"])) for s in rows}
        board = {s["id"]: s for s in rows}
        held = [board[x] for x in obs["held"]]
        enrolled = {s["course"] for s in held}
        weights = {c["id"]: c["weight"] for c in obs["courses"]}
        if len(enrolled) == len(weights):
            return {"op": "finish"}
        occupied = 0
        for section in held:
            occupied |= self.masks[section["id"]]
        feasible = [s for s in rows if s["course"] not in enrolled and
                    s["free"] > 0 and not self.masks[s["id"]] & occupied]
        if self.name == "static":
            if not self.planned:
                from .exact import optimum
                self.planned = optimum(obs, ORDER)[1]
            legal = {s["id"] for s in feasible}
            for x in self.planned:
                if x in legal:
                    return {"op": "add", "id": x}
        if self.name == "planner":
            action = self._plan(obs, board, held, feasible, weights)
            if action:
                return action
        if not feasible:
            # Waiting does not update the board. Explicitly request a new snapshot.
            return {"op": "sync" if obs["last"] == "wait" else "wait"}
        if self.name == "first":
            pick = feasible[0]
        elif self.name == "random":
            pick = self.rng.choice(feasible)
        else:
            by_course = {}
            for s in feasible:
                by_course.setdefault(s["course"], []).append(s)
            slots = [i for s in held for i in s["slots"]]

            def fit(s):
                return quality(slots + s["slots"], obs["preferences"])

            if self.name in ("anchor", "static"):
                cid = next((c for c in ORDER if c in by_course), next(iter(by_course)))
                pick = max(by_course[cid], key=fit)
            else:
                # Favor high-weight courses with few remaining compatible seats.
                cid = max(by_course, key=lambda c: weights[c] /
                          sum(s["free"] for s in by_course[c]))
                # Keep other courses feasible, then use the student's preferences.
                def flexibility(s):
                    mask = self.masks[s["id"]]
                    blocked = sum(weights[c] for c, options in by_course.items()
                                  if c != cid and all(mask & self.masks[o["id"]] for o in options))
                    return -blocked, not _unsafe(s), fit(s), s["free"]

                pick = max(by_course[cid], key=flexibility)
        return {"op": "add", "id": pick["id"]}

    def _plan(self, obs, board, held, feasible, weights):
        """Keep an executable plan. Replan when a target closes or a plan runs out."""
        ids = set(obs["held"])
        if feasible:
            self.stuck = None
            chosen = [x for x in self.planned if x not in ids]
            if not chosen or any(board[x]["free"] < 1 for x in chosen):
                self.planned = self._beam(obs, held, feasible, weights)
                chosen = [x for x in self.planned if x not in ids]
            if chosen:
                total = {}
                for s in feasible:
                    c = s["course"]
                    total[c] = total.get(c, 0) + s["free"]

                def urgency(x):
                    c = board[x]["course"]
                    return weights[c] / total[c], -board[x]["free"]

                return {"op": "add", "id": max(chosen, key=urgency)}
            return None
        # No immediately legal addition. A drop is considered only with evidence
        # of better coverage, and can still backfire because it is not atomic.
        if not ids or self.drops >= 2 or obs["deadline"] - obs["t"] < 2000:
            return None
        alternatives = [s for s in board.values() if s["free"] > 0 or s["id"] in ids]
        key = frozenset(ids), frozenset(s["id"] for s in alternatives)
        if self.stuck == key:
            return None
        self.stuck = key
        option = self._beam(obs, [], alternatives, weights)
        remove = ids.difference(option)
        gain = (sum(weights[board[x]["course"]] for x in option)
                - sum(weights[s["course"]] for s in held))
        if len(remove) == 1 and len(option) > len(ids) and gain > 0:
            self.planned = ()
            self.drops += 1
            return {"op": "drop", "id": next(iter(remove))}
        return None

    def _beam(self, obs, held, available, weights):
        """Search up to WIDTH partial schedules after each course, allowing skips."""
        groups = {}
        for s in available:
            groups.setdefault(s["course"], []).append(s)
        occupied = 0
        for s in held:
            occupied |= self.masks[s["id"]]
        slots = tuple(i for s in held for i in s["slots"])
        # Rank by added course weight, then fewer risky sections, then quality.
        # Held items are constant during a search, so omit them from score.
        beam = [((0, 0, 0.0), occupied, slots, ())]
        for c in sorted(groups, key=lambda x: (len(groups[x]), -weights[x], x)):
            expanded = beam.copy()
            for (value, risk, _), mask, times, chosen in beam:
                for s in groups[c]:
                    new = self.masks[s["id"]]
                    if mask & new:
                        continue
                    new_times = times + tuple(s["slots"])
                    score = (value + weights[c], risk - _unsafe(s),
                             quality(new_times, obs["preferences"]))
                    expanded.append((score, mask | new, new_times, chosen + (s["id"],)))
            expanded.sort(key=lambda state: state[0], reverse=True)
            beam = expanded[:WIDTH]
        return beam[0][3]
