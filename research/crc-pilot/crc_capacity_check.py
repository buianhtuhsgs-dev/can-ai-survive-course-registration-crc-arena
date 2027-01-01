"""Audit how reliably opening capacities alone identify a public CRC Core group.

From a CRC Arena source checkout (Python 3.12), run
    PYTHONPATH=. python3 /path/to/crc_capacity_check.py
Redirect stdout to save the JSON result. No network or model calls are made.
The generator uses a public seed only to replay each opening observation.
Prediction receives anonymous (section count, capacity) pairs and the published
Core supply levels. It never sees the seed, label, time slots, names, order,
future events or student behavior. No parameters are estimated on either panel.
"""
from collections import Counter, defaultdict
import json
from math import prod
from pathlib import Path

from crc_arena.engine import Arena
from crc_arena.report import load
from crc_arena.worlds import CORE, N, REGIMES

PANELS = ('examples/study/hybrid-repair-300', 'examples/panel/hybrid')
SUPPLIES = {g: REGIMES[g].supply for g in CORE}


def opening_features(sections):
    """One draw per course, not one draw per section. Ignore fixed singletons."""
    grouped = defaultdict(list)
    for section in sections:
        grouped[section['course']].append(section['cap'])
    observed = []
    for values in grouped.values():
        if len(values) == 1:  # AI is always a single section with capacity N.
            if values != [N]:
                raise ValueError('Unexpected singleton capacity')
            continue
        if len(set(values)) != 1 or values[0] <= 2:
            raise ValueError('Expected the Core capacity model')
        observed.append((len(values), values[0]))
    if len(observed) != 8 or len(grouped) != 9:
        raise ValueError('Expected eight variable courses and one singleton')
    return sorted(observed)


def mass(number, observed, supply):
    """Probability of a rounded capacity under one Core supply value."""
    scale = N * supply / number
    lo, hi = .91 * scale, 1.10 * scale
    overlap = min(hi, observed + .5) - max(lo, observed - .5)
    return max(0., overlap) / (hi - lo)


def predict(features):
    scores = {g: prod(mass(k, c, supply) for k, c in features)
              for g, supply in SUPPLIES.items()}
    best = max(scores.values())
    if best <= 0:
        raise ValueError('Out-of-support observation')
    winners = sorted(g for g, value in scores.items() if value == best)
    return winners[0], len(winners) > 1


def main():
    result = {
        'scope': 'Opening-view diagnostic on reused public development worlds',
        'method': ('Equal-prior maximum likelihood. For each non-singleton '
                   'course multiply one probability of observing its rounded '
                   'capacity under the Core uniform sampling rule. Exact ties '
                   'go to the alphabetically first group.'),
        'groups': list(CORE), 'supplies': SUPPLIES,
        'chance_balanced': 1 / len(CORE), 'panels': [],
    }
    seen = set()
    all_correct = all_tied = 0
    for path in PANELS:
        metadata, _ = load(Path(path))
        confusion = {g: Counter() for g in CORE}
        n = correct = tied = 0
        for gold, seed in metadata['cases']:
            if gold not in CORE:
                continue
            if (gold, seed) in seen:
                raise ValueError('Duplicate public world')
            seen.add((gold, seed))
            obs = Arena(gold, seed).observation(0)
            if obs['t'] != 0 or any(s['free'] != s['cap'] for s in obs['sections']):
                raise ValueError('Expected the untouched opening view')
            predicted, tie = predict(opening_features(obs['sections']))
            confusion[gold][predicted] += 1
            n += 1
            tied += tie
            correct += int(predicted == gold)
        if not n or len({sum(row.values()) for row in confusion.values()}) != 1:
            raise ValueError('Expected balanced representation of all Core groups')
        result['panels'].append({
            'path': path, 'worlds': n, 'correct': correct, 'accuracy': correct / n,
            'exact_ties': tied, 'true_by_predicted': confusion,
        })
        all_correct += correct
        all_tied += tied
    result['combined'] = dict(worlds=len(seen), correct=all_correct,
                              accuracy=all_correct / len(seen), exact_ties=all_tied)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
