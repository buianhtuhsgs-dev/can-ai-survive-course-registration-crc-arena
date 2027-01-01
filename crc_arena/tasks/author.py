"""Task templates and offline contract checks for a community contribution."""
import json
from pathlib import Path

from .catalog import HERE, PACKS, SLUG, canonical, load_engine, pack_from, require
from .judge import Channel, dump, leg, public_prompt, validate_result


def check(pack, trusted=None):
    engine, _ = load_engine(pack, trusted)
    # Fresh baselines must reproduce at least one full mirrored trajectory per group.
    first = engine.BASELINES[0]
    for g, case in enumerate(pack['cases']):
        cfg = case['config']
        require(public_prompt(engine,cfg,300)==public_prompt(engine,cfg,300),
                'prompt must be deterministic')
        meta = dict(pack=pack, seeds=[731], entrants=[first,first], step_ms=300)
        run = lambda seat: leg(engine,meta,(0,g,0,seat),[0],live=True)
        a = run(0)
        require(canonical(run(0)) == canonical(a), 'trajectory was not deterministic')
        b = run(1)
        require(a['pointA']+b['pointA']==1 and a['results']==b['results'][::-1]
                and a['turns']==b['turns'][::-1], 'self-play did not mirror')
        # Unknown actions must consume a turn rather than crash or deadlock.
        invalid = [Channel(lambda view: {},None,[0]) for _ in range(2)]
        bad = engine.play(json.loads(canonical(cfg)),711,invalid,300)
        require(type(bad) is list and len(bad)==2 and all(ch.turns for ch in invalid),
                'invalid-action control failed')
        for outcome in bad:
            validate_result(outcome,engine)
    for name in engine.BASELINES[1:]:
        meta['entrants'] = [name, first]
        leg(engine,meta,(0,0,0,0),[0],live=True)
    return engine


def scaffold(path, slug, kind):
    require(SLUG.fullmatch(slug) and not (PACKS/(slug+'.json')).exists(),
            'use a distinct lowercase task id with letters, digits or hyphens')
    if kind == 'custom':
        pack = dict(schema=1, id=slug, version='1.0.0', title=slug.replace('-',' ').title(),
                    engine='custom',cases=[dict(group='standard',config=dict(rounds=5,budget=10))])
        a,b = 'first','spend'
    else:
        pack = pack_from('blackout-lab' if kind=='registration' else 'dispatch')
        pack.update(id=slug,title=slug.replace('-',' ').title(),version='1.0.0')
        a,b = ('first','adaptive') if kind=='registration' else ('greedy','nearest')
    path = Path(path)
    path.mkdir(parents=True)
    dump(path/'task.json',pack)
    flag = ''
    trust = 'None'
    if kind == 'custom':
        (path/'engine.py').write_bytes((HERE/'starter.py').read_bytes())
        flag = ' --trust-engine engine.py'
        trust = "root/'engine.py'"
    (path/'test_task.py').write_text(f'''"""Run from an environment with crc-arena installed."""
from pathlib import Path
import unittest
from crc_arena.tasks.author import check
from crc_arena.tasks.catalog import pack_from


class Contract(unittest.TestCase):
    def test_contract(self):
        root = Path(__file__).resolve().parent
        engine = check(pack_from(root/'task.json'), {trust})
        self.assertIn('{a}', engine.BASELINES)
        self.assertIn('{b}', engine.BASELINES)


if __name__ == '__main__':
    unittest.main()
''',encoding='utf8')
    lines = [f'# {pack["title"]}', '', 'Generated CRC Arena task · API 1 · development only.',
             '', 'With the project installed, run these commands inside this directory.',
             'Review Python files before executing them. Use a new result directory for each run.',
             '', '    python3 test_task.py',
             f'    python3 -m crc_arena.tasks check task.json{flag}',
             f'    python3 -m crc_arena.tasks run task.json {a} {b} --public-seed 7 --out runs/demo{flag}',
             f'    python3 -m crc_arena.tasks verify runs/demo{flag}', '',
             '## Before submitting', '',
             '- Define the target capability and a failure case that would disprove success.',
             '- Document observations, permitted actions, hidden information and scoring.',
             '- Write one hand-checked result, one boundary test and one information leak test.',
             '- Compare at least two baselines and disclose saturated or impossible cases.',
             '- Record limitations, provenance and licensing. Bump the task version for rule changes.',
             '- Submit source and public examples only. Keep private seeds and credentials out.', '']
    (path/'README.md').write_text('\n'.join(lines),encoding='utf8')
    (path/'.gitignore').write_text('runs/\n.env*\n__pycache__/\nprivate.json\n',encoding='utf8')
