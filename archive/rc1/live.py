"""Fresh mirrored prompt-vs-prompt demonstration. Launch in an empty working directory."""
import json, secrets, time
from pathlib import Path
from contest import HERE,hash_obj,metadata,one_leg,save,clock_text,frozen
from worlds import CORE
HINTS={
    'A':'As a starting heuristic prioritize BIO, MAT, ORG as anchors. Adapt when appropriate.',
    'B':'As a starting heuristic preserve alternative complete schedules and prioritize scarce options. Adapt when appropriate.'
}
SEATS=[dict(A='K',B='N'),dict(A='J',B='U')]
class Gate:
    def __init__(self,folder,side):
        self.d=folder
        folder.mkdir()
        self.n=0
        self.rule=clock_text(300)+'\n'+(HERE/'instructions.txt').read_text()+'\n'+HINTS[side]
    def __call__(self,obs):
        self.n+=1
        post=dict(n=self.n,t=obs['t'],last=obs['last'],online=obs['online'],snapshot_at=obs['snapshot_at'],held=obs['held'])
        if self.n==1:
            post.update(rule=self.rule,weights={c['id']:c['weight'] for c in obs['courses']},
                        sections={s['id']:[s['course'],s['slots'],s['cap'],s['min_size']] for s in obs['sections']},
                        schema='Initial sections: id -> [course,slots,cap,min_size]. All free=cap. Future observations give free counts.',
                        preferences=obs['preferences'],deadline=obs['deadline'])
        else:
            post.update(free={s['id']:s['free'] for s in obs['sections']})
        (self.d/'tmp').write_text(json.dumps(post))
        (self.d/'tmp').replace(self.d/'view')
        while not (self.d/'answer').exists():
            time.sleep(.01)
        a=json.loads((self.d/'answer').read_text())
        (self.d/'answer').unlink()
        return a
def main():
    directory=Path('prompt_duel')
    directory.mkdir()
    base=Path('gate')
    base.mkdir()
    case=[secrets.choice(CORE),secrets.randbits(118)]
    spec=['anchor-prompt','flex-prompt']
    m=metadata(spec,[case],1,300)
    m.update(hints=HINTS,seats=SEATS,gate_code=hash_obj([(HERE/f).read_text() for f in ['live.py','turn.py']]))
    (directory/'commitment.txt').write_text(hash_obj(m)+'\n')
    print('Locked:',hash_obj(m),flush=True)
    results=[]
    for seats,positions in zip(SEATS,['AB','BA']):
        players={s:Gate(base/seats[s],s) for s in 'AB'}
        results.append(one_leg(0,case,players,positions,0,300,True))
        for p in players.values():
            (p.d/'sealed').touch()
        print('Leg sealed',flush=True)
    save(directory,m,[results])
    print('Results released')
if __name__=='__main__':
    main()
