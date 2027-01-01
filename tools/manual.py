"""Two fresh, text-only sessions against a built-in opponent on one private draw.

Educational bridge for a trusted operator with no model API. Keep the judge
folder private. Send each player only their own displayed observation. This
folder protocol provides no access control. Do not run untrusted code here.
"""
import argparse
import json
from pathlib import Path
import secrets
import time

from crc_arena.contest import HERE, POLICIES, clock_text, frozen, hash_obj, one_leg, save
from crc_arena import __version__
from crc_arena.new_agents import new_agent
from crc_arena.worlds import CORE
from crc_arena.model_client import action, decode, public


def fingerprint():
    root = Path(__file__).parent
    return hash_obj([(root/f).read_text(encoding='utf8') for f in ('manual.py','move.py')])


class Desk:
    def __init__(self, d):
        self.d = d
        self.calls = 0

    def __call__(self, obs):
        self.calls += 1
        view = public(obs)
        # Stable fields stay in the session after the opening message.
        if self.calls == 1:
            prompt = clock_text(300) + '\n' + (HERE/'instructions.txt').read_text(encoding='utf8')
            prompt += '\nLater messages replace sections with free, mapping section IDs to free counts. All static fields remain unchanged.\n'
        else:
            prompt = ''
            view['free'] = {r['id']:r['free'] for r in view.pop('sections')}
            for k in ('preferences','courses'):
                del view[k]
        temp = self.d/'pending'
        temp.write_text(prompt+json.dumps(view,ensure_ascii=False,separators=(',',':')),encoding='utf8')
        temp.replace(self.d/'view')
        answer = self.d/'answer'
        limit = time.monotonic() + 300
        while not answer.exists():
            if time.monotonic() > limit:
                raise TimeoutError('no player response in five minutes, no comparison')
            time.sleep(.03)
        raw = answer.read_text(encoding='utf8')
        answer.unlink()
        try:
            return action({'content':raw})
        except (ValueError, RecursionError):
            return {}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('--against',choices=POLICIES,default='planner')
    p.add_argument('--label',required=True)
    opt = p.parse_args()
    base = opt.folder
    base.mkdir(mode=0o700,parents=True)
    for sub in ['one','two']:
        (base/sub).mkdir()
    case = [secrets.choice(CORE),secrets.randbits(118)]
    import sys
    meta = dict(version=__version__,names=[opt.label,opt.against],entrants=['model',opt.against],
                files=frozen(),cases=[case],repeats=1,python=sys.version.split()[0],
                step_ms=300,audit=True,practice=False,bridge=fingerprint(),
                mode='manual relay, separate sessions, unmetered. Demonstration only')
    pledge = hash_obj(meta)
    (base/'commitment.txt').write_text(pledge+'\n',encoding='utf8')
    print('Precommit',pledge,flush=True)
    games = []
    for sub,order in [('one','AB'),('two','BA')]:
        player = Desk(base/sub)
        row,log = one_leg(0,case,{'A':player,'B':new_agent(opt.against)},order,0,300,True)
        row.update(A_fault='',A_metered_calls=0,A_prompt_tokens=0,A_completion_tokens=0,
                   A_calls=player.calls,B_fault='',B_metered_calls='',B_prompt_tokens='',
                   B_completion_tokens='',B_calls='')
        games.append((row,log))
        (base/sub/'closed').touch()
        print('Session closed',sub,flush=True)
    save(base,meta,[games])
    print('Revealed',flush=True)


if __name__ == '__main__':
    main()
