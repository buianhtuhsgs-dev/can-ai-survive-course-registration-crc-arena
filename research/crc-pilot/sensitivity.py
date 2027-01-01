"""Post hoc stress test. Same 96 worlds and 0.88 supply. Vary background ordering."""
from followup import SEED, PER_GROUP, CORE, contest, ProcessPoolExecutor, Path, csv, argparse
from followup import configured, EARLY, LATE, ORDER, optimum,new_agent
from analyze import estimates, byboard, read
from collections import defaultdict,Counter
from statistics import mean
import json
ORDERS=('shuffle','early','late')
def one(job):
    idx,case,seat=job
    out=[]
    for population in ORDERS:
        for method,perm in (('early',EARLY),('late',LATE)):
            a=configured(case,seat,'shared',.88,idx)
            # Original speed style (fast or not), arrival and release rules,
            # and the shift to fast remain active. Use the same first-available
            # action on three different priority lists. Tie ordering within
            # a course uses the same shuffled IDs as the source engine.
            for student in a.students[2:]:
                if student.style!='fast':
                    student.style='first'
                if population!='shuffle':
                    order=EARLY if population=='early' else LATE
                    rank={ORDER[k]:i for i,k in enumerate(order)}
                    student.priority=tuple(sorted(student.priority,key=lambda s:rank[a.board[s]['course']]))
            _,opt,_=optimum(a.observation(seat),ORDER)
            agent=new_agent('static')
            agent.planned=tuple(opt[j] for j in perm)
            agents=[agent,new_agent('planner')]
            res=a.run(agents[::-1] if seat else agents,300)[seat]
            out.append(dict(board=idx,group=case[0],seed=case[1],seat=seat,background=population,
                        policy=method,complete=res['complete'],coverage=res['coverage'],earned=res['earned']))
    return out
def summarize(filename):
    rows=read(filename)
    assert len(rows)==1152 and len(byboard(rows))==96
    g=defaultdict(list)
    c={p:Counter() for p in ORDERS}
    for (group,board,seed),subset in sorted(byboard(rows).items()):
        d={(r['background'],r['policy'],r['seat']):int(r['complete']) for r in subset}
        assert len(d)==12
        x=[]
        for p in ORDERS:
            for name in ('early','late'):
                c[p][name]+=sum(d[p,name,s] for s in ('0','1'))
            x.append(mean(d[p,'early',s]-d[p,'late',s] for s in ('0','1')))
        g[group].append(x+[x[1]-x[2]])
    return dict(out_of_192=c,early_minus_late_pp=dict(zip(ORDERS+('early_vs_late_interaction',),estimates(g))))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=5)
    args=parser.parse_args()
    if not __debug__ or args.jobs<1:
        parser.error('require assertions and positive count')
    jobs=[(idx,case,seat) for idx,case in enumerate(contest.draw(list(CORE),PER_GROUP,SEED)) for seat in (0,1)]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool,args.out.open('x') as file:
        writer=None
        for batch in pool.map(one,jobs,chunksize=2):
            if writer is None:
                writer=csv.DictWriter(file,fieldnames=list(batch[0]))
                writer.writeheader()
            writer.writerows(batch)
    print(json.dumps(summarize(args.out.resolve()),indent=2))
