"""Small, hand-checkable controls for the separate courier task."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from crc_arena.tasks import dispatch


CONFIG = dict(waves=1, batch=1, window_ms=4000, target=1)


def stop(obs):
    return {"op": "finish"}


def parcel(due, release=0):
    # From the starting cell (2, 2), one grid step costs 300 + 250 = 550 ms.
    return dict(pickup=(2, 2), drop=(3, 2), due=due, release=release, value=7)


def take(obs):
    return {"op": "take", "id": "P7812"}


def pair(due, players, step=300):
    with patch.object(dispatch, "_generate", return_value={"P7812": parcel(due)}):
        return dispatch.play(CONFIG, 51, players, step)


class DispatchTests(TestCase):
    def test_validation(self):
        self.assertIsNone(dispatch.validate(CONFIG))
        for bad in (None, [], {}, dict(CONFIG, typo=1), dict(CONFIG, waves=True),
                    dict(CONFIG, batch=7), dict(CONFIG, target=2),
                    dict(CONFIG, window_ms=0), dict(CONFIG, waves=1.0)):
            with self.assertRaises(ValueError):
                dispatch.validate(bad)
        for step in (True, -1, 0, 30_001, 2.5):
            with self.assertRaises(ValueError):
                dispatch.play(CONFIG, 7, [stop, stop], step)
        with self.assertRaises(ValueError):
            dispatch.policy("unknown")

    def test_concrete_trip_and_exact_deadlines(self):
        seen = []

        def caller(o):
            seen.append(o)
            return take(o) if len(seen) == 1 else stop(o)

        a, b = pair(850, [caller, stop])
        self.assertEqual([a["score"], b["score"]], [[1, 7, 1], [0, 0, 0]])
        self.assertEqual([o["t"] for o in seen], [0, 850])
        self.assertEqual(seen[1]["position"], [3, 2])
        self.assertEqual(a["metrics"]["travel_ms"], 550)
        seen.clear()
        a, _ = pair(849, [caller, stop])
        self.assertEqual(a["score"], [0, 0, 0])
        self.assertEqual(seen[1]["last"], "late")
        self.assertEqual(seen[1]["t"], 800)
        a, _ = pair(24_000, [take, stop], step=23_450)
        self.assertEqual(a["score"], [1, 7, 1])
        a, _ = pair(24_000, [take, stop], step=24_000)
        self.assertEqual((a["score"], a["metrics"]["actions"]), ([0, 0, 0], 1))

    def test_shared_order_one_winner(self):
        first = dispatch.policy("first")
        a, b = pair(850, [first, first])
        self.assertEqual(sorted([a["score"], b["score"]]), [[0, 0, 0], [1, 7, 1]])
        self.assertEqual(a["metrics"]["taken"] + b["metrics"]["taken"], 1)
        self.assertEqual([a, b], pair(850, [first, first]))
        self.assertEqual(pair(850, [first, stop]), pair(850, [stop, first])[::-1])

    def test_order_reserved_before_delivery(self):
        # Seat 0 reserves at 600 and delivers at 1150. Seat 1 cannot see
        # the reserved parcel after waking at 1100, even during the trip.
        seen = [[], []]

        def a(o):
            seen[0].append(o)
            if len(seen[0]) == 1:
                return take(o)
            if len(seen[0]) == 2:
                return {"op":"take", "id":"P9000"}
            return stop(o)

        def b(o):
            seen[1].append(o)
            if len(seen[1]) == 1:
                return {"op":"wait"}
            return stop(o)

        jobs = {"P7812": parcel(1500), "P9000": parcel(4000)}
        with patch.object(dispatch, "_generate", return_value=jobs):
            dispatch.play(CONFIG, 42, [a, b], 600)
        self.assertEqual(seen[0][0], seen[1][0])
        self.assertEqual(seen[1][1]["t"], 1100)
        self.assertEqual([p["id"] for p in seen[1][1]["orders"]], ["P9000"])
        self.assertEqual(seen[0][1]["t"], 1150)

    def test_hidden_future_and_mutation(self):
        views = []

        def mutate(o):
            views.append(json.loads(json.dumps(o)))
            o["position"][0] = 0
            if o["orders"]:
                o["orders"][0]["drop"][0] = 0
                return take(o)
            return stop(o)

        orders = {"P7812": parcel(850), "P9898": parcel(5000, release=2000)}
        with patch.object(dispatch, "_generate", return_value=orders):
            dispatch.play(CONFIG, 9, [mutate, stop], 300)
        self.assertEqual([o["id"] for o in views[0]["orders"]], ["P7812"])
        self.assertEqual(views[1]["position"], [3, 2])
        self.assertEqual(views[1]["orders"], [])
        self.assertFalse({"seed", "group", "opponent", "waves"} & views[0].keys())

    def test_invalid_actions_are_charged_and_no_future_reservation(self):
        bad = [{}, None, {"op": "take", "id": ["P7812"]}, {"op": "wait", "extra": 1},
               {"op": "take", "id": "P7812"}]
        arrivals = []

        def invalid(o):
            arrivals.append(o["t"])
            return bad.pop(0) if bad else stop(o)

        with patch.object(dispatch, "_generate", return_value={"P7812": parcel(7000, 3300)}):
            a, _ = dispatch.play(CONFIG, 0, [invalid, stop], 300)
        self.assertEqual(arrivals, [0, 800, 1600, 2400, 3200, 4000])
        self.assertEqual(a["metrics"]["invalid"], 5)
        self.assertEqual(a["metrics"]["charged_ms"], 1800)
        self.assertEqual(a["score"], [0, 0, 0])

    def test_reproducible_pack(self):
        path = Path(dispatch.__file__).parent / "packs" / "dispatch.json"
        pack = json.loads(path.read_text(encoding="utf8"))
        prompts = set()
        for case in pack["cases"]:
            cfg = case["config"]
            prompts.add(dispatch.prompt(cfg, 300))
            for policy in dispatch.BASELINES:
                def run():
                    return dispatch.play(cfg, 2027, [dispatch.policy(policy), stop], 300)
                a, b = run()
                self.assertEqual([a, b], run())
                self.assertEqual(len(a["score"]), len(dispatch.SCORE))
                self.assertEqual(a["metrics"]["invalid"], 0)
                self.assertLessEqual(a["metrics"]["actions"], 30)
                self.assertEqual(b["score"], [0, 0, 0])
        self.assertEqual(len(prompts), 1)
