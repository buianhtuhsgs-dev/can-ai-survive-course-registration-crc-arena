"""CRC Arena. Two independent player factories, same event queue. Python 3.11+."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import secrets
import subprocess
import sys
import threading
from queue import Queue, Empty
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from .engine import Arena
from . import __version__
from .worlds import REGIMES, CORE
from .agents import NAMES
from .new_agents import new_agent, NEW

HERE=Path(__file__).resolve().parent
POLICIES=NAMES+NEW
FROZEN=['engine.py','worlds.py','agents.py','new_agents.py','exact.py','scoring.py',
        'model_client.py','instructions.txt','contest.py','report.py','__init__.py',
        'replay.py','opportunity.py','__main__.py']
def hash_obj(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def frozen():
    return {n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in FROZEN}
def value(r):
    return (r['complete'],round(r['coverage'],12),round(r['earned'],12))
def points(a,b):
    return 1 if value(a)>value(b) else (0 if value(a)<value(b) else .5)
def clock_text(cost):
    return ('Each decision costs its measured request latency rounded up to at least 1 simulated ms.'
            if cost is None else f'Each decision consumes exactly {cost} simulated ms before your request is sent.')

class Client:
    """Organizer-owned connector only. No untrusted executable is loaded."""
    def __init__(self,side,cost):
        env={k:v for k,v in os.environ.items() if k in ('PATH','SYSTEMROOT','SSL_CERT_FILE','LANG','LC_ALL')}
        for field in ('URL','KEY','MODEL'):
            key='CRC_'+side+'_'+field
            if key in os.environ:
                env['CRC_'+field]=os.environ[key]
        env.update(CRC_USAGE='1',CRC_CLOCK=clock_text(cost),PYTHONUTF8='1')
        self.proc=subprocess.Popen([sys.executable,'-u',str(HERE/'model_client.py')],cwd=HERE,
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        self.fault=''
        self.usage={}
        self.lines=Queue()
        def output():
            for line in self.proc.stdout:
                self.lines.put(line)
            self.lines.put(None)
        def telemetry():
            for line in self.proc.stderr:
                try:
                    data=json.loads(line)
                    if type(data)==dict:
                        self.usage={k:v for k,v in data.items() if type(v)==int}
                except Exception:
                    pass
        self.threads=[threading.Thread(target=f,daemon=True) for f in (output,telemetry)]
        for th in self.threads:
            th.start()

    def __call__(self,obs):
        try:
            self.proc.stdin.write((json.dumps(obs,ensure_ascii=False)+'\n').encode())
            self.proc.stdin.flush()
            line=self.lines.get(timeout=60)
            if not line:
                raise EOFError
            return json.loads(line)
        except (OSError,ValueError,EOFError,Empty):
            self.fault='connector'
            return {'op':'finish'}

    def close(self):
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=.5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        for th in self.threads:
            th.join(timeout=1)
        self.proc.stdout.close()
        self.proc.stderr.close()

def draw(groups,n,seed):
    rnd=random.Random(seed)
    boards=[[g,rnd.randrange(1<<98,1<<120)] for g in groups for _ in range(n)]
    rnd.shuffle(boards)
    return boards

def one_leg(tag,case,players,positions,rep,cost,trace=False):
    arena=Arena(*case,trace=trace)
    scores=arena.run([players[side] for side in positions],cost)
    a,b=[scores[positions.index(s)] for s in 'AB']
    pair=dict(board=tag,group=case[0],repeat=rep,seatA=positions.index('A'),pointA=points(a,b))
    for side,r in zip('AB',(a,b)):
        for k,v in r.items():
            pair[side+'_'+k]=v
    return pair,arena.log

def block(job):
    tag,case,spec,repeat,cost,trace=job
    rows=[]
    for rep in range(repeat):
        order=['AB','BA']
        if (tag+rep)%2:
            order.reverse()
        for positions in order:
            with ExitStack() as stack:
                players={}
                for side,name in zip('AB',spec):
                    if name=='model':
                        p=Client(side,cost)
                        stack.callback(p.close)
                    else:
                        p=new_agent(name)
                    players[side]=p
                r,audit=one_leg(tag,case,players,positions,rep,cost,trace)
            for s,p in players.items():
                r[s+'_fault']=getattr(p,'fault','')
                usage=getattr(p,'usage',{})
                for k in ('metered_calls','prompt_tokens','completion_tokens','calls'):
                    r[s+'_'+k]=usage.get(k,'')
            rows.append((r,audit))
    return rows

def metadata(spec,cases,repeat,cost,audit=False,practice=False):
    names=[os.environ['CRC_'+s+'_MODEL'] if n=='model' else n for s,n in zip('AB',spec)]
    return dict(version=__version__,audit=audit,practice=practice,entrants=list(spec),names=names,cases=cases,repeats=repeat,
                step_ms=cost,files=frozen(),python=sys.version.split()[0])

def save(path,meta,blocks):
    if meta['files'] != frozen():
        raise ValueError('Source changed during the run')
    path.mkdir(parents=True,exist_ok=True)
    (path/'reveal.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    with (path/'duels.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=blocks[0][0][0].keys())
        w.writeheader()
        for pair in blocks:
            for r,audit in pair:
                w.writerow(r)
                if audit is not None:
                    name='audit_%s_%s_%s.json'%(r['board'],r['repeat'],r['seatA'])
                    (path/name).write_text(json.dumps(audit,ensure_ascii=False),encoding='utf8')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('a',choices=POLICIES+('model',))
    parser.add_argument('b',choices=POLICIES+('model',))
    parser.add_argument('--groups',nargs='+',choices=tuple(REGIMES),default=list(CORE))
    parser.add_argument('--cases',type=int,default=1,help='worlds per group')
    parser.add_argument('--repeats',type=int,default=1)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--public-seed',type=int,help='reproducible practice only. Default generates fresh private worlds.')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--seal',action='store_true',
                        help='only prepare a private manifest and public commitment. No games or API calls')
    timing=parser.add_mutually_exclusive_group()
    timing.add_argument('--fixed',type=int,default=300)
    timing.add_argument('--wall',action='store_true')
    p=parser.parse_args(argv)
    spec=[p.a,p.b]
    if p.out.exists() or min(p.jobs,p.cases,p.repeats,p.fixed)<1 or len(p.groups)!=len(set(p.groups)):
        parser.error('provide a new output directory, unique groups and positive counts')
    if p.jobs!=1 and (p.wall or 'model' in spec):
        parser.error('model and measured latency tests require --jobs 1')
    for side,n in zip('AB',spec):
        if n=='model':
            for field in (('MODEL',) if p.seal else ('MODEL','URL')):
                if not os.getenv('CRC_'+side+'_'+field):
                    parser.error(f'missing CRC_{side}_{field}')
    cost=None if p.wall else p.fixed
    boards=draw(p.groups,p.cases,secrets.randbits(192) if p.public_seed is None else p.public_seed)
    p.audit = p.audit or p.wall or 'model' in spec
    meta=metadata(spec,boards,p.repeats,cost,p.audit,p.public_seed is not None)
    if any(not name.strip() or not name.isprintable() for name in meta['names']):
        parser.error('empty or non-printable model id')
    p.out.mkdir(mode=0o700,parents=True)
    pledge=hash_obj(meta)
    (p.out/'commitment.txt').write_text(pledge+'\n')
    print('Precommit SHA256',pledge,flush=True)
    if p.seal:
        (p.out/'private.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
        print('Sealed. Keep private.json private. Publish only the commitment before launch.')
        return
    execute(p.out,meta,p.jobs)


def execute(path,meta,jobs):
    spec,boards,cost,repeat = (meta[k] for k in ('entrants','cases','step_ms','repeats'))
    print('Games:',2*len(boards)*repeat, '  Clock:',clock_text(cost),flush=True)
    tasks=[(j,c,spec,repeat,cost,meta['audit']) for j,c in enumerate(boards)]
    if jobs>1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            data=list(pool.map(block,tasks))
    else:
        data=[]
        for task in tasks:
            bundle=block(task)
            data.append(bundle)
            if any(r[s+'_fault'] for r,_ in bundle for s in 'AB'):
                # Do not spend more API calls on a quarantined comparison.
                if len(data)<len(tasks):
                    (path/'aborted.json').write_text(json.dumps(dict(
                        status='connector fault',finished_boards=len(data),
                        rows=[r for group in data for r,_ in group])),encoding='utf8')
                    raise SystemExit('Connector failure. Aborted after this board. No score.')
    save(path,meta,data)
    from .report import report
    print(report(path))
    if any(row[side+'_fault'] for block_ in data for row,_ in block_ for side in 'AB'):
        raise SystemExit('Connector failure. Quarantine this run. No scored comparison.')


def launch(argv=None):
    parser=argparse.ArgumentParser(description='Run a locally sealed match once.')
    parser.add_argument('path',type=Path)
    parser.add_argument('--expect',required=True,help='externally recorded commitment')
    parser.add_argument('--jobs',type=int,default=1)
    p=parser.parse_args(argv)
    path=p.path
    meta=json.loads((path/'private.json').read_text(encoding='utf8'))
    if not (p.expect == (path/'commitment.txt').read_text().strip() == hash_obj(meta)):
        parser.error('mismatched precommitment')
    spec=meta['entrants']
    if p.jobs<1 or (p.jobs!=1 and (meta['step_ms'] is None or 'model' in spec)):
        parser.error('invalid worker count')
    for s,n in zip('AB',spec):
        if n=='model' and not all(os.getenv('CRC_'+s+'_'+key) for key in ('MODEL','URL')):
            parser.error(f'missing model configuration for {s}')
    check=metadata(spec,meta['cases'],meta['repeats'],meta['step_ms'],meta['audit'],meta['practice'])
    if meta!=check or any(n not in POLICIES+('model',) for n in spec):
        parser.error('code, Python or entrant changed')
    # An accidental second launch cannot overwrite a finished or partial run.
    (path/'started').touch(exist_ok=False)
    execute(path,meta,p.jobs)
    (path/'private.json').unlink()


if __name__=='__main__':
    main()
