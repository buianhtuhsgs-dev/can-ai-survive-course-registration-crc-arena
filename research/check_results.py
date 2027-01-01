"""Calculate main contrasts directly from the archived legs. No external packages."""
from pathlib import Path
import json, csv, hashlib
from collections import defaultdict, Counter

base = Path(__file__).resolve().parent
def data(path):
    return json.loads((base / path).read_bytes())

def followup():
    cells = defaultdict(dict)
    for name in ("personal", "alignment"):
        with (base / "crc-personal" / (name+".csv")).open(newline="") as f:
            for r in csv.DictReader(f):
                w = (r["group"],r["board"],r["seed"],r["seat"])
                k = r["arm"],r["policy"]
                assert k not in cells[w]
                cells[w][k] = int(r["complete"])
    assert len(cells)==384 and all(len(w)==12 for w in cells.values())
    for arm, expected in [("CD",(223,149,154,250,38)), ("AB",(195,213,173,195,1)),
                          ("PQ",(188,158,194,232,9))]:
        grid = [[row[z,p] for z in arm for p in ("early","late")] for row in cells.values()]
        a,b,c,d = map(sum,zip(*grid))
        switches = sum((i-j)*(k-l)<0 for i,j,k,l in grid)
        assert (a,b,c,d,switches)==expected
        print(f"{arm} | interaction {100*(a-b-c+d)/384:.2f} pp | strict either way {switches}/384")

    totals = defaultdict(Counter)
    raw = set()
    with (base/"crc-repeats/replicate.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            k = r["crowd"]+r["method"]
            uid = r["panel"],r["profile"],r["block"],r["seat"],k
            assert uid not in raw
            raw.add(uid)
            totals[r["block"]][k] += int(r["complete"])
    assert len(raw)==8064 and len(totals)==56
    gaps = [(d["EE"]-d["EL"],d["LE"]-d["LL"]) for d in totals.values()]
    assert sum(a-b for a,b in gaps)==785 and sum(a>0>b for a,b in gaps)==54
    print(f"Fresh panels | interaction {100*sum(a-b for a,b in gaps)/2016:.2f} pp | strict 54/56")
    choices = data("crc-choice/choice_summary.json")
    assert choices["focal_actions"]==20361 and choices["treated_adds"]==126395 and choices["mismatches"]==0
    print("Stored choice audit totals matched.")


def assess():
    if not __debug__:
        raise RuntimeError("Please run with assertions enabled.")
    for line in (base / 'SHA256SUMS').read_text().splitlines():
        expected, path = line.split("  ", 1)
        assert hashlib.sha256((base/path).read_bytes()).hexdigest() == expected, path
    print("File checksums matched.")
    seen = {}
    for opponent,filename,stats,expected in [
        ('Planner','crc-pilot/trial/legs.json','crc-pilot/trial/scores.json',(111,65,77,122,19)),
        ('Support','crc-review-extra/support_legs.json','crc-review-extra/support_summary.json',(111,69,79,125,16))]:
        legs = data(filename)
        assert len(legs)==1920
        by_key = {}
        for x in legs:
            g,b,z,s,p = (x[k] for k in ['group','board','population','seat','policy'])
            assert seen.setdefault((g,b),x['opening']) == x['opening']
            key = (g,b,s,z,p)
            assert key not in by_key and x['complete'] in (0,1)
            by_key[key] = x['complete']
        profiles = Counter(g for g,b in seen)
        assert len(profiles)==6 and set(profiles.values())=={16}
        panels = [(g,b,s) for (g,b) in seen for s in range(2)]
        def column(p,z):
            return [by_key[g,b,s,z,p] for g,b,s in panels]
        summary = data(stats)['entrants']
        assert len(summary)==5
        for p,row in summary.items():
            assert {z:sum(column(p,z)) for z in "EL"} == row['completed']
        cells = [column(p,z) for z in "EL" for p in ['early','late']]
        a,b,c,d = map(sum,cells)
        strict = sum((e-l)*(f-h)==-1 for e,l,f,h in zip(*cells))
        assert (a,b,c,d,strict)==expected
        assert data('crc-transfer/bounds.json')[opponent]['totals']['oracle']-data('crc-transfer/bounds.json')[opponent]['totals']['blind']==strict
        print(f"{opponent} | E {a} vs {b} | L {c} vs {d} | interaction {100*(a-b-c+d)/192:.2f} pp | strict {strict}/192")
    blocks=defaultdict(Counter)
    complete=Counter()
    unique=set()
    with (base/'crc-transfer/partitions.csv').open() as f:
        for row in csv.DictReader(f):
            block=row['block']
            k=row['crowd']+row['method']
            key=(block,row['profile'],row['seat'],k)
            assert key not in unique
            unique.add(key)
            blocks[block][k]+=int(row['complete'])
            complete[k]+=int(row['complete'])
    assert len(unique)==2688 and len(blocks)==56
    assert [complete[k] for k in ('EE','EL','LE','LL')]==[368,245,243,372]
    gaps=[(x['EE']-x['EL'],x['LE']-x['LL']) for x in blocks.values()]
    counts=(sum(e>l for e,l in gaps),sum(e==l for e,l in gaps),sum(e<l for e,l in gaps),sum(e>0>l for e,l in gaps))
    assert counts==(51,3,2,35)
    print(f"Partitions | interaction {100*sum(e-l for e,l in gaps)/672:.2f} pp | strict {counts[-1]}/56")
    followup()
    check=data('crc-event-check/event_summary.json')
    assert check['mismatches']==0 and check['totals']['commits']==368447 and check['totals']['terminal_holdings_checked']==16200
    assert Counter(data('crc-event-check/mutation_summary.json')['edits'].values())=={'rejected':6}
    print("Stored event summaries agree. This quick check does not rerun the simulation.")
if __name__=='__main__':
    assess()
