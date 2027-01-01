"""One independent block per seed, including every condition and both seats."""
from collections import Counter, defaultdict
from random import Random
from statistics import mean

from .catalog import digest


def intervals(blocks):
    # Both estimands and every condition use the same resampled indices.
    if len(blocks) < 10:
        return None
    random = Random(731)
    draws = [[], []]
    for _ in range(4000):
        sample = random.choices(blocks, k=len(blocks))
        for target, values in zip(draws, zip(*sample)):
            target.append(sum(values) / len(values))
    return [[v[100], v[-101]] for v in map(sorted, draws)]


class Cell:
    def __init__(self):
        self.blocks = defaultdict(Counter)
        self.outcomes = Counter()
        self.metrics = [Counter(), Counter()]
        self.usage = [Counter(), Counter()]
        self.labels = None

    def add(self, row):
        b = self.blocks[row['block']]
        self.outcomes[row['pointA']] += 1
        b['n'] += 1
        b['points'] += row['pointA']
        for i, name in enumerate('AB'):
            result = row['results'][i]
            b[name] += result['score'][0]
            labels = set(result['metrics'])
            if self.labels is None:
                self.labels = labels
            elif self.labels != labels:
                raise ValueError('metric names changed across players or legs')
            self.metrics[i].update(result['metrics'])
            self.usage[i].update(row['usage'][i])

    def report(self):
        blocks = [(r['points']/r['n'], (r['A']-r['B'])/r['n'])
                  for _, r in sorted(self.blocks.items())]
        n = sum(self.outcomes.values())
        bounds = intervals(blocks)
        result = dict(blocks=len(blocks), legs=n,
                      wdl=[self.outcomes[p] for p in (1, .5, 0)],
                      points_A=mean(b[0] for b in blocks),
                      points_A_ci95=bounds[0] if bounds else None,
                      completion_delta=mean(b[1] for b in blocks),
                      completion_delta_ci95=bounds[1] if bounds else None)
        for i, name in enumerate('AB'):
            result[name] = dict(complete=sum(r[name] for r in self.blocks.values()) / n,
                                all_legs_complete=mean(r[name] == r['n'] for r in self.blocks.values()),
                                mean_metrics={k:v/n for k,v in self.metrics[i].items()},
                                known_usage=dict(self.usage[i]))
        return result


class Summary:
    """Store only counters per independent block, never whole game histories."""
    def __init__(self):
        self.total = Cell()
        self.groups = defaultdict(Cell)

    def add(self, row):
        self.total.add(row)
        self.groups[row['group']].add(row)

    def finish(self, meta):
        pack = meta['pack']
        return dict(task=pack['id'], version=pack['version'], engine=pack['engine'],
                    pack_sha256=digest(pack), commitment=digest(meta),
                    public_practice=meta['practice'], entrants=meta['names'],
                    step_ms=meta['step_ms'], repeats=meta['repeats'], score=meta['score'],
                    bootstrap=dict(unit='paired seed block', draws=4000, seed=731,
                                   minimum_blocks=10, method='percentile', level=.95),
                    overall=self.total.report(),
                    groups={k:v.report() for k,v in sorted(self.groups.items())})


def render(summary):
    lines = [f"{summary['task']} v{summary['version']}   A={summary['entrants'][0]}   "
             f"B={summary['entrants'][1]}   {summary['step_ms']} ms per decision",
             'Public practice' if summary['public_practice'] else 'Fresh draw',
             'Group            Legs     A W/D/L         A points    A complete    B complete']
    for label, r in [*summary['groups'].items(), ('[all]', summary['overall'])]:
        wdl = '/'.join(map(str, r['wdl']))
        lines.append(f"{label:<16} {r['legs']:>4}    {wdl:<14} {r['points_A']:>8.2%}"
                     f"      {r['A']['complete']:>8.2%}      {r['B']['complete']:>8.2%}")
    overall = summary['overall']
    lines.append(f"{overall['blocks']} independent seed blocks. All groups and seats stay paired.")
    if overall['points_A_ci95']:
        for key in ('points_A','completion_delta'):
            lo, hi = overall[key+'_ci95']
            lines.append(f"{key} {overall[key]:.2%}   95% paired interval [{lo:.2%}, {hi:.2%}]")
    else:
        lines.append('Demo only. Fewer than 10 blocks, intervals withheld.')
    return '\n'.join(lines)
