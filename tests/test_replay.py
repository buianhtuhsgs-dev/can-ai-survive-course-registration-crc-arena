"""Judge and CLI acceptance tests, using only the loopback model stub."""
import csv
from contextlib import redirect_stdout, redirect_stderr
from http.server import ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import tempfile
import threading
from unittest import TestCase
from unittest.mock import patch
from crc_arena.__main__ import main
from crc_arena.report import load, analyze
from crc_arena.replay import verify, export
from crc_arena.viewer import render
from .test_model_client import Mock, reply


class Acceptance(TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)/'match'

    def duel(self,*opts):
        self.invoke('duel','first','adaptive','--groups','churn','--out',str(self.folder),*opts)

    def invoke(self,*argv):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            main(list(argv))

    def test_two_phase(self):
        d = self.folder
        self.duel('--seal')
        self.assertFalse((d/'duels.csv').exists())
        self.assertFalse((d/'reveal.json').exists())
        pledge = (d/'commitment.txt').read_text().strip()
        args = ('launch',str(d),'--expect')
        with self.assertRaises(SystemExit):
            self.invoke(*args,'1'*64)
        self.invoke(*args,pledge)
        self.invoke('verify',str(d),'--expect',pledge)
        with self.assertRaises(SystemExit):
            self.invoke(*args,pledge)
        self.assertFalse((d/'private.json').exists())

    def test_wall_replay_and_tamper(self):
        self.duel('--wall')
        d = self.folder
        self.assertEqual(verify(d),2)
        trace = d/'audit_0_0_0.json'
        data = json.loads(trace.read_text())
        data[0]['cost'] += 1
        trace.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            verify(d)
        trace.unlink()
        with self.assertRaises(FileNotFoundError):
            verify(d)

    def test_consistent_but_false_trace(self):
        self.duel('--fixed','300','--audit')
        d = self.folder
        trace = d/'audit_0_0_0.json'
        data = json.loads(trace.read_text())
        data[0]['obs']['t'] = 9
        trace.write_text(json.dumps(data))
        load(d)  # terminal checks alone cannot detect this edit
        with self.assertRaises(ValueError):
            verify(d)

    def test_summary_counters_not_trusted(self):
        self.duel()
        d = self.folder
        _,rows = load(d)
        # Plausible modified count still obeys bounds.
        rows[0]['A_actions'] = str(int(rows[0]['A_actions'])+1)
        rows[0]['A_think_ms'] = str(int(rows[0]['A_think_ms'])+300)
        with (d/'duels.csv').open('w', newline='') as f:
            w = csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
        load(d)
        with self.assertRaises(ValueError):
            verify(d)

    def test_curated_example(self):
        d = self.folder
        self.invoke('demo','--out',str(d))
        with (d/'diagnostics.csv').open() as f:
            rows = list(csv.DictReader(f))
        b = rows[1]
        self.assertEqual((b['omega_initial'],b['zero_background'],b['revivals'],
                          b['lost_success']),('2780','3','2','2'))
        payload = export(d,d/'second.html',seat=1)
        self.assertEqual(payload['points'],[0,1])
        self.assertEqual(payload['frames'][0]['op'],'start')
        last = payload['frames'][-1]
        self.assertEqual(last['op'],'settle')
        self.assertEqual([s['omega'] for s in last['states']],[0,1])
        self.assertNotIn('</script><script>alert',render({'names':['</script><script>alert']}))

    def test_model_adapter_offline_replay(self):
        server = ThreadingHTTPServer(('127.0.0.1',0), Mock)
        server.received = []
        server.responses = [reply('oops'),reply('{"op":"finish"}')]*2
        threading.Thread(target=server.serve_forever,args=(.01,),daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        env = dict(CRC_A_MODEL='test-bot',CRC_A_URL=f'http://127.0.0.1:{server.server_port}/',
                   CRC_A_KEY='test-secret-key')
        d = self.folder
        with patch.dict(os.environ,env):
            self.invoke('duel','model','first','--groups','scarce','--out',str(d))
        server.shutdown()
        self.assertEqual(verify(d),2)
        self.assertTrue(analyze(d)['fault_free'])
        self.assertEqual(analyze(d)['tracks']['core']['A']['invalid'],2)
        self.assertEqual(len(server.received),4)
        self.assertTrue(all('test-secret-key' not in p.read_text() for p in d.iterdir()))
