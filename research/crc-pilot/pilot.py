"""Offline exploratory comparison. Run in the root of the specified CRC repository."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from heapq import heapify
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from crc_arena import contest, report
from crc_arena.engine import Arena
from crc_arena.new_agents import new_agent
from crc_arena.worlds import CORE, N
from tools.panel import SEED, PER_GROUP

MODES = ('alone','queue','shared','reference')

class Controlled(Arena):
    """In queue mode only the focal agent has its own inventory. The clock is shared."""
    def __init__(self, case, seat, mode):
        self.seat = seat
        self.private = None
        super().__init__(*case)
        if mode != 'reference':
            for row in self.board.values():
                row['min_size'] = 0
        if mode == 'alone':
            self.queue = [ev for ev in self.queue if ev[4]==seat]
            heapify(self.queue)
            assert len(self.queue)==1
        if mode=='queue':
            self.private = self.free.copy()

    def snapshot(self,i):
        if self.private is None or i!=self.seat:
            return super().snapshot(i)
        return (self.t, tuple(sorted(self.students[i].held)), tuple(self.private.values()))

    def apply(self, i, op, sid):
        if self.private is None or i!=self.seat:
            return super().apply(i,op,sid)
        shared = self.free
        self.free = self.private
        try:
            return super().apply(i,op,sid)
        finally:
            self.free = shared

    def check(self):
        if self.private is None:
            return super().check()
        # Check each independent inventory and time conflicts via the base checks.
        from crc_arena.engine import Student
        actors, inventory = self.students, self.free
        try:
            self.students = [x if i!=self.seat else Student() for i,x in enumerate(actors)]
            super().check()
            self.students = [actors[self.seat]]
            self.free = self.private
            super().check()
        finally:
            self.students, self.free = actors, inventory

def one(job):
    idx, case, seat, name, ref = job
    output=[]
    for mode in MODES:
        arena=Controlled(case,seat,mode)
        agents=[new_agent(name),new_agent('planner')]
        ended=arena.run(agents[::-1] if seat else agents,300)
        result=ended[seat]
        if mode=='reference' and ref is not None:
            for side,score in zip('AB',ended[::-1] if seat else ended):
                for k,v in score.items():
                    assert ref[side+'_'+k]==str(v),(idx,seat,name,k)
        if mode!='reference':
            assert not arena.cancelled
        if mode in ('alone','queue'):
            assert not result['full']
        if mode=='alone':
            assert not any(s.turn or s.held for i,s in enumerate(arena.students) if i!=seat)
        output.append(dict(board=idx,group=case[0],seed=case[1],seat=seat,policy=name,mode=mode,
                           **{k:result[k] for k in ('complete','coverage','earned','full','actions','timeouts','lost_cancel')}))
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=5)
    parser.add_argument('--seed',type=int,default=SEED)
    parser.add_argument('--per-group',type=int,default=PER_GROUP)
    parser.add_argument('--policies',nargs='+',choices=contest.POLICIES,default=contest.POLICIES)
    args=parser.parse_args()
    if not __debug__ or args.jobs<1 or args.per_group<1:
        parser.error('require assertions and positive counts')
    cases=contest.draw(list(CORE),args.per_group,args.seed)
    jobs=[]
    for name in args.policies:
        lookup={}
        if (args.seed,args.per_group)==(SEED,PER_GROUP):
            meta,rows=report.load(Path('examples/panel')/name)
            assert meta['cases']==cases and meta['step_ms']==300
            lookup={(int(r['board']),int(r['seatA'])):r for r in rows}
            assert len(lookup)==2*len(cases)
        jobs.extend((i,c,seat,name,lookup.get((i,seat))) for i,c in enumerate(cases) for seat in (0,1))
    with ProcessPoolExecutor(max_workers=args.jobs) as pool, args.out.open('x') as file:
        writer=None
        for n,results in enumerate(pool.map(one,jobs,chunksize=3),1):
            if not writer:
                writer=csv.DictWriter(file,fieldnames=list(results[0]))
                writer.writeheader()
            writer.writerows(results)
            if n%(2*len(cases))==0:
                print(results[0]['policy'],n*len(MODES),flush=True)
    print('Finished',len(cases),'worlds and',len(jobs)*len(MODES),'runs.',flush=True)
if __name__=='__main__':
    main()
