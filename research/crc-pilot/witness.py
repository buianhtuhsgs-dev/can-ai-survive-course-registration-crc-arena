"""Explain one post hoc example and count all strict reversals. Run from the CRC root."""
from pathlib import Path
from collections import defaultdict
import csv, json
from fractions import Fraction
from mixtures import PER_GROUP,SEED,CORE,contest,configured,Random,EARLY,LATE,ORDER,new_agent,optimum
HERE=Path(__file__).resolve().parent
def toy(p,q):
    """Probability of completion. The rival tries just once, between focal moves."""
    # Each agent wants one seat from each of X and Y. Rival wants a single seat.
    # The first actor completes if the rival tries their already-held section.
    return sum(a*b for mine,a in [('X',q),('Y',1-q)] for other,b in [('X',p),('Y',1-p)] if mine==other)
def main():
    for p in [Fraction(i,100) for i in range(101)]:
        assert toy(p,1)==p and toy(p,0)==1-p and toy(p,Fraction(1,2))==Fraction(1,2)
    with (HERE/'mixtures.csv').open() as h:
        matched=defaultdict(dict)
        for r in csv.DictReader(h):
            if r['count']=='17':
                matched[int(r['board']),int(r['seat'])][r['background'],r['policy']]=int(r['complete'])
    assert len(matched)==192 and all(len(r)==4 for r in matched.values())
    keys=['early','late']
    x=[k for k,v in matched.items() if all(v[a,b]==int(a==b) for a in keys for b in keys)]
    y=[k for k,v in matched.items() if all(v[a,b]==int(a!=b) for a in keys for b in keys)]
    assert len(x)==11 and not y
    idx,seat=x[0]
    case=contest.draw(list(CORE),PER_GROUP,SEED)[idx]
    people=Random(idx+9191357).sample(range(2,36),34)[:17]
    sims=[]
    obs0=None
    for crowd,order in zip(keys,(EARLY,LATE),strict=True):
        for probe,perm in zip(keys,(EARLY,LATE),strict=True):
            a=configured(case,seat,'shared',.88,idx+5000)
            a.log=[]
            rank={ORDER[k]:i for i,k in enumerate(order)}
            for j in people:
                st=a.students[j]
                if st.style!='fast': st.style='first'
                st.priority=tuple(sorted(st.priority,key=lambda s:rank[a.board[s]['course']]))
            obs=a.observation(seat)
            if obs0 is None: obs0=obs
            assert obs==obs0
            quality,opt,count=optimum(obs,ORDER)
            policy=new_agent('static')
            policy.planned=tuple(opt[j] for j in perm)
            agents=[policy,new_agent('planner')]
            result=a.run(agents[::-1] if seat else agents,300)[seat]
            assert result['complete']==matched[idx,seat][crowd,probe]
            held={a.board[s]['course'] for s in a.students[seat].held}
            actions=[dict(ms=b['t'],op=b['op'],course=a.board[b['id']]['course'] if b['id'] else None,
                          section=b['id'],outcome=b['outcome'],reply=b['intended_reply'])
                     for b in a.log if b['event']=='commit' and b['seat']==seat]
            sims.append(dict(crowd=crowd,policy=probe,first_six=actions[:6],missing=sorted(set(ORDER)-held),
                             complete=result['complete'],held=result['held'],earned=result['earned']))
    print(json.dumps(dict(same_order_only=x,opposite_order_only=y,pairs=len(matched),board=idx,seat=seat,
                  case=case,quality=quality,optimum=opt,plans=count,identical_opening=True,runs=sims),indent=2))
if __name__=='__main__':
    main()
