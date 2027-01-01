"""Post hoc shortcut audit on the now-public exam draw. No claim of held-out testing.
How easy is population inference using a passive public-data probe?
"""
import json
from fractions import Fraction
from pathlib import Path
from blind import run
from statistics import mean
from collections import defaultdict
from analyze import estimates
HERE=Path(__file__).resolve().parent
def main():
    meta=json.loads((HERE/'trial/sealed.json').read_bytes())
    all_turns=[]
    def make():
        views=[]
        all_turns.append(views)
        def act(o):
            if not o['online']:
                return {'op':'login'}
            assert not o['held']
            # Compare the number of unavailable seats in two blocks,
            # per course, from an observer that holds nothing.
            first=sum(s['cap']-s['free'] for s in o['sections'] if s['course'] in {'BIO','MAT','ORG'})
            rest=sum(s['cap']-s['free'] for s in o['sections'] if s['course'] in {'ANA','DATA','POL','HCM','SKILL'})
            if not views or o['snapshot_at']>views[-1][1]:
                views.append((o['t'],o['snapshot_at'],5*first-3*rest))
            return {'op':'finish'} if len(views)>=4 else {'op':'sync'}
        return act
    rows=run(make,meta['seed'],meta['per_group'])
    board=defaultdict(list)
    missing=[0]*4
    ties=[0]*4
    for r,views in zip(rows,all_turns,strict=True):
        assert not r['complete'] and not r['coverage'] and views[0]==(0,0,0)
        values=[]
        for i in range(4):
            if len(views)<=i: missing[i]+=1
            sign=views[i][-1] if len(views)>i else 0
            if sign==0: ties[i]+=1
            values.append(0.5 if sign==0 else int((sign>0)==(r['population']=='E')))
        board[r['group'],r['board']].append(values)
    groups=defaultdict(list)
    for (g,b),values in sorted(board.items()):
        assert len(values)==4
        groups[g].append(list(map(mean,zip(*values))))
    print(json.dumps(dict(legs=len(rows),worlds=len(board),metric='Crowd classification percent. Half credit for ties or missing snapshots.',
        timing='index 0 is opening, 1 to 3 are first fresh snapshots after sync or login, earlier failures retained',
        ties_including_missing=ties,missing=missing,accuracy=estimates(groups),complete=0),indent=2))
if __name__=='__main__':main()
