"""Integrity and paired-inference regressions for CRC Arena reports."""
import csv
import io
import json
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase

from crc_arena.contest import block, hash_obj, metadata, save
from crc_arena.report import USAGE, _track, analyze, load, main, report
from crc_arena.worlds import DEADLINE, DIAGNOSTIC


class Integrity(TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.csv = self.folder / "duels.csv"
        cases = [["calm", 541], ["mixed", 542], [DIAGNOSTIC[0], 543]]
        spec = ["first", "random"]
        self.meta = metadata(spec, cases, 1, DEADLINE)
        data = [block((i, case, spec, 1, DEADLINE, False)) for i, case in enumerate(cases)]
        save(self.folder, self.meta, data)
        self.manifest()
        with self.csv.open(encoding="utf8", newline="") as f:
            self.rows = list(csv.DictReader(f))

    def manifest(self):
        (self.folder / "reveal.json").write_text(json.dumps(self.meta), encoding="utf8")
        (self.folder / "commitment.txt").write_text(hash_obj(self.meta), encoding="utf8")

    def write(self, rows):
        with self.csv.open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    def test_tracks_cli_and_empty_denominators(self):
        # With one decision consuming the entire budget neither player can register.
        meta, rows = load(self.folder)
        self.assertEqual((meta, rows), (self.meta, self.rows))
        data = analyze(self.folder)
        self.assertEqual(set(data["tracks"]), {"core", "transfer", "diagnostic"})
        for t in data["tracks"].values():
            self.assertEqual((t["worlds"], t["legs"], t["draws"]), (1, 2, 2))
            self.assertEqual((t["point_rate_A"], t["completion_delta"]), (.5, 0))
            self.assertIsNone(t["point_rate_A_ci95"])
            self.assertIsNone(t["completion_delta_ci95"])
            self.assertIsNone(t["A"]["quality_if_complete"])
            self.assertIsNone(t["B"]["timeout_rate"])
            self.assertNotIn("calls", t["A"])
        out = io.StringIO()
        with redirect_stdout(out):
            main([str(self.folder), "--json"])
        self.assertEqual(json.loads(out.getvalue()), data)
        self.assertNotIn("cases", data)
        self.assertIn("Demo only", report(self.folder))

    def test_missing_duplicate_and_wrong_coordinates(self):
        for rows in (self.rows[:-1], [self.rows[0], *self.rows[:-1]]):
            self.write(rows)
            with self.assertRaises(ValueError):
                load(self.folder)
        for key, value in (("seatA", 2), ("board", 9), ("repeat", 1), ("group", "mixed")):
            self.write([dict(self.rows[0], **{key: value}), *self.rows[1:]])
            with self.assertRaises(ValueError):
                load(self.folder)

    def test_duplicate_world_wrong_digest_and_unbalanced_groups(self):
        (self.folder / "commitment.txt").write_text("0" * 64)
        with self.assertRaisesRegex(ValueError, "commitment"):
            load(self.folder)
        old = self.meta["cases"]
        for cases, error in ((old + [old[0]], "duplicate world"),
                             (old + [["calm", 89], ["rush", 44]], "unbalanced"),
                             ([["oops", 23]], "invalid case")):
            self.meta["cases"] = cases
            self.manifest()
            with self.assertRaisesRegex(ValueError, error):
                load(self.folder)
        self.meta["cases"] = old
        self.meta["files"]["report.py"] = "0" * 64
        self.manifest()
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            load(self.folder)

    def test_reject_bad_cells_even_with_internally_consistent_scores(self):
        for key, value in (
                ("A_quality", "NaN"), ("A_quality", "0.25"), ("B_earned", "Infinity"),
                ("A_complete", 2), ("A_held", "S0000"), ("A_coverage", 0.5),
                ("B_invalid", -1), ("B_invalid", 2), ("A_timeouts", 1),
                ("B_full", 1), ("A_actions", 0), ("B_requests", "1.0"),
                ("A_think_ms", 1), ("A_calls", 1), ("B_fault", "connector"),
                ("A_lost_cancel", 1), ("pointA", 1), ("pointA", "NaN")):
            with self.subTest(key=key, value=value):
                self.write([dict(self.rows[0], **{key: value}), *self.rows[1:]])
                with self.assertRaises(ValueError):
                    load(self.folder)

    def test_duplicate_columns_and_missing_cells(self):
        text = self.csv.read_text(encoding="utf8")
        self.csv.write_text("board," + text, encoding="utf8")
        with self.assertRaisesRegex(ValueError, "columns"):
            load(self.folder)
        self.csv.write_text(text.rstrip(",\n") + "\n", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "cells"):
            load(self.folder)

    def model(self):
        self.meta["entrants"][0] = "model"
        self.meta["names"][0] = "mock"
        self.manifest()
        for i, r in enumerate(self.rows):
            r.update(A_calls=1, A_metered_calls=i % 2, A_prompt_tokens=11 * (i % 2),
                     A_completion_tokens=5 * (i % 2), A_invalid=i % 2)

    def test_incomplete_metering_and_bad_usage(self):
        self.model()
        self.write(self.rows)
        p = analyze(self.folder)["tracks"]["core"]["A"]
        self.assertEqual([p[k] for k in USAGE], [2, 1, 11, 5])
        self.assertEqual(p["invalid_rate"], .5)
        for patch in (dict(A_prompt_tokens=-1), dict(A_calls=0), dict(A_metered_calls=2),
                      dict(A_completion_tokens=1), dict(A_calls=""), dict(A_fault="other")):
            self.write([dict(self.rows[0], **patch), *self.rows[1:]])
            with self.assertRaises(ValueError):
                load(self.folder)

    def test_any_fault_suppresses_comparisons_but_retains_all_legs(self):
        self.model()
        self.rows[0].update(A_fault="connector", **{"A_" + k: "" for k in USAGE})
        self.write(self.rows)
        result = analyze(self.folder)
        self.assertFalse(result["fault_free"])
        self.assertEqual(result["tracks"]["core"]["A"]["fault_rate"], .5)
        self.assertEqual(result["tracks"]["core"]["A"]["calls"], 1)
        for t in result["tracks"].values():
            self.assertEqual(t["legs"], 2)
            self.assertIsNone(t["point_rate_A"])
            self.assertIsNone(t["completion_delta"])
        self.assertIn("INVALID FOR RANKING", report(self.folder))
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            main([str(self.folder)])
        self.assertEqual(stopped.exception.code, 1)


class PairedAnalysis(TestCase):
    @staticmethod
    def synthetic(repeats, swap=False):
        # The first stratum has five all-win and five all-loss worlds.
        # Every leg in the second stratum is a tie with two completed plans.
        groups = ("calm", "rush")
        cases = [[g, k] for g in groups for k in range(10)]
        meta = dict(cases=cases, entrants=["random", "first"])
        rows = []
        for i, (g, k) in enumerate(cases):
            for _ in range(repeats):
                for seat in range(2):
                    a = seat if swap else int(k < 5)
                    scores = (a, 1 - a) if g == "calm" else (1, 1)
                    row = dict(board=i, pointA=(1 + scores[0] - scores[1]) / 2)
                    for s, complete in zip("AB", scores):
                        fields = dict(complete=complete, quality=.75 if complete else .9,
                                      earned=.75 * complete, coverage=1 if complete else .5,
                                      actions=10, requests=9, invalid=0, full=0, timeouts=1,
                                      lost_cancel=0, think_ms=3000, fault="")
                        row.update({s + "_" + k: v for k, v in fields.items()})
                    rows.append(row)
        return _track(meta, rows, groups, True)

    def test_repeating_legs_never_inflates_sample_size(self):
        once, thrice = self.synthetic(1), self.synthetic(3)
        self.assertEqual((thrice["worlds"], thrice["legs"]), (20, 120))
        self.assertEqual((once["wins"], once["draws"], once["losses"]), (10, 20, 10))
        self.assertEqual(once["point_rate_A_ci95"], thrice["point_rate_A_ci95"])
        self.assertEqual(once["completion_delta_ci95"], thrice["completion_delta_ci95"])
        # Both metrics must use the same draws of paired worlds.
        for x, d in zip(once["point_rate_A_ci95"], once["completion_delta_ci95"]):
            self.assertAlmostEqual(d, 2 * x - 1)
        self.assertLess(once["point_rate_A_ci95"][0], .5)
        self.assertGreater(once["point_rate_A_ci95"][1], .5)
        p = once["A"]
        self.assertEqual((p["complete"], p["reliability"], p["quality_if_complete"]),
                         (.75, .75, .75))
        self.assertEqual((p["coverage"], p["earned"]), (.875, .5625))

    def test_seat_effect_never_inflates_uncertainty(self):
        result = self.synthetic(2, swap=True)
        self.assertEqual(result["point_rate_A_ci95"], [.5, .5])
        self.assertEqual(result["completion_delta_ci95"], [0, 0])
        self.assertEqual(result["A"]["reliability"], .5)
        self.assertEqual(result["A"]["complete"], .75)
