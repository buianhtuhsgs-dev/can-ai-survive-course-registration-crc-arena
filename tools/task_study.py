"""Post-run contrasts for Blackout Lab and an audit storage check on identical legs."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean

from crc_arena.tasks import registration
from crc_arena.tasks.analysis import intervals
from crc_arena.tasks.judge import read_json, verify

BASE = Path('examples/tasks/blackout')


def analyze(path=BASE):
    report = verify(path)
    meta = read_json(path/'reveal.json')
    assert report['task'] == 'blackout-lab'
    assert meta['entrants'] == ['anchor','planner']
    assert meta['repeats'] == 1
    cfgs = {c['group']:c['config'] for c in meta['pack']['cases']}
    assert all({key:v for key,v in c.items() if key!='windows'} ==
               {'regime':'rush','down':0,'lost':0} for c in cfgs.values())
    completed = defaultdict(dict)
    full_bytes = 0
    log = path/'legs.jsonl'
    with log.open(encoding='utf8') as f:
        for line in f:
            row = json.loads(line)
            group, block, seat = row['group'],row['block'],row['seatA']
            completed[block][group,seat] = tuple(result['score'][0] for result in row['results'])
            # Replay this exact board, timing intervention and pair with full trace enabled.
            game = registration._arena(cfgs[group],meta['seeds'][block])
            game.log = []
            players = [registration.policy(x) for x in meta['entrants']]
            scores = game.run(players[::-1] if seat else players, meta['step_ms'])
            if seat:
                scores.reverse()
            for old, new in zip(scores,row['results']):
                assert list(registration.value(old)) == new['score']
                assert all(old[k]==v for k,v in new['metrics'].items())
            full_bytes += len(json.dumps(game.log,ensure_ascii=False).encode('utf8'))
    actual_bytes = log.stat().st_size
    result = dict(legs=report['overall']['legs'], seed_blocks=len(completed),
                  full_trace_bytes=full_bytes, compact_jsonl_bytes=actual_bytes,
                  reduction=1-actual_bytes/full_bytes,interventions={})
    for g in ('early','late'):
        changes = []
        for block in sorted(completed):
            pairs = completed[block]
            changes.append(tuple(mean(pairs[g,seat][i]-pairs['control',seat][i]
                                      for seat in (0,1)) for i in (0,1)))
        bounds = intervals(changes)
        result['interventions'][g] = {
            s:dict(completion_delta=mean(pair[i] for pair in changes),ci95=bounds[i])
            for i,s in enumerate(meta['names'])
        }
    return result


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    print(json.dumps(analyze(),indent=2))
