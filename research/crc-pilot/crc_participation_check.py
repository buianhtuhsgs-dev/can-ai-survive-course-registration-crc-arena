"""How do the 34 background students and the direct rival affect completion?

From the CRC Arena source root with Python 3.12, run
    PYTHONPATH=. python3 /path/to/crc_participation_check.py --jobs 4
No network calls, no model calls and no changes to the source checkout.
This is an exploratory reuse of public Core worlds, not a new independent split.
"""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import heapq
import json
from pathlib import Path
from random import Random
from statistics import mean

from crc_arena.contest import points
from crc_arena.engine import Arena
from crc_arena.new_agents import new_agent
from crc_arena.report import load
from crc_arena.worlds import CORE, N

STUDY = Path('examples/study/hybrid-repair-300')
ORDER = ('solo', 'pair', 'background_only', 'full')
POLICIES = ('hybrid', 'repair')
CLOCK = 300


def stop(_):
    return {'op': 'finish'}


def play(case, seat, background, present):
    arena = Arena(*case)
    if not background:
        # Remove only initial decision events from the 34 background seats.
        # Supplies, minima, the server and both scored seats stay unchanged.
        if N != 36 or any(e[3] != 'decide' for e in arena.queue):
            raise ValueError('Unexpected initial event queue')
        arena.queue = [e for e in arena.queue if e[4] < 2]
        heapq.heapify(arena.queue)
    agents = [new_agent(name) if enabled else stop
              for name, enabled in zip(POLICIES, present, strict=True)]
    scores = arena.run(agents[::-1] if seat else agents, CLOCK)
    return scores[::-1] if seat else scores


def run_leg(job):
    case, row = job
    seat = int(row['seatA'])
    result = dict(board=int(row['board']), seatA=seat, group=case[0])
    for background, joined, separate in [(True, 'full', 'background_only'),
                                          (False, 'pair', 'solo')]:
        both = play(case, seat, background, (True, True))
        if background:
            for label, data in zip('AB', both, strict=True):
                if any(row[label + '_' + k] != str(v) for k, v in data.items()):
                    raise ValueError('Original score mismatch')
            if float(row['pointA']) != points(*both):
                raise ValueError('Original points mismatch')
        # In the separate condition each entrant retains its own assigned
        # seat, while the other finishes immediately in that copy.
        a = play(case, seat, background, (True, False))[0]
        b = play(case, seat, background, (False, True))[1]
        for label, (h, r) in ((joined, both), (separate, (a, b))):
            result[label] = (h['complete'], r['complete'])
    return result


def summarize(records):
    out = {'worlds': len({r['board'] for r in records}), 'paired_seats': len(records)}
    for condition in ORDER:
        counts = [sum(r[condition][i] for r in records) for i in range(2)]
        out[condition] = dict(zip(POLICIES, counts, strict=True))
        out[condition]['repair_minus_hybrid_pp'] = 100*(counts[1] - counts[0])/len(records)
    # Subtract full minus background-only for the same board, seat and policy.
    # The contribution of a direct rival includes its impact on queueing and
    # the responses of the other 34. A paired cluster bootstrap keeps both
    # orientations, arms, and policy outcomes together in each sampled world.
    clusters = defaultdict(lambda: defaultdict(list))
    for r in records:
        diffs = [a - b for a, b in zip(r['full'], r['background_only'], strict=True)]
        clusters[r['group']][r['board']].append((*diffs, diffs[1] - diffs[0]))
    groups = [[tuple(map(mean, zip(*pair))) for pair in clusters[g].values()] for g in CORE]
    rng = Random(731)
    samples = [[], [], []]
    for _ in range(4000):
        draw = [row for group in groups for row in rng.choices(group, k=len(group))]
        for sample, values in zip(samples, zip(*draw), strict=True):
            sample.append(100*sum(values)/len(values))
    results = {}
    for i, key in enumerate((*POLICIES, 'repair_minus_hybrid')):
        dist = sorted(samples[i])
        estimate = mean(row[i] for group in groups for row in group)
        results[key] = {'change_pp': 100*estimate, 'bootstrap_95_pp': [dist[100], dist[-101]]}
    out['full_minus_background_only'] = results
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--rows', type=Path, help='Optional new JSON file for paired leg data')
    args = parser.parse_args()
    if not __debug__ or args.jobs < 1:
        parser.error('Enable Python assertions and choose a positive worker count')
    meta, rows = load(STUDY)
    if (meta['entrants'] != list(POLICIES) or meta['step_ms'] != CLOCK
            or meta['repeats'] != 1 or not meta['practice']):
        raise ValueError('Unexpected study design')
    jobs = [(meta['cases'][int(r['board'])], r) for r in rows if r['group'] in CORE]
    if len(jobs) != 300 or any(sum(c[0] == g for c, r in jobs) != 50 for g in CORE):
        raise ValueError('Expected the balanced public Core study')
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        records = list(pool.map(run_leg, jobs, chunksize=3))
    if args.rows:
        with args.rows.open('x', encoding='utf-8') as f:
            json.dump(records, f, indent=2)
            f.write('\n')
    print(json.dumps({
        'scope': 'Exploratory reanalysis of existing Core boards',
        'clock_ms': CLOCK, 'metric': 'completion after cancellation',
        'design': {'solo': 'one active entrant, no background',
                   'pair': 'both entrants, no background',
                   'background_only': 'one active entrant plus 34 scripted students',
                   'full': 'both entrants plus 34 scripted students'},
        'controls': 'Keep capacities, minima, seat orientation and keyed draws fixed.',
        'intervals': '4000 resamples of paired worlds within Core groups, RNG seed 731',
        'counts_and_effects': summarize(records),
    }, indent=2))


if __name__ == '__main__':
    main()
