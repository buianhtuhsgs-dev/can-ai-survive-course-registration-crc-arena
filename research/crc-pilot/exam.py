"""Frozen local dry run for deterministic, reviewed policies. No sandbox.
Run from the CRC checkout. This simulator is separate from the upstream duels.
"""
import argparse, csv, hashlib, json, os, secrets, sys
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from pathlib import Path
from statistics import mean
from blind import run, factory, summarize, CORE
from analyze import estimates
from crc_arena.model_client import public
from crc_arena.contest import frozen
from reproduce import TREE
HERE=Path(__file__).resolve().parent
NAMES=('first','early','late','repair','guest:make')
SOURCES=('exam.py','blind.py','followup.py','pilot.py','analyze.py','guest.py','reproduce.py')
def pack(x):
    return json.dumps(x,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
def digest(data):
    return hashlib.sha256(data).hexdigest()
def manifest(seed, size):
    return dict(version=1,python=sys.version.split()[0], tree=TREE, upstream_files=frozen(),
                supplement={f:digest((HERE/f).read_bytes()) for f in SOURCES},
                seed=seed,per_group=size,entrants=list(NAMES),decision_ms=300,
                primary='equally weighted E and L completion vs Planner',contrast='interaction E-order versus L-order',tie='share rank')
def seal(path,size):
    path.mkdir(mode=0o700)
    x=manifest(secrets.randbits(192),size)
    (path/'sealed.json').write_bytes(pack(x))
    commit=digest(pack(x))
    (path/'pledge.txt').write_text(commit+'\n')
    print(commit,flush=True)
def one(job):
    name, seed, size=job
    make=factory(name)
    traces=[]
    def fresh():
        policy=make()
        state=hashlib.sha256()
        traces.append(dict(decisions=0))
        rec=traces[-1]
        def decision(obs):
            clean=public(obs)
            assert clean==obs
            if not rec['decisions']:
                assert obs['t']==0 and obs['online'] and not obs['held']
                rec['opening']=digest(pack(clean))
            state.update(pack(clean)+b'\n')
            a=policy(clean)
            state.update(pack(a)+b'\n')
            rec['history']=state.hexdigest()
            rec['decisions']+=1
            return a
        return decision
    rows=run(fresh,seed,size)
    return [dict(policy=name,**row,**tr) for row,tr in zip(rows,traces,strict=True)]
def stats(rows,size):
    byname={p:[] for p in NAMES}
    boards=defaultdict(dict)
    for r in rows:
        key=(r['policy'],r['population'],r['seat'])
        assert key not in boards[r['board']]
        boards[r['board']][key]=r
        byname[key[0]].append(r)
    assert len(boards)==6*size
    groups=defaultdict(list)
    for _,d in sorted(boards.items()):
        assert len(d)==4*len(NAMES)
        assert len({r['opening'] for r in d.values()})==1
        assert len({r['group'] for r in d.values()})==1
        profile=next(iter(d.values()))['group']
        assert profile in CORE
        def f(p,c):
            return mean(d[p,c,s]['complete'] for s in (0,1))
        def avg(p):
            return (f(p,'E')+f(p,'L'))/2
        groups[profile].append([avg(p) for p in NAMES]+[f('early','E')-f('late','E')-f('early','L')+f('late','L'),
                 f('early','E')-f('late','E'),f('early','L')-f('late','L'),avg('guest:make')-avg('repair')])
    assert all(len(groups[g])==size for g in CORE)
    report={}
    for p,subset in byname.items():
        report[p]=dict(**summarize(subset),completed={c:sum(r['complete'] for r in subset if r['population']==c) for c in ('E','L')},
                       actions=sum(r['decisions'] for r in subset))
    effects=dict(zip(NAMES+('interaction','early_minus_late_crowd_E','early_minus_late_crowd_L','guest_minus_repair'),estimates(groups),strict=True))
    return dict(primary='Mean completion across E and L (larger is better). Exact ties share a rank.',
                units='Rates in 0 to 1. Effects below in percentage points. Paired stratified bootstrap by world, 4000 draws.',
                entrants=report,percent_or_pp=effects)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=('seal','run','verify'))
    ap.add_argument('path',type=Path)
    ap.add_argument('--expect')
    ap.add_argument('--per-group',type=int,default=16)
    ap.add_argument('--jobs',type=int,default=4)
    a=ap.parse_args()
    if not __debug__ or a.per_group<10 or a.jobs<1: ap.error('Enable assertions, use >=10 worlds per group and >=1 process.')
    path=a.path
    if a.action=='seal':
        return seal(path,a.per_group)
    x=json.loads((path/'sealed.json').read_bytes())
    if not a.expect or a.expect!=digest(pack(x)) or (path/'pledge.txt').read_text().strip()!=a.expect:
        ap.error('Manifest pledge mismatch')
    size=x['per_group']
    if x!=manifest(x['seed'],size):
        ap.error('Code or Python version changed. Use the published versions.')
    if a.action=='run':
        (path/'started').touch(exist_ok=False)
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        rows=[r for group in pool.map(one,[(p,x['seed'],size) for p in NAMES]) for r in group]
    out=stats(rows,size)
    if x!=manifest(x['seed'],size): raise ValueError('Source changed during run')
    for file,data in [('legs.json',rows),('scores.json',out)]:
        if a.action=='run':
            with (path/file).open('x') as h: json.dump(data,h,indent=2)
        elif pack(json.loads((path/file).read_bytes()))!=pack(data):
            raise ValueError('Reproduction mismatch for '+file)
    print(a.action,len(rows),'legs',len(rows)//(4*len(NAMES)),'worlds. MATCH' if a.action=='verify' else 'worlds. DONE')
if __name__=='__main__':main()
