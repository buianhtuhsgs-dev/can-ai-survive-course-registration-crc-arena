"""Exercise API opt-in, accounting and replay through the complete task judge."""
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

from crc_arena.tasks import catalog, judge
from crc_arena.tasks.connector import ConnectorError
from .test_model_client import Mock, reply


class ModelRun(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'run'
        server = self.server = ThreadingHTTPServer(('127.0.0.1', 0), Mock)
        server.received, server.responses = [], [reply('{"op":"finish"}')] * 2
        Thread(target=server.serve_forever, args=(.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        env = patch.dict(os.environ, dict(
            CRC_A_MODEL='local-model',
            CRC_A_URL=f'http://127.0.0.1:{server.server_port}/chat',
            CRC_A_KEY='server-test-key',
        ), clear=True)
        env.start()
        self.addCleanup(env.stop)

    def prepare(self, limit=2):
        pack = catalog.pack_from('dispatch')
        pack['id'] = 'tiny-test'
        pack['cases'] = pack['cases'][:1]
        return judge.prepare(self.path, pack, ['model','first'], 1, 1, 300, 42, None, limit)

    def test_opt_in_mirrored_and_offline_replay(self):
        pledge = self.prepare()
        with self.assertRaises(ValueError):
            judge.launch(self.path, pledge)
        self.assertFalse(self.server.received)
        report = judge.launch(self.path, pledge, allow_model=True)
        summary = report['overall']
        self.assertEqual(summary['legs'], 2)
        self.assertEqual(summary['A']['known_usage'], dict(
            calls=2, metered_calls=2, prompt_tokens=20, completion_tokens=6))
        self.assertEqual(summary['B']['known_usage'], {})
        self.assertEqual(len(self.server.received), 2)
        for _, auth, body in self.server.received:
            self.assertEqual(auth, 'Bearer server-test-key')
            self.assertEqual(len(body['messages']), 2)
            obs = json.loads(body['messages'][1]['content'])
            self.assertIn('orders', obs)
            self.assertFalse(set(obs) & {'seed','group','opponent_actions','future','pointA'})
        for f in self.path.iterdir():
            self.assertNotIn('server-test-key', f.read_text(encoding='utf8'))
        log = self.path/'legs.jsonl'
        rows = [json.loads(s) for s in log.read_text(encoding='utf8').splitlines()]
        self.assertEqual([r['seatA'] for r in rows], [0, 1])
        self.assertTrue(all(r['turns'][0][0]['action']=={'op':'finish'} for r in rows))
        with patch.dict(os.environ, {}, clear=True), patch(
                'crc_arena.tasks.connector.post', side_effect=AssertionError('unexpected model call')) as post:
            self.assertEqual(judge.verify(self.path), report)
            rows[1]['turns'][0][0]['view'] = '0'*64
            log.write_text(''.join(catalog.canonical(r)+'\n' for r in rows),encoding='utf8')
            with self.assertRaises(ValueError):
                judge.verify(self.path)
            post.assert_not_called()

    def assert_aborted(self, expected_legs):
        self.assertFalse((self.path/'summary.json').exists())
        self.assertFalse((self.path/'reveal.json').exists())
        info = catalog.read_json(self.path/'aborted.json')
        self.assertEqual(info['completed_legs'],expected_legs)
        self.assertEqual(info['model_attempts'],1)
        self.assertEqual(len(self.server.received),1)
        with self.assertRaises(ValueError):
            judge.verify(self.path)

    def test_budget_is_shared_across_both_seats(self):
        pledge = self.prepare(limit=1)
        with self.assertRaisesRegex(ConnectorError,'budget'):
            judge.launch(self.path, pledge, allow_model=True)
        self.assert_aborted(1)

    def test_provider_failure_aborts_without_score(self):
        self.server.responses = [b'{"error":"broken service"}']
        pledge = self.prepare()
        with self.assertRaises(ConnectorError):
            judge.launch(self.path, pledge, allow_model=True)
        self.assert_aborted(0)

    def test_offline_verification_fails_closed_on_null(self):
        pledge = self.prepare()
        judge.launch(self.path,pledge,allow_model=True)
        path = self.path/'legs.jsonl'
        original = json.loads(path.read_text().splitlines()[0])
        for row in (None, {}, dict(original,turns=[None, []]), dict(original,usage=[])):
            path.write_text(json.dumps(row)+'\n')
            with patch('crc_arena.tasks.connector.post') as post, self.assertRaises(ValueError):
                judge.verify(self.path)
            post.assert_not_called()
        self.assertEqual(len(self.server.received),2)
