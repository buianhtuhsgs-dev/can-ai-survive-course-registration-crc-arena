"""Fresh-seed check of a post hoc hypothesis. No external preregistration.
At low supply, switching the priority order of 17 of 34 background agents
from late to early should increase the focal early-minus-late completion gap.
0, 8 and 26 treated background seats are diagnostics. All others use native CRC.
"""
from followup import CORE, contest, ProcessPoolExecutor, Path, csv, argparse, Random
from followup import configured, EARLY, LATE, ORDER, optimum,new_agent
from analyze import estimates,byboard,read
from collections import defaultdict,Counter
from statistics import mean
import json

SEED=95942007
PER_GROUP=16
LEVELS=((0,'native'),)+tuple((n,z) for n in (8,17,26) for z in ('early','late'))
def one(job):
    idx,case,seat=job
    order=Random(idx+9191357).sample(range(2,36),34)
    out=[]
    start=configured(case,seat,'shared',.88,idx+5000).observation(seat)
    _,opt,_=optimum(start,ORDER)
    for n,pop in LEVELS:
        for method,perm in (('early',EARLY),('late',LATE)):
            a=configured(case,seat,'shared',.88,idx+5000)
            assert start==a.observation(seat)
            if n:
                rank={ORDER[k]:i for i,k in enumerate(EARLY if pop=='early' else LATE)}
                for j in order[:n]:
                    st=a.students[j]
                    if st.style!='fast':
                        st.style='first'
                    st.priority=tuple(sorted(st.priority,key=lambda s:rank[a.board[s]['course']]))
            agent=new_agent('static')
            agent.planned=tuple(opt[j] for j in perm)
            agents=[agent,new_agent('planner')]
            res=a.run(agents[::-1] if seat else agents,300)[seat]
            out.append(dict(board=idx,group=case[0],seed=case[1],seat=seat,count=n,background=pop,
                            policy=method,complete=res['complete'],coverage=res['coverage'],earned=res['earned']))
    return out
def summarize(filename):
    rows=read(filename)
    assert len(rows)==PER_GROUP*6*2*len(LEVELS)*2
    assert len(byboard(rows))==PER_GROUP*6
    effects=defaultdict(list)
    totals={f'{n}_{p}':Counter() for n,p in LEVELS}
    for (group,board,seed),subset in sorted(byboard(rows).items()):
        d={(int(r['count']),r['background'],r['policy'],r['seat']):int(r['complete']) for r in subset}
        assert len(d)==len(LEVELS)*4
        x={}
        for n,p in LEVELS:
            key=f'{n}_{p}'
            for name in ('early','late'):
                totals[key][name]+=sum(d[n,p,name,s] for s in ('0','1'))
            x[key]=mean(d[n,p,'early',s]-d[n,p,'late',s] for s in ('0','1'))
        for n in (8,17,26):
            x[f'{n}_interaction']=x[f'{n}_early']-x[f'{n}_late']
        effects[group].append(list(x.values()))
    return dict(out_of_192=totals,early_minus_late_and_interactions_pp=dict(zip(x,estimates(effects))))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=5)
    args=parser.parse_args()
    if not __debug__ or args.jobs<1:parser.error('require assertions and positive count')
    cases=contest.draw(list(CORE),PER_GROUP,SEED)
    assert len(set(c[1] for c in cases))==len(cases)
    jobs=[(idx,c,seat) for idx,c in enumerate(cases) for seat in (0,1)]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool,args.out.open('x') as file:
        writer=None
        for i,batch in enumerate(pool.map(one,jobs,chunksize=1)):
            if writer is None:
                writer=csv.DictWriter(file,fieldnames=list(batch[0]))
                writer.writeheader()
            writer.writerows(batch)
    print(json.dumps(summarize(args.out.resolve()),indent=2))
