"""Matched hidden-population challenge for trusted local Python policies."""
import argparse
import importlib
import json
import os
import secrets
from random import Random
from statistics import mean

from followup import CORE, EARLY, LATE, ORDER, configured, contest, new_agent, optimum

POPS = {'E': EARLY, 'L': LATE}


def factory(name):
    if name in contest.POLICIES:
        return lambda: new_agent(name)
    if name in ('early', 'late'):
        perm = EARLY if name == 'early' else LATE

        def create():
            policy = new_agent('static')

            def act(obs):
                if not policy.planned:
                    plan = optimum(obs, ORDER)[1]
                    policy.planned = tuple(plan[k] for k in perm)
                return policy(obs)

            return act
        return create
    module, _, attribute = name.partition(':')
    return getattr(importlib.import_module(module), attribute)


def run(create, seed, per_group):
    # Disjoint world-seed range from pilot draws. Independent auxiliary draws
    # keep the capacity multiplier and treated subset fresh across panels.
    cases = contest.draw(list(CORE), per_group, f'blind:cases:{seed}')
    assert len({s for _, s in cases}) == len(cases)
    aux = Random(f'blind:aux:{seed}')
    rows = []
    for idx, (group, s) in enumerate(cases):
        case = (group, (1 << 120) + s)
        capacity_key = (1 << 128) + aux.getrandbits(128)
        people = aux.sample(range(2, 36), 17)
        legs = [(pop, seat) for pop in POPS for seat in (0, 1)]
        aux.shuffle(legs)
        opening = None
        for pop, seat in legs:
            arena = configured(case, seat, 'shared', .88, capacity_key)
            rank = {ORDER[k]: i for i, k in enumerate(POPS[pop])}
            for j in people:
                st = arena.students[j]
                if st.style != 'fast':
                    st.style = 'first'
                st.priority = tuple(sorted(st.priority, key=lambda x: rank[arena.board[x]['course']]))
            obs = arena.observation(seat)
            if opening is None:
                opening = obs
            assert opening == obs
            agents = [create(), new_agent('planner')]
            result = arena.run(agents[::-1] if seat else agents, 300)[seat]
            rows.append(dict(board=idx, group=group, population=pop, seat=seat,
                             **{k: result[k] for k in ('complete', 'coverage', 'earned', 'invalid')}))
    return rows


def summarize(rows):
    scores = {}
    for pop in POPS:
        subset = [r for r in rows if r['population'] == pop]
        scores[pop] = {k: mean(r[k] for r in subset) for k in ('complete', 'coverage', 'earned')}
        scores[pop]['invalid_total'] = sum(r['invalid'] for r in subset)
    e, l = (scores[p]['complete'] for p in ('E', 'L'))
    return dict(worlds=len(rows)//4, legs=len(rows), by_population=scores,
                mean_completion=(e+l)/2, worst_completion=min(e, l),
                E_minus_L_pp=100*(e-l))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('policy', help=', '.join((*contest.POLICIES, 'early', 'late', 'module:factory')))
    p.add_argument('--per-group', type=int, default=1)
    p.add_argument('--seed', type=int, help='Practice or replay. Omit for a fresh random draw.')
    p.add_argument('--record', help='New private JSON file with seed and per-leg outcomes.')
    a = p.parse_args()
    if not __debug__ or a.per_group < 1 or not (a.policy in (*contest.POLICIES, 'early', 'late') or ':' in a.policy):
        p.error('Use an advertised policy, positive group size and enabled assertions.')
    seed = a.seed if a.seed is not None else secrets.randbits(128)
    rows = run(factory(a.policy), seed, a.per_group)
    report = dict(policy=a.policy, **summarize(rows))
    if a.record:
        fd = os.open(a.record, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf8') as f:
            json.dump(dict(seed=seed, per_group=a.per_group, report=report, rows=rows), f, indent=2)
    print(json.dumps(report, indent=2))
