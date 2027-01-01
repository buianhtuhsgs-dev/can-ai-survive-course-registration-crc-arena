"""Generic two-seat evaluation. One JSONL row in memory at a time."""
import hashlib
import json
import os
from pathlib import Path
import random
import secrets
import sys

from ..model_client import decode
from . import VERSION
from .analysis import Summary
from .catalog import (LABEL, canonical, check_json, digest, expect_keys, load_engine,
                      normalize, number, read_json, require, sources)
from .connector import ConnectorError, Model

USAGE = ('calls', 'metered_calls', 'prompt_tokens', 'completion_tokens')


def dump(path, value):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, indent=2, ensure_ascii=True, allow_nan=False)
        f.write('\n')


def settings(blocks, repeats, step_ms, limit):
    for val, bound, name in [(blocks,100000,'cases'), (repeats,1000,'repeats'),
                             (step_ms,30000,'step_ms'), (limit,10000000,'max_calls')]:
        require(type(val) is int and 1 <= val <= bound, f'{name} must be 1..{bound}')


def names_for(spec):
    names = [os.environ.get(f'CRC_{s}_MODEL') if n=='model' else n for s,n in zip('AB',spec)]
    for name in names:
        require(type(name) is str and name.isprintable() and name.strip() == name and 0<len(name)<=256,
                'missing or invalid CRC_A_MODEL or CRC_B_MODEL')
    return names


def public_prompt(engine, config, step_ms):
    text = engine.prompt(json.loads(canonical(config)), step_ms)
    require(type(text) is str and text.strip() and len(text)<=65536, 'invalid prompt')
    return text


def fingerprints(engine, pack, step_ms):
    return [digest(public_prompt(engine, c['config'], step_ms)) for c in pack['cases']]


def prepare(path, pack, spec, blocks, repeats, step_ms, public_seed, trusted, limit):
    path = Path(path)
    settings(blocks, repeats, step_ms, limit)
    engine, files = load_engine(pack, trusted)
    require(len(spec)==2 and all(n in (*engine.BASELINES,'model') for n in spec),
            'unknown policy, choose from ' + ', '.join((*engine.BASELINES,'model')))
    rng = random.Random(public_seed) if public_seed is not None else secrets.SystemRandom()
    seeds = [rng.getrandbits(128) for _ in range(blocks)]
    require(len(set(seeds)) == len(seeds), 'duplicate sampled seed')
    meta = dict(runner=VERSION, python=sys.version.split()[0], pack=pack, sources=files,
                names=names_for(spec), entrants=list(spec), score=list(engine.SCORE),
                step_ms=step_ms, repeats=repeats, seeds=seeds, practice=public_seed is not None,
                prompt_ids=fingerprints(engine,pack,step_ms), max_calls=limit)
    path.mkdir(mode=0o700, parents=True)
    dump(path/'private.json',meta)
    pledge = digest(meta)
    (path/'commitment.txt').write_text(pledge+'\n',encoding='ascii')
    return pledge


def open_manifest(path, trusted, expected, live):
    meta = read_json(path/('private.json' if live else 'reveal.json'))
    pledge = digest(meta)
    require((path/'commitment.txt').read_text().strip() == pledge and
            (expected is None or expected == pledge), 'commitment mismatch')
    expect_keys(meta, ('runner','python','pack','sources','names','entrants','score','step_ms',
                       'repeats','seeds','practice','prompt_ids','max_calls'), 'manifest')
    require(meta['runner'] == VERSION and type(meta['practice']) is bool, 'wrong version or practice flag')
    seeds = meta['seeds']
    require(type(seeds) is list and all(type(x) is int and 0 <= x < 2**128 for x in seeds)
            and len(set(seeds)) == len(seeds), 'invalid or duplicate seeds')
    settings(len(seeds),meta['repeats'],meta['step_ms'],meta['max_calls'])
    pack = meta['pack']
    engine, _ = load_engine(pack, trusted, meta['sources'])
    spec = meta['entrants']
    require(type(spec) is list and len(spec)==2 and all(n in (*engine.BASELINES, 'model') for n in spec),
            'invalid policy names')
    require(type(meta['names']) is list and len(meta['names'])==2 and
            all(type(x) is str and x.isprintable() and 0<len(x)<=256 and
                (n=='model' or x==n) for n,x in zip(spec,meta['names'])), 'mislabelled policies')
    require(list(engine.SCORE)==meta['score'] and
            fingerprints(engine,pack,meta['step_ms'])==meta['prompt_ids'], 'score or prompts changed')
    if live:
        require(meta['python']==sys.version.split()[0] and names_for(spec)==meta['names'],
                'Python or entrant changed since precommitment')
    return meta, engine


def coordinates(meta):
    # Experimental unit = a seed block. The same seed underlies all conditions.
    # Shuffle group order within blocks and counterbalance mirrored seat order.
    for block, seed in enumerate(meta['seeds']):
        groups = list(range(len(meta['pack']['cases'])))
        random.Random(f'order:{seed}').shuffle(groups)
        for g in groups:
            for repeat in range(meta['repeats']):
                first = (block+g+repeat) % 2
                for seat in (first, 1-first):
                    yield block, g, repeat, seat


def validate_result(result, engine):
    expect_keys(result, ('score','metrics'), 'outcome')
    score, metrics = result['score'], result['metrics']
    require(type(score) is list and len(score)==len(engine.SCORE)
            and all(map(number,score)) and score[0] in (0,1), 'bad score vector')
    require(type(metrics) is dict and len(metrics)<=100
            and all(type(k) is str and LABEL.fullmatch(k) and number(v)
                    for k,v in metrics.items()), 'bad metrics')


class Channel:
    """A player gets a detached JSON view, never the mutable server object."""
    def __init__(self, actor, replay, budget):
        self.actor = actor
        self.replay = replay
        self.budget = budget
        self.turns = []

    def __call__(self, view):
        require(type(view) is dict, 'observation must be an object')
        check_json(view, public=True)
        text = json.dumps(view,ensure_ascii=True,allow_nan=False,separators=(',',':'))
        require(len(text) <= 262144 and len(self.turns) < 30000, 'observation or turn limit exceeded')
        if self.replay is not None:
            require(len(self.turns)<len(self.replay), 'missing recorded model action')
            action = self.replay[len(self.turns)]['action']
        else:
            if isinstance(self.actor, Model):
                if self.budget[0] <= 0:
                    raise ConnectorError('model call budget exhausted, no score')
                self.budget[0] -= 1
            action = self.actor(json.loads(text))
        action = normalize(action)
        self.turns.append(dict(view=hashlib.sha256(text.encode('ascii')).hexdigest(),
                               action=action))
        return json.loads(canonical(action))


def telemetry(data, count):
    expect_keys(data, USAGE, 'usage')
    require(all(type(v) is int and v>=0 for v in data.values()) and data['calls']==count
            and data['metered_calls']<=count and
            (data['metered_calls'] or not (data['prompt_tokens'] or data['completion_tokens'])),
            'inconsistent usage counters')


def leg(engine, meta, coord, budget, recorded=None, *, live=False):
    # Default deny. Malformed recordings must never trigger a provider call.
    if not live:
        expect_keys(recorded, ('block','group','repeat','seatA','results','pointA','turns','usage'), 'leg')
        for name in ('turns','usage'):
            require(type(recorded[name]) is list and len(recorded[name]) == 2, 'malformed log')
        for sequence in recorded['turns']:
            require(type(sequence) is list and 1 <= len(sequence) <= 30000, 'invalid action log')
            for turn in sequence:
                expect_keys(turn, ('view','action'), 'turn')
                require(type(turn['action']) is dict, 'invalid action record')
    else:
        require(recorded is None, 'unexpected recording during live play')
    block, g, repeat, seat = coord
    case = meta['pack']['cases'][g]
    cfg = json.loads(canonical(case['config']))
    cost = meta['step_ms']
    channels = []
    for i, policy in enumerate(meta['entrants']):
        if policy != 'model':
            actor = engine.policy(policy)
            channels.append(Channel(actor,None,budget))
        elif not live:
            channels.append(Channel(None,recorded['turns'][i],budget))
        else:
            system = public_prompt(engine,cfg,cost)
            require(digest(system)==meta['prompt_ids'][g], 'public prompt drift')
            channels.append(Channel(Model('AB'[i],system),None,budget))
    results = engine.play(cfg, meta['seeds'][block], channels[::-1] if seat else channels[:], cost)
    require(type(results) is list and len(results)==2, 'engine must return two results')
    require(canonical(cfg)==canonical(case['config']), 'engine mutated config')
    if seat:
        results.reverse()
    usage = []
    for i, r in enumerate(results):
        validate_result(r, engine)
        ch = channels[i]
        require(ch.turns, 'player received no decision')
        if meta['entrants'][i] == 'model':
            data = recorded['usage'][i] if recorded is not None else ch.actor.usage
            telemetry(data,len(ch.turns))
            if recorded is not None:
                budget[0] -= len(ch.turns)
                require(budget[0]>=0, 'recorded call limit exceeded')
            usage.append(data)
        else:
            usage.append({})
    a,b = (result['score'] for result in results)
    return dict(block=block,group=case['group'],repeat=repeat,seatA=seat,
                results=results,pointA=1 if a>b else (0 if a<b else .5),
                turns=[c.turns for c in channels],usage=usage)


def launch(path, expected, trusted=None, allow_model=False):
    path = Path(path)
    require(expected, 'provide an external commitment')
    require(not (path/'started').exists(), 'this run has already started')
    meta, engine = open_manifest(path,trusted,expected,True)
    require(allow_model or 'model' not in meta['entrants'], 'model calls require --allow-model')
    summary = Summary()
    budget = [meta['max_calls']]
    (path/'started').touch(exist_ok=False)
    completed = 0
    try:
        with (path/'legs.jsonl').open('x',encoding='utf8',newline='\n') as f:
            for coord in coordinates(meta):
                r = leg(engine,meta,coord,budget, live=True)
                summary.add(r)
                f.write(canonical(r)+'\n')
                f.flush()
                completed += 1
        require(meta['sources']==sources(meta['pack'], trusted), 'source changed during evaluation')
        report = summary.finish(meta)
        dump(path/'summary.json', report)
        (path/'private.json').rename(path/'reveal.json')
        return report
    except BaseException:
        dump(path/'aborted.json', dict(completed_legs=completed,
                                      model_attempts=meta['max_calls']-budget[0]))
        raise


def verify(path, trusted=None, expected=None):
    """Never call an API, including when replaying model-vs-model."""
    path = Path(path)
    require(not (path/'aborted.json').exists(), 'aborted run has no score')
    meta, engine = open_manifest(path,trusted,expected,False)
    budget = [meta['max_calls']]
    summary = Summary()
    with (path/'legs.jsonl').open(encoding='utf8') as f:
        for coord in coordinates(meta):
            text = f.readline()
            require(text, 'missing leg')
            actual = decode(text)
            row = leg(engine,meta,coord,budget,actual)
            require(canonical(actual) == canonical(row), f'trace or score mismatch at {coord}')
            summary.add(row)
        require(f.readline()=='', 'extra leg')
    result = summary.finish(meta)
    require(canonical(result)==canonical(read_json(path/'summary.json')), 'summary mismatch')
    return result
