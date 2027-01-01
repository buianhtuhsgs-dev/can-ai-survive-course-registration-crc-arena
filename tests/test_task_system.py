"""Cross-engine acceptance checks for the task SDK and sealed matches."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from crc_arena.tasks import author, catalog, judge
from crc_arena.tasks.analysis import intervals
from crc_arena.tasks.__main__ import main


class TaskSystem(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.path = self.base/'game'
        self.pack = catalog.pack_from('dispatch')

    def setup_run(self, pack=None, repeats=1):
        return judge.prepare(self.path, pack or self.pack,['first','nearest'],2,repeats,300,12,None,200)

    def test_seal_and_both_seats(self):
        digest = self.setup_run(repeats=2)
        self.assertFalse((self.path/'reveal.json').exists())
        with self.assertRaisesRegex(ValueError,'commitment'):
            judge.launch(self.path,'0'*64)
        result = judge.launch(self.path,digest)
        self.assertEqual(result['overall']['blocks'],2)
        self.assertEqual(result['overall']['legs'],24)
        self.assertIsNone(result['overall']['points_A_ci95'])
        self.assertFalse((self.path/'private.json').exists())
        self.assertEqual(judge.verify(self.path,expected=digest),result)
        with self.assertRaises(ValueError):
            judge.launch(self.path,digest)

    def test_invalid_metadata_and_duplicate_conditions(self):
        for key,value in [('schema',True),('engine','some_path.py'),('id','../path'),
                          ('version','1'),('cases',[]),('title','bad\nname')]:
            with self.assertRaises(ValueError):
                self.setup_run(dict(self.pack,**{key:value}))
        clone = deepcopy(self.pack)
        clone['id'] = 'another-task'
        clone['cases'][0]['config'] = clone['cases'][1]['config']
        with self.assertRaises(ValueError):
            self.setup_run(clone)
        with self.assertRaises(ValueError):
            self.setup_run(dict(self.pack,other='seed'))
        malformed = self.base/'bad.json'
        malformed.write_text('{"x":1,"x":2}')
        with self.assertRaises(ValueError):
            catalog.pack_from(malformed)
        self.assertFalse(self.path.exists())

    def test_observations_and_actions_detached(self):
        original = {'items':[{'n':22}]}
        returned = {'a':[1]}
        def meddle(obs):
            obs['items'].clear()
            return returned
        c = judge.Channel(meddle,None,[0])
        actual = c(original)
        actual['a'].clear()
        returned['a'].clear()
        self.assertEqual(c.turns[0]['action'], {'a':[1]})
        self.assertEqual(original['items'],[{'n':22}])
        with self.assertRaisesRegex(ValueError,'reserved'):
            c({'items':[{'seed':1}]})
        for invalid in [{'a':float('inf')},[], {'x':'a'*16385}]:
            self.assertEqual(catalog.normalize(invalid),{})

    def test_duplicate_missing_and_tampered_rows(self):
        pledge = self.setup_run()
        judge.launch(self.path,pledge)
        log = self.path/'legs.jsonl'
        rows = log.read_text().splitlines()
        forged = json.loads(rows[0])
        forged['pointA'] = -1
        for wrong in [rows[:-1],rows+[rows[0]],[rows[1]]+rows[1:],
                      [json.dumps(forged)]+rows[1:]]:
            log.write_text('\n'.join(wrong)+'\n')
            with self.assertRaises(ValueError):
                judge.verify(self.path)
        log.write_text('\n'.join(rows)+'\n')
        (self.path/'summary.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'summary'):
            judge.verify(self.path)

    def test_custom_requires_explicit_trust_and_exact_source(self):
        folder = self.base/'kit'
        author.scaffold(folder,'permit-demo','custom')
        plugin = folder/'engine.py'
        txt = 'from __future__ import annotations\nfrom dataclasses import dataclass\n'
        txt += '@dataclass\nclass Award:\n    bid: int\n'
        plugin.write_text(txt+plugin.read_text())
        pack = catalog.pack_from(folder/'task.json')
        with self.assertRaisesRegex(ValueError,'trust-engine'):
            author.check(pack)
        author.check(pack,plugin)
        pledge = judge.prepare(self.path,pack,['first','spend'],1,1,300,13,plugin,20)
        judge.launch(self.path,pledge,plugin)
        self.assertEqual(judge.verify(self.path,plugin)['overall']['legs'],2)
        with self.assertRaises(ValueError):
            judge.verify(self.path)
        plugin.write_text('raise AssertionError("must check digest first")')
        with self.assertRaisesRegex(ValueError,'different judge'):
            judge.verify(self.path,plugin)

    def test_data_pack_never_executes_a_sibling(self):
        folder = self.base/'scenario'
        author.scaffold(folder,'busy','dispatch')
        (folder/'engine.py').write_text('raise AssertionError("unexpected import")')
        with redirect_stdout(io.StringIO()):
            main(['check',str(folder/'task.json')])
        with self.assertRaises(FileExistsError):
            author.scaffold(folder,'busy','dispatch')

    def test_control_and_resampling(self):
        pledge = judge.prepare(self.path,self.pack,['first','first'],10,1,300,17,None,12)
        r = judge.launch(self.path,pledge)['overall']
        self.assertEqual(r['points_A_ci95'],[.5,.5])
        self.assertEqual(r['completion_delta_ci95'],[0.,0.])
        self.assertEqual(r['blocks'],10)
        self.assertEqual(r['legs'],60)
        self.assertIsNone(intervals([(1.,.5)]*9))

    def test_config_mutation_and_nonfinite_score_rejected(self):
        with patch.object(catalog.dispatch,'validate',lambda d:d.update(batch=0)):
            with self.assertRaisesRegex(ValueError,'changed'):
                catalog.load_engine(self.pack)
        for score in [[1,2,float('nan')],[2,1,1],[True,1,1],[1]]:
            with self.assertRaises(ValueError):
                judge.validate_result(dict(score=score,metrics={}),catalog.dispatch)

    def test_list_shows_untrusted_engine_as_data(self):
        folder = self.base/'outside'
        author.scaffold(folder,'other','custom')
        (folder/'engine.py').write_text('raise AssertionError("do not run")')
        with redirect_stdout(io.StringIO()) as text:
            main(['list','--directory',str(self.base)])
        self.assertIn('Custom engine (no code loaded)',text.getvalue())

    def test_protect_official_ids(self):
        edited = dict(self.pack, title='Same ID with changed rules')
        with self.assertRaisesRegex(ValueError, 'reserved'):
            catalog.load_engine(edited)
