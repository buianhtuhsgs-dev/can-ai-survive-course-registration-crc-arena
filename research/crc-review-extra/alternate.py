"""Matched replacement of the direct Planner opponent by Support, after unsealing.
Run from the CRC engine checkout with the original crc-pilot folder adjacent to
this directory. Uses only the standard library and the two local source trees.
"""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import mean
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / 'crc-pilot'
TRIAL = PILOT / 'trial'
sys.path.insert(0, str(PILOT))
import blind
import exam
from analyze import estimates

PLEDGE = '7baf9ade79118dae183e21f834a0dddc0236cc4b52ac95a57b7b87bd34ecc092'

def read(filename):
    return json.loads(filename.read_bytes())

def play(job):
    """Use the exact trial code, redirecting only the direct opponent factory.
    No other frozen policy requests planner. Check the number of replacements.
    """
    name, seed, size = job
    assert name in exam.NAMES and name != 'planner'
    original = blind.new_agent
    replacements = 0
    def select(label):
        nonlocal replacements
        if label == 'planner':
            replacements += 1
            return original('support')
        return original(label)
    with patch.object(blind, 'new_agent', select):
        rows = exam.one(job)
    assert replacements == len(rows) == 4*len(blind.CORE)*size
    return rows

def contrast(base, alt):
    grouped = defaultdict(dict)
    for a, b in zip(base, alt, strict=True):
        assert all(a[k] == b[k] for k in ('board','group','population','seat','policy','opening'))
        k = (a['policy'], a['population'], a['seat'])
        cells = grouped[a['group'],a['board']]
        assert k not in cells
        cells[k] = b['complete'] - a['complete']
    strata = defaultdict(list)
    flips = {p: {'support_only':0,'planner_only':0} for p in exam.NAMES}
    for (g, board), cells in sorted(grouped.items()):
        assert len(cells) == 4*len(exam.NAMES)
        def change(p, crowd):
            return mean(cells[p,crowd,s] for s in (0,1))
        avg = {p:mean(change(p,c) for c in ('E','L')) for p in exam.NAMES}
        delta = [change('early',c) - change('late',c) for c in ('E','L')]
        strata[g].append([*avg.values(), delta[0]-delta[1], *delta,
                          avg['guest:make']-avg['repair']])
        for (p,_,_),v in cells.items():
            if v:
                flips[p]['support_only' if v==1 else 'planner_only'] += 1
    keys = (*exam.NAMES,'interaction','early_minus_late_crowd_E','early_minus_late_crowd_L','guest_minus_repair')
    return dict(support_minus_planner_pp=dict(zip(keys,estimates(strata),strict=True)),flips=flips)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['generate','verify','summarize'])
    parser.add_argument('--jobs', type=int, default=5)
    a=parser.parse_args()
    if not __debug__ or a.jobs < 1:
        parser.error('Use enabled assertions and a positive worker count.')
    x=read(TRIAL/'sealed.json')
    assert exam.digest(exam.pack(x))==PLEDGE
    assert exam.manifest(x['seed'], x['per_group'])==x
    base=read(TRIAL/'legs.json')
    base_stats=exam.stats(base, x['per_group'])
    assert base_stats==read(TRIAL/'scores.json')
    if a.mode=='summarize':
        alt=read(HERE/'support_legs.json')
    else:
        jobs=[(p, x['seed'], x['per_group']) for p in exam.NAMES]
        with ProcessPoolExecutor(max_workers=a.jobs) as pool:
            alt=[r for batch in pool.map(play, jobs) for r in batch]
    alt_stats=exam.stats(alt,x['per_group'])
    summary=dict(scope='Post hoc sensitivity on the original 96 exam worlds. Replace only the direct rival.',
                 rival='support',balanced_per_profile=x['per_group'],worlds=6*x['per_group'],
                 added_legs=len(alt),units=alt_stats['units'],
                 entrants=alt_stats['entrants'],support_percent_or_pp=alt_stats['percent_or_pp'],
                 **contrast(base,alt))
    assert exam.manifest(x['seed'],x['per_group'])==x
    for file,data in [('support_legs.json',alt),('support_summary.json',summary)]:
        if a.mode=='generate':
            with (HERE/file).open('x',encoding='utf8') as h:
                json.dump(data,h,indent=2)
        else:
            assert exam.pack(data)==exam.pack(read(HERE/file)),file
    print(a.mode, len(alt), 'legs checked. Original and modified trial openings matched.')
    print(json.dumps({k:v for k,v in summary.items() if k!='entrants'},indent=2))
    for p,r in summary['entrants'].items():
        print(p,r['completed'])
if __name__=='__main__':
    main()
