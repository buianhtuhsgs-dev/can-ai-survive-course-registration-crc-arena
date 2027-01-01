"""Fixed pilot: same locked worlds for each direct algorithm matchup."""
import argparse
from contest import *
from report import report

MATCHUPS=[('hybrid','planner'),('repair','planner'),('hybrid','repair')]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--cases',type=int,default=25)
    parser.add_argument('--jobs',type=int,default=4)
    a=parser.parse_args()
    a.folder.mkdir(parents=True)
    worlds=draw(list(REGIMES),a.cases,secrets.randbits(192))
    tournament=[]
    for spec in MATCHUPS:
        directory=a.folder/('_'.join(spec))
        directory.mkdir()
        meta=metadata(spec,worlds,1,300)
        (directory/'commitment.txt').write_text(hash_obj(meta)+'\n')
        tournament.append((spec,directory,meta))
    print('All locked:',hash_obj([m for s,d,m in tournament]),flush=True)
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        for spec,directory,meta in tournament:
            jobs=[(i,c,spec,1,300,False) for i,c in enumerate(worlds)]
            runs=list(pool.map(block,jobs))
            save(directory,meta,runs)
            text=report(directory)
            print(text,flush=True)
            (directory/'summary.txt').write_text(text+'\n')
if __name__=='__main__':
    main()
