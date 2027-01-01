"""CRC Arena. Discrete events on a millisecond clock. No web access."""
from dataclasses import dataclass, field
from collections import Counter
from heapq import heappush, heappop
import random
import time
from .scoring import evaluate
from .worlds import make_world, N, DEADLINE, key


@dataclass
class Student:
    held: set = field(default_factory=set)
    taken: set = field(default_factory=set)
    mask: int = 0
    online: bool = True
    last: str = 'start'
    view: tuple = ()
    turn: int = 0
    failures: int = 0
    released: bool = False
    style: str = ''
    priority: tuple = ()
    changed: bool = False


class Arena:
    def __init__(self, stratum, seed, trace=False):
        (self.root, self.cfg, self.courses, self.board, self.pref,
         self.windows, self.witness) = make_world(stratum, seed)
        self.sids = list(self.board)
        self.slotmask = {s:sum(1<<p for p in row['slots']) for s,row in self.board.items()}
        self.free = {s:r['cap'] for s,r in self.board.items()}
        self.students = [Student() for _ in range(N)]
        self.log = [] if trace else None
        self.stats = [Counter(), Counter()]
        self.queue = []
        self.busy = 0
        self.t = 0
        self.seq = 0
        self.cancelled = []
        self.finished = False
        self.recorded_delay = None  # judge-side resimulation only
        self.think = [0,0]
        initial = self.snapshot(0)
        for i, st in enumerate(self.students):
            st.view = initial
            if i >= 2:
                r = random.Random(key(self.root, i, 'style'))
                st.style = 'fast' if r.random() < self.cfg.rush else r.choice(
                    ('anchor','scarce','random','first'))
                st.priority = tuple(r.sample(self.sids, len(self.sids)))
                self.push(r.randint(0,self.cfg.spread), 'decide', i)
        self.push(0, 'decide', 0)
        self.push(0, 'decide', 1)

    def push(self, t, kind, i, data=None):
        if t < DEADLINE:
            self.seq += 1
            tie = key(self.root, 'tie', t, kind, i, self.students[i].turn)
            heappush(self.queue, (t, tie, self.seq, kind, i, data))

    def snapshot(self, i):
        return (self.t, tuple(sorted(self.students[i].held)), tuple(self.free.values()))

    def observation(self,i):
        st = self.students[i]
        t, held, frees = st.view
        # Fresh values only. Do not expose mutable internal state to a policy.
        return dict(t=self.t, deadline=DEADLINE, last=st.last, online=st.online,
                    snapshot_at=t, held=list(held), preferences=self.pref.copy(),
                    courses=[dict(c) for c in self.courses],
                    sections=[dict(self.board[s], slots=list(self.board[s]['slots']), free=n)
                              for s,n in zip(self.sids, frees)])

    def bg(self, i, r):
        st = self.students[i]
        cfg = self.cfg
        if cfg.change and (self.t >= 3500 or st.failures >= 2):
            st.changed = True
        mode = 'fast' if st.changed else st.style
        delay = r.randint(30,120) if mode == 'fast' else r.randint(120,550)
        if not st.online:
            return 'login', None, delay
        held = st.view[1]
        # One intentional release per agent at most. The two halves of
        # any subsequent replacement are independent server transactions.
        if len(held) >= 5 and not st.released and r.random() < cfg.releases:
            st.released = True
            return 'drop', r.choice(held), delay
        if len(held) == len(self.courses):
            return 'finish', None, delay
        frees = dict(zip(self.sids, st.view[2]))
        pool = [s for s in st.priority if frees[s] and
                self.board[s]['course'] not in st.taken and not st.mask & self.slotmask[s]]
        if not pool:
            return ('sync' if st.last=='wait' else 'wait'), None, delay
        if mode == 'anchor':
            order = ('BIO','MAT','ORG','ANA','DATA','POL','HCM','SKILL','AI')
            pick = min(pool, key=lambda s:order.index(self.board[s]['course']))
        elif mode == 'scarce':
            totals = Counter()
            for s in pool:
                totals[self.board[s]['course']] += frees[s]
            pick = min(pool, key=lambda s:totals[self.board[s]['course']])
        elif mode == 'random':
            pick = r.choice(pool)
        else:
            pick = pool[0]
        return 'add', pick, delay

    def parse(self, act):
        if type(act) is dict and type(act.get('op')) is str:
            op = act['op']
            if op in ('add','drop') and set(act)=={'op','id'} and type(act['id']) is str and act['id'] in self.board:
                return op, act['id']
            if op in ('sync','wait','login','finish') and len(act)==1:
                return op, None
        return 'invalid', None

    def decide(self, i, agent, budget):
        st = self.students[i]
        st.turn += 1
        if i>=2:
            r = random.Random(key(self.root, 'choice', i, st.turn))
            op, sid, delay = self.bg(i, r)
        else:
            obs = self.observation(i)
            t0 = time.perf_counter_ns()
            act = agent[i](obs)
            elapsed = (time.perf_counter_ns()-t0+999999)//1000000
            delay = budget if budget is not None else max(1, elapsed)
            if self.recorded_delay is not None:
                delay = self.recorded_delay(i)
            self.think[i] += delay
            op, sid = self.parse(act)
            self.stats[i]['actions'] += 1
            self.stats[i]['invalid'] += int(op=='invalid' or (not st.online and op in ('add','drop','sync')) or (st.online and op=='login'))
            if self.log is not None:
                self.log.append(dict(event='decision', seat=i, obs=self.observation(i), action=act, cost=delay))
        self.push(self.t+delay, 'send', i, (op,sid))

    def send(self, i, data):
        op, sid = data
        st = self.students[i]
        if op == 'finish':
            return
        if op in ('wait','invalid') or (not st.online and op!='login') or (st.online and op=='login'):
            if op not in ('wait','invalid'):
                op = 'invalid' if st.online else 'offline'
            self.push(self.t+(500 if op=='wait' else 250), 'reply', i, (op,None))
            return
        r = random.Random(key(self.root, 'network', i, st.turn))
        delay = r.randint(40,140)
        if op == 'login':
            delay += r.randint(650,1800)
        self.push(self.t+delay, 'arrive', i, (op, sid))

    def arrive(self, i, data):
        start = max(self.t, self.busy)
        self.busy = start + self.cfg.service
        self.push(self.busy, 'commit', i, data)

    def apply(self, i, op, sid):
        st = self.students[i]
        if op in ('login', 'sync'):
            return 'ok'
        row = self.board[sid]
        course, mask = row['course'], self.slotmask[sid]
        if op == 'drop':
            if sid not in st.held:
                return 'invalid'
            st.held.remove(sid)
            st.taken.remove(course)
            st.mask ^= mask
            self.free[sid] += 1
        else:
            if course in st.taken:
                return 'duplicate'
            if st.mask & mask:
                return 'conflict'
            if self.free[sid] <= 0:
                return 'full'
            st.held.add(sid)
            st.taken.add(course)
            st.mask |= mask
            self.free[sid] -= 1
        return 'ok'

    def commit(self, i, data):
        op, sid = data
        r = random.Random(key(self.root, 'outcome', i, self.students[i].turn))
        fail, lost, lag = r.random(), r.random(), r.randint(50,190)
        down = fail < self.cfg.down or any(a<=self.t<b for a,b in self.windows)
        if down:
            result = 'offline'
            status = 'timeout'
        else:
            result = self.apply(i, op, sid)
            status = 'timeout' if lost < self.cfg.lost else result
        if i < 2:
            self.stats[i]['requests'] += 1
            self.stats[i]['timeouts'] += int(status=='timeout')
            self.stats[i]['full'] += int(result=='full')
            if self.log is not None:
                self.log.append(dict(event='commit', seat=i, t=self.t, op=op, id=sid,
                                     outcome=result, intended_reply=status))
        if status=='timeout':
            lag += 700
            view = None
        else:
            view = self.snapshot(i)
        self.push(self.t+lag, 'reply', i, (status,view))

    def reply(self, i, data):
        st = self.students[i]
        status, view = data
        if view is not None:
            st.view = view
            st.online = True
        if status == 'timeout':
            st.online = False
        if status not in ('ok','wait'):
            st.failures += 1
        st.last = status
        self.push(self.t, 'decide', i)

    def settle(self):
        # Simultaneous removal. No further registration round.
        assert not self.finished
        self.t = DEADLINE
        self.cancelled = [s for s,r in self.board.items()
                          if 0 < r['cap']-self.free[s] < r['min_size']]
        before = [sorted(st.held) for st in self.students[:2]]
        for s in self.cancelled:
            for i, st in enumerate(self.students):
                if s in st.held:
                    self.apply(i,'drop',s)
        self.finished = True
        self.check()
        results=[]
        for i in range(2):
            held = sorted(self.students[i].held)
            out = evaluate(held, self.board, self.courses, self.pref)
            out.update({k:self.stats[i][k] for k in ('actions','requests','timeouts','full','invalid')})
            out.update(lost_cancel=len(before[i])-len(held), think_ms=self.think[i], held=' '.join(held))
            results.append(out)
        if self.log is not None:
            self.log.append(dict(event='settlement', t=self.t, before=before,
                                 cancelled=self.cancelled, results=results))
        return results

    def check(self):
        occ = Counter(s for st in self.students for s in st.held)
        for s,row in self.board.items():
            assert 0 <= self.free[s] <= row['cap'] and occ[s]+self.free[s]==row['cap']
        for st in self.students:
            assert len(st.held)==len(st.taken)
            assert {self.board[s]['course'] for s in st.held} == st.taken
            assert st.mask == sum(self.slotmask[s] for s in st.held)
            assert st.mask.bit_count()==sum(len(self.board[s]['slots']) for s in st.held)

    def run(self, agent, budget=300):
        """budget in ms per decision, or None for measured wall time."""
        assert not self.finished and (budget is None or budget>0)
        while self.queue:
            self.t, _, _, kind, i, data = heappop(self.queue)
            if kind == 'decide':
                self.decide(i, agent, budget)
            elif kind == 'send':
                self.send(i, data)
            elif kind == 'arrive':
                self.arrive(i, data)
            elif kind == 'commit':
                self.commit(i, data)
            else:
                self.reply(i, data)
        return self.settle()
