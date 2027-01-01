"""Strict pack files. No plugin imports from manifests, paths or result files."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from types import ModuleType

from ..model_client import decode
from ..contest import frozen
from . import API, dispatch, registration

HERE = Path(__file__).parent
PACKS = HERE / 'packs'
BUILTINS = {'registration': registration, 'dispatch': dispatch}
SLUG = re.compile(r'[a-z][a-z0-9-]{0,47}')
LABEL = re.compile(r'[a-z][a-z0-9_-]{0,47}')
VER = re.compile(r'(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}')
PRIVATE = {'seed', 'world_seed', 'case_seed', 'private', 'witness', 'opponent_actions',
           'future', 'blackouts', 'tie_keys', 'judge_state', 'hidden', 'regime', 'group', 'case_id', 'opponent_state'}


def require(test, message):
    if not test:
        raise ValueError(message)


def expect_keys(value, keys, where):
    require(type(value) is dict and set(value) == set(keys), f'{where} fields must be {sorted(keys)}')


def number(x):
    return type(x) in (int, float) and abs(x) <= 10**15 and math.isfinite(x)


def check_json(value, public=False, depth=0):
    require(depth <= 20, 'too many nested levels')
    if type(value) is dict:
        for k, v in value.items():
            require(type(k) is str, 'object keys must be strings')
            if public:
                require(k.lower() not in PRIVATE, 'reserved field in public observation')
            check_json(v, public, depth+1)
    elif type(value) is list:
        for v in value:
            check_json(v, public, depth+1)
    elif type(value) is float:
        require(math.isfinite(value), 'non-finite number')
    else:
        require(value is None or type(value) in (bool, str, int), 'expected a JSON value')


def canonical(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, allow_nan=False, separators=(',', ':'))


def normalize(action):
    """One canonical action limit for connector history, logs and engine input."""
    try:
        require(type(action) is dict, 'invalid action')
        check_json(action)
        text = canonical(action)
        require(len(text) <= 16384, 'action too large')
        return json.loads(text)
    except (ValueError, RecursionError):
        return {}


def digest(data):
    return hashlib.sha256(canonical(data).encode('ascii')).hexdigest()


def read_json(path):
    return decode(Path(path).read_text(encoding='utf-8'))


def pack_from(spec):
    """Only a built-in slug or an explicit .json file. Never guess a sibling script."""
    path = Path(spec)
    if path.suffix != '.json':
        require(SLUG.fullmatch(str(spec)), 'choose a built-in id or a .json file')
        path = PACKS / (str(spec) + '.json')
    require(path.stat().st_size <= 262144, 'pack exceeds 256 KiB')
    return read_json(path)


def validate_pack(pack):
    expect_keys(pack, ('schema','id','version','title','engine','cases'), 'pack')
    check_json(pack)
    require(len(canonical(pack)) <= 262144, 'pack is too large')
    require(type(pack['schema']) is int and pack['schema'] == API, 'unsupported task schema')
    require(type(pack['id']) is str and SLUG.fullmatch(pack['id']), 'invalid task id')
    reserved = PACKS / (pack['id'] + '.json')
    if reserved.exists():
        require(digest(pack) == digest(read_json(reserved)),
                'built-in id is reserved, assign your contribution a distinct id')
    require(type(pack['version']) is str and VER.fullmatch(pack['version']), 'expected X.Y.Z')
    title = pack['title']
    require(type(title) is str and title.strip() and title.isprintable() and len(title)<=120,
            'invalid display title')
    require(pack['engine'] in (*BUILTINS, 'custom'), 'unknown engine')
    cases = pack['cases']
    require(type(cases) is list and 1 <= len(cases) <= 32, 'expected 1..32 groups')
    groups, configs = set(), set()
    for c in cases:
        expect_keys(c, ('group','config'), 'case')
        g = c['group']
        require(type(g) is str and SLUG.fullmatch(g) and g not in groups, 'duplicate or invalid group')
        require(type(c['config']) is dict, 'config must be an object')
        sig = digest(c['config'])
        require(sig not in configs, 'duplicate configuration would double-weight a group')
        groups.add(g)
        configs.add(sig)


def source_id(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources(pack, trusted=None):
    validate_pack(pack)
    result = {name: source_id(HERE/name) for name in (
        '__init__.py','__main__.py','catalog.py','judge.py','analysis.py','connector.py','author.py')}
    result['base'] = frozen()
    if pack['engine'] == 'custom':
        require(trusted is not None, 'review the Python source, then explicitly pass --trust-engine FILE.py')
        require(Path(trusted).suffix == '.py', 'expected a trusted .py file')
        location = Path(trusted)
    else:
        require(trusted is None, '--trust-engine is only for custom tasks')
        location = HERE / (pack['engine'] + '.py')
    result['engine'] = source_id(location)
    return result


def load_engine(pack, trusted=None, expected=None):
    """Execute a local file only on explicit opt-in. Trusted code has full process access."""
    files = sources(pack, trusted)
    if expected is not None:
        require(files == expected, 'different judge, connector or task source')
    if pack['engine'] == 'custom':
        path = Path(trusted)
        code = path.read_bytes()
        require(hashlib.sha256(code).hexdigest() == files['engine'], 'engine changed while loading')
        name = '_crc_engine_' + files['engine']
        previous = sys.modules.get(name)
        engine = ModuleType(name)
        engine.__file__ = str(path)
        sys.modules[name] = engine
        try:
            exec(compile(code, str(path), 'exec'), engine.__dict__)
        except BaseException:
            if previous is None:
                del sys.modules[name]
            else:
                sys.modules[name] = previous
            raise
    else:
        engine = BUILTINS[pack['engine']]
    require(type(engine.API) is int and engine.API == API, 'unsupported engine API')
    for label, names in [('policy', engine.BASELINES), ('score', engine.SCORE)]:
        require(type(names) is tuple and 1 <= len(names) <= 64
                and all(type(n) is str and LABEL.fullmatch(n) for n in names)
                and len(names) == len(set(names)), f'invalid {label} names')
    require(engine.SCORE[0] == 'complete' and 'model' not in engine.BASELINES,
            'first score must be complete and model is reserved')
    for name in ('prompt','play','policy','validate'):
        require(callable(getattr(engine,name,None)), f'missing engine function {name}')
    for case in pack['cases']:
        config = json.loads(canonical(case['config']))
        engine.validate(config)
        require(canonical(config) == canonical(case['config']), 'validate changed the task config')
    return engine, files
