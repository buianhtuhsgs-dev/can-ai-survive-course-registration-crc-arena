"""CRC Arena generator (RC1 draws preserved). The evaluator supplies private case seeds."""
from dataclasses import dataclass
import random
import hashlib
from .scoring import PROFILES


def key(*parts):
    data = '|'.join(map(str, parts)).encode()
    return int.from_bytes(hashlib.blake2b(data, digest_size=8).digest(), 'big')


@dataclass(frozen=True)
class Regime:
    supply: float
    spread: int
    service: int
    down: float
    lost: float
    rush: float
    releases: float
    blackouts: int
    change: bool = False


REGIMES = {
    'calm':    Regime(1.46, 6800,  6, .006, .006, .12, .015, 0),
    'scarce':  Regime( .88, 1900,  9, .012, .012, .25, .015, 0),
    'rush':    Regime(1.12,  550, 13, .020, .015, .80, .030, 0),
    'outage':  Regime(1.22, 2200, 13, .080, .075, .24, .040, 2),
    'churn':   Regime(1.08, 2200, 10, .025, .025, .25, .220, 0),
    'shift':   Regime( .96, 1200, 15, .045, .045, .15, .100, 1, True),
}

COURSES = [
    ('BIO', 'Động vật học động vật không xương sống', 3, 2),
    ('MAT', 'Giải tích 2', 3, 3),
    ('ORG', 'Hoá hữu cơ', 3, 2),
    ('ANA', 'Hoá phân tích', 2, 3),
    ('DATA', 'Nhập môn phân tích dữ liệu', 2, 4),
    ('POL', 'Kinh tế chính trị', 1, 5),
    ('HCM', 'Tư tưởng Hồ Chí Minh', 1, 5),
    ('SKILL', 'Kỹ năng bổ trợ', 1, 5),
    ('AI', 'Nhập môn công nghệ số và ứng dụng AI', 1, 1)
]
DURATIONS = (4,3,4,3,3,2,2,3,1)
N = 36
DEADLINE = 30000


CORE=tuple(REGIMES)
TRANSFER=('compressed','mixed')
REGIMES.update(compressed=Regime(1.07,1100,11,.02,.02,.48,.06,0,True),
               mixed=Regime(1.11,1600,15,.035,.035,.32,.15,1,True))


DIAGNOSTIC = ('threshold',)
REGIMES['threshold'] = Regime(1.40, 1500, 10, .015, .015, .30, .22, 0)


def compatible(sections):
    """Existence only. Never select, store or label a planted answer."""
    domains={}
    for row in sections.values():
        domains.setdefault(row['course'],[])
        if row['min_size']==0:
            domains[row['course']].append(sum(1<<t for t in row['slots']))
    lists=sorted(domains.values(),key=len)
    def solve(k,used):
        if k==len(lists):
            return True
        return any(solve(k+1,used|m) for m in lists[k] if not used&m)
    return solve(0,0)


def make_world(stratum,seed):
    cfg=REGIMES[stratum]
    root=key('CRC2.0rc1',stratum,seed)
    rng=random.Random(key(root,'board'))
    courses=[dict(id=c,name=name,weight=w) for c,name,w,_ in COURSES]
    rng.shuffle(courses)
    counts=[c[-1] for c in COURSES]
    days=6
    if stratum=='compressed':
        counts=[2,2,3,2,3,4,4,4,1]
        days=5
    if stratum=='mixed':
        counts=[3,2,2,4,3,4,3,6,1]
    for attempt in range(10000):
        rows=[]
        for (code,_,_,_),k,n in zip(COURSES,DURATIONS,counts):
            if code=='AI':
                options=[[p] for p in (range(72,84) if stratum!='mixed' else range(84))]
            elif code=='BIO':
                options=[[12*d+p for p in (a,a+1,b,b+1)]
                         for d in range(days) for a in range(5) for b in range(6,11)]
            else:
                options=[list(range(start,start+k)) for d in range(days)
                         for base in (0,6) for a in range(7-k)
                         for start in [12*d+base+a]]
            samples=rng.sample(options,n)
            at_risk=set(rng.sample(range(n),n//2)) if code=='SKILL' else set()
            scale=rng.uniform(.91,1.10)*N*cfg.supply/n
            for j,slots in enumerate(samples):
                h=rng.uniform(.76,1.24) if stratum=='mixed' else 1
                size=N if code=='AI' else max(2,round(scale*h))
                minimum=round(size*.65) if j in at_risk else 0
                # In the cancellation diagnostic, all but one SKILL section
                # need near-full enrollment. Keep a structurally safe path.
                if stratum == 'threshold' and code == 'SKILL':
                    minimum = size - (j % 2) if j else 0
                rows.append(dict(course=code,slots=slots,cap=size,min_size=minimum))
        # Assign randomized opaque IDs only after sampling every section.
        rng.shuffle(rows)
        ids=rng.sample(range(1000,10000),len(rows))
        sections={f'S{x}':dict(id=f'S{x}',**r) for r,x in zip(rows,ids)}
        if compatible(sections):
            break
    else:
        raise RuntimeError('cannot draw an individually feasible board')
    r=random.Random(key(root,'server'))
    windows=[(s,s+r.randint(900,2400)) for s in
             [r.randint(300,6000)+i*8700 for i in range(cfg.blackouts)]]
    pref=PROFILES[key(root,'preference')%len(PROFILES)].copy()
    if stratum=='mixed':
        pref=dict(early=.13,late=.22,overload=.19,gap=.38,days=.08)
    return root,cfg,courses,sections,pref,windows,None
