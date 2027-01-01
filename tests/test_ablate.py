import io
import json
from contextlib import redirect_stdout
from unittest import TestCase
from unittest.mock import patch

from crc_arena.contest import block
from tools import ablate


class OpponentAblation(TestCase):
    def test_changes_and_board_counts(self):
        missing = dict(held="s1", coverage=0.5, earned=0.0, complete=0)
        full = dict(held="s1 s2", coverage=1.0, earned=0.6, complete=1)
        gain = ablate._changes(missing, full)
        loss = ablate._changes(full, missing)
        equal = ablate._changes(full, dict(full, held="s2 s1"))
        better = ablate._changes(full, dict(full, held="s1 s3", earned=0.7))
        result = ablate._summarize([
            ("rush", "0", gain), ("rush", "0", equal),
            ("rush", "0", gain), ("rush", "0", equal),
            ("calm", "1", loss), ("calm", "1", better),
        ])
        self.assertEqual(result["aggregate"], dict(
            boards=2, legs=6, held_changed=4, score_changed=4,
            coverage_changed=3, earned_changed=4, completion_changed=3,
            complete_with_b=4, complete_without_b=5,
            incomplete_to_complete=2, complete_to_incomplete=1,
        ))
        self.assertEqual(result["by_stratum"]["rush"]["boards"], 1)
        self.assertEqual(result["by_stratum"]["rush"]["legs"], 4)
        self.assertEqual(result["by_stratum"]["calm"]["complete_to_incomplete"], 1)

    def test_mirrored_legs_and_replay_guard(self):
        # Removing B changes the section set in both seats on this board,
        # while leaving A's coverage and earned score unchanged.
        case, spec = ["scarce", 5], ["anchor", "first"]
        meta = dict(step_ms=300, cases=[case], entrants=spec, repeats=1)
        runs = block((0, case, spec, 1, 300, False))
        rows = [{k: str(v) for k, v in row.items()} for row, _ in runs]
        with patch.object(ablate, "load", return_value=(meta, rows)):
            output = io.StringIO()
            with redirect_stdout(output):
                ablate.main(["dummy"])
            counts = json.loads(output.getvalue())["aggregate"]
            self.assertEqual((counts["boards"], counts["legs"]), (1, 2))
            self.assertEqual((counts["held_changed"], counts["score_changed"]), (2, 0))
            rows[0]["A_timeouts"] = "7"
            with self.assertRaisesRegex(ValueError, "Replay mismatch for A_timeouts"):
                ablate.ablate("dummy")

    def test_reject_nonreproducible_trials(self):
        for step, spec in [(None, ["first", "first"]), (300, ["model", "anchor"])]:
            meta = dict(step_ms=step, entrants=spec)
            with patch.object(ablate, "load", return_value=(meta, [])):
                with self.assertRaises(ValueError):
                    ablate.ablate("dummy")
        with self.assertRaises(ValueError):
            ablate.ablate("dummy", jobs=0)
