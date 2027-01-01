"""Four deterministic policies with observation-only input."""
from collections import defaultdict
from math import exp, fsum
from .scoring import quality
from .agents import make_agent

NEW = ('support','reserve','repair','hybrid')

def new_agent(name):
    if name in NEW:
        return Policy(name)
    return make_agent(name)

class Policy:
    def __init__(self,name):
        self.name=name
        self.fallback=make_agent('adaptive')
        self.plans=None
        self.last=None
        self.velocity={}
        self.drops=0
        self.abandoned=set()

    def start(self,o,board):
        self.w={c['id']:c['weight'] for c in o['courses']}
        self.course={s:r['course'] for s,r in board.items()}
        self.mx=max(r['cap'] for r in board.values())
        groups={c:[] for c in self.w}
        self.plans=[]
        for s,row in board.items():
            slots=tuple(row['slots'])
            groups[self.course[s]].append((s,slots,sum(1<<n for n in slots)))
        order=sorted(groups,key=lambda c:(len(groups[c]),c))
        def dfs(k,busy,slots,ids):
            if k==len(order):
                self.plans.append((frozenset(ids),quality(slots,o['preferences'])))
                return
            for s,ts,mask in groups[order[k]]:
                if not busy & mask:
                    dfs(k+1,busy|mask,slots+ts,ids+(s,))
        dfs(0,0,(),())
        self.latest={s:r['cap'] for s,r in board.items()}
        self.velocity={s:0.0 for s in board}
        self.last=0

    def __call__(self,o):
        if not o['online']:
            return {'op':'login'}
        board={s['id']:s for s in o['sections']}
        if self.plans is None:
            self.start(o,board)
        held=frozenset(o['held'])
        if len(held)==len(self.w):
            return {'op':'finish'}
        free={s:r['free'] for s,r in board.items()}
        if o['snapshot_at']>self.last:
            dt=max(200,o['snapshot_at']-self.last)
            for s in free:
                self.velocity[s]=.55*self.velocity[s]+.45*max(0,self.latest[s]-free[s])*500/dt
            self.last=o['snapshot_at']
            self.latest=free
        closed={s for s in board if free[s]==0 and s not in held}
        live=[(ids,q) for ids,q in self.plans if held<=ids and ids.isdisjoint(closed)]
        risk={s:max(0,r['min_size']-(r['cap']-free[s]+1)) for s,r in board.items()}
        if not live:
            if (self.name in ('repair','hybrid') and held and self.drops<2 and o['deadline']-o['t']>2300):
                choices=[]
                for ids,q in self.plans:
                    if not ids.isdisjoint(closed) or len(held-ids)!=1:
                        continue
                    (s,)=held-ids
                    if s in self.abandoned:
                        continue
                    need=ids-held
                    slack=min(free[x]/(1+self.velocity[x]) for x in need)
                    choices.append((not any(risk[x] for x in need),
                                    slack-.4*self.w[self.course[s]]+q,s))
                if choices:
                    s=max(choices)[-1]
                    self.drops+=1
                    self.abandoned.add(s)
                    return {'op':'drop','id':s}
            return self.fallback(o)
        if self.name=='support':
            mass=defaultdict(float)
            best=defaultdict(float)
            for ids,q in live:
                for s in ids-held:
                    mass[s]+=1
                    best[s]=max(best[s],q)
            groups=defaultdict(list)
            for s in sorted(mass):
                groups[self.course[s]].append(s)
            c=min(groups,key=lambda c:(c=='AI',len(groups[c]),sum(free[s] for s in groups[c]),-self.w[c],c))
            s=max(groups[c],key=lambda s:(mass[s],best[s],free[s],s))
            return {'op':'add','id':s}

        # Filter out avoidable cancellation risk. A class is safe if our
        # successful addition alone already takes it over the threshold.
        safe=[(ids,q) for ids,q in live if all(not risk[s] for s in ids-held)]
        if safe:
            live=safe
        if self.name=='hybrid':
            # Preserve options scoring within 3.5 percentage points of the best
            # surviving plan. Among them favor quality and registration safety.
            cutoff=max(q for ids,q in live)-.035
            live=[(ids,q) for ids,q in live if q>=cutoff]
        # Discount plans containing vulnerable seats, reward quality.
        # Sorted iterations make floating-point sums reproducible.
        margin={s:free[s]/(1+self.velocity[s]) for s in board}
        loss={s:1.35/(.35+margin[s])+.50*risk[s] for s in board}
        score=defaultdict(float)
        peak=defaultdict(float)
        for ids,q in live:
            need=sorted(ids-held)
            v=exp((35 if self.name=="hybrid" else 4)*q-fsum(loss[s] for s in need))
            for s in need:
                score[s]+=v
                peak[s]=max(peak[s],q)
        groups=defaultdict(list)
        for s in sorted(score):
            groups[self.course[s]].append(s)
        def danger(c):
            xs=groups[c]
            total=fsum(score[s] for s in xs)
            # High concentration implies few realistic alternative schedules.
            concentration=fsum((score[s]/total)**2 for s in xs)
            pressure=fsum(score[s]/total/(.5+margin[s]) for s in xs)
            return (c!='AI',concentration*(.80+pressure*3)*self.w[c]**.32,c)
        c=max(groups,key=danger)
        choice=max(groups[c],key=lambda s:(score[s]*exp(1.3*peak[s]),free[s],s))
        return {'op':'add','id':choice}
