"""Optimize only the static full-schedule problem at the initial snapshot."""
from .scoring import quality


def optimum(obs, order):
    groups = {c:[] for c in order}
    for s in obs['sections']:
        if s['free'] > 0:
            groups[s['course']].append((s['id'],tuple(s['slots']),sum(1<<x for x in s['slots'])))
    best_value, best_ids, count = -1, (), 0

    def visit(k, used, slots, ids):
        nonlocal best_value, best_ids, count
        if k==len(order):
            count += 1
            q = quality(slots, obs['preferences'])
            if q > best_value:
                best_value, best_ids = q, ids
            return
        for sid, times, mask in groups[order[k]]:
            if not used & mask:
                visit(k+1,used|mask,slots+times,ids+(sid,))

    visit(0,0,(),())
    return best_value, best_ids, count
