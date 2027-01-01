"""Public development study. Run from project root with python -m tools.study PATH."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
from .ablate import ablate
from crc_arena import contest, report, replay
from crc_arena.worlds import REGIMES

SEED = 20270101
PER_GROUP = 25
DESIGN = [
    ('hybrid', 'repair', 300),
    ('repair', 'planner', 300),
    ('anchor', 'hybrid', 300),
    ('hybrid', 'repair', 100),
    ('hybrid', 'repair', 900),
]


def run(path, workers):
    path.mkdir(parents=True)
    for a, b, delay in DESIGN:
        d = path / f'{a}-{b}-{delay}'
        print(d, flush=True)
        with (path/'progress.log').open('a', encoding='utf8') as stream, redirect_stdout(stream):
            contest.main([a,b,'--fixed',str(delay),'--cases',str(PER_GROUP),
                          '--groups',*REGIMES,'--public-seed',str(SEED),
                          '--out',str(d),'--jobs',str(workers)])
        (d/'summary.json').write_text(json.dumps(report.analyze(d),indent=2)+'\n',encoding='utf8')
    print('Opponent ablation', flush=True)
    check = ablate(path/'hybrid-repair-300',workers)
    (path/'ablation.json').write_text(json.dumps(check,indent=2)+'\n',encoding='utf8')


def verify(path, workers):
    """Check paired design, every original leg and the ablation."""
    from concurrent.futures import ProcessPoolExecutor
    expected = contest.draw(list(REGIMES), PER_GROUP, SEED)
    for a, b, delay in DESIGN:
        d = path / f'{a}-{b}-{delay}'
        meta, rows = report.load(d)
        if not (meta['cases'] == expected and meta['entrants']==[a,b]
                and meta['step_ms']==delay and meta['repeats']==1 and meta['practice']):
            raise ValueError(f'design mismatch in {d}')
        if report.analyze(d) != json.loads((d/'summary.json').read_text(encoding='utf8')):
            raise ValueError(f'summary mismatch in {d}')
        from itertools import repeat
        with ProcessPoolExecutor(max_workers=workers) as pool:
            list(pool.map(replay.replay_leg,repeat(d),repeat(meta),rows,chunksize=5))
        print(d, len(rows), 'verified', flush=True)
    if ablate(path/'hybrid-repair-300',workers) != json.loads(
            (path/'ablation.json').read_text(encoding='utf8')):
        raise ValueError('ablation mismatch')
    print('All five matchups and the opponent ablation verified.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--verify', action='store_true')
    args = p.parse_args()
    (verify if args.verify else run)(args.path,args.jobs)
