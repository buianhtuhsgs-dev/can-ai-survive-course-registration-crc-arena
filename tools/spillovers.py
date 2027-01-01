"""What changed for the other 35 students in the public RC2 calibration panel?"""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from random import Random
from statistics import mean

from crc_arena import contest, report
from crc_arena.engine import Arena
from crc_arena.new_agents import new_agent
from crc_arena.worlds import CORE, N
from .panel import PER_GROUP, SEED, OPPONENT

PAIR = ('anchor', 'hybrid')
ILLUSTRATION = (3, 0)  # Public board and A seat, selected after inspecting results.
STEP_MS = 300


def compare(before, after, seat):
    """Match identities by seat within one fixed world and orientation."""
    if len(before) != len(after) or len(before) < 2 or seat not in (0, 1):
        raise ValueError('unmatched seats')
    gains = [i for i,(a,b) in enumerate(zip(before,after)) if b and not a]
    losses = [i for i,(a,b) in enumerate(zip(before,after)) if a and not b]
    return dict(focal_before=int(before[seat]), focal_after=int(after[seat]),
                total_before=sum(before), total_after=sum(after),
                other_gains=[i for i in gains if i != seat],
                other_losses=[i for i in losses if i != seat])


def paired(job):
    idx, case, seat, rows = job
    identity = dict(board=idx, group=case[0], seatA=seat)
    missing = []
    for policy, row in zip(PAIR, rows, strict=True):
        arena = Arena(*case)
        players = [new_agent(policy), new_agent(OPPONENT)]
        scores = arena.run(players[::-1] if seat else players, STEP_MS)
        for side, score in zip('AB', scores[::-1] if seat else scores, strict=True):
            if any(row[side+'_'+k] != str(v) for k,v in score.items()):
                raise ValueError(f'panel mismatch at {idx} seat {seat}')
        # Arena.run returns after simultaneous section cancellations.
        required = {course['id'] for course in arena.courses}
        if len(arena.students) != N:
            raise ValueError('unexpected cohort size')
        missing.append([sorted(required - s.taken) for s in arena.students])
    completed = [[not absent for absent in roster] for roster in missing]
    record = dict(**identity, **compare(*completed, seat))
    illustration = None
    if (idx, seat) == ILLUSTRATION:
        illustration = dict(**identity, before=missing[0], after=missing[1])
    return record, illustration


def deltas(row):
    focal = row['focal_after']-row['focal_before']
    others = len(row['other_gains'])-len(row['other_losses'])
    if focal + others != row['total_after']-row['total_before']:
        raise ValueError('inconsistent participant counts')
    return focal, others, focal+others


def describe(rows):
    """Descriptive contrasts per paired leg. Keep mirrors together within strata."""
    strata = defaultdict(lambda: defaultdict(list))
    for r in rows:
        strata[r['group']][r['board']].append(deltas(r))
    groups = [[tuple(map(mean,zip(*legs))) for legs in strata[g].values()] for g in CORE]
    rng = Random(report.SEED)
    samples = [[],[],[]]
    for _ in range(report.RESAMPLES):
        draw = [item for group in groups for item in rng.choices(group,k=len(group))]
        for dst, col in zip(samples, zip(*draw)):
            dst.append(sum(col)/len(col))
    result = dict(boards=sum(map(len,groups)), paired_legs=len(rows),
                  focal_before=sum(r['focal_before'] for r in rows),
                  focal_after=sum(r['focal_after'] for r in rows),
                  other_exposures=(N-1)*len(rows),
                  other_gains=sum(len(r['other_gains']) for r in rows),
                  other_losses=sum(len(r['other_losses']) for r in rows),
                  affected_legs=sum(bool(r['other_gains'] or r['other_losses']) for r in rows),
                  same_total_new_people=sum(r['total_before']==r['total_after'] and
                                            bool(r['other_gains'] or r['other_losses']) for r in rows),
                  all_before=sum(r['total_before'] for r in rows),
                  all_after=sum(r['total_after'] for r in rows))
    tail = report.RESAMPLES // 40
    for j,key in enumerate(('focal','others','all')):
        sample = sorted(samples[j])
        result[key] = dict(mean_delta=mean(deltas(r)[j] for r in rows),
                           ci95=[sample[tail], sample[-tail-1]])
    return result


def run(path, workers):
    expected = contest.draw(list(CORE), PER_GROUP, SEED)
    tables = []
    for name in PAIR:
        meta, rows = report.load(path/name)
        if (not meta['practice'] or meta['entrants'] != [name, OPPONENT]
                or meta['cases'] != expected or meta['step_ms'] != STEP_MS
                or meta['repeats'] != 1):
            raise ValueError('unexpected calibration design')
        tables.append({(int(r['board']),int(r['seatA'])):r for r in rows})
    jobs = [(i,case,seat,[t[i,seat] for t in tables])
            for i,case in enumerate(expected) for seat in (0,1)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(paired,jobs,chunksize=3))
    records = [record for record, _ in results]
    illustration, = [example for _, example in results if example is not None]
    return dict(policies=list(PAIR), fixed_opponent=OPPONENT, summary=describe(records),
                illustration=illustration, paired_legs=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs',type=int,default=4)
    parser.add_argument('--write',type=Path,help='write a new detailed JSON artifact')
    parser.add_argument('--check',type=Path,help='compare with the bundled artifact')
    args = parser.parse_args()
    if not __debug__ or args.jobs < 1:
        parser.error('enable Python assertions and use a positive worker count')
    data = run(Path('examples/panel'), args.jobs)
    if args.check and data != json.loads(args.check.read_text(encoding='utf8')):
        raise SystemExit('spillover replay mismatch')
    if args.write:
        with args.write.open('x',encoding='utf8') as f:
            json.dump(data,f,indent=2)
            f.write('\n')
    print(json.dumps(data['summary'],indent=2))
