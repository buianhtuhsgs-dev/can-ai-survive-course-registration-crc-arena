"""Offline replay. All statistics are evaluator snapshots, never policy inputs."""

import json


def render(payload: dict) -> str:
    """Build an offline bilingual spectator view from a recorded match."""
    # A participant's name can contain arbitrary Unicode, including </script>.
    data = json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    data = data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    return _HTML.replace("__RECORDING__", data)


_HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>CRC Arena · Xem lại trận đấu</title>
<style>
*{box-sizing:border-box}
:root{--ink:#142d2a;--muted:#53665f;--line:#d9dfd9;--page:#f4f5ef;--teal:#006c62;--red:#ac4024;
 --mono:ui-monospace,'SFMono-Regular',Consolas,'Liberation Mono',monospace}
body{margin:0;color:var(--ink);background:var(--page);font:15px/1.46 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{width:min(1430px,96%);margin:auto;padding:0 1% 2rem}
button,input,select{cursor:pointer;font:inherit;color:inherit;accent-color:#d8f86a}
button,select{border:1px solid var(--line);border-radius:7px;background:white;padding:.4em .76em;font-weight:600}
button:hover,select:hover{background:#ebf0e7}
button:disabled{opacity:.48;cursor:default}
:focus-visible{outline:3px solid #4588f4;outline-offset:-3px}
h1,h2,h3,p{margin:0}
h1{letter-spacing:-.048em;line-height:1.12;font-size:clamp(25px,3.15vw,44px)}
h2{font-size:18px;letter-spacing:-.025em}
small{font-size:13px;color:var(--muted)}
header,.row,.brand,.controls,.playername{display:flex;align-items:center;gap:10px}
header,.row{justify-content:space-between}
header{padding:17px 0;border-bottom:1px solid #c3ccc1}
.brand{font:900 21px/1 system-ui;letter-spacing:-1px}
.caps{font:700 12px/1.4 var(--mono);letter-spacing:.075em;text-transform:uppercase}
.intro{padding:24px 0 18px;flex-wrap:wrap}
#meta{color:var(--muted);margin-top:7px}
.controls{padding:14px 16px;flex-wrap:wrap;border-radius:13px 13px 0 0;background:var(--ink);color:white}
.controls button{background:#25463f;border:1px solid #3e6059;min-height:39px;min-width:40px}
.controls button:hover{background:#366155}
.controls #play{background:#daff77;color:var(--ink);border-color:transparent;min-width:93px}
#stamp{font:700 18px var(--mono);white-space:nowrap}
#slider{flex:1 1 130px;min-width:70px;height:26px;margin-inline:6px}
#number{font:13px var(--mono);color:#d1e1d9}
#current{padding:11px 17px;border-radius:0 0 12px 12px;background:#e1e9de;overflow-wrap:anywhere}
#grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr)) minmax(284px,.8fr);gap:14px;margin-top:16px}
.panel{min-width:0;background:white;border:1px solid var(--line);border-radius:13px;overflow:hidden}
.A{--color:var(--teal);--tint:#e2f3ef}
.B{--color:var(--red);--tint:#ffede3}
article{border-top:4px solid var(--color)!important;padding:15px}
.playername{overflow-wrap:anywhere;color:var(--color)}
.mark{background:var(--color);color:white;font:700 16px var(--mono);padding:6px 9px;border-radius:6px}
.stats{display:flex;justify-content:space-between;align-items:start;margin:17px 0 12px;gap:8px}
.stat b{display:block;font-size:clamp(21px,2vw,31px);line-height:1.2;letter-spacing:-.04em}
.stat small{font-size:12px}
.note{border-radius:6px;padding:8px 10px;background:var(--tint);color:var(--color);font-size:13px;font-weight:600;margin:8px 0}
.warning{background:#fff3cf;color:#7f4300}
.week{display:grid;grid-template-columns:20px repeat(7,minmax(0,1fr));grid-template-rows:26px repeat(12,21px);gap:2px;margin:11px 0}
.week>*{display:grid;place-items:center;border-radius:4px;font:600 12px var(--mono);color:var(--muted)}
.cell{background:#f3f5f1}
.block{background:var(--color);color:white;z-index:1;font:700 clamp(9px,.83vw,12px) system-ui;overflow:hidden}
.focus{outline:2px solid #de9a22;outline-offset:-2px}
aside{display:flex;flex-direction:column}
aside .row,.tabletop{padding:15px 14px;flex-wrap:wrap}
select{font-size:13px;padding:6px}
#feed{flex:1;height:0;min-height:0;overflow:auto;border-top:1px solid var(--line);overscroll-behavior:contain}
.event{display:grid;grid-template-columns:58px 26px 1fr;gap:7px;align-items:start;width:100%;border:0;border-bottom:1px solid #edf0eb;
 border-radius:0;text-align:left;padding:9px;font-size:13px;overflow-wrap:anywhere}
.event time,.tag{font:12px var(--mono);padding:3px 0;color:var(--muted)}
.event small{display:block;font-weight:400;font-size:12px}
.tag{font-weight:700;text-align:center;background:var(--tint,#edf0eb);color:var(--color,var(--muted));border-radius:4px}
.event[aria-current=true]{background:#edf8d1;box-shadow:inset 4px 0 #81a434}
#guide{font-size:13px;margin:12px 2px 17px;color:var(--muted)}
.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;text-align:left;white-space:nowrap;font-size:14px}
td,th{padding:9px 13px;border-top:1px solid #e7ebe5}
th{font-size:12px;color:var(--muted);background:#fafbf8}
td:last-child,th:last-child{text-align:right}
td:first-child{font-family:var(--mono)}
.held{background:var(--tint);color:var(--color);font-weight:700}
tr.active{background:#f4fbdc}
#board{margin-top:16px}
#board h2{padding:14px}
#board td:first-child{white-space:normal;overflow-wrap:anywhere;min-width:130px}
footer{color:var(--muted);margin-top:18px;font-size:13px}
[hidden]{display:none!important}
@media(max-width:1060px){
 #grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 aside{grid-column:1/-1}#feed{flex:auto;height:240px}
 .event{grid-template-columns:66px 28px 1fr}
 .block{font-size:11px}
}
@media(max-width:730px){
 #grid{grid-template-columns:1fr}
 .controls{padding:11px;gap:6px}
 #slider{order:1;flex-basis:70%}
 #number{order:2}
 #stamp{margin-left:auto;font-size:15px}
 article{padding:12px}
 #current{font-size:14px}
 .intro{padding:18px 0}
 .brand{font-size:19px}
 .block{font-size:10px}
 #grid{gap:10px}
}
@media(max-width:420px){
 .controls button{min-width:34px;padding:5px}
 .controls #play{min-width:77px}
 #stamp{font-size:13px}
 #slider{flex-basis:55%}
 .week{grid-template-columns:16px repeat(7,minmax(0,1fr))}
 .block{font-size:9px}
 .stat small{font-size:11px}
}
</style>
</head>
<body>
<main>
<header>
<div class="brand"><svg width="40" height="36" viewBox="0 0 40 36" aria-hidden="true">
<rect x="0" y="0" width="40" height="36" rx="9" fill="#142d2a"/>
<path d="M8 28C7 20 9 16 14 14Q8 2 13 4Q17 5 19 13L22 13Q28 0 31 5Q32 8 26 15Q33 20 32 28Z" fill="#daff77"/>
<path d="M16 19v4m9-4v4" stroke="#142d2a" stroke-width="2.6"/>
</svg> CRC ARENA</div>
<button id="lang">English</button>
</header>
<div class="row intro"><div><h1 id="heading"></h1><p id="meta"></p></div><button id="jump"></button></div>
<div class="controls">
<button id="prev">‹</button><button id="play"></button><button id="next">›</button>
<span id="stamp"></span><input id="slider" type="range" min="0" step="1"><span id="number"></span>
</div>
<div id="current" aria-live="polite"></div>
<section id="board" class="panel" hidden></section>
<div id="grid">
<article class="panel A" id="p0"></article>
<article class="panel B" id="p1"></article>
<aside class="panel">
<div class="row"><h2 id="events"></h2><select id="who"></select></div>
<div id="feed"></div>
</aside>
</div>
<p id="guide"></p>
<section class="panel">
<div class="row tabletop"><h2 id="classes"></h2><select id="course"></select></div>
<div id="sections" class="scroll"></div>
</section>
<footer id="footer"></footer>
<noscript>Hãy bật JavaScript để xem lại trận đấu. Enable JavaScript to view the replay.</noscript>
</main>
<script type="application/json" id="recording">__RECORDING__</script>
<script>
'use strict';
const $ = id => document.getElementById(id);
const match = JSON.parse($('recording').textContent);
const {frames, courses, sections, names, points, results} = match;
const last = frames.length-1;
const index = new Map(sections.map(s=>[s.id,s]));
const labels = new Map(courses.map(c=>[c.id,c.name]));
const actors = ['A','B'];
let en = false, timer = null;
let pos = frames.findIndex(f => f.states.every(s=>s.held.length >= Math.ceil(courses.length/2)));
if(pos<0 || pos===last) pos = Math.floor(last/2);
const tr = (vi,eng)=>en?eng:vi;
const sec = ms=>(ms/1000).toFixed(3)+' s';
const pct = x=>(x*100).toFixed(1)+'%';
const day = i=>tr(['T2','T3','T4','T5','T6','T7','CN'],['Mon','Tue','Wed','Thu','Fri','Sat','Sun'])[i];
function node(tag, content, css){
  const el = document.createElement(tag);
  if(content != null) el.textContent = content;
  if(css) el.className = css;
  return el;
}
function put(id, str){ $(id).textContent = str }
function choice(id, values, label){
  const el=$(id), old=el.value;
  el.setAttribute('aria-label',label);
  el.replaceChildren(...values.map(([v,t])=>new Option(t,v)));
  if(values.some(([v])=>v===old)) el.value=old;
}
function spans(s){
  const out=[];
  for(const t of s.slots){
    const run=out[out.length-1];
    if(run && run[1]+1===t && t%12!==0) run[1]=t;
    else out.push([t,t]);
  }
  return out;
}
function slotText(s){
  return spans(s).map(([a,b])=>day(Math.floor(a/12))+' · '+(a%12+1)+(a===b?'':'–'+(b%12+1))).join(', ');
}
function timetable(state, focus){
  const week=node('div',null,'week');
  week.append(node('span','#'));
  for(let i=0;i<7;i++)week.append(node('span',day(i)));
  for(let p=1;p<=12;p++){
    week.append(node('span',p));
    for(let d=0;d<7;d++)week.append(node('span',null,'cell'));
  }
  // Pin all cell coordinates before drawing spans over them.
  Array.from(week.children).forEach((el,i)=>{
    el.style.gridColumn=1+i%8;
    el.style.gridRow=1+Math.floor(i/8);
  });
  for(const id of state.held){
    const s=index.get(id);
    for(const [a,b] of spans(s)){
      const el=node('span',s.course,'block'+(focus===id?' focus':''));
      el.title=labels.get(s.course)+' · '+id+' · '+slotText(s);
      el.style.gridColumn=2+Math.floor(a/12);
      el.style.gridRow=(2+a%12)+' / span '+(b-a+1);
      week.append(el);
    }
  }
  return week;
}
function player(i,f){
  const s=f.states[i], box=$('p'+i);
  const title=node('div',null,'playername');
  title.append(node('span',actors[i],'mark'),node('h2',names[i]));
  const stats=node('div',null,'stats');
  for(const [v,k] of [[s.held.length+'/'+courses.length,tr('Đã giữ','Held')],
    [s.omega,tr('Lịch đủ Ω','Full plans Ω')],[s.safe,tr('Đủ sĩ số','Meet minima')],
    [s.best_q==null?'—':s.best_q.toFixed(3),tr('Q cao nhất','Best Q')]]){
    const stat=node('div',null,'stat');
    stat.append(node('b',v),node('small',k));stats.append(stat);
  }
  let note=tr('Còn cách đăng ký đủ môn','A complete schedule is reachable');
  if(!s.omega) note=tr('Chưa thể đủ môn nếu giữ nguyên các lớp','No full plan with current holdings');
  else if(!s.safe) note=tr('Mọi lịch đủ môn đều có lớp thiếu sĩ số','Every full plan has an underfilled class');
  else if(s.held.length===courses.length) note=tr('Đã đủ môn và đạt sĩ số','Complete and meets minima');
  if(s.critical.length) note=tr('Còn 1 chỗ bắt buộc · ','Last required seat · ')+s.critical.map(id=>index.get(id).course+' '+id).join(', ');
  if(pos===last) note=results[i].complete?tr('Đủ môn','Complete'):tr('Thiếu môn','Incomplete');
  const warning=!s.safe || s.critical.length;
  box.replaceChildren(title,stats,node('div',note,'note'+(warning?' warning':'')),timetable(s,f.id));
}
function describe(f){
  const op=tr({start:'Mở cổng',add:'Đăng ký',drop:'Hủy',login:'Đăng nhập',sync:'Cập nhật',wait:'Chờ',
    finish:'Dừng',settle:'Chốt lớp',invalid:'Lệnh lỗi'},
    {start:'Open',add:'Add',drop:'Drop',login:'Login',sync:'Sync',wait:'Wait',finish:'Finish',settle:'Settlement',invalid:'Invalid'})[f.op]||f.op;
  const result=tr({ok:'Thành công',full:'Hết chỗ',offline:'Mất kết nối',conflict:'Trùng lịch',duplicate:'Đã giữ môn này',invalid:'Không hợp lệ'},
    {ok:'Success',full:'Full',offline:'Offline',conflict:'Clash',duplicate:'Duplicate',invalid:'Invalid'})[f.outcome]||f.outcome;
  const row=index.get(f.id);
  const action=op+(row?' '+row.course+' · '+row.id:'');
  const detail=[result,f.lost?tr('Mất phản hồi','Reply lost'):''].filter(Boolean).join(' · ');
  const actor=f.actor==='server'?tr('Máy chủ','Server'):f.actor==='other'?tr('Người khác','Other'):f.actor;
  return {action,detail,actor};
}
function feed(){
  const list=$('feed');
  list.replaceChildren();
  frames.forEach((f,j)=>{
    if($('who').value && $('who').value!==f.actor) return;
    const {action,detail,actor}=describe(f);
    const el=node('button',null,'event');
    const text=node('span',action);
    if(detail) text.append(node('small',detail));
    el.id='ev'+j;
    el.title=actor;
    el.append(node('time',(f.t/1000).toFixed(3)),node('span',f.actor==='server'?'■':f.actor==='other'?'…':f.actor,
      'tag '+(actors.includes(f.actor)?f.actor:'')),text);
    el.onclick=()=>seek(j);
    list.append(el);
  });
}
function table(headers,parent){
  const tab=node('table'), head=tab.createTHead().insertRow();
  headers.forEach(v=>head.append(node('th',v)));
  parent.replaceChildren(tab);
  return tab.createTBody();
}
function classList(f){
  const body=table(tr(['Mã lớp','Học phần','Ngày · Tiết','Chỗ trống','Sĩ số tối thiểu','A','B'],
    ['Section','Course','Day · Period','Free seats','Minimum size','A','B']),$('sections'));
  sections.forEach((s,j)=>{
    if($('course').value && $('course').value!==s.course) return;
    const row=body.insertRow(), free=f.free[j], low=s.cap-free<s.min_size;
    if(f.id===s.id) row.className='active';
    const cancelled=pos===last && frames[last-1]?.free[j]<s.cap && free===s.cap && s.min_size>0;
    row.append(node('td',s.id),node('td',s.course+' · '+labels.get(s.course)),node('td',slotText(s)),
      node('td',cancelled?tr('Đã hủy','Cancelled'):free+' / '+s.cap),
      node('td',s.min_size||'—',low?'warning':''));
    f.states.forEach((state,i)=>{
      const held=state.held.includes(s.id), risk=state.critical.includes(s.id);
      row.append(node('td',held?'✓':risk?'!':'·',held?'held '+actors[i]:risk?'warning':''));
    });
  });
}
function score(){
  const board=$('board'), wrap=node('div',null,'scroll');
  board.replaceChildren(node('h2',tr('Kết quả sau khi chốt lớp','Final results')),wrap);
  const body=table(tr(['Đối thủ','Đủ môn','Tỷ lệ theo trọng số','Q','Điểm Q được tính','Lớp bị hủy','Điểm trận'],
    ['Player','Complete','Weighted coverage','Q','Earned Q','Cancelled','Match points']),wrap);
  results.forEach((r,i)=>{
    const row=body.insertRow();
    [actors[i]+' · '+names[i],r.complete?tr('Có','Yes'):tr('Không','No'),pct(r.coverage),r.quality.toFixed(3),
      r.earned.toFixed(3),r.lost_cancel??'—',points[i]].forEach((v,j)=>row.append(node('td',v,j===6?'held '+actors[i]:'')));
  });
}
function paint(){
  const f=frames[pos], desc=describe(f);
  $('slider').value=pos;
  $('prev').disabled=pos===0;
  $('next').disabled=pos===last;
  put('stamp',sec(f.t));put('number',(pos+1)+' / '+frames.length);
  put('current',[desc.actor,desc.action,desc.detail].filter(Boolean).join('  ·  '));
  put('jump',pos===last?tr('Về đầu trận','Restart'):tr('Xem kết quả ↗','Final score ↗'));
  put('play',timer?tr('Ⅱ Dừng','Ⅱ Pause'):tr('▶ Phát','▶ Play'));
  $('board').hidden=pos!==last;
  player(0,f);player(1,f);classList(f);
  const list=$('feed'), el=$('ev'+pos);
  list.querySelector('[aria-current]')?.removeAttribute('aria-current');
  if(el){
    el.setAttribute('aria-current','true');
    list.scrollTop+=el.getBoundingClientRect().top-list.getBoundingClientRect().top-list.clientHeight/3;
  }
}
function seek(j){
  clearInterval(timer);timer=null;
  pos=Math.max(0,Math.min(last,j));paint();
}
function setup(){
  document.documentElement.lang=en?'en':'vi';
  document.title='CRC Arena · '+tr('Xem lại trận đấu','Match replay');
  put('lang',tr('English','Tiếng Việt'));
  put('heading',tr('Cuộc đua đăng ký học phần','Course registration race'));
  put('meta',[tr('Kịch bản ','Regime ')+match.group, tr('Thời hạn ','Deadline ')+match.deadline/1000+' s',
    tr('Đồng hồ ','Clock ')+match.clock, tr('Góc nhìn máy chủ','Server view')].join('   ·   '));
  put('classes',tr('Trạng thái các lớp','Section status'));
  put('events',tr('Diễn biến','Event log'));
  put('guide',tr('Ω đếm các lịch đủ môn có thể ghép ngay từ các lớp đang giữ và chỗ còn trống. “Đủ sĩ số” đếm các lịch đạt mức tối thiểu nếu đăng ký ngay. Q cao nhất bỏ qua điều kiện sĩ số. Dấu ! chỉ lớp bắt buộc trong mọi lịch đủ môn và chỉ còn một chỗ.',
    'Ω counts full schedules available now that retain all held sections. “Meet minima” counts those meeting enrolment thresholds if completed now. Best Q ignores these thresholds. ! marks the last seat in a section required by every full plan.'));
  put('footer',tr('Trạng thái sau mỗi sự kiện trên máy chủ có thể khác dữ liệu người chơi thấy. Phát lại theo từng sự kiện, dùng phím ← → để chuyển bước.',
    'Post-event server state may differ from what players saw. Playback advances by event. Step with ← and →.'));
  for(const [id,text] of [['prev',tr('Bước trước','Previous')],['next',tr('Bước sau','Next')],['slider',tr('Sự kiện','Event')]]){
    $(id).setAttribute('aria-label',text);$(id).title=text;
  }
  choice('who',[['',tr('Tất cả','All')],['A','A'],['B','B'],['other',tr('Khác','Other')]],tr('Lọc sự kiện','Filter events'));
  choice('course',[['',tr('Tất cả môn','All courses')],...courses.map(c=>[c.id,c.id])],tr('Lọc môn','Filter courses'));
  feed();score();paint();
}
$('lang').onclick=()=>{ en=!en;setup() };
$('who').onchange=()=>{feed();paint()};
$('course').onchange=()=>classList(frames[pos]);
$('jump').onclick=()=>seek(pos===last?0:last);
$('prev').onclick=()=>seek(pos-1);
$('next').onclick=()=>seek(pos+1);
$('slider').max=last;
$('slider').oninput=e=>seek(Number(e.target.value));
$('play').onclick=()=>{
  if(timer) return seek(pos);
  if(pos===last) pos=0;
  timer=setInterval(()=>{if(pos+1>=last) seek(last);else {pos++;paint()}},360);
  paint();
};
document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||e.target.matches('input,select'))return;
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
    e.preventDefault();seek(pos+(e.key==='ArrowLeft'?-1:1));
  }
});
setup();
</script>
</body></html>
"""
