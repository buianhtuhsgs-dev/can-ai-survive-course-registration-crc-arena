"""One CRC episode per process, one JSONL observation/action per turn.

Set CRC_URL to a full chat-completions endpoint and CRC_MODEL to its model ID.
CRC_KEY is an optional bearer token. CRC_USAGE=1 prints running totals on stderr.
CRC_CLOCK, if provided, adds a public clock line before the system prompt.
No redirects, external tools, output repair, cross-episode storage or HTTP retries.
"""
import http.client
import ipaddress
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit


def compact(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def unique(fields):
    obj = dict(fields)
    if len(obj) != len(fields):
        raise ValueError('duplicate key')
    return obj


def reject_constant(_):
    raise ValueError('invalid JSON number')


def decode(s):
    return json.loads(s, object_pairs_hook=unique, parse_constant=reject_constant)


def endpoint(url):
    u = urlsplit(url)
    if not u.hostname or u.username is not None or u.fragment or u.port == 0:
        raise ValueError('invalid endpoint')
    if u.scheme == 'https':
        cls = http.client.HTTPSConnection
    elif u.scheme == 'http' and (u.hostname == 'localhost' or
                                 ipaddress.ip_address(u.hostname).is_loopback):
        cls = http.client.HTTPConnection
    else:
        raise ValueError('use HTTPS or a loopback HTTP server')
    return cls, u.hostname, u.port, (u.path or '/') + ('?' + u.query if u.query else '')


def public(o):
    # Only emit allow-listed public fields, even if a judge supplies audit metadata.
    x = {k: o[k] for k in ('t', 'deadline', 'last', 'online', 'snapshot_at', 'held')}
    x['preferences'] = {k: o['preferences'][k]
                        for k in ('early', 'late', 'overload', 'gap', 'days')}
    x['courses'] = [{k: c[k] for k in ('id', 'name', 'weight')} for c in o['courses']]
    x['sections'] = [{k: s[k] for k in ('id', 'course', 'slots', 'cap', 'min_size', 'free')}
                     for s in o['sections']]
    return x


def post(target, headers, model, messages):
    cls, host, port, path = target
    conn = cls(host, port, timeout=45)
    try:
        body = compact(dict(model=model, messages=messages, stream=False)).encode('utf-8')
        conn.request('POST', path, body, headers)
        res = conn.getresponse()
        if res.status != 200:
            raise RuntimeError('server error')
        raw = res.read(2_097_153)
        return raw if len(raw) <= 2_097_152 else b''
    finally:
        conn.close()


def action(message):
    if message.get('tool_calls') or message.get('function_call'):
        return {}
    text = message['content']
    if not isinstance(text, str):
        return {}
    a = decode(text)
    if type(a) is not dict:
        return {}
    if set(a) == {'op'} and a['op'] in ('sync', 'wait', 'login', 'finish'):
        return a
    if (set(a) == {'op', 'id'} and a['op'] in ('add', 'drop')
            and type(a['id']) is str and len(a['id'].encode('utf8')) <= 4096):
        return a
    return {}


def play(env, prompt, stdin, stdout, stderr):
    target = endpoint(env['CRC_URL'])
    model = env['CRC_MODEL'].strip()
    if not model:
        raise ValueError('missing model')
    headers = {'Content-Type': 'application/json'}
    if env.get('CRC_KEY'):
        headers['Authorization'] = 'Bearer ' + env['CRC_KEY']
    if env.get('CRC_CLOCK'):
        prompt = env['CRC_CLOCK'] + '\n' + prompt
    history = [dict(role='system', content=prompt)]
    totals = dict(calls=0, metered_calls=0, prompt_tokens=0, completion_tokens=0, invalid=0)
    for line in stdin:
        obs = public(decode(line))
        current = dict(role='user', content=compact(obs))
        totals['calls'] += 1
        raw = post(target, headers, model, history + [current])
        # Provider/transport faults invalidate the run. An invalid answer
        # inside a well-formed envelope is instead charged as a model turn.
        reply = decode(raw.decode('utf-8'))
        message = reply['choices'][0]['message']
        if not isinstance(message, dict) or not any(
                k in message for k in ('content', 'tool_calls', 'function_call', 'refusal')):
            raise ValueError('invalid response envelope')
        usage = reply.get('usage')
        if isinstance(usage, dict) and all(type(usage.get(k)) is int and usage[k] >= 0
                                           for k in ('prompt_tokens', 'completion_tokens')):
            totals['metered_calls'] += 1
            for k in ('prompt_tokens', 'completion_tokens'):
                totals[k] += usage[k]
        try:
            a = action(message)
        except (KeyError, TypeError, AttributeError, ValueError, RecursionError):
            a = {}
        totals['invalid'] += int(not a)
        if env.get('CRC_USAGE') == '1':
            print(compact(totals), file=stderr, flush=True)
        print(json.dumps(a, separators=(',', ':')), file=stdout, flush=True)
        # Every live observation is complete. Keep only dynamic fields for old turns.
        old = {k: obs[k] for k in ('t', 'last', 'online', 'snapshot_at', 'held')}
        old['free'] = {s['id']: s['free'] for s in obs['sections']}
        history.extend([dict(role='user', content=compact(old)),
                        dict(role='assistant', content=compact(a))])


if __name__ == '__main__':
    try:
        prompt = Path(__file__).with_name('instructions.txt').read_text(encoding='utf-8')
        play(os.environ, prompt, sys.stdin.buffer, sys.stdout, sys.stderr)
    except Exception:
        # Avoid echoing credentials, endpoint, private observations or remote errors.
        sys.exit('CRC model client failed. Check configuration, transport or input.')
