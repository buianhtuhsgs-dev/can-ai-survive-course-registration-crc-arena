"""Run every built-in entrant against the same opponent on the public Core panel."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from itertools import repeat
from pathlib import Path
import json
from crc_arena import contest, replay, report
from crc_arena.worlds import CORE

SEED = 271828
PER_GROUP = 15
OPPONENT = 'planner'


def cell(a):
    lo, hi = a['point_rate_A_ci95']
    return (f"| {a['policy']} | {a['wins']}/{a['draws']}/{a['losses']} | "
            f"{a['point_rate_A']:.1%} [{lo:.1%}, {hi:.1%}] | {a['A']['complete']:.1%} | "
            f"{a['B']['complete']:.1%} | {a['A']['reliability']:.1%} |")


def run(path, jobs, verify=False):
    if not verify:
        path.mkdir(parents=True)
    expected = contest.draw(list(CORE), PER_GROUP, SEED)
    data = []
    for policy in contest.POLICIES:
        folder = path/policy
        if not verify:
            with (path/'progress.log').open('a',encoding='utf8') as log, redirect_stdout(log):
                contest.main([policy,OPPONENT,'--cases',str(PER_GROUP),'--public-seed',str(SEED),
                              '--out',str(folder),'--jobs',str(jobs)])
        meta,rows = report.load(folder)
        if not (meta['cases']==expected and meta['step_ms']==300 and meta['repeats']==1
                and meta['practice'] and meta['entrants']==[policy,OPPONENT]):
            raise ValueError(f'wrong design for {policy}')
        if verify:
            with ProcessPoolExecutor(max_workers=jobs) as pool:
                list(pool.map(replay.replay_leg,repeat(folder),repeat(meta),rows,chunksize=4))
        core = report.analyze(folder)['tracks']['core']
        core['policy'] = policy
        data.append(core)
        print(cell(core), flush=True)
    control = next(t for t in data if t['policy']==OPPONENT)
    if control['point_rate_A'] != .5 or control['completion_delta'] != 0:
        raise ValueError('self-play control failed')
    summary = path/'panel.json'
    if verify:
        if json.loads(summary.read_text(encoding='utf8')) != data:
            raise ValueError('panel summary mismatch')
    else:
        summary.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    return data


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--verify',action='store_true')
    args=p.parse_args()
    run(args.path,args.jobs,args.verify)
