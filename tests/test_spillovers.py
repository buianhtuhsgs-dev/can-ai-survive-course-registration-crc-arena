import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tools import spillovers as s


EXAMPLES = Path(__file__).resolve().parents[1] / 'examples'


class Spillovers(TestCase):
    def test_focal_and_other_changes_are_disjoint(self):
        row = s.compare([True, False, False, True], [True, True, True, False], 1)
        self.assertEqual(row['other_gains'], [2])
        self.assertEqual(row['other_losses'], [3])
        self.assertEqual(s.deltas(row), (1, 0, 1))
        with self.assertRaises(ValueError):
            s.deltas(dict(row, total_after=2))
        with self.assertRaises(ValueError):
            s.compare([True, False], [True], 0)

    def test_example_reproduces_both_rosters_and_rejects_drift(self):
        index, seat = s.ILLUSTRATION
        rows = []
        for policy in s.PAIR:
            meta, table = s.report.load(EXAMPLES / 'panel' / policy)
            rows.append(next(r for r in table
                             if int(r['board']) == index and int(r['seatA']) == seat))
        job = index, meta['cases'][index], seat, rows
        row, example = s.paired(job)
        saved = json.loads((EXAMPLES / 'spillovers.json').read_text(encoding='utf8'))
        self.assertEqual(example, saved['illustration'])
        self.assertIn(row, saved['paired_legs'])
        self.assertEqual((row['total_before'], row['total_after']), (15, 15))
        self.assertEqual(row['other_gains'], [9, 32])
        self.assertEqual(row['other_losses'], [10, 14])
        for key, expected in [('before', [[], ['MAT'], ['SKILL'], [], []]),
                              ('after', [[], [], [], ['ANA'], ['POL']])]:
            self.assertEqual(len(example[key]), s.N)
            self.assertEqual([example[key][i] for i in [0, 9, 32, 10, 14]], expected)
        rows[1]['B_timeouts'] = '-1'
        with self.assertRaisesRegex(ValueError, 'panel mismatch'):
            s.paired(job)

    def test_summary_accounts_for_both_seats_of_each_public_board(self):
        saved = json.loads((EXAMPLES / 'spillovers.json').read_text(encoding='utf8'))
        rows = saved['paired_legs']
        expected = s.contest.draw(list(s.CORE), s.PER_GROUP, s.SEED)
        self.assertEqual([(r['board'], r['group'], r['seatA']) for r in rows],
                         [(i, group, seat) for i, (group, _) in enumerate(expected)
                          for seat in (0, 1)])
        summary = s.describe(rows)
        self.assertEqual(summary, saved['summary'])
        self.assertEqual(summary['all_after'] - summary['all_before'],
                         summary['focal_after'] - summary['focal_before']
                         + summary['other_gains'] - summary['other_losses'])
        self.assertEqual(summary['same_total_new_people'], 38)

    def test_reject_nonpractice_draw(self):
        with patch.object(s.report, 'load', return_value=({'practice': False}, [])):
            with self.assertRaisesRegex(ValueError, 'unexpected calibration design'):
                s.run(EXAMPLES / 'panel', 1)
