"""Verify the evidence included in the source distribution, without external APIs."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from .figure import draw
from .manual import fingerprint
from .study import verify as verify_study
from crc_arena.contest import main as duel
from crc_arena.replay import export, verify
from crc_arena.report import load


def equal(path, other):
    if path.suffix == '.csv':
        with path.open(encoding='utf8',newline='') as a, other.open(encoding='utf8',newline='') as b:
            match = list(csv.reader(a)) == list(csv.reader(b))
    else:
        match = path.read_text(encoding='utf8') == other.read_text(encoding='utf8')
    if not match:
        raise ValueError(f'mismatch in {path}')


def check(workers=4, quick=False):
    base = Path('examples')
    study = base/'study'
    relay = base/'relay'
    meta, rows = load(relay)
    if meta['bridge'] != fingerprint() or len(rows) != 2:
        raise ValueError('unexpected text relay')
    if draw(study) != Path('docs/core.svg').read_text(encoding='utf8'):
        raise ValueError('figure mismatch')
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        verify(relay,root/'relay.csv')
        equal(relay/'diagnostics.csv',root/'relay.csv')
        export(relay,root/'guest.html')
        equal(base/'Rond_vs_Planner.html',root/'guest.html')
        duel(['repair','hybrid','--groups','churn','outage','shift',
              '--public-seed','20','--out',str(root/'sample'),'--audit'])
        export(root/'sample',root/'sample.html')
        equal(base/'CRC_Replay.html',root/'sample.html')
        if not quick:
            verify_study(study, workers)
            d = study/'repair-planner-300'
            verify(d,root/'paths.csv')
            equal(d/'diagnostics.csv',root/'paths.csv')
    print('Checked release evidence' + (' (quick mode)' if quick else ' (full mode)'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--quick',action='store_true',help='skip long study reruns')
    args = p.parse_args()
    check(args.jobs,args.quick)
