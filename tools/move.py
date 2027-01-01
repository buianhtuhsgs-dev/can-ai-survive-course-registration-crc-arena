"""Trusted operator. Read one view or submit one JSON string and wait."""
from pathlib import Path
import sys
import time


def main():
    d = Path(sys.argv[1])
    if len(sys.argv)==3:
        if not (d/'view').exists():
            raise SystemExit('No pending decision')
        (d/'view').unlink()
        (d/'tmp').write_text(sys.argv[2],encoding='utf8')
        (d/'tmp').replace(d/'answer')
    for _ in range(1200):
        if (d/'closed').exists():
            print('DONE')
            return
        if (d/'view').exists():
            print((d/'view').read_text(encoding='utf8'))
            return
        time.sleep(.015)
    print('PENDING, request the view again with no action')


if __name__ == '__main__':
    main()
