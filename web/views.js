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

// Renders: the finished work worth a look, one flat grid per day, newest first. The scan decides what is finished (collect.worth).
let HERE=new URLSearchParams(location.search).get('session');let rk='all',rs=null,rsAsked=new URLSearchParams(location.search).get('session'),rkJump=new URLSearchParams(location.search).get('day');
const RK=[['all','All'],['img','Images'],['vid','Videos'],['pdf','PDFs'],['page','Pages']];
function rtile(list,i,d){const r=list[i],t=el('div','tile');t.title=r.n?`${r.n}, ${r.t}`:r.t;
 if(r.k==='page'){const a=el('a','pagecard rpage');a.href=`/p/${r.i}/page.html`;a.target='_blank';if(r.thumb){const m=media({i:r.thumb,n:r.n});load(m);a.append(m)}a.append(el('span',null,r.n||'Page'));t.append(a)}
 else{const m=media(r);load(m);t.append(m);t.onclick=()=>{shownFiles=list.filter(x=>x.k!=='page');look(shownFiles.indexOf(r),t)}}
 if(r.k==='vid')t.append(el('span','badge','Video'));if(r.k==='pdf')t.append(el('span','badge','PDF'));
 if(r.p&&!DATA.showcase){const c=el('span','who',r.p+(r.x?` +${r.x}`:''));c.onclick=e=>{e.stopPropagation();const k=cards.find(k=>k.i===d&&k.p.name===r.p);if(k){origin=t;current=k;spread(k)}};t.append(c)}
 return t}
function renders(F){
 if(D.every(d=>!('renders' in d))){F.append(el('h1',null,'Worth seeing'),el('p','daysub','Reading your projects…'));setTimeout(async()=>{try{const r=await fetch('data.json');if(r.ok&&(await r.json()).days.some(d=>'renders' in d))location.reload()}catch{}if(mode==='renders')setTimeout(()=>feed(),3000)},2500);return}
 const SS=DATA.sessions||[];if(rsAsked){const at=SS.findIndex(s=>s.id===rsAsked);rs=at>=0?at:null;rsAsked=null}
 const mineR=r=>rs===null||(r.s||[]).includes(rs);
 const days=D.map((d,i)=>[d,i]).filter(([d])=>(d.renders||[]).some(mineR)).reverse(),count=k=>days.reduce((a,[d])=>a+d.renders.filter(r=>mineR(r)&&(k==='all'||r.k===k)).length,0);
 F.append(el('h1',null,'Worth seeing'));const chips=el('div','rchips');
 RK.forEach(([k,say])=>{if(k!=='all'&&!count(k)&&rk!==k)return;const b=el('button',k===rk?'on':'',`${say} ${count(k)}`);b.onclick=()=>{rk=k;feed()};chips.append(b)});F.append(chips);
 if(SS.length){const row=el('div','rchips rsess');const b0=el('button',rs===null?'on':'','Everything');b0.onclick=()=>{rs=null;feed()};row.append(b0);const here=SS.findIndex(s=>s.id===HERE);SS.forEach((s,n)=>{if(n>=7&&n!==rs&&n!==here)return;const b=el('button',n===rs?'on':'',(n===here?'This session: ':'')+s.t+' · '+s.n);b.title=s.t;b.onclick=()=>{rs=n;feed()};row.append(b)});F.append(row)}
 if(!days.length){F.append(el('p','daysub',rs===null?'Nothing finished in this window.':'Nothing from this session yet. Pick Everything to see the day.'));return}
 let hid={},shown=0;
 days.forEach(([d,i],n)=>{const list=d.renders.filter(r=>mineR(r)&&(rk==='all'||r.k===rk)&&(!query||(r.p||'').toLowerCase().includes(query)));
  Object.entries(d.hid||{}).forEach(([k,v])=>hid[k]=(hid[k]||0)+v);if(!list.length)return;shown+=list.length;
  const sec=el('section','rday');sec.dataset.d=i;sec.append(el('h2',null,`${d.label}, ${d.date}`),el('small',null,`${list.length} ${list.length===1?'thing':'things'}`));
  const g=el('div','rgrid');list.forEach((r,k)=>g.append(rtile(list,k,i)));sec.append(g);F.append(sec)});
 const left=Object.entries(hid).filter(([,v])=>v).sort((a,b)=>b[1]-a[1]);
 if(left.length)F.append(el('p','rhid',`Left out: ${left.map(([k,v])=>`${v.toLocaleString('en-US')} ${k}`).join(', ')}.`));
 if(rkJump){const hit=D.findIndex(d=>d.date.toLowerCase()===rkJump.toLowerCase());rkJump=null;if(hit>=0)requestAnimationFrame(()=>F.querySelector(`[data-d="${hit}"]`)?.scrollIntoView())}}
VIEWS.renders=renders;
