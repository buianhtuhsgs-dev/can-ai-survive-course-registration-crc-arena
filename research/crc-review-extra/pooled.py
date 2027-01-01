"""Paired uncertainty for equal-weight completion differences from the two recorded rivals."""
from collections import defaultdict
from statistics import mean
from pathlib import Path
import json
import sys
from profiles import PLANNER, SUPPORT, HERE
sys.path.insert(0,str(HERE.parent/'crc-pilot'))
from analyze import estimates

def main():
    if not __debug__:
        raise ValueError('Enable assertions')
    by_world = defaultdict(list)
    for path in [PLANNER,SUPPORT]:
        results=defaultdict(dict)
        for r in json.loads(path.read_bytes()):
            results[r['group'],r['board']][r['policy'],r['population'],r['seat']] = r['complete']
        for k,v in sorted(results.items()):
            by_world[k].append(mean(v['early',c,s]-v['late',c,s] for c in ('E','L') for s in (0,1)))
    assert len(by_world)==96
    strata=defaultdict(list)
    for (profile,_),v in sorted(by_world.items()):
        assert len(v)==2
        strata[profile].append([v[0],v[1],v[1]-v[0]])
    print(json.dumps(dict(zip(('early_minus_late_vs_planner_pp','early_minus_late_vs_support_pp',
                                'support_gap_minus_planner_gap_pp'),estimates(strata),strict=True)),indent=2))
if __name__=='__main__':
    main()
