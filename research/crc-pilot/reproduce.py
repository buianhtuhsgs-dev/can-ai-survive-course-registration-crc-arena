"""Rerun the complete experiment suite on the pinned clean CRC checkout.
Use: python3 reproduce.py <path-to-arena> --jobs 4. No downloads or model calls.
"""
import argparse, csv, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
TREE='693f0aae5aadd436132c8dec42a49de3d9083ad1'
HERE=Path(__file__).resolve().parent
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo',type=Path)
    parser.add_argument('--jobs',type=int,default=4)
    args=parser.parse_args()
    if not __debug__ or args.jobs<1: parser.error('Use positive jobs with assertions enabled')
    root=args.repo.resolve()
    def git(*cmd):
        return subprocess.check_output(['git',*cmd],cwd=root,text=True).strip()
    if git('rev-parse','HEAD^{tree}')!=TREE or git('status','--porcelain','--untracked-files=no'):
        raise RuntimeError('Use the pinned clean CRC tree specified in README.md')
    env=dict(os.environ,PYTHONPATH=str(root),PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        for src in HERE.glob('*.py'):
            shutil.copy2(src,d/src.name)
        def go(script,*args,out=None):
            cmd=[sys.executable,str(d/(script+'.py')),*map(str,args)]
            print('Running',script,flush=True)
            body=subprocess.check_output(cmd,cwd=root,env=env)
            if out: (d/out).write_bytes(body)
        j=['--jobs',args.jobs]
        go('crc_capacity_check',out='capacity.json')
        go('crc_participation_check',*j,'--rows',d/'participation_rows.json',out='participation.json')
        for key in ['pilot','followup','sensitivity','mixtures']:
            go(key,*j,'--out',d/(key+'.csv'),out=key+'.json' if key in ('sensitivity','mixtures') else None)
        go('analyze',out='analysis.json')
        for f in sorted([*d.glob('*.json'),*d.glob('*.csv')]):
            def parse(p):
                with p.open(encoding='utf8',newline='') as h:
                    return json.load(h) if p.suffix=='.json' else list(csv.reader(h))
            if parse(f)!=parse(HERE/f.name):
                raise RuntimeError(f'Content mismatch for {f.name}')
            print('MATCH',f.name,flush=True)
        print('All simulation tables and summaries match.')
if __name__=='__main__':
    main()
