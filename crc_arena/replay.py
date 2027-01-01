"""Re-simulate a run locally, without API calls. Use only on revealed runs."""
import csv
import json
from collections import deque
from pathlib import Path

from .contest import points
from .model_client import decode
from .engine import Arena
from .new_agents import new_agent
from .opportunity import Plans, summarize
from .worlds import DEADLINE


class ObservedArena(Arena):
    """Judge-only monitor. Never part of a live decision or measured latency."""
    def start_recording(self, order):
        self.order = order
        self.index = Plans(self.courses, self.board, self.pref)
        self.frames = []
        self.frame('server', 'start')

    def frame(self, actor, op, sid=None, outcome='', lost=False):
        states = [self.index.measure(self.students[self.order.index(s)].held,
                                     self.free, self.finished) for s in 'AB']
        if actor == 'other' and states == self.frames[-1]['states']:
            # Retain seat closures and releases, even outside both live plans.
            if self.free[sid] != (0 if op == 'add' else 1):
                return
        self.frames.append(dict(t=self.t, actor=actor, op=op, id=sid, outcome=outcome,
                                lost=lost, free=list(self.free.values()), states=states))

    def commit(self, i, data):
        op, sid = data
        before = self.free.get(sid)
        super().commit(i, data)
        if i < 2:
            event = self.log[-1]
            self.frame(self.order[i], op, sid, event['outcome'],
                       event['outcome'] != 'offline' and event['intended_reply'] == 'timeout')
        elif sid and self.free[sid] != before:
            self.frame('other', op, sid, 'ok')

    def send(self, i, data):
        super().send(i, data)
        op, sid = data
        if i < 2:
            if op in ('finish', 'wait'):
                self.frame(self.order[i], op)
            elif op == 'invalid' or self.students[i].online == (op == 'login'):
                self.frame(self.order[i], 'invalid', sid, 'invalid')

    def settle(self):
        scores = super().settle()
        self.frame('server', 'settle')
        return scores


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def replay_leg(path, meta, row, monitor=False):
    """Verify each score and (if present) each action, observation and commit.

    Recorded model actions and wall durations are inputs to replay. Built-in
    actions are always regenerated, including in mixed model/script games.
    """
    tag, rep, pos = (int(row[k]) for k in ('board','repeat','seatA'))
    case = meta['cases'][tag]
    clock = meta['step_ms']
    order = 'BA' if pos else 'AB'
    spec = dict(zip('AB', meta['entrants']))
    file = Path(path) / f'audit_{tag}_{rep}_{pos}.json'
    required = meta['audit'] or clock is None or 'model' in spec.values()
    log = None
    if required or file.exists():
        log = decode(file.read_text(encoding='utf-8'))
        if not isinstance(log, list) or not log:
            raise ValueError(f'empty audit {file.name}')
    arena = (ObservedArena if monitor else Arena)(*case, trace=monitor or log is not None)
    if monitor:
        arena.start_recording(order)
    if log:
        queues = [deque(e for e in log if e['event'] == 'decision' and e['seat'] == i)
                  for i in range(2)]

        def charge(i):
            if not queues[i]:
                raise ValueError('missing decision')
            cost = queues[i].popleft()['cost']
            if type(cost) is not int or cost < 1 or (clock is not None and cost != clock):
                raise ValueError('invalid time charge')
            return cost

        def recorded(i):
            def act(obs):
                if not queues[i] or not same(queues[i][0]['obs'], obs):
                    raise ValueError('invalid decision view')
                a = queues[i][0]['action']
                if a != {} and arena.parse(a)[0] == 'invalid':
                    # Model ids may be unknown to the board, still charged.
                    from .model_client import action
                    if not same(action({'content': json.dumps(a)}), a):
                        raise ValueError('noncanonical action')
                return a
            return act

        arena.recorded_delay = charge
    players = [recorded(i) if spec[s] == 'model' else new_agent(spec[s])
               for i, s in enumerate(order)]
    result = arena.run(players, clock)
    if log is not None and not same(log, arena.log):
        raise ValueError(f'audit differs from simulation in {file.name}')
    scores = [result[order.index(s)] for s in 'AB']
    for s, score in zip('AB', scores):
        if row[s + '_fault']:
            raise ValueError('connector failure, quarantine this run')
        for key, actual in score.items():
            if row[s + '_' + key] != str(actual):
                raise ValueError(f'{file.name} differs for {s}_{key}')
    point = points(*scores)
    if float(row['pointA']) != point:
        raise ValueError('point mismatch')
    if monitor:
        return dict(names=meta['names'], group=case[0], deadline=DEADLINE,
                    clock='Wall' if clock is None else f'{clock} ms',
                    courses=arena.courses, sections=list(arena.board.values()),
                    frames=arena.frames, results=scores, points=[point, 1-point])


def verify(path, diagnostics=None):
    from .report import load
    meta, rows = load(path)
    details = []
    for row in rows:
        p = replay_leg(path, meta, row, diagnostics is not None)
        if p:
            for values in summarize(p):
                details.append({**{k:row[k] for k in ('board','group','repeat','seatA')}, **values})
    if diagnostics is not None:
        with Path(diagnostics).open('x', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=details[0])
            w.writeheader()
            w.writerows(details)
    return len(rows)


def export(path, target, board=0, repeat=0, seat=0):
    from .report import load
    from .viewer import render
    meta, rows = load(path)
    key = tuple(map(str, (board, repeat, seat)))
    for r in rows:
        if tuple(r[k] for k in ('board','repeat','seatA')) == key:
            payload = replay_leg(path, meta, r, True)
            with Path(target).open('x', encoding='utf-8') as f:
                f.write(render(payload))
            return payload
    raise ValueError('leg not found')
