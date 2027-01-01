"""Run task packs, create new scenarios or author a trusted engine."""
import argparse
import json
from pathlib import Path

from . import VERSION
from .analysis import render
from .author import check, scaffold
from .catalog import BUILTINS, PACKS, pack_from, require, validate_pack
from .connector import ConnectorError
from .judge import launch, prepare, verify


def parser():
    p = argparse.ArgumentParser(prog='crc-tasks',description=__doc__)
    p.add_argument('--version',action='version',version=VERSION)
    sub = p.add_subparsers(dest='cmd',required=True)
    item = sub.add_parser('list',help='list the packaged tasks and their baselines')
    item.add_argument('--directory',type=Path,help='also scan DIRECTORY/*/task.json as data')
    new = sub.add_parser('new',help='write a runnable starter folder')
    new.add_argument('id')
    new.add_argument('--engine',choices=[*BUILTINS,'custom'],default='registration')
    new.add_argument('--out',type=Path,required=True)
    for name,desc in [('check','run offline contract tests'),('run','play a paired match'),
                      ('seal','commit the manifest without playing'),('launch','launch a sealed match'),
                      ('verify','recompute a run offline and print verified results')]:
        q = sub.add_parser(name,help=desc)
        q.add_argument('--trust-engine',type=Path,metavar='FILE.py',
                       help='execute this reviewed local Python file with FULL user privileges')
        if name in ('check','run','seal'):
            q.add_argument('pack',help='pack id or explicit .json path')
        else:
            q.add_argument('path',type=Path)
            q.add_argument('--expect',required=name=='launch',help='independently recorded commitment')
        if name in ('run','seal'):
            q.add_argument('a')
            q.add_argument('b')
            q.add_argument('--cases',type=int,default=1,help='independent seed blocks, shared across groups')
            q.add_argument('--repeats',type=int,default=1)
            q.add_argument('--step-ms',type=int,default=300)
            q.add_argument('--public-seed',type=int,help='deterministic public practice only')
            q.add_argument('--max-calls',type=int,default=200,help='total model request limit for this run')
            q.add_argument('--out',type=Path,required=True)
        if name in ('launch','run'):
            q.add_argument('--allow-model',action='store_true',help='enable potentially billable model calls')
        if name=='verify':
            q.add_argument('--json',action='store_true',help='write machine-readable verified report to stdout')
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if not __debug__:
        p.error('Python assertions must be enabled')
    try:
        if args.cmd=='list':
            paths = sorted(PACKS.glob('*.json'))
            if args.directory:
                require(args.directory.is_dir(), 'expected a directory of task folders')
                paths += sorted(args.directory.glob('*/task.json'))
            seen = set()
            for f in paths:
                pack = pack_from(f)
                validate_pack(pack)
                key = (pack['id'],pack['version'])
                require(key not in seen, 'duplicate task id and version')
                seen.add(key)
                name = pack['engine']
                print(*key,'/',pack['title'],'/',len(pack['cases']),'groups',flush=True)
                if name == 'custom':
                    print('   Custom engine (no code loaded)')
                else:
                    for c in pack['cases']:
                        BUILTINS[name].validate(c['config'])
                    print('   ' + ', '.join((*BUILTINS[name].BASELINES, 'model')))
                if f.parent != PACKS:
                    print('   File',f)
            return
        if args.cmd=='new':
            scaffold(args.out,args.id,args.engine)
            print('Created',args.out,'with a runnable example, tests and instructions.')
            return
        trusted = args.trust_engine
        if args.cmd=='check':
            pack = pack_from(args.pack)
            engine = check(pack,trusted)
            print('PASS',pack['id'],pack['version'],'/',len(pack['cases']),'groups /',*engine.SCORE)
            return
        if args.cmd=='verify':
            report = verify(args.path,trusted,args.expect)
            print(json.dumps(report,indent=2) if args.json else 'Verified offline.\n'+render(report))
            return
        if args.cmd=='launch':
            report = launch(args.path,args.expect,trusted,args.allow_model)
        else:
            spec = [args.a,args.b]
            require(args.cmd=='seal' or 'model' not in spec or args.allow_model,
                    'model calls require --allow-model')
            pack = pack_from(args.pack)
            pledge = prepare(args.out,pack,spec,args.cases,args.repeats,args.step_ms,
                             args.public_seed,trusted,args.max_calls)
            print('Commitment SHA256',pledge,flush=True)
            print('Planned legs',len(pack['cases'])*args.cases*2*args.repeats,flush=True)
            if args.cmd=='seal':
                print('Only share the commitment until play ends. Keep private.json private.')
                return
            report = launch(args.out,pledge,trusted,args.allow_model)
        print(render(report))
    except (ValueError, OSError, ConnectorError, KeyError, TypeError, AttributeError,
            IndexError, SyntaxError, RecursionError) as exc:
        p.error(str(exc))


if __name__ == '__main__':
    main()
