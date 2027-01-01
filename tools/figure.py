"""Render the README figure from a verified public study summary."""
from pathlib import Path
import json
from .study import DESIGN


def draw(base):
    ink,secondary,green,orange,light = '#132e2d','#465c60','#126353','#a64c2c','#e1e9e7'
    y = 108
    output = ['''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="388" viewBox="0 0 900 388" role="img" aria-labelledby="title desc">
<title id="title">Core results for Hybrid and Repair as the cost per decision increases</title>
<desc id="desc">Hybrid wins more competitive points. Repair enrolls in all nine courses more often at each of the three clocks. Each row reuses the same 150 worlds.</desc>
<rect width="900" height="388" rx="14" fill="#f6faf9"/>
<g font-family="system-ui, sans-serif" font-size="15" fill="#132e2d">''']
    put = output.append

    def text(x,y,s,size=15,weight=400,color=ink,anchor='start'):
        put(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>')

    def line(x1,y1,x2,y2,color=light,width=1):
        put(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')

    text(28,38,'Who wins the duel? Who gets all nine courses?',23,700)
    text(28,65,'Core   /   150 shared worlds   /   300 mirrored legs per clock',15,400,secondary)
    for x,label,color in [(651,'Hybrid',green),(758,'Repair',orange)]:
        put(f'<circle cx="{x}" cy="45" r="6" fill="{color}"/>')
        text(x+13,50,label,16,650,color)
    for x,label in [(28,'Cost / turn'),(160,'Match points'),(530,'Complete schedules')]:
        text(x,y,label,16,700)
    line(28,y+12,868,y+12)
    for i,delay in enumerate(sorted(d for a,b,d in DESIGN if a=='hybrid' and b=='repair')):
        y = 159 + 72*i
        key = base / f'hybrid-repair-{delay}' / 'summary.json'
        track = json.loads(key.read_text(encoding='utf8'))['tracks']['core']
        text(28,y+4,f'{delay} ms',18,650)
        for j,(s,color) in enumerate([('A',green),('B',orange)]):
            point = track['point_rate_A']
            vals = [1-point if j else point,track[s]['complete']]
            for left,val in zip([160,530],vals):
                yy = y+23*j-12
                line(left,yy,left+241,yy,light,12)
                line(left,yy,left+241*val,yy,color,12)
                text(left+307,yy+5,f'{val:.1%}',15,700,color,'end')
    line(28,338,868,338)
    text(28,366,'Fixed simulated delay for both entrants. A draw earns half a point. Paired intervals in the study report.',14,400,secondary)
    put('</g></svg>')
    return '\n'.join(output)+'\n'


if __name__ == '__main__':
    Path('docs/core.svg').write_text(draw(Path('examples/study')),encoding='utf8')
