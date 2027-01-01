"""Run from an environment with crc-arena installed."""
from pathlib import Path
import unittest
from crc_arena.tasks.author import check
from crc_arena.tasks.catalog import pack_from


class Contract(unittest.TestCase):
    def test_contract(self):
        root = Path(__file__).resolve().parent
        engine = check(pack_from(root/'task.json'), root/'engine.py')
        self.assertIn('first', engine.BASELINES)
        self.assertIn('spend', engine.BASELINES)


    def test_hand_scored(self):
        root = Path(__file__).resolve().parent
        engine = check(pack_from(root/'task.json'), root/'engine.py')
        cfg = dict(rounds=5,budget=10)
        players = [engine.policy(name) for name in ('first','spend')]
        result = engine.play(cfg, 7, players, 300)
        self.assertEqual([r['score'] for r in result],[[0,0,5],[1,5,0]])

    def test_overspend_is_zero(self):
        root = Path(__file__).resolve().parent
        engine = check(pack_from(root/'task.json'), root/'engine.py')
        def excessive(view):
            self.assertEqual(set(view), {'t','rounds','rounds_left','left','wins'})
            return {'bid':view['left']+1}
        out = engine.play(dict(rounds=3,budget=3),11,[excessive,engine.policy('first')],300)
        self.assertEqual(out[0],dict(score=[0,0,3],metrics={'invalid':3}))


if __name__ == '__main__':
    unittest.main()
