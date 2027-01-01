"""How often do the assigned lists start with different sections or courses?

This is an opening-list diagnostic on the selected actors. It does not count
actual requests, which can change with the live inventory.
"""
from collections import Counter
from random import Random
import json

from personal import CORE, actors, configured, contest
from alignment import align


def census():
    totals = {arm:Counter() for arm in ('AB','PQ')}
    for idx, (profile, s) in enumerate(contest.draw(list(CORE),32,280137)):
        key = (1 << 252) + Random(f'cap:{idx}').getrandbits(160)
        base = configured((profile,(1<<250)+s), 0,'shared',.88,key)
        switch, info = actors(idx,base.board)
        for j in sorted(switch):
            a,b = [info[j][1][z] for z in 'AB']
            p,q = [align(a,base.board,first) for first in (True,False)]
            for arm,x,y in [('AB',a,b),('PQ',p,q)]:
                same = base.board[x[0]]['course'] == base.board[y[0]]['course']
                totals[arm].update(actors=1, order_diff=int(x!=y),
                                   top_section_diff=int(x[0]!=y[0]), top_course_diff=int(not same))
    assert all(row['actors']==3264 for row in totals.values())
    return totals


if __name__ == '__main__':
    print(json.dumps(census(),indent=2))
