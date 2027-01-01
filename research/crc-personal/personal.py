"""Population transfer with two matched personal strategies and a scripted reference."""
import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from types import MethodType

import cohort

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "crc-pilot"))
from analyze import estimates
from followup import CORE, ORDER, EARLY, LATE, configured, contest, new_agent, optimum
from crc_arena.engine import Arena


def personal_action(self, i, r):
    st = self.students[i]
    if st.online and st.taken == self.required[i]:
        return 'finish', None, 0
    return Arena.bg(self, i, r)


def actors(idx, board):
    select = Random(f'subset:{idx}')
    switch = set(select.sample(range(2, 36), 17))
    info = {}
    for j in range(2, 36):
        r = Random(f'personal:{idx}:{j}')
        intent, taste = cohort.population(r, board)
        assert len(set(intent)) == len(intent) and 7 <= len(intent) <= 9
        eligible = {s for s, row in board.items() if row['course'] in intent}
        pair = {}
        fixed = select.choice('AB')
        for z in 'AB':
            seq = cohort.order(z if j in switch else fixed, intent, taste, board)
            assert len(seq) == len(eligible) and set(seq) == eligible
            pair[z] = seq
        info[j] = frozenset(intent), pair
    return switch, info


def apply(a, switch, info, z):
    if z in 'AB':
        a.required = {}
        for j, (intent, pair) in info.items():
            st = a.students[j]
            a.required[j] = intent
            st.priority = pair[z]
            if st.style != 'fast':
                st.style = 'first'
        a.bg = MethodType(personal_action, a)
    else:
        rank = {ORDER[k]: p for p, k in enumerate(EARLY if z == 'C' else LATE)}
        for j in switch:
            st = a.students[j]
            if st.style != 'fast':
                st.style = 'first'
            st.priority = tuple(sorted(st.priority, key=lambda s: rank[a.board[s]['course']]))


def run(job):
    idx, (g, seed) = job
    case = g, (1 << 250) + seed
    key = (1 << 252) + Random(f'cap:{idx}').getrandbits(160)
    base = configured(case, 0, 'shared', .88, key)
    start = base.observation(0)
    plan = optimum(start, ORDER)[1]
    assert len(plan) == 9
    switch, info = actors(idx, base.board)
    counts = Counter(len(intent) for intent, _ in info.values())
    changed = sum(pair['A'] != pair['B'] for _, pair in info.values())
    assert changed <= 17
    rows = []
    for condition in 'ABCD':
        for label, order in [('early', EARLY), ('late', LATE)]:
            for seat in range(2):
                a = configured(case, seat, 'shared', .88, key)
                apply(a, switch, info, condition)
                assert start == a.observation(seat)
                agent = new_agent('static')
                agent.planned = tuple(plan[k] for k in order)
                policies = [agent, new_agent('planner')]
                result = a.run(policies[::-1] if seat else policies, 300)[seat]
                if condition in 'AB':
                    assert all(a.students[j].taken <= a.required[j] for j in info)
                rows.append(dict(board=idx, group=g, seed=case[1], arm=condition, policy=label,
                                 seat=seat, complete=result['complete'], req7=counts[7],
                                 req8=counts[8], req9=counts[9], changed_lists=changed))
    return rows


def summarize(rows):
    by = defaultdict(dict)
    counts, sizes = Counter(), Counter()
    changed = []
    for r in rows:
        cells = by[r['group'], r['board']]
        if not cells:
            sizes.update({n:r['req'+str(n)] for n in (7,8,9)})
            changed.append(r['changed_lists'])
        key = r['arm'], r['policy'], r['seat']
        assert key not in cells
        cells[key] = r['complete']
        counts[key[:2]] += r['complete']
    assert len(by) == 192 and sum(sizes.values()) == 192 * 34
    groups = defaultdict(list)
    strict = Counter()
    for (group, _), cells in sorted(by.items()):
        assert len(cells) == 16
        gap = {z:[cells[z,'early',s] - cells[z,'late',s] for s in range(2)] for z in 'ABCD'}
        for x,y in ('AB','CD'):
            for a,b in zip(gap[x], gap[y]):
                if a*b == -1:
                    strict[x+y+('_positive' if a == 1 else '_negative')] += 1
        a,b,c,d = [sum(v)/2 for v in gap.values()]
        groups[group].append([a,b,c,d,a-b,c-d,a-b-c+d])
    return dict(worlds=len(by), legs=len(rows), per_cell=384, sizes=sizes,
                altered=sum(changed), strict_pairs=strict,
                totals={z:{p:counts[z,p] for p in ('early','late')} for z in 'ABCD'},
                contrasts_pp=dict(zip(['A','B','C','D','A-B','C-D','(A-B)-(C-D)'],estimates(groups))),
                fingerprints={p:hashlib.sha256((HERE/p).read_bytes()).hexdigest()
                              for p in ('DESIGN.md','cohort.py','personal.py')})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--verify', action='store_true')
    args = p.parse_args()
    if not __debug__ or args.jobs < 1:
        p.error('Assertions and a positive number of workers required.')
    worlds = contest.draw(list(CORE), 32, 280137)
    assert len(set(s for _,s in worlds)) == 192
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows = [r for batch in pool.map(run, enumerate(worlds)) for r in batch]
    summary = summarize(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    for filename, data in [('personal.csv', buf.getvalue()), ('personal.json', json.dumps(summary,indent=2)+'\n')]:
        path = HERE / filename
        if args.verify:
            assert path.read_text(encoding='utf8') == data, filename
        else:
            with path.open('x', encoding='utf8', newline='') as f:
                f.write(data)
    print(json.dumps(summary,indent=2))
