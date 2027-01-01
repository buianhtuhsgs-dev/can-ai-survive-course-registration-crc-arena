"""Exact, post-game diagnostics. No future arrivals or simulated actions are used."""
from .scoring import quality


class Plans:
    """One bit per full timetable, ordered by descending quality.

    The course domain is explicit so a course with no sections yields zero.
    The index is small for this generator. Do not scale it to a university.
    """
    def __init__(self, courses, board, preferences):
        self.board = board
        groups = {c['id']: [] for c in courses}
        for sid, row in board.items():
            slots = tuple(row['slots'])
            groups[row['course']].append((sid, slots, sum(1 << n for n in slots)))
        self.n = len(groups)
        choices = sorted(groups.values(), key=len)
        plans = []

        def visit(k, used, ids, times):
            if k == self.n:
                plans.append((quality(times, preferences), ids))
                return
            for sid, slots, mask in choices[k]:
                if not used & mask:
                    visit(k + 1, used | mask, ids + (sid,), times + slots)

        visit(0, 0, (), ())
        plans.sort(reverse=True)
        self.values = [q for q, _ in plans]
        self.full = (1 << len(plans)) - 1
        self.support = dict.fromkeys(board, 0)
        for i, (_, ids) in enumerate(plans):
            bit = 1 << i
            for sid in ids:
                self.support[sid] |= bit

    def measure(self, held, free, settled=False):
        """Count compatible extensions keeping all held sections.

        safe is immediate threshold support, never a survival guarantee.
        critical means a single remaining seat is on every extension. It
        measures exposure to closure, even if no rival can take that seat.
        """
        valid = 0 if settled and len(held) < self.n else self.full
        risky = 0
        for sid, row in self.board.items():
            owned = sid in held
            if owned:
                valid &= self.support[sid]
            elif free[sid] == 0:
                valid &= ~self.support[sid]
            if row['cap'] - free[sid] + int(not owned) < row['min_size']:
                risky |= self.support[sid]
        critical = sorted(s for s in self.board if valid and s not in held
                          and free[s] == 1 and valid & self.support[s] == valid)
        best = self.values[(valid & -valid).bit_length() - 1] if valid else None
        return dict(held=sorted(held), omega=valid.bit_count(),
                    safe=(valid & ~risky).bit_count(), critical=critical, best_q=best)


def summarize(payload):
    """One row per player. A natural narrowing after an add is not failure."""
    frames = payload['frames']
    for i, label in enumerate('AB'):
        start = frames[0]['states'][i]
        out = dict(side=label, omega_initial=start['omega'], first_zero_ms='',
                   first_zero_by='', zero_self=0, zero_rival=0, zero_background=0,
                   revivals=0, exposed_ms=0, lost_success=0, at_close=0,
                   cancelled=payload['results'][i]['lost_cancel'])
        for prev, curr in zip(frames, frames[1:]):
            x, y = prev['states'][i], curr['states'][i]
            if x['critical']:
                out['exposed_ms'] += curr['t'] - prev['t']
            if curr['op'] == 'settle':
                out['at_close'] = y['omega']
                continue
            actor = curr['actor']
            if actor == label and curr['lost'] and curr['outcome'] == 'ok':
                out['lost_success'] += int(curr['op'] in ('add', 'drop'))
            if x['omega'] and not y['omega']:
                why = 'self' if actor == label else ('rival' if actor in ('A','B') else 'background')
                if not out['first_zero_by']:
                    out.update(first_zero_ms=curr['t'], first_zero_by=why)
                out['zero_' + why] += 1
            elif not x['omega'] and y['omega']:
                out['revivals'] += 1
        yield out
