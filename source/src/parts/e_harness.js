/* ---------- #harness: self-checks that run in the page and list what passed ---------- */
(()=>{if(!/harness|selftest/.test(location.hash))return;
const PH=window.PH,B=window.PH_B,rows=[],$=s=>document.querySelector(s);
const ok=(name,pass,note='')=>rows.push([name,!!pass,note]);
const sends=[];const of=window.fetch;window.fetch=function(u,o){const url=String(u&&u.url||u),m=(o&&o.method||'GET').toUpperCase();if(m!=='GET'||!/^(assets|vendor)\//.test(url.replace(location.origin+location.pathname.replace(/[^/]*$/,''),'')))sends.push(m+' '+url);return of.apply(this,arguments)};
const sb=navigator.sendBeacon;navigator.sendBeacon=function(u){sends.push('beacon '+u);return false};
const ox=XMLHttpRequest.prototype.open;XMLHttpRequest.prototype.open=function(m,u){sends.push('xhr '+m+' '+u);return ox.apply(this,arguments)};
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const lum=h=>{const c=[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(v=>v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4));return .2126*c[0]+.7152*c[1]+.0722*c[2]};
const cr=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
async function run(){
 const D=PH.DATA,C=PH.C;
 ok('content loads',C.sessions.length===8&&C.tiers.length===3,`${C.sessions.length} sessions, ${C.tiers.length} tiers`);
 ok('ball path for every frame',D.meta_d.ball.length===240&&D.meta_p.ball.length===240,'desktop and phone');
 ok('tour pins for every tour frame',Object.values(D.meta_d.pins).every(a=>a.length===80),Object.keys(D.meta_d.pins).join(', '));
 let mono=true,prev=-1;for(let x=0;x<=PH.TOTAL;x+=.5){const k=PH.mapStory(x).k;if(k<prev-1e-9)mono=false;prev=k}
 ok('scroll only moves the rally forward',mono&&Math.abs(PH.mapStory(PH.TOTAL).k-239)<1e-6,`story ${PH.TOTAL}vh, ends on frame ${PH.mapStory(PH.TOTAL).k.toFixed(0)}`);
 ok('hits and bounces fall inside the rally',[...PH.HITS,...PH.BOUNCES].every(k=>k>0&&k<160),PH.HITS.map(k=>k.toFixed(0)).join('/')+' and '+PH.BOUNCES.map(k=>k.toFixed(0)).join('/'));
 // schedule maths on a fixed day: Monday 14 Dec 2026 at 08:00
 const mon=new Date(2026,11,14,8,0),wk=PH.pick('week',mon),ids=wk.map(o=>o.s.id);
 ok('this week lists each daily session once',ids.filter(i=>i==='morning').length===1&&wk.length>=6,`${wk.length} sessions from Mon Dec 14`);
 ok('second Saturday shootout lands on Jan 9 2027',PH.schedule(new Date(2027,0,1),31).some(o=>o.s.id==='shootout'&&PH.ymd(o.d)==='2027-01-09'));
 ok('last Sunday ladder final lands on Dec 27 2026',PH.schedule(mon,20).some(o=>o.s.id==='ladder'&&PH.ymd(o.d)==='2026-12-27'));
 ok('late at night, today is empty',PH.pick('today',new Date(2026,11,14,22,30)).length===0);
 ok('tournaments filter shows only tournaments',PH.pick('tournaments',mon).every(o=>o.s.type==='tournament')&&PH.pick('tournaments',mon).length>=3);
 // the demo flows send nothing
 const saved=localStorage.getItem('ph-joined');PH.setFilter('week',true);
 const o=PH.pick('week')[0];PH.openJoin(o);await wait(50);$('#shIn [data-save]').click();await wait(50);
 ok('joining a session saves it in this browser only',PH.joined.has(o.key)&&JSON.parse(localStorage.getItem('ph-joined')||'[]').includes(o.key));
 PH.closeSheet();PH.joined.delete(o.key);if(saved==null)localStorage.removeItem('ph-joined');else localStorage.setItem('ph-joined',saved);PH.setFilter('week',true);
 $('#joinTier').click();await wait(50);$('#shIn [data-go]').click();await wait(50);ok('membership demo ends without a charge',/Nothing was charged/.test($('#shIn').textContent));PH.closeSheet();
 const f=$('#cform');if(f.elements.name){f.elements.name.value='Test Person';f.elements.email.value='test@example.com';f.elements.msg.value='Hello';f.requestSubmit?f.requestSubmit():f.dispatchEvent(new Event('submit'));await wait(30)}
 ok('contact form stays on the page',/not sent anywhere/.test($('#cform').textContent));
 ok('nothing was sent anywhere',sends.length===0,sends.join(', ')||'no requests beyond the page\'s own frames and scripts');
 // colours: text pairs used on the page
 const pairs=[['#f2f1ea','#0b0f14','body text'],['#b9b9b5','#0b0f14','quiet text'],['#0b0f14','#dcf23c','button text'],['#dcf23c','#0b0f14','labels in optic'],['#f2f1ea','#1f4f9a','text on court blue'],['#0b0f14','#ff5b3a','today tag'],['#ffb3a3','#121923','error text']];
 pairs.forEach(([a,b,n])=>ok('contrast: '+n,cr(a,b)>=4.5,cr(a,b).toFixed(1)+':1'));
 // frames and stills reachable
 const probe=async u=>{try{const r=await of(u,{method:'HEAD'});return r.ok}catch(e){return false}};
 for(const u of ['assets/d/s000.webp','assets/d/s199.webp','assets/d/000.webp','assets/d/i00.webp','assets/p/s000.webp','assets/p/s199.webp','assets/stills/lounge.webp'])ok('file: '+u,await probe(u));
 // drawing
 let t0=performance.now();for(let i=0;i<30;i++){PH.cur.k=i*8;PH.draw(true)}const ms=(performance.now()-t0)/30;PH.update();
 ok('one frame draws in under 8 ms',ms<8,ms.toFixed(2)+' ms, tier '+PH.Q.tier+(PH.Q.why?' ('+PH.Q.why+')':''));
 const cv=document.createElement('canvas');ok('drawn court fallback works',(()=>{try{PH.greybox(40);PH.greybox(200);PH.draw(true);return true}catch(e){return false}})());
 B.load();for(let i=0;i<40&&!B.P.ready&&!B.P.failed;i++)await wait(100);
 ok('3D paddle',B.P.ready,B.P.ready?'three.js running':'fell back to the flat drawing: '+(PH.Q.log.slice(-1)[0]||''));
 if(B.P.ready){B.show('competitor','flip');await wait(1400);ok('paddle flips to the new tier',Math.abs(Math.cos(B.P.yaw))>.8&&!B.P.swap);B.show('regular','instant')}
 ok('notes',true,PH.Q.log.join('; ')||'none');
 const out=document.createElement('div');out.id='harnessOut';out.setAttribute('data-lenis-prevent','');const pass=rows.filter(r=>r[1]).length;
 out.innerHTML=`<b>Pickleball Hub self-test: ${pass} of ${rows.length} passed</b><table>${rows.map(([n,p,x])=>`<tr><td class="${p?'ok':'bad'}">${p?'pass':'FAIL'}</td><td>${n}${x?'<br><small>'+String(x).replace(/</g,'&lt;')+'</small>':''}</td></tr>`).join('')}</table>`;
 document.body.appendChild(out);console.log('PH self-test',pass+'/'+rows.length,rows.filter(r=>!r[1]));window.PH_RESULT={pass,total:rows.length,rows};
}
setTimeout(run,400);
})();
