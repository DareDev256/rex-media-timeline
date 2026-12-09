// Three more looks over the same scan: Wall (a column a day), Tracks (projects like an editor), Day (one day, big).
// They draw only when chosen, and pictures load as they come into view, so the canvas stays as quick as before.
let dayPick=null;
const wanted=p=>p.name.toLowerCase().includes(query);
const filesOf=d=>d.projects.filter(wanted).flatMap(p=>p.files.filter(filter==='page'?()=>false:kind));
function shot(list,i,cls,label,later){const f=list[i],t=el('div','tile '+(cls||'')),m=media(f);later||load(m);t.append(m);if(f.v)t.append(el('span','badge','Video'));if(label)t.append(el('span','who',label));t.title=`${f.n}, ${f.t}`;t.onclick=()=>{shownFiles=list;look(i,t)};return t}
function wall(F){F.append(el('h1',null,DATA.drive?'On '+DATA.drive.name:'What I made'));
 const row=el('div','wallrow');D.forEach((d,n)=>{const col=el('section','fday'),later=n<D.length-10;col.append(el('h2',null,d.label),el('small',null,d.date));const list=filesOf(d);list.slice(0,9).forEach((f,i)=>col.append(shot(list,i,i?'':'big','',later)));row.append(col)});F.append(row);row.scrollLeft=row.scrollWidth;row.onscroll=()=>{for(const col of row.children){const x=col.offsetLeft-row.offsetLeft-row.scrollLeft;if(x>-500&&x<row.clientWidth+500)col.querySelectorAll('img').forEach(load)}}}
function tracks(F){const span=D.slice(-12),sum=n=>span.reduce((a,d)=>a+(d.projects.find(p=>p.name===n)?.total??0),0);
 const names=[...new Set(span.flatMap(d=>d.projects.filter(wanted).map(p=>p.name)))].sort((a,b)=>sum(b)-sum(a)).slice(0,14);
 const g=el('div','tracks'),head=el('div','trow ruler');head.append(el('b'));span.forEach(d=>head.append(el('span',null,d.date)));g.append(head);
 names.forEach(n=>{const r=el('div','trow');r.append(el('b',null,n));span.forEach(d=>{const cell=el('div','tcell'),p=d.projects.find(q=>q.name===n),list=p?p.files.filter(kind):[];
  if(list.length){const c=el('div','clip');list.slice(0,2).forEach(f=>{const m=media(f);load(m);c.append(m)});c.title=`${n}, ${d.date}, ${p.total} files`;c.onclick=()=>{origin=c;current=cards.find(k=>k.p===p);spread(current)};cell.append(c)}r.append(cell)});g.append(r)});F.append(g)}
function oneDay(F){const i=dayPick??D.length-1,d=D[i],made=d.projects.reduce((a,p)=>a+p.total,0);F.append(el('h1',null,d.label),el('p','daysub',`${d.date}. You made ${made.toLocaleString('en-US')} files in ${d.projects.length} projects.`));
 const mine=d.projects.filter(wanted),picks=[];for(let n=0;picks.length<10&&n<12;n++)for(const p of mine){const f=p.files.filter(kind)[n];if(f&&picks.length<10)picks.push([f,p.name])}
 const list=picks.map(x=>x[0]),g=el('div','hero');list.forEach((f,k)=>g.append(shot(list,k,k?'':'big',picks[k][1])));F.append(g);ticks.forEach((t,k)=>t.classList.toggle('on',k===i))}
const VIEWS={wall,tracks,day:oneDay};
