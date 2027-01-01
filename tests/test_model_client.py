"""Offline connector tests. Bind only an ephemeral IPv4 loopback port."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
import threading
import unittest
from crc_arena import model_client as mc


def view(t):
    return dict(t=t, deadline=30000, last='start' if not t else 'ok', online=True,
                snapshot_at=t, held=[], seed='HIDDEN', stratum='HIDDEN',
                preferences=dict(early=.2, late=.2, overload=.2, gap=.2, days=.2, debug='HIDDEN'),
                courses=[dict(id='x', name='Thử', weight=3, witness='HIDDEN')],
                sections=[dict(id='α-1', course='x', slots=[3, 4], cap=4, min_size=0,
                               free=4-t, private='HIDDEN')])


def reply(content, **extra):
    return mc.compact(dict(choices=[dict(message=dict(content=content, **extra))],
                           usage=dict(prompt_tokens=10, completion_tokens=3))).encode()


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.received.append((self.path, self.headers.get('Authorization'), body))
        result = self.server.responses.pop(0)
        self.send_response(302 if result is None else 200)
        if result is None:
            self.send_header('Location', '/redirect')
        self.end_headers()
        self.wfile.write(result or b'')


class TestModelClient(unittest.TestCase):
    def setUp(self):
        server = self.mock = ThreadingHTTPServer(('127.0.0.1', 0), Mock)
        server.received, server.responses = [], []
        self.env = dict(CRC_URL='http://127.0.0.1:%d/v1/chat?test=1' % server.server_port,
                        CRC_MODEL='test', CRC_KEY='private-token', CRC_USAGE='1')
        t = threading.Thread(target=server.serve_forever, args=(.01,), daemon=True)
        t.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

    def launch(self, replies):
        self.mock.responses = replies
        n = len(replies)
        data = StringIO(''.join(mc.compact(view(i))+'\n' for i in range(n)))
        out, err = StringIO(), StringIO()
        mc.play(self.env, 'Exact prompt\n', data, out, err)
        self.assertEqual(len(out.getvalue().splitlines()), n)
        return [json.loads(x) for x in out.getvalue().splitlines()], err.getvalue()

    def test_history_privacy_and_usage(self):
        move = dict(op='add', id='α-1')
        actions, log = self.launch([reply(mc.compact(move)), reply('{"op":"finish"}')])
        self.assertEqual(actions, [move, {'op':'finish'}])
        path, token, request = self.mock.received[-1]
        self.assertEqual((path, token), ('/v1/chat?test=1', 'Bearer private-token'))
        self.assertEqual(set(request), {'model','messages','stream'})
        h = request['messages']
        self.assertEqual(h[0], {'role':'system', 'content':'Exact prompt\n'})
        self.assertEqual(json.loads(h[1]['content'])['free'], {'α-1':4})
        self.assertEqual(json.loads(h[2]['content']), move)
        self.assertEqual(json.loads(h[3]['content'])['sections'][0]['free'], 3)
        self.assertNotIn('HIDDEN', mc.compact(request))
        self.assertNotIn('private-token', log)
        self.assertEqual(json.loads(log.splitlines()[-1]), dict(calls=2, metered_calls=2,
                         prompt_tokens=20, completion_tokens=6, invalid=0))
        self.env['CRC_CLOCK'] = '300 ms'
        self.env.pop('CRC_USAGE')
        self.env.pop('CRC_KEY')
        _, log = self.launch([reply('{"op":"sync"}')])
        self.assertEqual(log, '')
        self.assertIsNone(self.mock.received[-1][1])
        self.assertEqual(len(self.mock.received[-1][2]['messages']), 2)
        self.assertEqual(self.mock.received[-1][2]['messages'][0]['content'], '300 ms\nExact prompt\n')

    def test_invalid_is_charged_once(self):
        actions, _ = self.launch([reply('no json'), reply('{"op":"sync"} {}'),
                                  reply('{"op":"sync","op":"wait"}'),
                                  reply('{"op":"sync"}', tool_calls=[{}])])
        self.assertEqual(actions, [{}]*4)
        self.assertEqual(len(self.mock.received), 4)
        for msg in ('[]', 'null', 'NaN', '{"op":"sync","id":0}', 'bad', '~~~{"op":"login"}~~~'):
            try:
                got = mc.action({'content':msg})
            except ValueError:
                got = {}
            self.assertEqual(got, {})

    def test_broken_envelope_is_not_a_model_error(self):
        for raw in [b'bad', b'{}', b'{"choices":[{"message":{}}]}']:
            with self.assertRaises((ValueError, KeyError)):
                self.launch([raw])

    def test_endpoint_and_no_redirect(self):
        for url in ('http://192.0.2.7/a', 'http://example.com', 'https://key@host/path',
                    'file:///tmp/a', 'http://127.0.0.1:0/'):
            with self.assertRaises(ValueError):
                mc.endpoint(url)
        self.assertEqual(mc.endpoint('https://example.com/v1')[1], 'example.com')
        self.assertEqual(mc.endpoint('http://[::1]/v1')[1], '::1')
        with self.assertRaises(RuntimeError):
            self.launch([None])
        self.assertEqual(len(self.mock.received), 1)


if __name__=='__main__':
    unittest.main()
