"""Validate the precommit and logs for one finished contest, or the bundled demos."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,sys
from collections import defaultdict
import argparse
from contest import Arena, block, one_leg, hash_obj, HERE, POLICIES
from report import load
from duos import MATCHUPS

def checked_leg(path,row,case,cost):
    """Replay only public moves. Derive every observation again independently."""
    log=json.loads(path.read_text(encoding='utf8'))
    stream=iter(e for e in log if e['event']=='decision')
    def policy(i):
        def play(obs):
            e=next(stream)
            assert e['seat']==i and e['obs']==obs and e['cost']==cost
            return e['action']
        return play
    order='AB' if row['seatA']=='0' else 'BA'
    entries={s:policy(order.index(s)) for s in 'AB'}
    result,audit=one_leg(int(row['board']),case,entries,order,int(row['repeat']),cost,True)
    assert audit==log
    assert all(row[k]==str(v) for k,v in result.items())

def check(path,workers):
    meta,rows=load(path)
    if 'gate_code' in meta:
        assert meta['gate_code']==hash_obj([(HERE/f).read_text() for f in ('live.py','turn.py')])
    if meta['step_ms'] is None:
        print(path, 'measured latency, consistency checks only')
        return meta
    lookup={(int(r['board']),int(r['repeat']),int(r['seatA'])):r for r in rows}
    if all(n in POLICIES for n in meta['entrants']):
        tasks=[(i,case,meta['entrants'],meta['repeats'],meta['step_ms'],False) for i,case in enumerate(meta['cases'])]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for group in pool.map(block,tasks):
                for result,_ in group:
                    idx=tuple(result[k] for k in ('board','repeat','seatA'))
                    assert lookup[idx]=={k:str(v) for k,v in result.items()}
        print(path, 'verified by rerunning',len(rows),'legs')
    else:
        for index,row in lookup.items():
            target=path/('audit_%d_%d_%d.json'%index)
            if not target.exists():
                raise ValueError('Need --audit at run time for model replays')
            checked_leg(target,row,meta['cases'][index[0]],meta['step_ms'])
        print(path,'verified from recorded moves, not by re-querying models:',len(rows),'legs')
    return meta

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    ap=argparse.ArgumentParser()
    ap.add_argument('directory',nargs='?',type=Path)
    ap.add_argument('--jobs',type=int,default=4)
    args=ap.parse_args()
    if args.directory:
        check(args.directory,args.jobs)
    else:
        docs=[check(HERE/'pilot'/('_'.join(spec)),args.jobs) for spec in MATCHUPS]
        assert hash_obj(docs)=='8e1b29c20221e6bb2ad13311d74e0a1f56049b25b7d17457bcc724320f185fd8'
        assert all(m['cases']==docs[0]['cases'] for m in docs)
        demo=check(HERE/'prompt_duel',args.jobs)
        assert hash_obj(demo)=='30768a1ac06039db09cfbd274f0cde7e14e63a94d120f1aca59c0da431e0b7b2'
        print('Verified bundled pilots.')
