"""Describe crowd contrasts by profile for both direct rivals. No new simulations."""
import argparse, csv, io, json
from pathlib import Path
from statistics import mean

HERE=Path(__file__).resolve().parent
PLANNER=HERE.parent/'crc-pilot'/'trial'/'legs.json'
SUPPORT=HERE/'support_legs.json'

def rows(path):
    data=json.loads(path.read_text())
    for g in ['calm','scarce','rush','outage','churn','shift','pooled']:
        x=[r for r in data if r['group']==g or g=='pooled']
        fields={}
        for c in ('E','L'):
            for p in ('early','late'):
                z=[r for r in x if r['policy']==p and r['population']==c]
                n=len(z)
                assert n==(192 if g=='pooled' else 32)
                fields[c+'_'+p]=sum(r['complete'] for r in z)
            fields[c+'_gap']=fields[c+'_early']-fields[c+'_late']
        i=fields['E_gap']-fields['L_gap']
        yield dict(profile=g,legs_per_policy_per_crowd=n,**fields,interaction_pp=round(i*100/n,4),
                   strict_reversal=int(fields['E_gap']*fields['L_gap']<0),
                   equalizing_E_weight=round(-fields['L_gap']/i,6) if fields['E_gap']*fields['L_gap']<0 else '')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('generate','verify'))
    a=ap.parse_args()
    if not __debug__: ap.error('Enable assertions.')
    out=io.StringIO()
    writer=None
    for rival,p in [('planner',PLANNER),('support',SUPPORT)]:
        for summary in rows(p):
            if writer is None:
                writer=csv.DictWriter(out,fieldnames=['direct_rival',*summary],lineterminator='\n')
                writer.writeheader()
            writer.writerow(dict(direct_rival=rival,**summary))
    file=HERE/'profiles.csv'
    if a.action=='generate':
        with file.open('x') as f: f.write(out.getvalue())
    else: assert file.read_text()==out.getvalue()
    print(out.getvalue())
if __name__=='__main__':main()
