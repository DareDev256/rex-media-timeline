const $=s=>document.querySelector(s),el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
let DATA,D;const W=640,CW=300,CH=288,HEAD=104,calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
world=$('#world'),cards=[];let filter='all',query='',mode='canvas';
const WANT=new URLSearchParams(location.search).get('drive');const ro=()=>!!(DATA.showcase||DATA.remote);
async function driveBoot(){{const l=OPEN();if(!l.includes(WANT)){l.push(WANT);localStorage.openFolders=JSON.stringify(l.slice(-6))}}let token=await (await fetch('/token')).text(),r=await fetch('/drive.json');
 if(!r.ok||(await r.clone().json()).drive.path!==WANT){await fetch('/drive/start',{method:'POST',headers:{'X-Token':token},body:JSON.stringify({id:WANT})});r=null}
 for(let n=0;n<400;n++){if(!r)r=await fetch('/drive.json');if(r.ok){const d=await r.json();DATA=d;if(d.drive.state!=='reading'||d.drive.found>=60||n>6)break}r=null;await new Promise(s=>setTimeout(s,700))}
 if(!DATA){$('#wait').textContent='That folder cannot be shown.';tabs();return}
 DATA.token=token;D=DATA.days;
 if(!D.length){$('#wait').textContent=`Nothing to show in ${DATA.drive.name}: no pictures or clips (looked in ${DATA.drive.folders} folders with media; files under 30 KB are skipped).`;tabs();return}
 $('#wait').hidden=true;main();driveBar()}
const OPEN=()=>{try{return JSON.parse(localStorage.openFolders||'[]')}catch{return[]}};
function tabs(){const old=$('#tabs');old?.remove();const list=OPEN();if(!WANT&&!list.length)return;const bar=el('div','glass');bar.id='tabs';
 const mine=el('button',WANT?'':'on','My work');mine.onclick=()=>{if(shell)shell.postMessage('home');else location.href='/'};bar.append(mine);
 for(const path of list){const b=el('button',path===WANT?'on':'',(parts=>list.filter(q=>q.split('/').pop()===parts[parts.length-1]).length>1?parts.slice(-2).join('/'):parts[parts.length-1])(path.split('/').filter(Boolean))||path);b.title=path;b.onclick=()=>{location.href='/?drive='+encodeURIComponent(path)};
  const x=el('i',null,'×');x.onclick=e=>{e.stopPropagation();localStorage.openFolders=JSON.stringify(OPEN().filter(q=>q!==path));if(path===WANT)(shell?shell.postMessage('home'):location.href='/');else tabs()};b.append(x);bar.append(b)}
 const plus=el('button',null,'+');plus.title='Drives and folders';plus.onclick=()=>openDrives();bar.append(plus);document.body.append(bar)}
function driveBar(){const bar=el('div','glass');bar.id='driveBar';document.body.append(bar);let shown=DATA.drive.found;const label=d=>`${d.name}: ${d.found.toLocaleString()} clips and pictures in ${d.folders.toLocaleString()} folders`+(d.older?`, ${d.older} older days hidden`:'');
 const stop=el('button',null,'Stop'),more=el('button',null,'Show new'),home=el('button',null,'Back to my work'),txt=el('span');more.hidden=true;
 stop.onclick=async()=>{await fetch('/drive/stop',{method:'POST',headers:{'X-Token':DATA.token},body:'{"id":"x"}'});txt.textContent=txt.textContent.replace(/ \(reading.*/,'')+' (stopped)';stop.hidden=true};
 more.onclick=()=>location.reload();home.onclick=()=>{if(shell)shell.postMessage('home');else location.href='/'};
 bar.append(txt,stop,more);tabs();const paint=d=>{txt.textContent=label(d)+(d.state==='reading'?' (reading…)':d.state==='done'?'':' ('+d.state.replace('stopped: ','')+')');stop.hidden=d.state!=='reading';more.hidden=d.found<=shown+9};paint(DATA.drive);
 const t=setInterval(async()=>{if(document.visibilityState==='hidden')return;try{const r=await fetch('/drive/status');if(!r.ok)return;const d={...DATA.drive,...await r.json()};paint(d);if(d.state!=='reading')clearInterval(t)}catch{}},2500)}
async function boot(){if(WANT)return driveBoot();for(;;){const r=await fetch('data.json');if(r.ok){DATA=await r.json();break}await new Promise(s=>setTimeout(s,700))}D=DATA.days;if(DATA.showcase)$('#drives')?.remove();$('#wait').hidden=true;main()}
function media(f){const m=el('img');m.dataset.src='/t/'+f.i;m.decoding='async';m.draggable=false;m.onload=()=>m.classList.add('in');m.onerror=()=>m.replaceWith(el('div','nothumb',f.n));return m}
const load=m=>{if(!m.getAttribute('src'))m.src=m.dataset.src};
function main(){
document.body.classList.toggle('remote',!!DATA.remote);
D.forEach((day,i)=>{const col=el('div','day');col.style.left=i*W+'px';const h=el('h2',null,day.label);h.append(el('small',null,`${day.date}, ${day.projects.length} projects`+(i===D.length-1?`, as of ${DATA.built}`:'')));col.append(h);
 day.projects.forEach((p,k)=>{const c=el('div','card'),x=(k%2)*CW,y=HEAD+Math.floor(k/2)*CH;c.style.left=x+'px';c.style.top=y+'px';
  if(p.files.length){const deck=el('div','deck');p.files.slice(0,3).reverse().forEach(f=>{const l=el('div','leaf');l.append(media(f));deck.append(l)});if(p.files[0].v)deck.lastChild.append(el('span','badge','Video'));c.append(deck)}
  else if(p.pages.some(g=>g.thumb)){const deck=el('div','deck');p.pages.filter(g=>g.thumb).slice(0,3).reverse().forEach(g=>{const l=el('div','leaf');l.append(media({i:g.thumb,n:g.n}));deck.append(l)});deck.lastChild.append(el('span','badge','Page'));c.append(deck)}
  else{c.dataset.big=p.commits?p.commits+(p.commits===1?' commit':' commits'):p.pages.length+(p.pages.length===1?' page':' pages');const n=el('div','notes');p.log.slice(0,4).forEach(s=>n.append(el('p',null,s)));c.append(n)}
  c.append(el('h3',null,p.name),el('div','meta',[p.total&&`${p.total} files`,p.commits&&`${p.commits} commits`,p.pages.length&&`${p.pages.length} pages`].filter(Boolean).join(', ')));
  c.dataset.name=p.name;col.append(c);cards.push({c,p,day,i,x:i*W+x,y})});world.append(col)});
WW=D.length*W;document.body.classList.toggle('long',D.length>45);makeScrub();to.s=1;to.x=innerWidth-WW-20;to.y=90;try{const v=JSON.parse(localStorage['view.cam']||'null');if(v&&Number.isFinite(v.dx)&&Number.isFinite(v.y)&&Number.isFinite(v.s)){to.s=v.s;to.x=innerWidth-WW-20+v.dx;to.y=v.y}}catch{}clamp(to);jump();see();apply();const first=localStorage['set.start'];const start=first&&first!=='last'?first:localStorage.mode;const Q=new URLSearchParams(location.search);if(Q.get('lens')==='renders'||DATA.remote&&!Q.get('lens')&&!WANT){const k=Q.get('kind');rk=['img','vid','pdf','page'].includes(k)?k:'all';setMode('renders')}else if(start&&start!=='canvas')setMode(start);requestAnimationFrame(()=>arrive());ink();$('#film').classList.toggle('lit',!!DATA.showcase)}
let WW=0;const heightOf=i=>HEAD+Math.ceil(D[i].projects.length/2)*CH;
/* camera: one critically damped spring, always from the live value, so any input can take over mid-flight */
const cam={x:0,y:90,s:1},to={...cam},vel={x:0,y:0,s:0};let last=0,running=false;
const dayAt=()=>cam.x<=edge(cam.s)+8?D.length-1:Math.max(0,Math.min(D.length-1,Math.floor(((innerWidth/2-cam.x)/cam.s)/W)));
const edge=s=>Math.min(24,innerWidth-24-(WW-40)*s);
function clamp(t){const m=innerWidth/2;t.x=Math.min(24,Math.max(edge(t.s),t.x));const i=Math.max(0,Math.min(D.length-1,Math.floor(((m-t.x)/t.s)/W)));t.y=Math.min(90,Math.max(Math.min(90,innerHeight-190-heightOf(i)*t.s),t.y))}
function kick(){if(!running){running=true;last=performance.now();requestAnimationFrame(step)}}
function step(now){const dt=Math.min(.032,(now-last)/1000);last=now;const w=2*Math.PI/.38;let moving=false;
 for(const k of ['x','y','s']){if(calm){cam[k]=to[k];continue}const d=cam[k]-to[k];vel[k]+=(-w*w*d-2*w*vel[k])*dt;cam[k]+=vel[k]*dt;const eps=k==='s'?.0005:.3;if(Math.abs(d)>eps||Math.abs(vel[k])>eps*10)moving=true;else{cam[k]=to[k];vel[k]=0}}
 paint();if(moving)requestAnimationFrame(step);else running=false}
let cull=0;
function paint(){world.style.transform=`translate3d(${cam.x}px,${cam.y}px,0) scale(${cam.s})`;document.body.classList.toggle('far',cam.s<.5);
 const n=dayAt();ticks.forEach((t,i)=>t.classList.toggle('on',i===n));if(!cull)cull=setTimeout(()=>{cull=0;see()},90)}
function see(){const pad=400;for(const {c,x,y} of cards){const sx=x*cam.s+cam.x,sy=y*cam.s+cam.y,sz=300*cam.s,on=sx<innerWidth+pad&&sx+sz>-pad&&sy<innerHeight+pad&&sy+sz>-pad;c.classList.toggle('off',!on);if(on){const ms=c.querySelectorAll('img');(cam.s<.5?[...ms].slice(-1):ms).forEach(load)}}}
function jump(){Object.assign(cam,to);vel.x=vel.y=vel.s=0;paint()}
function fly(t){Object.assign(to,t);clamp(to);kick()}
function goDay(i,s=Math.max(to.s,.8)){fly({s,x:innerWidth/2-(i*W+300-12)*s,y:90})}
function zoomAt(px,py,s,instant){s=Math.max(.14,Math.min(1.8,s));const k=s/to.s;Object.assign(to,{x:px-(px-to.x)*k,y:py-(py-to.y)*k,s});clamp(to);instant?jump():kick()}
/* scrubber */
const bar=$('#scrub');let ticks=[];
function makeScrub(){const count=D.map(d=>d.projects.reduce((a,p)=>a+p.total+p.commits,0)),max=Math.max(1,...count);
ticks=D.map((d,i)=>{const t=el('div','tick'),many=D.length>16,[mon,num]=d.date.split(' '),name=el('span','tname',D.length>45?(i===D.length-1?'Today':num==='1'?mon:''):!many?(i>=D.length-2?d.label:d.date):i===D.length-1?'Today':i===0||num==='1'?mon:num),film=el('div','tfilm'),act=el('div','tact'),lane=el('i');
 d.projects.flatMap(p=>p.files).slice(0,many?1:3).forEach(f=>{const m=media(f);load(m);film.append(m)});
 lane.style.height=Math.max(2,15*Math.sqrt(count[i]/max))+'px';act.append(lane);
 if(d.projects.some(p=>p.pages.length))t.append(el('b','tmark'));
 t.title=d.date+', '+count[i]+' things made';t.append(name,film,act);bar.append(t);return t})}
let scrubbing=false;const scrub=e=>{const r=bar.getBoundingClientRect(),u=Math.max(0,Math.min(.999,(e.clientX-r.left)/r.width))*D.length;if(mode==='renders'){const n=Math.floor(u);ticks.forEach((t,i)=>t.classList.toggle('on',i===n));for(let k=n;k>=0;k--){const s=document.querySelector(`#feed [data-d="${k}"]`);if(s){s.scrollIntoView({block:'start'});break}}return}if(mode!=='canvas'){const n=Math.floor(u),days=document.querySelectorAll('#feed .fday');ticks.forEach((t,i)=>t.classList.toggle('on',i===n));if(mode==='day'){if(dayPick!==n){dayPick=n;feed()}}else days[mode==='wall'?n:D.length-1-n]?.scrollIntoView({block:'nearest',inline:'center'});return}fly({x:innerWidth/2-Math.max(300,Math.min(WW-340,u*W))*to.s,y:90})};
bar.onpointerdown=e=>{e.stopPropagation();if(!D)return;scrubbing=true;bar.setPointerCapture(e.pointerId);scrub(e)};bar.onpointermove=e=>scrubbing&&scrub(e);
bar.onpointerup=bar.onpointercancel=()=>{if(scrubbing){scrubbing=false;if(mode==='canvas')goDay(Math.max(0,Math.min(D.length-1,Math.floor(((innerWidth/2-to.x)/to.s)/W))),to.s)}};
/* drag, flick, pinch */
let drag=null;const open=()=>!D||mode!=='canvas'||!$('#sheet').hidden||!$('#look').hidden;
addEventListener('pointerdown',e=>{if(open()||e.target.closest('.glass'))return;jump.call(null,Object.assign(to,cam));drag={x:e.clientX,y:e.clientY,ox:cam.x,oy:cam.y,moved:0,h:[[e.timeStamp,e.clientX,e.clientY]],card:e.target.closest('.card')}});
addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.moved=Math.max(drag.moved,Math.hypot(dx,dy));if(drag.moved<8)return;to.x=drag.ox+dx;to.y=drag.oy+dy;jump();drag.h.push([e.timeStamp,e.clientX,e.clientY]);if(drag.h.length>5)drag.h.shift()});
addEventListener('pointerup',e=>{if(!drag)return;const d=drag;drag=null;if(d.moved<8){const hit=d.card&&cards.find(k=>k.c===d.card);if(hit)spread(hit);return}
 const [t0,x0,y0]=d.h[0],dt=Math.max(16,e.timeStamp-t0)/1000;if(e.timeStamp-d.h.at(-1)[0]<80){const vx=(e.clientX-x0)/dt,vy=(e.clientY-y0)/dt;vel.x=vx;vel.y=vy;fly({x:to.x+vx*.18,y:to.y+vy*.18})}else{clamp(to);kick()}});
addEventListener('wheel',e=>{if(open())return;e.preventDefault();if(e.ctrlKey||e.metaKey)zoomAt(e.clientX,e.clientY,to.s*Math.exp(-e.deltaY*.01),true);else{to.x-=e.deltaX;to.y-=e.deltaY;clamp(to);jump()}},{passive:false});
addEventListener('dblclick',e=>{if(!open()&&!e.target.closest('.card,.glass'))zoomAt(e.clientX,e.clientY,to.s<.7?1:.3)});
/* a stack spreads from where it sits, and folds back to the same place */
let current=null,shownFiles=[],at=0,origin=null;
const originRect=()=>(mode!=='canvas'&&origin?.isConnected?origin:current.c.querySelector('.deck')||current.c).getBoundingClientRect();
const flip=(n,from,reverse)=>{const r=n.getBoundingClientRect();if(!r.width||calm)return null;const k=[{transform:`translate(${from.left-r.left}px,${from.top-r.top}px) scale(${from.width/r.width},${from.height/r.height})`,transformOrigin:'0 0'},{transform:'none',transformOrigin:'0 0'}];return n.animate(reverse?k.reverse():k,{duration:reverse?260:420,easing:'cubic-bezier(.22,1,.36,1)',fill:'both'})};
const kind=f=>filter==='vid'?f.v:filter==='img'?!f.v:filter!=='page';
function pill(text,fn,cls){const b=el('button','pill'+(cls?' '+cls:''),text);b.onclick=e=>{e.stopPropagation();fn()};return b}
const openId=id=>fetch('/open',{method:'POST',headers:{'X-Token':DATA.token},body:JSON.stringify({id})});
function tile(f,i){const t=el('div','tile'),m=media(f);t.title=`${f.n}, ${f.t}`;load(m);t.append(m);if(f.v){t.append(el('span','badge','Video'));let v;t.onpointerenter=()=>{if(f.np&&!f.pv)return;v=el('video','in');v.src='/f/'+(f.pv||f.i);v.muted=v.loop=v.autoplay=true;t.insertBefore(v,t.lastChild)};t.onpointerleave=()=>{if(v){v.removeAttribute('src');v.load();v.remove();v=null}}}t.onclick=e=>{e.stopPropagation();look(i,t)};return t}
function spread(k){current=k;const {p,day,c}=k,info=DATA.info[p.name],sheet=$('#sheet'),panel=sheet.querySelector('.panel');panel.textContent='';panel.scrollTop=0;
 panel.append(el('h2',null,p.name),el('div','meta',`${day.label}, ${day.date}. ${p.total} files`+(p.total>p.files.length?`, newest ${p.files.length} shown`:'')));
 if(info.summary)panel.append(el('p','sum',info.summary));
 const acts=el('div','acts');if(!ro()){const r=pill('Resume in Claude',async()=>{r.textContent='Opening…';const ok=(await fetch('/resume',{method:'POST',headers:{'X-Token':DATA.token},body:JSON.stringify({id:info.dir})})).ok;r.textContent=ok?'Opened in Rex':'Rex did not answer';if(ok){fold();shell?.postMessage('min')}},'main');const x=pill('Open in Rex',async()=>{x.textContent='Opening…';const ok=(await fetch('/openin',{method:'POST',headers:{'X-Token':DATA.token},body:JSON.stringify({id:info.dir,how:'rex'})})).ok;x.textContent=ok?'Opened in Rex':'Rex did not answer';if(ok){fold();shell?.postMessage('min')}});
 acts.append(...(DATA.rex?(DATA.drive?[x]:[r,x]):[]),pill('Terminal',()=>fetch('/openin',{method:'POST',headers:{'X-Token':DATA.token},body:JSON.stringify({id:info.dir,how:'terminal'})})),pill('Open folder',()=>openId(info.dir)))}info.links.forEach(l=>{const b=pill(l.n+' →',()=>travel(l.n));b.title=l.why;acts.append(b)});panel.append(acts);
 if(p.pages.length){const row=el('div','pages');p.pages.forEach(g=>row.append(pageCard(g)));panel.append(row)}
 const ul=el('ul');p.log.forEach(s=>ul.append(el('li',null,s)));panel.append(ul);
 const grid=el('div','grid');shownFiles=p.files.filter(kind);if(!shownFiles.length)shownFiles=p.files;shownFiles.forEach((f,i)=>grid.append(tile(f,i)));
 panel.append(grid);sheet.hidden=false;const from=originRect();requestAnimationFrame(()=>{sheet.classList.add('shown');[...grid.children].slice(0,18).forEach(t=>flip(t,from))})}
function pageCard(g){const a=el('a','pagecard');a.href=`/p/${g.i}/page.html`;a.target='_blank';if(g.thumb){const m=media({i:g.thumb,n:g.n});load(m);a.append(m)}a.append(el('span',null,g.n));return a}
/* glide to a linked project: pull back, travel, push in, open */
function travel(name){const here=current.i,k=cards.filter(c=>c.p.name===name).sort((a,b)=>Math.abs(a.i-here)-Math.abs(b.i-here))[0];if(!k)return;if(mode!=='canvas'){current=k;spread(k);return}fold();k.c.classList.remove('off');
 const at=s=>({s,x:innerWidth/2-(k.x+144)*s,y:innerHeight/2-(k.y+138)*s});setTimeout(()=>fly(at(.45)),200);setTimeout(()=>fly(at(1)),650);setTimeout(()=>spread(k),1200)}
function fold(){const sheet=$('#sheet'),from=originRect();sheet.classList.remove('shown');[...sheet.querySelectorAll('.tile')].slice(0,24).forEach(t=>flip(t,from,true));setTimeout(()=>{if(!sheet.classList.contains('shown'))sheet.hidden=true},calm?0:270)}
$('#sheet').onclick=e=>{if(!e.target.closest('.tile,.pill,.pagecard,ul,h2,p'))fold()};
/* quick look */
let lookFrom=null;
function look(i,from){if(from)lookFrom=from;at=(i+shownFiles.length)%shownFiles.length;const f=shownFiles[at],box=$('#look'),fig=box.querySelector('figure'),first=box.hidden;fig.textContent='';const m=el(f.v?'video':f.k==='pdf'?'iframe':'img');m.src='/f/'+f.i;if(f.v){m.controls=m.autoplay=m.loop=m.muted=true}
 const cap=el('figcaption',null,`${f.n}, ${f.t}  (${at+1} of ${shownFiles.length}) `);if(!ro()){const c=pill('Copy path',()=>{fetch('/copy',{method:'POST',headers:{'X-Token':DATA.token},body:JSON.stringify({id:f.i})});c.textContent='Copied, paste it to your agent'});cap.append(c,pill('Show in Finder',()=>openId(f.i)));if(f.k==='pdf')cap.append(pill('Open',()=>fetch('/launch',{method:'POST',headers:{'X-Token':DATA.token},body:JSON.stringify({id:f.i})})))}fig.append(m,cap);box.hidden=false;
 const go=()=>{box.classList.add('shown');if(first&&lookFrom)flip(m,lookFrom.getBoundingClientRect())};f.v?(m.onloadeddata=go):f.k==='pdf'?go():(m.complete?go():m.onload=go)}
function shut(){const box=$('#look'),m=box.querySelector('img,video');box.classList.remove('shown');if(m&&lookFrom?.isConnected)flip(m,lookFrom.getBoundingClientRect(),true);setTimeout(()=>{box.hidden=true;box.querySelector('figure').textContent=''},calm?0:260)}
$('#look').onclick=e=>{if(!e.target.closest('img,video,iframe,.pill'))shut()};
/* compact scroll view: native scrolling, newest first */
function feed(){if(!D)return;const F=$('#feed');F.textContent='';F.className='v-'+mode;if(VIEWS[mode])return VIEWS[mode](F);[...D].reverse().forEach((day,r)=>{const s=el('section','fday');s.append(el('h2',null,`${day.label}, ${day.date}`));
 day.projects.forEach(p=>{if(!p.name.toLowerCase().includes(query))return;if(filter==='page'){if(!p.pages.length)return;const row=el('div','pages');p.pages.forEach(g=>row.append(pageCard(g)));s.append(el('h3',null,p.name),row);return}if(!p.files.length)return;const files=p.files.filter(kind);if(!files.length)return;const k=cards.find(c=>c.p===p);const h=el('h3',null,p.name);h.append(el('span','meta',` ${p.total} files`));h.onclick=()=>{origin=h;current=k;spread(k)};
  const g=el('div','mini');files.slice(0,24).forEach((f,i)=>{const t=el('div','tile'),m=media(f);m.loading='lazy';m.src=m.dataset.src;t.append(m);if(f.v)t.append(el('span','badge','Video'));t.title=f.n;t.onclick=()=>{shownFiles=files;look(i,t)};g.append(t)});s.append(h,g)});F.append(s)})}
function ink(){const b=$('#mode .on');if(b)$('#ink').style.transform=`translateX(${b.offsetLeft}px)`}
function setMode(m){mode=m;document.body.classList.toggle('lens',m==='renders');[...$('#mode').querySelectorAll('button')].forEach(x=>x.classList.toggle('on',x.dataset.m===m));ink();$('#feed').hidden=m==='canvas';world.hidden=m!=='canvas';localStorage.mode=m;if(!D)return;if(m!=='canvas')feed();else{paint();see()}}
$('#mode').onclick=e=>{const b=e.target.closest('button');if(b)setMode(b.dataset.m)};
function goToday(){if(!D)return;if(mode!=='canvas'){dayPick=null;feed();$('#feed').scrollTo({top:0,behavior:'smooth'})}else goDay(D.length-1,1)}
$('#today').onclick=goToday;
/* filter, find, keys */
function apply(){const used=D.map(()=>0);for(const k of cards){const p=k.p,has=filter==='all'||(filter==='page'?p.pages.length:p.files.some(kind)),out=!has||!p.name.toLowerCase().includes(query);k.c.classList.toggle('dim',!!out);if(out)continue;const n=used[k.i]++,x=(n%2)*CW,y=HEAD+Math.floor(n/2)*CH;k.c.style.left=x+'px';k.c.style.top=y+'px';k.x=k.i*W+x;k.y=y}if(mode!=='canvas')feed();else{clamp(to);jump();see()}}
$('#seg').onclick=e=>{const b=e.target.closest('button');if(!b)return;filter=b.dataset.f;[...$('#seg').children].forEach(x=>x.classList.toggle('on',x===b));apply()};
$('#q').oninput=e=>{query=e.target.value.toLowerCase();apply()};
$('#q').onkeydown=e=>{if(e.key==='Enter'){const k=[...cards].reverse().find(k=>!k.c.classList.contains('dim'));if(k)fly({s:1,x:innerWidth/2-(k.x+144),y:innerHeight/2-(k.y+138)})}if(e.key==='Escape'){e.target.value='';query='';apply();e.target.blur()}e.stopPropagation()};
addEventListener('keydown',e=>{if(!D||e.metaKey||e.ctrlKey)return;
 if(!$('#look').hidden){if(e.key==='ArrowRight')look(at+1);if(e.key==='ArrowLeft')look(at-1);if(e.key==='Escape'||e.key===' '){e.preventDefault();shut()}return}
 if(!$('#sheet').hidden){if(e.key==='Escape')fold();return}
 if(e.key==='/'){e.preventDefault();$('#q').focus()}else if(e.key==='t')goToday();else if(e.key==='r')setMode(mode==='renders'?'canvas':'renders');else if(mode!=='canvas')return;else if(e.key==='ArrowLeft')goDay(Math.max(0,dayAt()-1),to.s);else if(e.key==='ArrowRight')goDay(Math.min(D.length-1,dayAt()+1),to.s);else if(e.key==='1')fly({s:.2,x:innerWidth/2-(WW-W*3)*.2,y:90});else if(e.key==='2')goDay(dayAt(),1)});
addEventListener('resize',()=>{if(D){clamp(to);jump()}});
// A saved scan shows at once; when a newer one exists, take it, but never while something is open on top.
window.fresh=async()=>{if(!DATA||!$('#sheet').hidden||!$('#look').hidden)return;try{const r=await fetch('data.json');if(r.ok&&(await r.json()).built!==DATA.built)location.reload()}catch{}};
addEventListener('focus',()=>fresh());setTimeout(()=>fresh(),45000);
// WebKit reports a trackpad pinch as gesture events, not as ctrl+wheel.
let pinch=1;addEventListener('gesturestart',e=>{e.preventDefault();pinch=to.s});addEventListener('gesturechange',e=>{e.preventDefault();if(!open())zoomAt(e.clientX,e.clientY,pinch*e.scale,true)});
// The entrance, replayed every time the window is shown: the camera settles in and the cards land one after another.
// Tucked away with the cards already hidden, so the next opening cannot flash the finished page first.
const saveView=()=>{if(DATA&&!DATA.showcase&&typeof WW==='number'&&mode==='canvas')try{localStorage['view.cam']=JSON.stringify({dx:to.x-(innerWidth-WW-20),y:to.y,s:to.s})}catch{}};setInterval(saveView,2000);addEventListener('pagehide',saveView);
window.leave=()=>{saveView();if(!calm&&mode==='canvas')document.body.classList.add('away')};
window.arrive=()=>{document.body.classList.remove('away');if(!D||calm||mode!=='canvas'||!$('#sheet').hidden||!$('#look').hidden)return;
 const x=to.x,y=to.y,s=to.s,k=.78;Object.assign(cam,{s:s*k,x:innerWidth/2-(innerWidth/2-x)*k,y:y+70});vel.x=vel.y=vel.s=0;see();paint();kick();
 const seen=cards.filter(c=>!c.c.classList.contains('off')).map(c=>[c,c.c.getBoundingClientRect()]).filter(([,r])=>r.right>0&&r.left<innerWidth&&r.top<innerHeight).sort((a,b)=>(a[1].left+a[1].top*1.4)-(b[1].left+b[1].top*1.4));
 const ease='cubic-bezier(.2,1.15,.3,1)';
 seen.forEach(([c],i)=>c.c.animate([{opacity:0,transform:'translateY(90px) scale(.82) rotate(2deg)'},{opacity:1,transform:'none'}],{duration:560,delay:60+i*38,easing:ease,fill:'backwards'}));
 $('#top').animate([{transform:'translate(-50%,-80px)'},{transform:'translate(-50%,0)'}],{duration:520,delay:120,easing:ease,fill:'backwards'});
 ticks.forEach((t,i)=>t.animate([{opacity:0,transform:'translateY(40px)'},{opacity:getComputedStyle(t).opacity,transform:'none'}],{duration:380,delay:100+i*14,easing:ease,fill:'backwards'}))};
const keys=show=>{$('#keys').hidden=!show};
$('#help').onclick=()=>keys($('#keys').hidden);$('#keys').onclick=e=>{if(e.target.id==='keys')keys(false)};
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;if(e.key==='?')keys($('#keys').hidden);else if(e.key==='Escape')keys(false)});
$('#film').onclick=()=>window.webkit?.messageHandlers?.win.postMessage('film');
// Settings. The orb, renders and greeting live in the Mac app; the rest in this page.
const mac=()=>window.webkit?.messageHandlers?.win;let macPrefs=null;
const mine=(k,d)=>localStorage['set.'+k]??d;
const ROWS=[['Orb in Rex','orb',[['always','Always'],['hover','On hover'],['off','Off']],1],
 ['New renders','renders',[['hover','On hover'],['popup','Pop up'],['off','Off']],1],
 ['Pop-up stays','stay',[['4','4 s'],['7','7 s'],['15','15 s']],1],
 ['Open on first Rex visit each day','greet',[['on','On'],['off','Off']],1],
 ['Opens in','start',[['last','Last used'],['canvas','Canvas'],['wall','Wall'],['day','Day'],['renders','Renders']]]];
function drawSettings(){const box=$('#settings .card2');box.textContent='';box.append(el('h3',null,'Settings'));
 for(const [name,key,choices,native] of ROWS){if(native&&!macPrefs)continue;const row=el('div','srow'),seg=el('div','sseg'),cur=native?macPrefs[key]:mine(key,choices[0][0]);
  for(const [v,say] of choices){const b=el('button',v===cur?'on':'',say);b.onclick=()=>{if(native)mac().postMessage(`set:${key}:${v}`);else{localStorage['set.'+key]=v;drawSettings()}};seg.append(b)}
  row.append(el('span',null,name),seg);box.append(row)}
 if(!DATA.showcase){const row=el('div','srow'),seg=el('div','sseg');for(const n of [30,90]){const b=el('button',D.length===n?'on':'',n+' days');b.onclick=async()=>{if(D.length===n)return;b.textContent='Reading…';await fetch('/days',{method:'POST',headers:{'X-Token':DATA.token},body:JSON.stringify({id:String(n)})});
   for(let i=0;i<120;i++){try{const r=await fetch('data.json');if(r.ok&&(await r.json()).days.length===n)return location.reload()}catch{}await new Promise(s=>setTimeout(s,1500))}b.textContent='Still reading, reopen soon'};seg.append(b)}
  row.append(el('span',null,'History'),seg);box.append(row)}}
window.prefs=p=>{macPrefs=p;if(!$('#settings').hidden)drawSettings()};
window.openSettings=()=>{$('#keys').hidden=true;$('#settings').hidden=false;drawSettings();mac()?.postMessage('prefs')};
window.openDrives=async()=>{$('#keys').hidden=true;$('#settings').hidden=false;const box=$('#settings .card2');box.textContent='';box.append(el('h3',null,'Drives and folders'),el('p','sum','Read only. Nothing is written to a drive, and nothing is read until you pick one.'));
 let vols=[];try{vols=await (await fetch('/volumes.json')).json()}catch{}
 const gb=n=>n>=1e12?(n/1e12).toFixed(1)+' TB':Math.round(n/1e9)+' GB';
 for(const v of vols){const row=el('div','srow'),b=el('button',null,'Open');b.onclick=()=>{location.href='/?drive='+encodeURIComponent(v.path)};row.append(el('span',null,v.name+', '+gb(v.free)+' free'),b);box.append(row)}
 if(!vols.length)box.append(el('p','sum','No external drive is plugged in.'));
 const more=el('div','srow'),pick=el('button',null,'Choose a folder…');pick.onclick=()=>mac()?mac().postMessage('pick'):0;if(mac())more.append(el('span',null,'Any folder on this Mac'),pick),box.append(more);
 if(WANT){const row=el('div','srow'),b=el('button',null,'Back to my work');b.onclick=()=>{location.href='/'};row.append(el('span',null,'Showing '+DATA.drive.name),b);box.append(row)}};
$('#drives').onclick=()=>openDrives();
$('#gear').onclick=()=>$('#settings').hidden?openSettings():($('#settings').hidden=true);
$('#settings').onclick=e=>{if(e.target.id==='settings')$('#settings').hidden=true};
addEventListener('keydown',e=>{if(e.key==='Escape')$('#settings').hidden=true});
// Inside the Mac window: minimise, close, and drag by the top bar. A browser tab has its own.
const shell=window.webkit?.messageHandlers?.win;
if(shell){const box=el('div','glass');box.id='winbar';for(const [mark,say,tip] of [['\u2013','min','Minimise (\u2318M)'],['\u00d7','close','Tuck away (\u2318W)']]){const b=el('button',null,mark);b.title=tip;b.onclick=()=>shell.postMessage(say);box.append(b)}document.body.append(box);
 $('#top').addEventListener('pointerdown',e=>{if(!e.target.closest('button,input,select,textarea,a,label'))shell.postMessage('drag')})}
boot();
