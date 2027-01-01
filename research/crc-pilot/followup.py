"""New-board diagnostic designed after the 90-world pilot, not a preregistration.
Primary exploratory contrast: completion difference early minus late with shared
inventory, equally weighted across supplies, server profiles and orientations.
Matched controls: the same policies alone and with queue-only interference.
"""
from pilot import Controlled, CORE, N, ProcessPoolExecutor, report, contest, Path, csv, argparse, new_agent
from crc_arena.agents import ORDER
from crc_arena.exact import optimum
from collections import Counter
from random import Random

SEED=17018429
PER_GROUP=16
SUPPLIES=(.88,1.08,1.46)
CONDITIONS=('alone','queue','shared')
METHODS=('early','late','repair')
# Same opening optimum, same static policy, same fallback. Only move
# BIO, MAT, ORG to immediately before AI. AI remains last in both orders.
EARLY=tuple(range(9))
LATE=(3,4,5,6,7,0,1,2,8)
assert tuple(ORDER)==('BIO','MAT','ORG','ANA','DATA','POL','HCM','SKILL','AI')

def configured(case, seat, mode, supply, idx):
    arena=Controlled(case, seat, mode)
    counts=Counter(r['course'] for r in arena.board.values())
    # Reuse exactly the same 8 underlying capacity multipliers within a base
    # world at all three supply levels. They are drawn independently of profile.
    r=Random(7903131+idx)
    c={name:max(2, round(r.uniform(.91,1.10)*N*supply/counts[name]))
       for name in ORDER if name!='AI'}
    c['AI']=N
    for s,row in arena.board.items():
        arena.free[s]=row['cap']=c[row['course']]
        assert row['min_size']==0
    if mode=='queue':
        arena.private=arena.free.copy()
    for i,student in enumerate(arena.students):
        student.view=arena.snapshot(i)
    return arena

def run(job):
    idx,case,supply,seat=job
    base=configured(case,seat,'alone',supply,idx)
    start=base.observation(seat)
    q,optimal,_=optimum(start,ORDER)
    assert len(optimal)==9
    assert tuple(base.board[x]['course'] for x in optimal)==tuple(ORDER)
    results=[]
    for mode in CONDITIONS:
        for method in METHODS:
            a=configured(case,seat,mode,supply,idx)
            assert a.observation(seat)==start
            agent=new_agent('repair' if method=='repair' else 'static')
            if method!='repair':
                perm=EARLY if method=='early' else LATE
                # Precompute solely from the same public opening observation
                # the built-in policy uses on its first 300 ms decision.
                agent.planned=tuple(optimal[j] for j in perm)
                assert set(agent.planned)==set(optimal)
            agents=[agent,new_agent('planner')]
            res=a.run(agents[::-1] if seat else agents,300)[seat]
            assert not a.cancelled
            if mode!='shared':
                assert not res['full']
                if method!='repair' and res['complete']:
                    assert set(a.students[seat].held)==set(optimal)
            results.append(dict(board=idx,group=case[0],seed=case[1],supply=supply,seat=seat,
                                mode=mode,policy=method,opening_quality=q,opening_plan=' '.join(optimal),
                                **{k:res[k] for k in ('complete','coverage','earned','full','actions','timeouts','held')}))
    return results

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--jobs',type=int,default=5)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if not __debug__ or args.jobs<1:
        parser.error('require assertions and positive count')
    cases=contest.draw(list(CORE),PER_GROUP,SEED)
    for path in ['examples/panel/hybrid','examples/study/hybrid-repair-300']:
        m,_=report.load(Path(path))
        assert not set(c[1] for c in cases).intersection(c[1] for c in m['cases'])
    jobs=[(i,c,r,s) for i,c in enumerate(cases) for r in SUPPLIES for s in (0,1)]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool, args.out.open('x') as file:
        writer=None
        for n,batch in enumerate(pool.map(run,jobs,chunksize=2),1):
            if not writer:
                writer=csv.DictWriter(file,fieldnames=list(batch[0]))
                writer.writeheader()
            writer.writerows(batch)
            if n%96==0:
                print(n,'of',len(jobs),flush=True)
if __name__=='__main__':
    main()
