/* ---------- Pickleball Hub core ----------
 The rally story (scroll-scrubbed image frames on one canvas, with a drawn fallback), tour pins and scoreboard counters,
 the events board, the demo join sheet, the contact form, header and menus, sound and motion switches.
 Nothing here sends anything: no fetch except the page's own image frames, no form posts, no storage beyond this browser. */
window.PH=(()=>{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v));
const ease={o:t=>1-Math.pow(1-t,3),io:t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2};
const root=document.documentElement,H=location.hash,HARNESS=/harness/.test(H),TEST=/selftest/.test(H)||HARNESS;
const TOUCH=matchMedia('(pointer:coarse)').matches;
const Q=window.PH_Q||{tier:'high',step:1,dpr:2,blend:true,why:''};Q.log=Q.log||[];
const DATA=JSON.parse($('#ph-data').textContent),C=DATA.content;
const store={get(k,d){try{const v=localStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const toastEl=$('#toast');let toastT=0;
function toast(msg){toastEl.textContent=msg;toastEl.classList.add('on');clearTimeout(toastT);toastT=setTimeout(()=>toastEl.classList.remove('on'),2800)}

/* ---------- story layout: render index k 0-239 (0-159 the rally, 160-239 the court tour), lengths in vh ---------- */
const SEGS=[{k0:0,k1:10,len:80},{k0:10,k1:46,len:170},{k0:46,k1:66,len:130},{k0:66,k1:90,len:140},{k0:90,k1:120,len:150},{k0:120,k1:159,len:170},{k0:160,k1:239,len:340}];
{let a=0;SEGS.forEach(s=>{s.a=a;s.b=a+s.len;a=s.b})}
const TOTAL=SEGS[SEGS.length-1].b,N=240;
function mapStory(x){x=clamp(x,0,TOTAL);let i=0;while(i<SEGS.length-1&&x>=SEGS[i].b)i++;const s=SEGS[i],u=clamp((x-s.a)/s.len);
 // the hero holds its first frame for a moment so the headline can be read before the serve
 const uu=i===0?clamp((u-.35)/.65):u;return {i,u,k:s.k0+uu*(s.k1-s.k0)}}
const kAnim=a=>a*.8;  // render index of an animation frame (rally only)
const HITS=[12,82,124,152].map(kAnim),BOUNCES=[58,112,140,185].map(kAnim);

/* ---------- frames: the desktop set (16:9) or the phone set (9:16), loaded coarse to fine around where you are ---------- */
const isPhone=()=>innerWidth<760&&innerHeight>innerWidth;
const BMP=!!(window.createImageBitmap&&window.fetch&&location.protocol!=='file:');
/* Frame index space. PC and phone alike: the rally has an in-between frame for every step
   (k 0, 0.5, 1 ... 159 is index 0-318), then the tour (k 160-239 is index 319-398). Files hold two frames
   stacked (s000 = index 0 and 1), so each set is 200 files. */
const PSET={n:399,per:2,fh:768,ix:k=>k<=159?k*2:318+(k-159),url:j=>`assets/p/s${String(j).padStart(3,'0')}.webp`,edge:318};
const DSET={n:399,per:2,fh:630,ix:PSET.ix,url:j=>`assets/d/s${String(j).padStart(3,'0')}.webp`,edge:318};
const WC=(()=>{try{const c=document.createElement('canvas');c.width=c.height=2;return c.getContext('2d')}catch(e){return null}})();
const F={set:isPhone()?'p':'d',fb:[],blob:[],st:new Uint8Array(400),queue:[],busy:0,MAX:4,oks:0,fails:0,absent:false,intro:[],subs:new Set(),requested:0,center:0,lastC:0,
 get S(){return this.set==='p'?PSET:DSET},
 get files(){return Math.ceil(this.S.n/this.S.per)},
 ix(k){return this.S.ix(k)},
 // keep a decoded window around where you are (all 399 decoded would be over 500 MB on a phone, 1 GB on PC):
 // phone 49 files, about 130 MB; PC 65 files, about 370 MB. The rest wait as small compressed files.
 get win(){return BMP?(Q.win||(this.set==='p'?(Q.tier==='low'?14:24):(Q.tier==='low'?20:32))):0},
 decode(u){if(BMP)return fetch(u).then(r=>{if(!r.ok)throw new Error(r.status);return r.blob()}).then(b=>createImageBitmap(b));
  return new Promise((res,rej)=>{const im=new Image();im.decoding='async';im.onload=()=>res(im);im.onerror=rej;im.src=u})},
 getBlob(j){if(this.blob[j])return Promise.resolve(this.blob[j]);return fetch(this.S.url(j)).then(r=>{if(!r.ok)throw new Error(r.status);return r.blob()}).then(b=>(this.blob[j]=b))},
 // draw once into a tiny canvas so the browser decodes the picture now, not in the middle of a swipe
 warm(b){try{if(WC)WC.drawImage(b,0,0,2,2)}catch(e){}return b},
 inWin(j){const w=this.win;return !w||Math.abs(j-this.center)<=w},
 stp(){return 1},  // every frame, on every tier (skipping frames is what made it look choppy)
 order(j0){const n=this.files,st=this.stp(),want=[],seen=new Set();const add=j=>{j=clamp(Math.round(j),0,n-1);if(j%st&&j!==this.S.edge&&j!==n-1)j-=j%st;if(!seen.has(j)){seen.add(j);want.push(j)}};
  for(let g=32;g>=st;g/=2){const near=[],far=[];for(let j=0;j<n;j+=g)(Math.abs(j-j0)<g*3?near:far).push(j);near.concat(far.sort((a,b)=>Math.abs(a-j0)-Math.abs(b-j0))).forEach(add)}
  add(this.S.edge);add(n-1);return want},
 // st per file: 0 nothing, 1 loading, 2 decoded, 3 failed, 4 compressed file only (phone, outside the window)
 evict(){const w=this.win;if(!w)return;for(let j=0;j<this.files;j++)if(this.st[j]===2&&Math.abs(j-this.center)>w+6){const b=this.fb[j];this.fb[j]=null;this.st[j]=4;if(b&&b.close)b.close()}},
 prioritize(k){if(this.absent)return;const j0=Math.floor(this.ix(k)/this.S.per);this.center=j0;this.evict();
  if(!this.win){this.queue=this.order(j0).filter(j=>this.st[j]===0);return this.pump()}
  const dir=Math.sign(j0-this.lastC)||1;this.lastC=j0;const near=[],w=this.win;
  // ahead in the direction you're moving first, then behind
  for(let d=0;d<=w;d++){const a=j0+d*dir;if(a>=0&&a<this.files)near.push(a)}
  for(let d=1;d<=w;d++){const b=j0-d*dir;if(b>=0&&b<this.files)near.push(b)}
  this.queue=near.filter(j=>this.st[j]===0||this.st[j]===4).concat(this.order(j0).filter(j=>this.st[j]===0&&!this.inWin(j)));this.pump()},
 follow(k){if(this.win&&Math.abs(Math.floor(this.ix(k)/this.S.per)-this.center)>=2)this.prioritize(k)},
 pump(){while(this.busy<this.MAX&&this.queue.length&&!this.absent){const j=this.queue.shift();const s0=this.st[j];if(s0===1||s0===2||s0===3)continue;
   const full=this.inWin(j);if(!full&&s0===4)continue;this.st[j]=1;this.busy++;this.requested++;
   const job=this.win?this.getBlob(j).then(b=>full?createImageBitmap(b):null):this.decode(this.S.url(j));
   job.then(b=>{this.oks++;if(!b){this.st[j]=4;return}
     if(!this.inWin(j)){this.st[j]=4;if(b.close)b.close();return}
     this.fb[j]=this.warm(b);this.st[j]=2;this.subs.forEach(f=>f(j*this.S.per))},()=>{this.st[j]=3;this.fails++;
   if(!this.oks&&this.fails>=6){if(this.set==='p'){Q.log.push('phone frames missing: using the desktop frames');this.reset('d');this.queue=this.order(Math.floor(this.ix(cur.k)));return}
    this.absent=true;this.queue.length=0;Q.log.push('frames not found: drawing the court instead')}}).finally(()=>{this.busy--;this.pump()})}},
 reset(set){this.fb.forEach(b=>b&&b.close&&b.close());this.set=set;this.fb=[];this.blob=[];this.st.fill(0);this.oks=this.fails=0;this.center=this.lastC=0},
 has(i){const S=this.S;return i>=0&&i<S.n&&!!this.fb[Math.floor(i/S.per)]},
 // one frame: the decoded file and where the frame sits in it
 frame(i){const S=this.S,b=this.fb[Math.floor(i/S.per)];if(!b)return null;if(S.per===1)return {im:b,sy:0,w:b.width,h:b.height};
  const h=S.fh||b.height/S.per;return {im:b,sy:(i%S.per)*h,w:b.width,h}},
 near(x){const n=this.S.n,f=clamp(Math.floor(x),0,n-1);if(this.has(f))return f;for(let d=1;d<n;d++){if(this.has(f-d))return f-d;if(this.has(f+d))return f+d}return -1},
 next(f){for(let d=1;d<=2*this.stp();d++)if(this.has(f+d))return f+d;return -1},
 loadIntro(){return Promise.all(Array.from({length:12},(_,i)=>this.decode(`assets/${this.set}/i${String(i).padStart(2,'0')}.webp`).then(b=>this.intro[i]=this.warm(b),()=>null)))}
};

/* ---------- drawing ---------- */
const cv=$('#court'),cx=cv.getContext('2d',{alpha:false});
const meta=()=>F.set==='p'?DATA.meta_p:DATA.meta_d;
let VW=0,VH=0,DPR=1;
function fit(iw,ih){const s=Math.max(VW/iw,VH/ih),w=iw*s,h=ih*s;return {x:(VW-w)/2,y:(VH-h)/2,w,h}}
function size(){const r=cv.getBoundingClientRect();VW=r.width||innerWidth;VH=r.height||innerHeight;DPR=Math.min(devicePixelRatio||1,Q.dpr||2,Math.max(1,(F.set==='p'?900:760)/(VH||1)));if(F.set==='p')DPR=Math.min(DPR,1.25);
 const W=Math.round(VW*DPR),Hh=Math.round(VH*DPR);if(cv.width!==W||cv.height!==Hh){cv.width=W;cv.height=Hh}cur.drawn=-1}
function lerpMeta(arr,k){const f=Math.floor(k),c=Math.min(arr.length-1,f+1),t=k-f,a=arr[clamp(f,0,arr.length-1)],b=arr[c];return a.map((v,i)=>v+(b[i]-v)*t)}
function greybox(k){
 const m=meta(),g=fit(m.w,m.h);
 const bg=cx.createLinearGradient(0,0,0,VH);bg.addColorStop(0,'#141c27');bg.addColorStop(.55,'#0b0f14');bg.addColorStop(1,'#10241d');cx.fillStyle=bg;cx.fillRect(0,0,VW,VH);
 // a court seen from behind the baseline, rising to a plan view during the tour
 const tour=clamp((k-160)/30),hz=g.y+g.h*(.42-.22*tour),cxm=g.x+g.w*.5,nb=g.w*(.12+.2*tour),fb=g.w*(.9-.3*tour),bot=g.y+g.h*(1.02-.05*tour);
 cx.fillStyle='#1d5e4a';cx.beginPath();cx.moveTo(cxm-nb*1.6,hz);cx.lineTo(cxm+nb*1.6,hz);cx.lineTo(cxm+fb*1.25,bot);cx.lineTo(cxm-fb*1.25,bot);cx.fill();
 cx.fillStyle='#1f4f9a';cx.beginPath();cx.moveTo(cxm-nb,hz);cx.lineTo(cxm+nb,hz);cx.lineTo(cxm+fb,bot);cx.lineTo(cxm-fb,bot);cx.fill();
 cx.strokeStyle='rgba(242,241,234,.85)';cx.lineWidth=Math.max(1.5,g.w*.003);cx.stroke();
 const ny=hz+(bot-hz)*.33,nw=nb+(fb-nb)*.33;cx.beginPath();cx.moveTo(cxm-nw*1.1,ny);cx.lineTo(cxm+nw*1.1,ny);cx.lineWidth=Math.max(2,g.w*.005);cx.stroke();
 cx.beginPath();cx.moveTo(cxm,hz);cx.lineTo(cxm,bot);cx.lineWidth=Math.max(1,g.w*.002);cx.stroke();
 // floodlight glow
 const gl=cx.createRadialGradient(cxm,g.y,0,cxm,g.y,g.h*.8);gl.addColorStop(0,'rgba(255,255,240,.18)');gl.addColorStop(1,'rgba(255,255,240,0)');cx.fillStyle=gl;cx.fillRect(0,0,VW,VH);
 if(k<=159){const [bx,by,d]=lerpMeta(m.ball,k),r=Math.max(3,g.h*.045/Math.max(.4,d));
  cx.fillStyle='#dcf23c';cx.beginPath();cx.arc(g.x+bx*g.w,g.y+by*g.h,r,0,7);cx.fill();
  cx.fillStyle='rgba(11,15,20,.55)';for(let i=0;i<5;i++){cx.beginPath();cx.arc(g.x+bx*g.w+Math.cos(i*1.3)*r*.5,g.y+by*g.h+Math.sin(i*1.3)*r*.5,r*.13,0,7);cx.fill()}}
}
function drawImg(im,al){const g=fit(im.width,im.height);cx.globalAlpha=al;cx.drawImage(im,g.x,g.y,g.w,g.h);cx.globalAlpha=1}
function drawFrame(fr,al){const g=fit(fr.w,fr.h);cx.globalAlpha=al;cx.drawImage(fr.im,0,fr.sy,fr.w,fr.h,g.x,g.y,g.w,g.h);cx.globalAlpha=1}
const cur={k:0,drawn:-1,intro:-1};
function draw(force){
 const k=cur.k;if(!force&&Math.abs(k-cur.drawn)<.005&&cur.intro<0)return;
 cx.setTransform(DPR,0,0,DPR,0,0);
 if(cur.intro>=0&&F.intro[cur.intro]){drawImg(F.intro[cur.intro],1);cur.drawn=-1;return}
 const x=F.ix(k),f=F.near(x);
 if(f<0){greybox(k);cur.drawn=k;return}
 drawFrame(F.frame(f),1);
 // fade toward the next frame by how far you are between the two, never across the cut from the rally to the tour
 if((Q.blend||Q.tier!=='low')&&f<=x){const n=F.next(f),E=F.S.edge;if(n>0&&!(f<=E&&n>E)){const t=clamp((x-f)/(n-f));if(t>.02)drawFrame(F.frame(n),t)}}
 cur.drawn=k;
}
F.subs.add(i=>{if(Math.abs(i-F.ix(cur.k))<8||cur.drawn<0)draw(true)});

/* ---------- motion mode: the sticky stage and everything scrubbed by it ---------- */
const story=$('#story'),shots=$$('.shot',story),pinsEl=$('#pins'),board=$('#board');
const motion=root.classList.contains('js')&&!root.classList.contains('rm');
board.innerHTML=C.stats.map(s=>`<div><b data-n="${s.n}" data-s="${esc(s.suffix)}">${s.n.toLocaleString(C.locale)}${esc(s.suffix)}</b><span>${esc(s.label)}</span></div>`).join('');
const PINS=[['courts','8 premium indoor courts'],['lounge','Community lounge'],['event','Event space'],['shop','Pro shop'],['parking','Ample parking']];
pinsEl.innerHTML=PINS.map(([id,l])=>`<div class="pin" data-p="${id}"><i></i><span>${esc(l)}</span></div>`).join('');
const pinEls=$$('.pin',pinsEl),boardB=$$('b',board);
const SC=TOUCH?.9:1;  // phones: a slightly shorter story
const stageEl=$('.stage',story);let storyTop=0,vhPx=innerHeight,lastW=innerWidth;
// the stage is 100lvh, which stays put while a phone's address bar slides in and out; measure that, not innerHeight
/* Headlines: two columns must fit the screen. Shrink the gap first (down to 5vw), then the type. */
function fitHl(){document.querySelectorAll('.hl').forEach(h=>{h.style.removeProperty('--k');h.style.removeProperty('column-gap');
 const cs=getComputedStyle(h);if(cs.flexDirection!=='row'||h.children.length<2)return;
 const avail=h.clientWidth;if(!avail)return;let w=0;for(const c of h.children)w+=c.getBoundingClientRect().width;
 const gap=parseFloat(cs.columnGap)||0;if(w+gap<=avail)return;
 const g=Math.max(innerWidth*.05,avail-w);h.style.columnGap=Math.min(gap,g)+'px';
 if(w+Math.min(gap,g)>avail)h.style.setProperty('--k',Math.max(.5,((avail-innerWidth*.05)/w)*.98).toFixed(3))})}
function layout(){vhPx=(stageEl&&stageEl.getBoundingClientRect().height)||innerHeight;lastW=innerWidth;story.style.setProperty('--story-h',(TOTAL*SC+100)+'vh');storyTop=story.getBoundingClientRect().top+scrollY;fitHl();size()}
function storyX(){return (scrollY-storyTop)/vhPx*100/SC}
let lastSeg=-1,lastK=0;
// tour pins follow the projected spots of the frame on screen
function placePins(k){const tk=k-160;
 if(k>=160){const md=meta(),g=fit(md.w,md.h);
  pinEls.forEach(p=>{const arr=md.pins[p.dataset.p];const [px,py,vis]=lerpMeta(arr,clamp(tk,0,arr.length-1));
   const sx=g.x+px*g.w,sy=g.y+py*g.h,inside=sx>VW*.05&&sx<VW*.95&&sy>vhPx*.18&&sy<vhPx*.62;
   const show=vis>.5&&inside&&!(p.dataset.p==='courts'&&tk>30);
   p.classList.toggle('on',show);p.style.transform=`translate(${sx-6}px,${sy-6}px)`})}
 else pinEls.forEach(p=>p.classList.remove('on'))}
/* the picture eases toward where you've scrolled (a scrub, as on Brace and Pearl Hour): a wheel step or a flick
   plays as one smooth glide through every frame in between, instead of jumping there and stopping */
const TAU=TEST?0:TOUCH?.06:.17;let sx=null,sraf=0,slast=0;
function scrubTick(t){sraf=0;const tx=storyX(),dt=Math.min(.1,Math.max(0,(t-slast)/1000));slast=t;
 if(sx===null||!TAU||Math.abs(tx-sx)>320)sx=tx;else sx+=(tx-sx)*(1-Math.exp(-dt/TAU));
 if(Math.abs(tx-sx)<.01)sx=tx;update(sx);if(sx!==tx)sraf=requestAnimationFrame(scrubTick)}
function glideTo(){if(!sraf){slast=performance.now();sraf=requestAnimationFrame(scrubTick)}}
function update(xs){
 if(xs===undefined)sx=storyX();
 const x=xs===undefined?sx:xs,m=mapStory(x);cur.k=m.k;F.follow(m.k);
 // which words show: each shot's words rise once its slice of the scroll is under way, and leave near its end
 shots.forEach((el,i)=>{const s=SEGS[i];const u=(x-s.a)/s.len;let on;
  if(i===0)on=x<s.len*.72;else if(i===SEGS.length-1)on=u>.05&&x<TOTAL+60;else on=u>.08&&u<.9;
  el.classList.toggle('on',on);if(i===0)el.inert=!on})
 // the serve headline stretches wider as the ball leaves the paddle
 if(m.i===1&&!TOUCH)shots[1].style.setProperty('--wd',Math.round(72+52*ease.o(clamp(m.u*1.6))));
 // tour: pins follow the projected spots, the scoreboard counts up
 const tk=m.k-160;placePins(m.k);
 const cnt=clamp((tk-48)/26);
 boardB.forEach((b,i)=>{const n=+b.dataset.n,t=clamp(cnt*1.25-i*.08),v=Math.round(n*ease.o(t));const tx=v.toLocaleString(C.locale)+(t>=1?b.dataset.s:'');if(b.textContent!==tx)b.textContent=tx;b.parentNode.classList.toggle('lit',t>0)});
 // sound on hits and bounces as the ball passes them
 if(SND.on&&m.k<=160){const a=Math.min(lastK,m.k),b=Math.max(lastK,m.k);if(b-a<20){HITS.forEach(h=>{if(h>a&&h<=b)SND.hit()});BOUNCES.forEach(h=>{if(h>a&&h<=b)SND.bounce()})}}
 lastK=m.k;
 if(m.i!==lastSeg){lastSeg=m.i;F.prioritize(Math.round(m.k))}
 draw();
 hdr.classList.toggle('solid',scrollY>40);
}

/* ---------- the lights coming on, once, when the page opens at the top ---------- */
function intro(){
 const L=$('#lights');if(scrollY>20||TEST)return Promise.resolve();
 L.style.transition='none';L.style.opacity=1;
 // on a slow connection, skip the lights rather than hold a dark screen
 return Promise.race([F.loadIntro(),new Promise(r=>setTimeout(r,1600))]).then(()=>new Promise(res=>{
  const have=F.intro.filter(Boolean).length;L.style.transition='';
  if(have<6){L.style.opacity=0;cur.intro=-1;draw(true);return res()}
  L.style.opacity=0;let i=0;const t0=performance.now();
  (function step(t){const n=Math.min(11,Math.floor((t-t0)/90));if(n!==i||i===0){i=n;cur.intro=n;draw(true)}
   if(scrollY>20||n>=11){cur.intro=-1;draw(true);return res()}requestAnimationFrame(step)})(t0)}));
}

/* ---------- header, menus, in-page links ---------- */
const hdr=$('#hdr'),mnav=$('#mnav'),menub=$('.menub');
function openNav(o){if(lenis){if(o)lenis.stop();else lenis.start()}if(o){mnav.hidden=false;requestAnimationFrame(()=>mnav.classList.add('on'));menub.setAttribute('aria-expanded','true');$('.x',mnav).focus()}
 else{mnav.classList.remove('on');menub.setAttribute('aria-expanded','false');setTimeout(()=>{if(!mnav.classList.contains('on'))mnav.hidden=true},260);menub.focus()}}
menub.addEventListener('click',()=>openNav(true));$('.x',mnav).addEventListener('click',()=>openNav(false));
mnav.addEventListener('keydown',e=>{if(e.key==='Escape')openNav(false)});
let lenis=null;
function goTo(target){
 const top=typeof target==='number'?target:target.getBoundingClientRect().top+scrollY;
 if(lenis)lenis.scrollTo(top,{duration:1.4});else scrollTo({top,behavior:root.classList.contains('rm')?'auto':'smooth'})}
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(!a)return;const id=a.getAttribute('href').slice(1);
 if(mnav.classList.contains('on'))openNav(false);
 if(a.dataset.filter)setFilter(a.dataset.filter,true);
 if(a.dataset.go!=null&&motion){e.preventDefault();const s=SEGS[+a.dataset.go];goTo(storyTop+(s.a+(+a.dataset.go?s.len*.12:0))*vhPx/100);history.replaceState(null,'',a.getAttribute('href'));return}
 const el=id&&document.getElementById(id);if(el&&id!=='top'){e.preventDefault();goTo(el);history.replaceState(null,'','#'+id)}
 else if(id==='top'){e.preventDefault();goTo(0)}});
// which nav item is current
const navMap={events:'#events',community:'#community',membership:'#membership',contact:'#contact'};
const navObs=new IntersectionObserver(es=>es.forEach(en=>{if(!en.isIntersecting)return;const h=navMap[en.target.id]||'#top';
 $$('.nav a').forEach(a=>{if(a.getAttribute('href')===h&&!a.dataset.filter)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')})}),{rootMargin:'-45% 0px -50% 0px'});
[story,...Object.keys(navMap).map(id=>document.getElementById(id))].forEach(el=>navObs.observe(el));
$$('.nav a').forEach(a=>a.removeAttribute('aria-current'));

/* reveal on scroll: once, small rise */
const rvObs=new IntersectionObserver(es=>es.forEach(en=>{if(en.isIntersecting){en.target.classList.add('in');rvObs.unobserve(en.target)}}),{rootMargin:'0px 0px -12% 0px'});
$$('.rv').forEach(el=>rvObs.observe(el));

/* ---------- events board: a weekly demo schedule turned into real dates from today ---------- */
const dayN=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'],monN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const ymd=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const tfmt=hm=>{let [h,m]=hm.split(':').map(Number);const ap=h>=12?'PM':'AM';h=h%12||12;return m?`${h}:${String(m).padStart(2,'0')} ${ap}`:`${h} ${ap}`};
function occurs(s,d){const dow=d.getDay();if(s.days)return s.days.includes(dow);
 if(s.nth)return dow===s.nth[1]&&Math.ceil(d.getDate()/7)===s.nth[0];
 if(s.last!=null){if(dow!==s.last)return false;const n=new Date(d);n.setDate(d.getDate()+7);return n.getMonth()!==d.getMonth()}return false}
function schedule(now,days){const out=[],t0=new Date(now.getFullYear(),now.getMonth(),now.getDate());
 for(let i=0;i<days;i++){const d=new Date(t0);d.setDate(t0.getDate()+i);C.sessions.forEach(s=>{if(!occurs(s,d))return;
  const [eh,em]=s.end.split(':').map(Number),end=new Date(d);end.setHours(eh,em,0,0);if(end<=now)return;
  out.push({s,d,key:s.id+'@'+ymd(d),today:i===0,inDays:i})})}
 return out.sort((a,b)=>a.d-b.d||a.s.start.localeCompare(b.s.start))}
const spotsLeft=o=>{let h=0;for(const c of o.key)h=(h*31+c.charCodeAt(0))>>>0;const taken=Math.floor(o.s.cap*(.35+(h%50)/100));return Math.max(1,o.s.cap-taken-(joined.has(o.key)?1:0))};
let joined=new Set(store.get('ph-joined',[]));
function pick(f,now=new Date()){
 if(f==='today')return schedule(now,1);
 const dedupe=(list,per)=>{const c={};return list.filter(o=>{c[o.s.id]=(c[o.s.id]||0)+1;return c[o.s.id]<=per})};
 if(f==='week')return schedule(now,7).filter((o,i,a)=>!(o.s.days&&o.s.days.length===7)||a.findIndex(x=>x.s.id===o.s.id)===i);
 if(f==='month')return dedupe(schedule(now,31).filter(o=>!(o.s.days&&o.s.days.length===7)),2).slice(0,12);
 if(f==='tournaments')return schedule(now,92).filter(o=>o.s.type==='tournament');
 if(f==='clinics')return schedule(now,31).filter(o=>o.s.type==='clinic').slice(0,12);
 return []}
const TYPE={social:'Open play',clinic:'Clinic',league:'League',tournament:'Tournament'};
function cardHtml(o){const j=joined.has(o.key);return `<li class="card${j?' joined':''}" data-key="${o.key}">
 <div class="dt" aria-hidden="true"><span>${o.today?'Today':dayN[o.d.getDay()]}</span><b>${o.d.getDate()}</b><span>${monN[o.d.getMonth()]}</span></div>
 <div><h3>${esc(o.s.title)}</h3><p class="tm"><span class="sr">${dayN[o.d.getDay()]} ${monN[o.d.getMonth()]} ${o.d.getDate()}, </span>${tfmt(o.s.start)} to ${tfmt(o.s.end)} · ${esc(o.s.court)}</p>
 <div class="tags"><span class="tag t-${o.s.type}">${TYPE[o.s.type]}</span><span class="tag">${esc(o.s.level)}</span>${o.s.days&&o.s.days.length===7?'<span class="tag">Every day</span>':''}</div></div>
 <div class="row"><span class="spots">${j?'You\'re on the list':spotsLeft(o)+' spots left'}</span><button class="btn" type="button" data-join="${o.key}" aria-label="${j?'View your spot':'Join'}: ${esc(o.s.title)}, ${dayN[o.d.getDay()]} ${monN[o.d.getMonth()]} ${o.d.getDate()}">${j?'Joined':'Join'}</button></div></li>`}
const cards=$('#cards'),filters=$('#filters'),pill=$('.pill',filters),evlive=$('#evlive');
const EMPTY={today:'Nothing else on court today. Tomorrow starts with Morning Open Play at 6 AM.',tournaments:'No tournaments in the next three months.',clinics:'No clinics in the next month.'};
let curF='week',curList=[];
function placePill(btn,anim){const r=btn.getBoundingClientRect(),p=filters.getBoundingClientRect();pill.style.transition=anim?'':'none';pill.style.width=r.width+'px';pill.style.height=r.height+'px';pill.style.transform=`translate(${r.left-p.left+filters.scrollLeft}px,${r.top-p.top}px)`;if(!anim)pill.offsetWidth}
function setFilter(f,kbd){curF=f;const btn=$(`[data-f="${f}"]`,filters);$$('button',filters).forEach(b=>b.setAttribute('aria-pressed',b===btn?'true':'false'));placePill(btn,!kbd);
 curList=pick(f);cards.innerHTML=curList.length?curList.map(cardHtml).join(''):`<li class="empty">${EMPTY[f]||'Nothing scheduled.'}</li>`;
 evlive.textContent=`${btn.textContent}: ${curList.length} ${curList.length===1?'session':'sessions'}`;
 // cards rise in with a short uneven stagger, but not when the filter was changed from the keyboard
 if(!kbd&&!root.classList.contains('rm')&&cards.animate)$$('.card',cards).slice(0,9).forEach((c,i)=>c.animate([{opacity:0,transform:'translateY(12px)'},{opacity:1,transform:'none'}],{duration:420,delay:[0,40,75,105,130,150,170,185,200][i],easing:'cubic-bezier(.23,1,.32,1)',fill:'backwards'}))}
filters.addEventListener('click',e=>{const b=e.target.closest('button[data-f]');if(b&&b.dataset.f!==curF)setFilter(b.dataset.f,e.detail===0)});
addEventListener('resize',()=>placePill($(`[data-f="${curF}"]`,filters),false));
cards.addEventListener('click',e=>{const b=e.target.closest('[data-join]');if(!b)return;const o=curList.find(x=>x.key===b.dataset.join);if(o)openJoin(o)});

/* ---------- the sheet: a demo join for a session or a membership ---------- */
const sheet=$('#sheet'),shIn=$('#shIn');let sheetBack=null;
function openSheet(html,back){shIn.innerHTML=`<div class="grab" aria-hidden="true"></div><button class="x" type="button" aria-label="Close">×</button>`+html;sheetBack=back||document.activeElement;
 if(sheet.showModal)sheet.showModal();else sheet.setAttribute('open','');if(lenis)lenis.stop();$('.x',shIn).addEventListener('click',closeSheet);const f=$('[data-first]',shIn);if(f)f.focus()}
function closeSheet(){if(sheet.close)sheet.close();else sheet.removeAttribute('open')}
sheet.addEventListener('close',()=>{if(lenis)lenis.start();if(sheetBack&&sheetBack.focus)sheetBack.focus()});
sheet.addEventListener('click',e=>{if(e.target===sheet)closeSheet()});
const tick='<svg width="30" height="30" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="#0b0f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function openJoin(o){const j=joined.has(o.key),when=`${dayN[o.d.getDay()]} ${monN[o.d.getMonth()]} ${o.d.getDate()}`;
 const body=done=>done?`<div class="done"><div class="tick">${tick}</div><h3 id="shTitle">You're on the list</h3><p>${esc(o.s.title)}, ${when} at ${tfmt(o.s.start)}. This is a demo, so nothing was booked or sent; your spot is saved in this browser only.</p>
  <p><button class="btn ghost" type="button" data-leave>Leave this session</button> <button class="btn" type="button" data-first data-close>Done</button></p></div>`
 :`<p class="eyebrow">${TYPE[o.s.type]}</p><h3 id="shTitle">${esc(o.s.title)}</h3><dl class="det"><dt>When</dt><dd>${when}, ${tfmt(o.s.start)} to ${tfmt(o.s.end)}</dd><dt>Where</dt><dd>${esc(o.s.court)}</dd><dt>Level</dt><dd>${esc(o.s.level)}</dd><dt>Spots</dt><dd>${spotsLeft(o)} of ${o.s.cap} left</dd></dl>
  <p>${esc(o.s.desc)}</p><p class="demo-note">Demo: saving a spot here books nothing and sends nothing.</p><button class="btn" type="button" data-first data-save style="width:100%">Save my spot</button>`;
 openSheet(body(j));
 shIn.onclick=e=>{const t=e.target.closest('button');if(!t)return;
  if(t.hasAttribute('data-save')){joined.add(o.key);store.set('ph-joined',[...joined]);shIn.innerHTML=shIn.innerHTML.split('<p class="eyebrow">')[0]+body(true);$('.x',shIn).addEventListener('click',closeSheet);$('[data-first]',shIn).focus();refreshCard(o)}
  else if(t.hasAttribute('data-leave')){joined.delete(o.key);store.set('ph-joined',[...joined]);refreshCard(o);closeSheet();toast(`You left ${o.s.title} on ${when}.`)}
  else if(t.hasAttribute('data-close'))closeSheet()}}
function refreshCard(o){const li=$(`[data-key="${o.key}"]`,cards);if(li){const t=document.createElement('template');t.innerHTML=cardHtml(o).trim();li.replaceWith(t.content.firstChild);sheetBack=$(`[data-key="${o.key}"] [data-join]`,cards)}}

/* ---------- contact: open-now badge and a form that stays on the page ---------- */
function openNow(){const now=new Date(),h=now.getHours()+now.getMinutes()/60,o=C.hours.open,c=C.hours.close,el=$('#openNow');
 const yes=h>=o&&h<c;el.classList.toggle('yes',yes);$('span',el).textContent=yes?`Open now, until ${tfmt(c+':00')}`:`Closed now, opens at ${tfmt(o+':00')}`}
openNow();setInterval(openNow,60000);
const cform=$('#cform'),cerr=$('#cerr');
cform.addEventListener('submit',e=>{e.preventDefault();const fd=new FormData(cform),n=String(fd.get('name')||'').trim(),m=String(fd.get('email')||'').trim(),msg=String(fd.get('msg')||'').trim();
 const bad=!n?['name','Add your name.']:!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(m)?['email','Add an email address we could reply to.']:!msg?['msg','Add a short message.']:null;
 if(bad){cerr.textContent=bad[1];cform.elements[bad[0]].focus();return}
 cerr.textContent='';cform.innerHTML=`<div class="done" style="text-align:left"><div class="tick" style="margin:0 0 14px;width:52px;height:52px;border-radius:50%;background:var(--ball);display:grid;place-items:center">${tick}</div><h3 class="disp" style="font-size:30px;margin:0" tabindex="-1" id="cdone">Thanks, ${esc(n.split(' ')[0])}.</h3><p style="color:var(--mut)">This is a demo, so your message about ${esc(String(fd.get('topic')).toLowerCase())} was not sent anywhere. On a live site, the club would reply to ${esc(m)}.</p></div>`;$('#cdone').focus()});

/* ---------- sound (off until you turn it on; synthesized, no files) and the motion switch ---------- */
const SND={on:false,ac:null,
 ensure(){if(!this.ac){const A=window.AudioContext||window.webkitAudioContext;if(!A)return false;this.ac=new A()}if(this.ac.state==='suspended')this.ac.resume();return true},
 blip(f0,f1,dur,vol){if(!this.ensure())return;const a=this.ac,t=a.currentTime,o=a.createOscillator(),g=a.createGain();o.type='triangle';o.frequency.setValueAtTime(f0,t);o.frequency.exponentialRampToValueAtTime(f1,t+dur);
  g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(.0001,t+dur);o.connect(g).connect(a.destination);o.start(t);o.stop(t+dur+.02)},
 hit(){this.blip(1400,520,.07,.22)},bounce(){this.blip(700,260,.09,.16)}};
const soundSw=$('#soundSw'),motionSw=$('#motionSw');
soundSw.addEventListener('click',()=>{SND.on=!SND.on;soundSw.setAttribute('aria-checked',SND.on);if(SND.on){SND.hit();toast('Ball sounds on: you\'ll hear each hit and bounce as you scroll the rally.')}});
motionSw.setAttribute('aria-checked',String(!root.classList.contains('rm')));
motionSw.addEventListener('click',()=>{const off=motionSw.getAttribute('aria-checked')==='true';try{localStorage.setItem('ph-motion',off?'off':'on')}catch(e){}
 toast(off?'Motion off: reloading with still pictures.':'Motion on: reloading with the full rally.');setTimeout(()=>location.reload(),900)});

/* footer ball: rolls in as the footer arrives */
const rb=$('#restball');let footOn=true;
if(window.IntersectionObserver){footOn=false;new IntersectionObserver(es=>{footOn=es[0].isIntersecting;if(footOn)footerBall()}).observe(rb.parentNode)}
function footerBall(){const r=rb.parentNode.getBoundingClientRect(),t=clamp(1-(r.top-innerHeight*.35)/(innerHeight*.55));rb.style.setProperty('--bx',(8+62*ease.o(t))+'%');rb.style.setProperty('--br',(ease.o(t)*620)+'deg')}

/* ---------- start ---------- */
function start(){
 placePill($('[data-f="week"]',filters),false);setFilter('week',true);
 if(!motion){root.classList.remove('mo');addEventListener('scroll',()=>{hdr.classList.toggle('solid',scrollY>40);footerBall()},{passive:true});hdr.classList.toggle('solid',scrollY>40);footerBall();return}
 root.classList.add('mo');layout();
 if(window.Lenis&&matchMedia('(pointer:fine)').matches&&!TEST){lenis=new Lenis({lerp:.11,wheelMultiplier:.9});(function raf(t){lenis.raf(t);requestAnimationFrame(raf)})(performance.now())}
 let ticking=false;const onScroll=()=>{if(ticking)return;ticking=true;requestAnimationFrame(()=>{ticking=false;if(footOn)footerBall();hdr.classList.toggle('solid',scrollY>40);glideTo()})};
 addEventListener('scroll',onScroll,{passive:true});
 addEventListener('resize',()=>{if(TOUCH&&innerWidth===lastW){size();draw(true);return}const was=F.set;if(was!==(isPhone()?'p':'d')&&!F.absent)F.reset(isPhone()?'p':'d');layout();F.prioritize(Math.round(cur.k));update()});
 F.prioritize(0);update();
 if(location.hash&&/^#(events|community|membership|contact)$/.test(location.hash))setTimeout(()=>goTo(document.querySelector(location.hash)),60);
 intro().then(update);
 if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{fitHl();placePill($(`[data-f="${curF}"]`,filters),false)});
}
start();
return {SEGS,TOTAL,N,mapStory,kAnim,HITS,BOUNCES,F,cur,draw,greybox,schedule,pick,occurs,setFilter,openJoin,openSheet,closeSheet,joined,store,toast,SND,Q,DATA,C,storyX,update,layout,meta,fit,lerpMeta,goTo,tfmt,ymd,get lenis(){return lenis}};
})();
