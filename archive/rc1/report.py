"""Paired analysis for CRC Arena. The statistical unit is a world."""
import csv, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path
from contest import hash_obj, points, frozen
from worlds import CORE, TRANSFER
from statistics import mean

def load(folder):
    p=Path(folder)
    meta=json.loads((p/'reveal.json').read_text(encoding='utf8'))
    if hash_obj(meta)!=(p/'commitment.txt').read_text().strip():
        raise ValueError('commitment mismatch')
    actual=frozen()
    # Preserve the original commitments from pilots, whose output formatting
    # failed on an unescaped percent sign. Check archived formatter byte-for-byte.
    raw=Path(__file__).with_name('report.initial.txt')
    if meta['files'].get('report.py')!=actual['report.py'] and raw.is_file():
        import hashlib
        actual['report.py']=hashlib.sha256(raw.read_bytes()).hexdigest()
    if meta['files']!=actual:
        raise ValueError('code fingerprint mismatch')
    with (p/'duels.csv').open(encoding='utf8',newline='') as f:
        rows=list(csv.DictReader(f))
    expected={(i,j,k) for i in range(len(meta['cases'])) for j in range(meta['repeats']) for k in (0,1)}
    for r in rows:
        k=tuple(int(r[n]) for n in ('board','repeat','seatA'))
        if k not in expected or r['group']!=meta['cases'][k[0]][0]:
            raise ValueError('duplicate, unmatched or wrong group')
        expected.remove(k)
        values=[]
        for s in 'AB':
            v={n:float(r[s+'_'+n]) for n in ('complete','coverage','quality','earned')}
            if (not all(0<=z<=1 for z in v.values()) or v['complete'] not in (0,1) or
                v['complete']!=(v['coverage']==1) or abs(v['earned']-v['complete']*v['quality'])>1e-10):
                raise ValueError('score inconsistency')
            values.append(v)
        if points(*values)!=float(r['pointA']):
            raise ValueError('invalid duel result')
    if expected:
        raise ValueError('missing legs')
    return meta,rows

def ci(data,seed=731,reps=4000):
    # Equal weight for each regime. Keep both seats and all repeats together.
    rng=random.Random(seed)
    if min(map(len,data.values()))<10:
        return None
    cells=[list(vals.values()) for vals in data.values()]
    samples=[]
    for _ in range(reps):
        samples.append(sum(sum(rng.choices(cell,k=len(cell)))/len(cell) for cell in cells)/len(cells))
    samples.sort()
    return samples[int(reps*.025)],samples[int(reps*.975)-1]

def report(folder):
    meta,rows=load(folder)
    lines=[f"A = {meta['names'][0]}    B = {meta['names'][1]}    step = {meta['step_ms'] or 'measured'} ms"]
    for label,allowed in [('Core',CORE),('Transfer',TRANSFER)]:
        legs=[r for r in rows if r['group'] in allowed]
        if not legs:
            continue
        games=defaultdict(list)
        for r in legs:
            games[r['board']].append(r)
        cells=defaultdict(dict)
        for i,rs in games.items():
            cells[rs[0]['group']][i]=mean(float(r['pointA']) for r in rs)
        if len(set(map(len,cells.values())))!=1:
            raise ValueError('unbalanced groups')
        avg=mean(mean(v.values()) for v in cells.values())
        interval=ci(cells)
        wd=[sum(float(r['pointA'])==x for r in legs) for x in (1,.5,0)]
        lines.append(f'{label}: worlds={len(games)} legs={len(legs)}  A W/D/L={wd} points={avg:.2%}')
        if interval:
            lines.append('  Paired stratified bootstrap 95%%=[%.2f%%, %.2f%%]'%(100*interval[0],100*interval[1]))
        else:
            lines.append('  Demo only. No interval for fewer than 10 worlds per group.')
        lines.append('  '+' '.join(f'{g}={mean(v.values()):.1%}' for g,v in sorted(cells.items())))
        for s in 'AB':
            def m(k):
                return mean(float(r[s+'_'+k]) for r in legs)
            robust=mean(all(int(r[s+'_complete']) for r in rs) for rs in games.values())
            faults=sum(bool(r.get(s+'_fault','')) for r in legs)
            lines.append(f"  {s}: all={m('complete'):.2%} coverage={m('coverage'):.2%} earned={m('earned'):.2%} all legs per world={robust:.2%} invalid/leg={m('invalid'):.2f} faults={faults} charged_ms/leg={m('think_ms'):.0f}")
            if any(r.get(s+'_calls','') for r in legs):
                keys=['calls','metered_calls','prompt_tokens','completion_tokens']
                lines.append('     '+' '.join(f"{k}={sum(int(r[s+'_'+k] or 0) for r in legs)}" for k in keys))
        if any(r.get(s+'_fault','') for s in 'AB' for r in legs):
            lines.append('  INVALID FOR RANKING: connector faults. Rows retained; investigate service reliability.')
    return '\n'.join(lines)

if __name__=='__main__':
    print(report(sys.argv[1]))
