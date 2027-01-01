"""TTY bridge for the blind demo. One action, then wait for your next public observation."""
from pathlib import Path
import sys,json,time
token=sys.argv[1]
assert token in ('K','N','J','U')
d=Path(__file__).resolve().parent/'gate'/token
if len(sys.argv)>2:
    a=json.loads(sys.argv[2])
    assert (d/'view').exists()
    (d/'view').unlink()
    (d/'write').write_text(json.dumps(a))
    (d/'write').replace(d/'answer')
    if a.get('op')=='finish':
        print('DONE')
        sys.exit()
for _ in range(4000):
    if (d/'sealed').exists():
        print('DONE')
        break
    if (d/'view').exists():
        print((d/'view').read_text())
        break
    time.sleep(.02)
else:
    print('PENDING: poll again without action')
