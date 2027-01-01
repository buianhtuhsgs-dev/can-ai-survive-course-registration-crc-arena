"""Create stratified, paired, world-level summaries using the Python standard library."""
from collections import Counter,defaultdict
import csv, json, random, statistics as st
from pathlib import Path
from math import isclose

HERE=Path(__file__).resolve().parent
def read(f):
    with (HERE/f).open() as h:
        return list(csv.DictReader(h))
def ci(sample, scale=100):
    x=sorted(sample)
    return [round(scale*x[i],4) for i in (100,-101)]
def estimates(rows):
    # rows: one vector per independent base world WITHIN each profile
    rng=random.Random(731)
    cols=[x for group in sorted(rows) for x in rows[group]]
    group_sizes=set(len(rows[g]) for g in rows)
    assert len(group_sizes)==1 and len(rows)==6
    means=list(map(st.mean,zip(*cols)))
    samples=[[] for _ in means]
    for _ in range(4000):
        sample=[v for group in sorted(rows) for v in rng.choices(rows[group],k=len(rows[group]))]
        for dest,col in zip(samples,zip(*sample)):
            dest.append(sum(col)/len(col))
    return [dict(estimate=round(100*m,4),ci95=ci(arr)) for m,arr in zip(means,samples)]

def index(rows):
    return {(r['policy'],r['mode'],float(r.get('supply',0)),int(r['seat'])):r for r in rows}
def byboard(rows):
    out=defaultdict(list)
    for r in rows:
        out[r['group'], r['board'],r['seed']].append(r)
    return out
def totals(rows):
    return {p:{mode:sum(int(r['complete']) for r in rows if r['policy']==p and r['mode']==mode)
             for mode in sorted(set(r['mode'] for r in rows))} for p in sorted(set(r['policy'] for r in rows))}
def pilot():
    data=read('pilot.csv')
    assert len(data)==7200 and len(byboard(data))==90
    groups=defaultdict(list)
    for (g,_,_),rows in sorted(byboard(data).items()):
        d=index(rows)
        assert len(d)==80
        def avg(mode,p=None,k='complete'):
            return st.mean(float(row[k]) for (pol,m,_,_),row in d.items() if (p==None or pol==p) and m==mode)
        groups[g].append([avg('queue')-avg('alone'),avg('shared')-avg('queue'),avg('shared','repair')-avg('shared','static'),
                          avg('shared','repair','earned')-avg('shared','static','earned'),
                          avg('alone','repair','earned')-avg('alone','static','earned')])
    e=estimates(groups)
    return {'by_policy_out_of_180':totals(data),'effects_100x':dict(zip(
        ['queue_minus_alone_completion','shared_minus_queue_completion','shared_repair_minus_static_completion',
         'shared_repair_minus_static_earned','alone_repair_minus_static_earned'],e))}
def followup():
    data=read('followup.csv')
    assert len(data)==5184 and len(byboard(data))==96
    assert len(set(r['seed'] for r in data))==96
    groups=defaultdict(list)
    supplies=(.88,1.08,1.46)
    paired=Counter()
    for (g,_,_),rows in sorted(byboard(data).items()):
        d=index(rows)
        assert len(d)==54
        def diff(mode,pol1='early',pol2='late',rhos=supplies,metric='complete'):
            return st.mean(float(d[pol1,mode,v,i][metric])-float(d[pol2,mode,v,i][metric]) for v in rhos for i in (0,1))
        for v in supplies:
            for i in (0,1):
                for m in ('alone','queue','shared'):
                    a,b=(d[x,m,v,i] for x in ('early','late'))
                    assert a['opening_plan']==b['opening_plan']
                    if m!='shared':
                        assert a['held']==b['held'] and isclose(float(a['earned']),float(b['earned']))
                    else:
                        paired[a['complete']+b['complete']]+=1
        effects=[diff('shared'),diff('alone'),diff('queue'),diff('shared',metric='coverage'),diff('shared',metric='earned')]
        s=[diff('shared',rhos=(v,)) for v in supplies]
        groups[g].append(effects+s+[s[0]-s[-1],diff('shared','repair','early')])
    e=estimates(groups)
    keys=['early_minus_late_shared_completion','alone_completion','queue_completion',
          'shared_weighted_coverage','shared_earned','shared_completion_088','shared_completion_108',
          'shared_completion_146','completion_interaction_088_minus_146','repair_minus_early_shared_completion']
    return {'by_policy_out_of_576':totals(data),
            'shared_only_by_supply_out_of_192':{str(v):totals([r for r in data if float(r['supply'])==v and r['mode']=='shared']) for v in supplies},
            'counts_early_then_late':dict(paired),'effects_100x':dict(zip(keys,e))}
if __name__=='__main__':
    print(json.dumps(dict(pilot=pilot(),followup=followup()),indent=2))
