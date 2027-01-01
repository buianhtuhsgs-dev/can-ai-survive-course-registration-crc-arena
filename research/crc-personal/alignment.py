"""Exploratory control on the SAME 192 worlds, designed after the personal contrast.

Reorder the selected actors' personal taste lists. Keep omitted courses omitted,
keep the single AI section at its personal rank, and leave both within-block
rankings unchanged. Unselected actors keep the exact behavior used in A and B.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import argparse
import csv
import io
import json
from pathlib import Path
from random import Random

from personal import HERE, actors, apply, configured, estimates, new_agent, optimum
from personal import CORE, ORDER, EARLY, LATE, contest


def align(seq, board, first):
    def subject(sid):
        return board[sid]['course']
    left = [s for s in seq if subject(s) in ORDER[:3]]
    right = [s for s in seq if subject(s) in ORDER[3:8]]
    ordered = iter(left + right if first else right + left)
    out = tuple(s if subject(s) == ORDER[8] else next(ordered) for s in seq)
    assert sorted(out) == sorted(seq)
    assert [s for s in out if s in left] == left
    assert [s for s in out if s in right] == right
    assert all(s == t for s,t in zip(seq,out) if subject(s) == ORDER[8])
    return out


def run(job):
    idx,(profile,s) = job
    case = profile,(1 << 250)+s
    key = (1 << 252) + Random(f'cap:{idx}').getrandbits(160)
    base = configured(case, 0, 'shared', .88, key)
    start = base.observation(0)
    plan = optimum(start, ORDER)[1]
    switch,info = actors(idx, base.board)
    rows = []
    for z in ('P','Q'):
        for policy,order in [('early',EARLY), ('late',LATE)]:
            for seat in range(2):
                a = configured(case,seat,'shared',.88,key)
                apply(a,switch,info,'A')
                for j in switch:
                    st = a.students[j]
                    st.priority = align(st.priority,a.board,z=='P')
                assert a.observation(seat) == start
                agent = new_agent('static')
                agent.planned = tuple(plan[k] for k in order)
                agents = [agent,new_agent('planner')]
                result = a.run(agents[::-1] if seat else agents,300)[seat]
                assert all(a.students[j].taken <= a.required[j] for j in info)
                rows.append(dict(board=idx,group=profile,seed=case[1],arm=z,policy=policy,
                                 seat=seat,complete=result['complete']))
    return rows


def summarize(rows):
    with (HERE/'personal.csv').open(newline='') as f:
        matched = list(csv.DictReader(f))
    worlds = defaultdict(dict)
    counts = Counter()
    for row in rows + matched:
        w = row['group'], int(row['board']), int(row['seed'])
        k = row['arm'],row['policy'],int(row['seat'])
        assert k not in worlds[w]
        worlds[w][k] = int(row['complete'])
        counts[k[:2]] += int(row['complete'])
    assert len(worlds) == 192
    groups = defaultdict(list)
    strict = Counter()
    for (profile,_,_),d in sorted(worlds.items()):
        assert len(d) == 24
        gaps = {z:[d[z,'early',s]-d[z,'late',s] for s in (0,1)] for z in 'PQABCD'}
        for x,y in zip(gaps['P'],gaps['Q']):
            if x*y == -1:
                strict['positive' if x == 1 else 'negative'] += 1
        p,q,a,b,c,d0 = [sum(x)/2 for x in gaps.values()]
        groups[profile].append([p,q,p-q,p-q-a+b,p-q-c+d0])
    keys = ['P','Q','P-Q','(P-Q)-(A-B)','(P-Q)-(C-D)']
    return dict(worlds=192,legs=len(rows),per_cell=384,strict_pairs=strict,
                totals={z:{p:counts[z,p] for p in ('early','late')} for z in 'PQ'},
                contrasts_pp=dict(zip(keys,estimates(groups))))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--verify', action='store_true')
    args = p.parse_args()
    if not __debug__ or args.jobs < 1:
        p.error('Assertions and a positive worker count required.')
    cases = contest.draw(list(CORE),32,280137)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows = [r for batch in pool.map(run, enumerate(cases)) for r in batch]
    report = summarize(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    for name,text in [('alignment.csv',buf.getvalue()),('alignment.json',json.dumps(report,indent=2)+'\n')]:
        path = HERE / name
        if args.verify:
            assert path.read_text(encoding='utf8') == text
        else:
            with path.open('x', encoding='utf8', newline='') as f:
                f.write(text)
    print(json.dumps(report,indent=2))
