"""Course Registration Challenge CLI."""
import argparse
from pathlib import Path
import sys

from . import __version__, contest, report, replay


def main(argv=None):
    if not __debug__:
        raise SystemExit("Run the judge with Python assertions enabled.")
    args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog='crc-arena', description=__doc__)
    parser.add_argument('--version', action='version', version=__version__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    for cmd, desc in [('duel','compete or seal a match'), ('launch','run a sealed match'),
                      ('report','summarize results and intervals')]:
        commands.add_parser(cmd, help=desc)
    check = commands.add_parser('verify', help='re-simulate a revealed run')
    check.add_argument('path', type=Path)
    check.add_argument('--diagnostics', type=Path, help='write exact opportunity metrics to a new CSV')
    check.add_argument('--expect', help='check an externally saved commitment as well')
    view = commands.add_parser('replay', help='create a self-contained interactive HTML file')
    view.add_argument('path', type=Path)
    view.add_argument('--out', type=Path, required=True)
    view.add_argument('--board', type=int, default=0)
    view.add_argument('--repeat', type=int, default=0)
    view.add_argument('--seat', type=int, choices=(0,1), default=0, help='seat of A')
    demo = commands.add_parser('demo', help='play the curated offline example and export HTML')
    demo.add_argument('--out', type=Path, default=Path('runs/demo'))
    try:
        if args and args[0] in ('duel','launch','report'):
            sub = {'duel':contest.main,'launch':contest.launch,'report':report.main}
            return sub[args[0]](args[1:])
        opt = parser.parse_args(args)
        if opt.cmd == 'verify':
            if opt.expect and opt.expect != (opt.path/'commitment.txt').read_text().strip():
                parser.error('external commitment mismatch')
            n = replay.verify(opt.path, opt.diagnostics)
            print(f'OK. Re-simulated {n} legs. Recorded model decisions and wall times are replay inputs.')
        elif opt.cmd == 'replay':
            replay.export(opt.path, opt.out, opt.board, opt.repeat, opt.seat)
            print(opt.out)
        elif opt.cmd == 'demo':
            contest.main(['repair','hybrid','--groups','churn','outage','shift',
                          '--public-seed','20','--out',str(opt.out),'--audit'])
            replay.verify(opt.out,opt.out/'diagnostics.csv')
            target = opt.out/'CRC_Replay.html'
            replay.export(opt.out,target)
            print('Open',target)
    except (ValueError, OSError, KeyError, IndexError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
