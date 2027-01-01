"""Conformance of the registration adapter to the original adjudicator."""
import json
from pathlib import Path
from unittest import TestCase

from crc_arena.contest import POLICIES, value
from crc_arena.engine import Arena
from crc_arena.new_agents import new_agent
from crc_arena.tasks import registration as task
from crc_arena.worlds import CORE, REGIMES


def cases(name):
    pack = Path(task.__file__).parent / "packs" / (name + ".json")
    return json.loads(pack.read_text(encoding="utf8"))["cases"]


def single_add(obs):
    if obs["last"] == "start":
        sid = next(s["id"] for s in obs["sections"] if s["course"] == "AI")
        return {"op": "add", "id": sid}
    return {"op": "finish"}


class RegistrationPack(TestCase):
    def test_unmodified_scores_and_counters_match_core(self):
        self.assertEqual(task.BASELINES, POLICIES)
        self.assertEqual(tuple(c["group"] for c in cases("registration")), CORE)
        for case in cases("registration"):
            group = case["group"]
            with self.subTest(group=group):
                self.assertEqual(case["config"], {"regime":group})
                expected = Arena(group, 73).run([new_agent("first"), new_agent("adaptive")], 300)
                match = task.play(case["config"], 73, [task.policy("first"), task.policy("adaptive")], 300)
                self.assertEqual(len(match), 2)
                for result, row in zip(expected, match):
                    self.assertEqual(row["score"],list(value(result)))
                    self.assertEqual(row["metrics"],{k:v for k,v in result.items()
                                                     if k not in (*task.SCORE, "held")})

    def test_private_outages_public_minima_and_no_shared_state(self):
        cfg = {"regime":"outage"}
        original = Arena("outage", 54)
        custom = task._arena(dict(cfg, windows=[], minimum_fraction=1, service_ms=42,
                                  releases=0, down=0, lost=0), 54)
        self.assertTrue(original.windows)
        self.assertEqual(custom.windows,[])
        self.assertEqual((custom.cfg.service,custom.cfg.releases),(42,0))
        self.assertEqual((custom.cfg.down,custom.cfg.lost),(0,0))
        for seat in range(2):
            for row in custom.observation(seat)["sections"]:
                old = original.board[row["id"]]
                self.assertEqual(row["min_size"],row["cap"] if old["min_size"] else 0)
        self.assertEqual(Arena("outage",54).board, original.board)
        self.assertEqual(Arena("outage",54).cfg,REGIMES["outage"])
        self.assertNotEqual(original.cfg.service,42)
        self.assertNotEqual(original.board, custom.board)
        self.assertTrue(all(s["min_size"] == 0 for s in
                            task._arena(dict(cfg, minimum_fraction=0),54).board.values()))

    def test_blackout_cases_have_the_same_rules_and_opening_snapshot(self):
        variants = [case["config"] for case in cases("blackout-lab")]
        self.assertEqual(len(variants),3)
        self.assertEqual(len({task.prompt(c,300) for c in variants}),1)
        games = [task._arena(cfg,20) for cfg in variants]
        self.assertEqual(len({tuple(g.windows) for g in games}),3)
        self.assertEqual(len({json.dumps(g.observation(0),sort_keys=True) for g in games}),1)
        self.assertNotEqual(task.prompt(variants[0],300),task.prompt(variants[0],400))

    def test_lost_and_uncommitted_share_the_same_status_but_different_scores(self):
        def exercise(**overrides):
            history = []

            def record(obs):
                history.append(obs)
                return single_add(obs)

            cfg = dict({"regime":"calm","down":0,"lost":0,"windows":[]},**overrides)
            a,_ = task.play(cfg,16,[record,single_add],300)
            return history,a

        committed, kept = exercise(lost=1)
        failed, empty = exercise(windows=[[0,30000]])
        self.assertEqual(committed,failed)
        self.assertEqual(committed[1]["last"],"timeout")
        self.assertGreater(kept["score"][1],0)
        self.assertEqual(empty["score"],[0,0,0])
        self.assertEqual(empty["metrics"]["timeouts"],1)
        self.assertEqual(exercise()[1]["metrics"]["timeouts"],0)

    def test_invalid_configs(self):
        for name in REGIMES:
            task.validate({"regime":name})
        for cfg in [None,{},[],{"regime":[]},{"regime":"unknown"}]:
            with self.assertRaises(ValueError):
                task.validate(cfg)
        for key, bad in {
            "service_ms":(0,30001,1.0,True),
            "down":(-1,1.01,"0",True),
            "lost":(None,float("nan"),float("inf")),
            "releases":(-.1,),
            "minimum_fraction":([1],2),
            "window":([],),
            "windows":(None,{},[1],[[0,1,2]],[[0,0]],[[1,2],[0,1]],[[4,6],[5,7]],
                       [[0,30001]],[[True,2000]],[[1.2,2]],[[i,i+1] for i in range(65)])
        }.items():
            for val in bad:
                with self.subTest(key=key,val=val), self.assertRaises(ValueError):
                    task.validate({"regime":"shift",key:val})
        for step in (False,0,30001,1.5):
            with self.assertRaises(ValueError):
                task.play({"regime":"calm"}, 42, [single_add,single_add], step)
