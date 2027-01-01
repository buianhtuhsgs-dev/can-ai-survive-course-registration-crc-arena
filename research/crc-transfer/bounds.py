"""Finite-panel upper envelopes for opening selection between two fixed policies."""
import sys, json, csv
from pathlib import Path
from collections import defaultdict,Counter
from statistics import mean
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'crc-pilot'))
from analyze import estimates

def calc(rows):
    pairs=defaultdict(dict)
    for r in rows:
        if r['policy'] not in ('early','late'):continue
        key=(r['group'],int(r['board']),int(r['seat']))
        j=(r['population'],r['policy'][0])
        assert j not in pairs[key]
        pairs[key][j]=int(r['complete'])
    counts=Counter()
    cell=Counter()
    by=defaultdict(list)
    for (g,b,s),v in sorted(pairs.items()):
        assert len(v)==4
        a,b1,c,d=(v[k] for k in [('E','e'),('E','l'),('L','e'),('L','l')])
        cell[f'{a}{b1}{c}{d}']+=1
        data=dict(early=a+c, late=b1+d, matched=a+d, blind=max(a+c,b1+d), oracle=max(a,b1)+max(c,d))
        counts.update(data)
        by[g,b].append([(data['matched']-data['blind'])/2,(data['oracle']-data['blind'])/2])
    groups=defaultdict(list)
    for (g,b),v in sorted(by.items()):
        assert len(v)==2
        groups[g].append(list(map(mean,zip(*v))))
    assert counts['oracle']-counts['blind']==cell['1001']+cell['0110']
    return dict(worlds=len(by),denominator=2*len(pairs),totals=counts,patterns=cell,
            pp=dict(zip(['matched_minus_blind','oracle_minus_blind'],estimates(groups))))
if __name__=='__main__':
    d={}
    for k,f in [('Planner','crc-pilot/trial/legs.json'),('Support','crc-review-extra/support_legs.json')]:
        d[k]=calc(json.loads((ROOT/f).read_bytes()))
    with (ROOT/'crc-pilot/mixtures.csv').open() as h:
        d['mix17']=calc([dict(r,population=r['background'][0].upper()) for r in csv.DictReader(h) if r['count']=='17'])
    print(json.dumps(d,indent=2))
