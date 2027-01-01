"""Post hoc ablation on the released exam draw. Only trusted local source."""
from pathlib import Path
from hashlib import sha256
import json
from collections import defaultdict
from statistics import mean
from blind import run
from analyze import estimates

HERE=Path(__file__).resolve().parent

def main():
    meta=json.loads((HERE/'trial/sealed.json').read_text())
    s=(HERE/'guest.py').read_bytes()
    assert sha256(s).hexdigest()==meta['supplement']['guest.py']
    old='demand[c] = base.get(c, 1) * bias * momentum ** 0.42'
    assert s.decode().count(old)==1
    modified=s.decode().replace(old,'demand[c] = base.get(c, 1)')
    guest={}
    exec(compile(modified,'guest_without_trend','exec'),guest)
    rows=run(guest['make'],meta['seed'],meta['per_group'])
    original=[r for r in json.loads((HERE/'trial/legs.json').read_text()) if r['policy']=='guest:make']
    board=defaultdict(list)
    for a,b in zip(original,rows,strict=True):
        assert all(a[k]==b[k] for k in ['board','group','seat','population'])
        board[a['group'],a['board']].append(a['complete']-b['complete'])
    groups=defaultdict(list)
    for (g,_),d in sorted(board.items()):
        assert len(d)==4
        groups[g].append([mean(d)])
    print(json.dumps(dict(scope='Post hoc. Retains current free counts, heat, repair, and feasible-set logic.',
                intervention='Remove only the learned block tilt and per-course growth terms from the demand factor.',
                worlds=len(board),legs=len(rows),original=sum(r['complete'] for r in original),
                without_trend=sum(r['complete'] for r in rows),
                original_only=sum(x==1 for d in board.values() for x in d),
                ablated_only=sum(x==-1 for d in board.values() for x in d),
                original_minus_ablated_pp=estimates(groups)[0]),indent=2))
if __name__=='__main__':main()
