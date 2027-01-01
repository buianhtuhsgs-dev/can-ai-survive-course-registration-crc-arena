"""Re-score all upstream calibration and study rows from holdings using rational arithmetic.
The world generator is shared. This is an independent scoring formula, not a second simulator.
"""
import csv, json, sys
from fractions import Fraction as F
from pathlib import Path
from math import isclose
from functools import lru_cache
from collections import defaultdict
sys.path.insert(0,str(Path.cwd()))
from crc_arena.worlds import make_world

@lru_cache(None)
def board(group,seed):
    _,_,courses,sections,pref,_,_=make_world(group,seed)
    return {c['id']:c['weight'] for c in courses},sections,pref
def score(row,player,world):
    w,sections,pref=world
    days=defaultdict(set)
    picked=set()
    for key in row[player+'_held'].split():
        s=sections[key]
        assert s['course'] not in picked
        picked.add(s['course'])
        for slot in s['slots']:
            d,h=divmod(slot,12)
            assert h not in days[d]
            days[d].add(h)
    assert len(w)==9 and sum(w.values())==17
    f=int(picked==w.keys())
    c=F(sum(w[x] for x in picked),17)
    p=dict(early=F(sum(bool(D & {0,1}) for D in days.values()),3),
           late=F(sum(bool(D & {10,11}) for D in days.values()),3),
           overload=F(sum((len(D)-6) for D in days.values() if len(D)>6),6),
           gap=F(sum(len(set(range(min(D),max(D)+1))-D) for D in days.values()),8),
           days=F(max(0,len(days)-3),4))
    q=max(0,min(1,1-sum(min(1,p[k])*F(str(v)) for k,v in pref.items())))
    for key,actual in dict(complete=f,coverage=c,quality=q,earned=f*q).items():
        assert isclose(float(row[player+'_'+key]),float(actual),rel_tol=0,abs_tol=1e-12)
    return (f,round(c,12),round(f*q,12))
def main():
    if not __debug__:raise ValueError('Enable assertions')
    paths=sorted([f for sub in ['panel','study'] for f in (Path('examples')/sub).glob('*/duels.csv')])
    n=0
    worlds=set()
    selfplay=[]
    for path in paths:
        metadata=json.loads((path.parent/'reveal.json').read_text())
        with path.open() as h:
            for r in csv.DictReader(h):
                case=tuple(metadata['cases'][int(r['board'])])
                worlds.add(case)
                world=board(*case)
                a,b=[score(r,p,world) for p in 'AB']
                value=1 if a>b else (0 if a<b else .5)
                assert float(r['pointA'])==value
                if metadata['entrants']==['planner','planner']: selfplay.append(value)
                n+=1
    assert n==4050 and len(worlds)==315 and len(selfplay)==180 and sum(selfplay)==90
    print(json.dumps(dict(legs=n,schedules=2*n,base_worlds=len(worlds),mismatches=0,
                     planner_selfplay_wdl=[selfplay.count(k) for k in (1,.5,0)]),indent=2))
if __name__=='__main__': main()
