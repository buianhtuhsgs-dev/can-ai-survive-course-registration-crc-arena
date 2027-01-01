"""One local, mocked chat-completions endpoint. Never use real credentials."""
import json
import os
from http.server import ThreadingHTTPServer
from threading import Thread
import unittest
from unittest.mock import patch

from crc_arena.tasks.connector import ConnectorError, Model
from .test_model_client import Mock, reply


class TestTaskModel(unittest.TestCase):
    def setUp(self):
        server = self.server = ThreadingHTTPServer(('127.0.0.1', 0), Mock)
        server.received, server.responses = [], []
        Thread(target=server.serve_forever, args=(.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f'http://127.0.0.1:{server.server_port}'
        env = patch.dict(os.environ, {
            'CRC_A_URL': base+'/a', 'CRC_A_MODEL':'model-a', 'CRC_A_KEY':'key-a',
            'CRC_B_URL': base+'/b', 'CRC_B_MODEL':'model-b', 'CRC_B_KEY':'key-b',
            'PRIVATE_SEED':'NOT_FOR_PLAYERS',
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_fresh_sessions_and_arbitrary_objects(self):
        self.server.responses = [reply('{"choose":[true,1,null,"ế"]}')]*4
        a, b = Model('A','Prompt A'), Model('B','Prompt B')
        obs = {'visible':['only-A',3.2]}
        answer = a(obs)
        self.assertEqual(answer, {'choose':[True,1,None,'ế']})
        obs['visible'].clear()
        answer.clear()
        b({'ticket':'only-B'})
        a({'round':2})
        fresh = Model('A','Prompt A')
        fresh({'visible':'new-game'})
        self.assertEqual(a.usage, dict(calls=2, metered_calls=2,
                                      prompt_tokens=20, completion_tokens=6))
        self.assertEqual([b.usage['calls'],fresh.usage['calls']], [1,1])
        self.assertEqual(len(self.server.received),4)
        for (path,auth,body), seat in zip(self.server.received,'abaa'):
            self.assertEqual((path,auth,body['model']),('/'+seat,'Bearer key-'+seat,'model-'+seat))
            self.assertEqual(set(body),{'messages','model','stream'})
            self.assertFalse(body['stream'])
            self.assertEqual(body['messages'][0],dict(role='system',content='Prompt '+seat.upper()))
            self.assertNotIn('key-', json.dumps(body))
            self.assertNotIn('NOT_FOR_PLAYERS', json.dumps(body))
            self.assertNotIn('only-A' if seat=='b' else 'only-B', json.dumps(body))
        prior = self.server.received[2][2]['messages']
        self.assertEqual(json.loads(prior[1]['content']),{'visible':['only-A',3.2]})
        self.assertEqual(json.loads(prior[2]['content']),{'choose':[True,1,None,'ế']})
        self.assertEqual(len(self.server.received[-1][2]['messages']),2)

    def test_history_keeps_first_and_recent_pairs(self):
        self.server.responses = [reply('{"op":"wait"}')]*14
        model = Model('A','rules')
        for t in range(14):
            model({'tick':t})
        messages = self.server.received[-1][2]['messages']
        self.assertEqual(len(messages),18)
        self.assertEqual([json.loads(r['content'])['tick'] for r in messages if r['role']=='user'],
                         [0,*range(6,14)])

    def test_malformed_action_costs_one_call(self):
        self.server.responses = [reply(v) for v in [
            '[]','wrong','{"duplicate":0,"duplicate":1}','null',None,'{"x":1e999}',
            '{"n":NaN}', '{"x":"\\ud800"}',
        ]] + [reply('{}',tool_calls=[{}]),reply('{"x":1}',refusal='no')]
        count = len(self.server.responses)
        model = Model('A','rules')
        for _ in range(count):
            self.assertEqual(model({'t':0}),{})
        self.assertEqual(len(self.server.received),count)
        self.assertEqual(model.usage['calls'],count)
        self.assertEqual(model.usage['metered_calls'],count)

    def test_provider_fault_is_not_model_output(self):
        for raw in [None,b'bad',b'{"error":"private detail"}',b'{"choices":[]}',
                    b'{"choices":[{"message":{}}]}']:
            self.server.responses = [raw]
            model = Model('A','rules')
            with self.assertRaises(ConnectorError) as err:
                model({'t':0})
            self.assertNotIn('private',str(err.exception))
            self.assertNotIn('key-a',str(err.exception))
            self.assertEqual(model.usage['calls'],1)
        self.assertEqual(len(self.server.received),5)
        with patch('crc_arena.tasks.connector.post',side_effect=RuntimeError('key-a')):
            with self.assertRaises(ConnectorError) as err:
                model({})
            self.assertNotIn('key-a',str(err.exception))

    def test_reject_invalid_config_or_observation_before_post(self):
        for key,value in [('URL','file:///private'),('URL','http://example.com'),
                          ('URL','https://user:psw@example.com/a'),
                          ('URL','http://127.0.0.1/\nnext'),('KEY','key\nheader'),
                          ('MODEL','')]:
            with patch.dict(os.environ, {'CRC_A_'+key:value}):
                with self.assertRaises(ConnectorError):
                    Model('A','rules')
        for side,prompt in [('X','ok'),('A',' '),('A',None)]:
            with self.assertRaises(ConnectorError):
                Model(side,prompt)
        model = Model('A','rules')
        for bad in [[], None, {4:'oops'}, {'s':float('nan')}, {'k':[(1,2)]}]:
            with self.assertRaises(ConnectorError):
                model(bad)
        self.assertEqual(self.server.received, [])
        self.assertEqual(model.usage['calls'],0)

    def test_partial_telemetry(self):
        self.server.responses = [
            b'{"choices":[{"message":{"content":"{}"}}]}',
            b'{"choices":[{"message":{"content":"{}"}}],"usage":{"completion_tokens":true,"prompt_tokens":1}}',
            reply('{}')]
        model = Model('B','rules')
        for _ in range(3):
            model({})
        self.assertEqual(model.usage,dict(calls=3,metered_calls=1,prompt_tokens=10,completion_tokens=3))

    def test_limits_applied_before_history(self):
        self.server.responses = [reply(json.dumps({'bad':'x'*17000})), reply('{}')]
        player = Model('A','bounded')
        self.assertEqual(player({'turn':1}),{})
        player({'turn':2})
        self.assertEqual(self.server.received[1][2]['messages'][-2]['content'],'{}')
