"""Independent finite checks for exact feasible extensions and threshold rules."""
from itertools import product
import random
from unittest import TestCase

from crc_arena.engine import Arena
from crc_arena.opportunity import Plans
from crc_arena.scoring import PROFILES, quality
from crc_arena.worlds import DEADLINE, N


def tiny(domains):
    courses = [{'id':c, 'weight':1} for c in domains]
    board = {f'{c}{k}': dict(course=c, slots=slots, min_size=0, cap=2)
             for c, choices in domains.items() for k, slots in enumerate(choices)}
    return courses, board


class TestOpportunity(TestCase):
    def test_hundred_fragile_two_independent(self):
        courses, board = tiny({'X':[[0]], 'Y':[[i] for i in range(1,11)],
                              'Z':[[i] for i in range(11,21)]})
        x = Plans(courses, board, PROFILES[0])
        free = dict.fromkeys(board, 2)
        free['X0'] = 1
        m = x.measure(set(), free)
        self.assertEqual((m['omega'],m['critical']), (100,['X0']))
        free['X0'] = 0
        self.assertEqual(x.measure(set(), free)['omega'], 0)
        self.assertEqual(x.measure({'X0'},free)['omega'], 100)
        c, b = tiny({'A':[[0],[1]],'B':[[1],[0]]})
        y = Plans(c,b,PROFILES[1])
        m = y.measure(set(),dict.fromkeys(b,1))
        self.assertEqual((m['omega'],m['critical']), (2,[]))

    def test_repair_and_full_held(self):
        c, b = tiny({'A':[[0],[1]],'B':[[0]]})
        idx = Plans(c,b,PROFILES[0])
        free = dict.fromkeys(b,1)
        self.assertEqual(idx.measure({'A0'}, free)['omega'],0)
        free['A0'] += 1
        self.assertEqual(idx.measure(set(),free)['omega'],1)
        self.assertEqual(idx.measure(set(),free,True)['omega'],0)
        self.assertEqual(idx.measure({'A1','B0'}, dict.fromkeys(b,0), True)['omega'],1)

    def test_last_seat_can_be_uncontestable(self):
        g = Arena('scarce',72)
        sid = next(s for s in g.sids if g.board[s]['course']=='AI')
        for i in range(1,N):
            self.assertEqual(g.apply(i,'add',sid),'ok')
        idx = Plans(g.courses,g.board,g.pref)
        self.assertIn(sid,idx.measure(set(),g.free)['critical'])
        self.assertTrue(all(g.apply(i,'add',sid)=='duplicate' for i in range(1,N)))

    def test_threshold_equality_and_late_drop(self):
        for delta,drop in [(-1,False),(0,False),(0,True)]:
            g = Arena('threshold',71)
            s = next(k for k in g.sids if g.board[k]['min_size']>1)
            count = g.board[s]['min_size'] + delta
            for i in range(count):
                self.assertEqual(g.apply(i,'add',s),'ok')
            if drop:
                g.t = DEADLINE-1
                self.assertEqual(g.apply(count-1,'drop',s),'ok')
            result = g.settle()[0]
            self.assertEqual(result['lost_cancel'],int(delta<0 or drop))
            self.assertEqual(s in g.cancelled,bool(delta<0 or drop))

    def test_bruteforce(self):
        # Independent itertools product over 120 noisy small instances.
        r = random.Random(57)
        for _ in range(120):
            c,b = tiny({cid:[r.sample(range(9),r.choice((1,2))) for _ in range(3)]
                        for cid in 'ABCD'})
            for s in b.values():
                s['min_size'] = r.choice([0,0,2])
            held = {r.choice(list(b))} if r.random()<.5 else set()
            free = {s:r.randrange(2 if s in held else 3) for s in b}
            plans = []
            for ids in product(*[[s for s in b if b[s]['course']==a['id']] for a in c]):
                if not held.issubset(ids) or any(not free[s] for s in set(ids)-held):
                    continue
                slots = [t for s in ids for t in b[s]['slots']]
                if len(set(slots))==len(slots):
                    safe = all(2-free[s]+(s not in held)>=b[s]['min_size'] for s in ids)
                    plans.append((set(ids),safe,quality(slots,PROFILES[0])))
            m = Plans(c,b,PROFILES[0]).measure(held,free)
            self.assertEqual(m['omega'],len(plans))
            self.assertEqual(m['safe'],sum(safe for _,safe,_ in plans))
            self.assertEqual(m['best_q'],max((q for _,_,q in plans),default=None))
            shared = set.intersection(*(p[0] for p in plans)) if plans else set()
            self.assertEqual(m['critical'],sorted(s for s in shared-held if free[s]==1))
