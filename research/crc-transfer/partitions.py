"""All possible three-course blocks. Random within-block crowd priorities.
Offline descriptive extension. Run from the pinned CRC Arena checkout.
"""
import argparse, csv, io, json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from random import Random
from collections import defaultdict, Counter
from statistics import mean, median
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'crc-pilot'))
from followup import CORE, ORDER, configured, new_agent, optimum

BLOCKS=list(combinations(range(8),3))
def one(job):
    i,g,s,block=job
    other=tuple(k for k in range(8) if k not in block)
    rng=Random('permutations-2027-01-01-'+str(i))
    ids=rng.sample(range(2,36),17)
    orders={j:(tuple(rng.sample(block,3)),tuple(rng.sample(other,5))) for j in ids}
    idx=(1<<166)+rng.getrandbits(158)
    case=(g,s)
    start=configured(case,0,'shared',.88,idx).observation(0)
    val,opt,count=optimum(start,ORDER)
    assert len(opt)==9
    results=[]
    for crowd in ('E','L'):
        for method in ('E','L'):
            for seat in (0,1):
                a=configured(case,seat,'shared',.88,idx)
                for j,(x,y) in orders.items():
                    pref=(x+y if crowd=='E' else y+x)+(8,)
                    rank={ORDER[k]:i for i,k in enumerate(pref)}
                    st=a.students[j]
                    if st.style!='fast':st.style='first'
                    st.priority=tuple(sorted(st.priority,key=lambda sid:rank[a.board[sid]['course']]))
                assert a.observation(seat)==start
                agent=new_agent('static')
                order=(block+other if method=='E' else other+block)+(8,)
                agent.planned=tuple(opt[k] for k in order)
                agents=[agent,new_agent('planner')]
                r=a.run(agents[::-1] if seat else agents,300)[seat]
                results.append(dict(board=i,profile=g,seed=s,block=' '.join(ORDER[k] for k in block),
                           crowd=crowd,method=method,seat=seat,complete=r['complete'],coverage=r['coverage'],
                           earned=r['earned'],opening_plans=count))
    return results

def totals(rows):
    d=defaultdict(Counter)
    for r in rows:
        d[r['block']][r['crowd']+r['method']]+=int(r['complete'])
    assert len(rows)==2688 and len(d)==56
    def get(c):
        e=c['EE']-c['EL']
        l=c['LE']-c['LL']
        return (e,l,e-l)
    by={k:get(v) for k,v in d.items()}
    c=sum(d.values(),Counter())
    interactions=[v[2] for v in by.values()]
    return dict(worlds=336,partitions=56,per_cell=672,successes=c,order_differences_and_interaction_pp=[round(100*x/672,5) for x in get(c)],
            positive=sum(i>0 for i in interactions),zero=interactions.count(0),negative=sum(i<0 for i in interactions),
            strict_reversals=sum(e>0 and l<0 for e,l,_ in by.values()),
            median_interaction_pp=median(interactions)*100/12,
            difference_counts_by_block_out_of_12=by)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--jobs',type=int,default=5)
    p.add_argument('--verify',action='store_true')
    args=p.parse_args()
    assert len(BLOCKS)==56
    if not __debug__ or args.jobs<1:p.error('Assertions required and jobs must be positive.')
    rng=Random(15001727)
    jobs=[(i,g,(1<<154)+rng.getrandbits(150),b) for i,(g,b) in enumerate((g,b) for g in CORE for b in BLOCKS)]
    assert len(set(s for _,_,s,_ in jobs))==336
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows=[r for batch in pool.map(one,jobs,chunksize=1) for r in batch]
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    summary=totals(rows)
    for file,text in [('partitions.csv',f.getvalue()),('partitions.json',json.dumps(summary,indent=2)+'\n')]:
        path=HERE/file
        if args.verify:assert path.read_text()==text,file
        else:
            with path.open('x',encoding='utf8',newline='') as out:out.write(text)
    print({k:v for k,v in summary.items() if not k.startswith('difference_counts')})
