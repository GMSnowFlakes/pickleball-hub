/* ---------- membership: tiers, demo prices and the 3D paddle ----------
 three.js loads only when the membership section comes near. Drag spins the paddle with momentum and a spring that
 settles it face-on; picking a tier flips it to that tier's paddle (instantly when picked from the keyboard or with
 motion off). If WebGL or three.js is missing, a flat drawing of the same paddle takes its place. Nothing is charged. */
window.PH_B=(()=>{
const PH=window.PH,$=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],C=PH.C,root=document.documentElement;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const fmt=new Intl.NumberFormat(C.locale||'en-US',{style:'currency',currency:C.currency||'USD',maximumFractionDigits:0});
const LOOK={
 new:{face:'#f2f1ea',stripe:'#1f4f9a',accent:'#dcf23c',edge:'#1f4f9a',grip:'#1f4f9a',cap:'#0b0e12',ink:'#1f4f9a',mark:'ROOKIE',carbon:false},
 regular:{face:'#14181d',stripe:'#dcf23c',accent:'#ff5b3a',edge:'#0b0e12',grip:'#f2f1ea',cap:'#0b0e12',ink:'#f2f1ea',mark:'REGULAR',carbon:false},
 competitor:{face:'#191c21',stripe:'#ff5b3a',accent:'#dcf23c',edge:'#ff5b3a',grip:'#0b0e12',cap:'#ff5b3a',ink:'#f2f1ea',mark:'PRO',carbon:true}};
const tiersEl=$('#tiers'),incl=$('#incl'),joinBtn=$('#joinTier'),stage=$('#pstage');
let cur=(C.tiers.find(t=>t.featured)||C.tiers[0]).id;
tiersEl.innerHTML=C.tiers.map(t=>`<button class="tier" type="button" role="radio" data-t="${t.id}" aria-checked="${t.id===cur}" tabindex="${t.id===cur?0:-1}">
 <span class="nm">${esc(t.name)}</span><span class="tg">${esc(t.tag)}${t.featured?' · most picked':''}</span><span class="pr">${fmt.format(t.price)}<small>a month</small></span></button>`).join('');
function show(id,how){cur=id;const t=C.tiers.find(x=>x.id===id);
 $$('.tier',tiersEl).forEach(b=>{const on=b.dataset.t===id;b.setAttribute('aria-checked',on);b.tabIndex=on?0:-1});
 incl.innerHTML=t.items.map(i=>`<li>${esc(i)}</li>`).join('');joinBtn.textContent=`Join as ${t.name}`;
 svgLook(id);if(P.ready)P.setTier(id,how)}
tiersEl.addEventListener('click',e=>{const b=e.target.closest('.tier');if(b&&b.dataset.t!==cur)show(b.dataset.t,e.detail===0?'instant':'flip')});
tiersEl.addEventListener('keydown',e=>{const i=C.tiers.findIndex(t=>t.id===cur),d={ArrowDown:1,ArrowRight:1,ArrowUp:-1,ArrowLeft:-1}[e.key];if(!d)return;e.preventDefault();
 const n=C.tiers[(i+d+C.tiers.length)%C.tiers.length].id;show(n,'instant');$(`[data-t="${n}"]`,tiersEl).focus()});
joinBtn.addEventListener('click',()=>{const t=C.tiers.find(x=>x.id===cur);
 const done=`<div class="done"><div class="tick"><svg width="30" height="30" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="#0b0f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg></div><h3 id="shTitle">Welcome to the Hub</h3><p>That's the end of the demo: on a live site you would pay and pick a start date here. Nothing was charged and nothing was sent.</p><button class="btn" type="button" data-first data-close>Done</button></div>`;
 PH.openSheet(`<p class="eyebrow">Membership</p><h3 id="shTitle">${esc(t.name)}</h3><dl class="det"><dt>Price</dt><dd>${fmt.format(t.price)} a month (demo price)</dd><dt>Includes</dt><dd>${t.items.map(esc).join('<br>')}</dd></dl><p class="demo-note">Demo: no payment is taken and nothing is sent.</p><button class="btn" type="button" data-first data-go style="width:100%">Start my membership</button>`);
 const shIn=$('#shIn');shIn.onclick=e=>{const b=e.target.closest('button');if(!b)return;if(b.hasAttribute('data-go')){shIn.querySelectorAll(':scope > :not(.grab):not(.x)').forEach(n=>n.remove());shIn.insertAdjacentHTML('beforeend',done);$('[data-first]',shIn).focus()}else if(b.hasAttribute('data-close'))PH.closeSheet()}});

/* flat fallback */
function svgLook(id){const L=LOOK[id];const set=(s,a,v)=>{const e=$(s,stage);if(e)e.setAttribute(a,v)};set('#fbFace','fill',L.face);set('#fbFace','stroke',L.edge);set('#fbStripe','fill',L.stripe);set('#fbGrip','fill',L.grip);set('#fbCap','fill',L.cap)}

/* ---------- the three.js paddle ---------- */
const P={ready:false,failed:false,
 init(){
  const T=window.THREE;if(!T)throw new Error('three.js missing');
  const cv=document.createElement('canvas');stage.prepend(cv);
  const r=new T.WebGLRenderer({canvas:cv,antialias:true,alpha:true,powerPreference:'low-power'});
  r.setPixelRatio(Math.min(devicePixelRatio||1,PH.Q.dpr||2));r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.05;
  const sc=new T.Scene(),cam=new T.PerspectiveCamera(30,1,.1,100);cam.position.set(0,0,9.8);
  const pm=new T.PMREMGenerator(r);sc.environment=pm.fromScene(new T.RoomEnvironment(),.04).texture;
  const key=new T.DirectionalLight(0xffffff,1.6);key.position.set(3,5,6);sc.add(key);
  const rim=new T.DirectionalLight(0xff8a6a,1.2);rim.position.set(-5,2,-4);sc.add(rim);
  const lime=new T.DirectionalLight(0xe6ff80,.6);lime.position.set(4,-3,-5);sc.add(lime);
  // face outline: a paddle face 1.9 wide and 2.7 tall, rounder at the top
  const W=1.9,Hf=2.7;
  const outline=(w,h,rt,rb)=>{const s=new T.Shape(),x0=-w/2,x1=w/2;s.moveTo(x0+rb,0);s.lineTo(x1-rb,0);s.quadraticCurveTo(x1,0,x1,rb);s.lineTo(x1,h-rt);s.quadraticCurveTo(x1,h,x1-rt,h);s.lineTo(x0+rt,h);s.quadraticCurveTo(x0,h,x0,h-rt);s.lineTo(x0,rb);s.quadraticCurveTo(x0,0,x0+rb,0);return s};
  const D=.11,BV=.035;
  const g=new T.Group();sc.add(g);
  const coreGeo=new T.ExtrudeGeometry(outline(W,Hf,.62,.42),{depth:D,bevelEnabled:true,bevelThickness:BV,bevelSize:BV,bevelSegments:3,curveSegments:24});coreGeo.translate(0,0,-D/2);
  const edgeGeo=new T.ExtrudeGeometry(outline(W+.1,Hf+.08,.66,.46),{depth:D*.92,bevelEnabled:true,bevelThickness:.02,bevelSize:.02,bevelSegments:2,curveSegments:24});edgeGeo.translate(0,-.04,-D*.46);
  const mEdge=new T.MeshStandardMaterial({roughness:.45,metalness:.1});const mCore=new T.MeshStandardMaterial({color:0x0b0e12,roughness:.6});
  g.add(new T.Mesh(edgeGeo,mEdge),new T.Mesh(coreGeo,mCore));
  // face decals (front and back) carry the tier's design
  const decal=()=>{const geo=new T.ShapeGeometry(outline(W-.02,Hf-.02,.6,.4),24);geo.translate(0,.01,0);const uv=geo.attributes.uv,pos=geo.attributes.position;
   for(let i=0;i<uv.count;i++)uv.setXY(i,(pos.getX(i)+W/2)/W,pos.getY(i)/Hf);return geo};
  const fc=document.createElement('canvas');fc.width=512;fc.height=728;const tex=new T.CanvasTexture(fc);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
  const mFace=new T.MeshPhysicalMaterial({map:tex,roughness:.5,metalness:0,clearcoat:.4,clearcoatRoughness:.35});
  const front=new T.Mesh(decal(),mFace);front.position.z=D/2+BV+.002;const back=new T.Mesh(decal(),mFace);back.rotation.y=Math.PI;back.position.z=-(D/2+BV+.002);g.add(front,back);
  // throat, grip and butt cap
  const gc=document.createElement('canvas');gc.width=64;gc.height=256;const gt=new T.CanvasTexture(gc);gt.wrapS=gt.wrapT=T.RepeatWrapping;gt.repeat.set(2,1);gt.colorSpace=T.SRGBColorSpace;
  const mGrip=new T.MeshStandardMaterial({map:gt,roughness:.85}),mCap=new T.MeshStandardMaterial({roughness:.4,metalness:.2});
  const throat=new T.Mesh(new T.CylinderGeometry(.34,.2,.34,24),mEdge);throat.position.y=-.1;throat.scale.z=.48;
  const grip=new T.Mesh(new T.CapsuleGeometry(.2,1.22,6,24),mGrip);grip.position.y=-.9;grip.scale.z=.74;
  const cap=new T.Mesh(new T.CylinderGeometry(.25,.25,.12,24),mCap);cap.position.y=-1.68;cap.scale.z=.78;g.add(throat,grip,cap);
  g.position.y=-.5;
  const tilt=new T.Group();sc.remove(g);tilt.add(g);sc.add(tilt);tilt.rotation.z=-.16;tilt.rotation.x=.08;
  this.T=T;Object.assign(this,{r,sc,cam,g,tilt,fc,tex,gc,gt,mEdge,mGrip,mCap,mFace});
  this.paint(cur);this.size();
  // drag to spin: momentum while you let go, then a spring settles it face-on
  this.yaw=-.5;this.v=0;this.target=0;this.drag=null;this.swap=null;
  stage.addEventListener('pointerdown',e=>{if(this.drag)return;this.drag={id:e.pointerId,x:e.clientX,t:performance.now(),v:0};stage.setPointerCapture(e.pointerId);this.kick()});
  stage.addEventListener('pointermove',e=>{const d=this.drag;if(!d||d.id!==e.pointerId)return;const dx=e.clientX-d.x,now=performance.now(),dt=Math.max(8,now-d.t);
   this.yaw+=dx*.012;d.v=d.v*.6+(dx*.012/dt*16)*.4;d.x=e.clientX;d.t=now;this.kick()});
  const up=e=>{const d=this.drag;if(!d||d.id!==e.pointerId)return;this.drag=null;this.v=d.v;const proj=this.yaw+this.v*14;this.target=Math.round(proj/Math.PI)*Math.PI;this.kick()};
  stage.addEventListener('pointerup',up);stage.addEventListener('pointercancel',up);
  addEventListener('resize',()=>{this.size();this.kick()});
  new IntersectionObserver(es=>{this.vis=es[0].isIntersecting;if(this.vis)this.kick()}).observe(stage);
  this.ready=true;stage.classList.add('gl');this.kick();
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{this.paint(cur);this.kick()});
 },
 size(){const w=stage.clientWidth,h=stage.clientHeight;this.r.setSize(w,h,false);this.cam.aspect=w/h;this.cam.updateProjectionMatrix();this.cam.position.z=w/h<.9?11.2:9.8},
 paint(id){const L=LOOK[id],c=this.fc.getContext('2d'),W=c.canvas.width,Hh=c.canvas.height;
  c.fillStyle=L.face;c.fillRect(0,0,W,Hh);
  if(L.carbon){c.globalAlpha=.16;for(let y=0;y<Hh;y+=12)for(let x=0;x<W;x+=12){c.fillStyle=((x+y)/12)%2?'#3a3f48':'#000';c.fillRect(x,y,12,6)}c.globalAlpha=1}
  // the diagonal stripe and a thin accent line beside it
  const band=(o,wid,col)=>{c.save();c.translate(W/2,Hh*.52);c.rotate(-.62);c.fillStyle=col;c.fillRect(-W,o-wid/2,W*2,wid);c.restore()};
  band(70,120,L.stripe);band(-14,14,L.accent);
  // a soft sheen and the wordmark
  const gr=c.createLinearGradient(0,0,W,Hh);gr.addColorStop(0,'rgba(255,255,255,.12)');gr.addColorStop(.5,'rgba(255,255,255,0)');c.fillStyle=gr;c.fillRect(0,0,W,Hh);
  c.save();c.translate(W*.2,Hh*.9);c.rotate(-Math.PI/2);c.fillStyle=L.ink;c.font='900 64px Archivo, Arial Black, sans-serif';c.fillText('HUB',0,0);
  c.font='700 22px Hanken Grotesk, Arial, sans-serif';c.globalAlpha=.8;c.fillText(L.mark,0,34);c.restore();
  c.fillStyle=L.accent;c.beginPath();c.arc(W*.78,Hh*.14,22,0,7);c.fill();c.fillStyle=L.face;[[-7,-6],[7,-4],[0,7]].forEach(([x,y])=>{c.beginPath();c.arc(W*.78+x,Hh*.14+y,4,0,7);c.fill()});
  this.tex.needsUpdate=true;
  const g=this.gc.getContext('2d');g.fillStyle=L.grip;g.fillRect(0,0,64,256);g.strokeStyle='rgba(0,0,0,.28)';g.lineWidth=5;for(let y=-64;y<320;y+=22){g.beginPath();g.moveTo(0,y);g.lineTo(64,y+40);g.stroke()}this.gt.needsUpdate=true;
  this.mEdge.color.set(L.edge);this.mCap.color.set(L.cap);this.mFace.clearcoat=L.carbon?1:.4},
 setTier(id,how){if(how==='instant'||root.classList.contains('rm')){this.paint(id);this.swap=null;this.kick();return}
  // flip half a turn and swap the design while the paddle is edge-on
  this.swap={id,from:Math.cos(this.yaw)};this.target=Math.round(this.yaw/Math.PI)*Math.PI+Math.PI;this.v+=.02;this.kick()},
 kick(){if(!this.raf)this.raf=requestAnimationFrame(t=>this.frame(t))},
 frame(t){this.raf=0;if(!this.ready)return;
  const rm=root.classList.contains('rm'),idle=rm?0:Math.sin(t/1600)*.32;
  if(!this.drag){const k=.018,damp=.88;this.v=(this.v+(this.target+idle-.0-this.yaw)*k)*damp;this.yaw+=this.v}
  if(this.swap&&Math.sign(Math.cos(this.yaw))!==Math.sign(this.swap.from)){this.paint(this.swap.id);this.swap=null}
  this.g.rotation.y=this.yaw;this.g.position.y=-.5+(rm?0:Math.sin(t/1100)*.05);
  this.r.render(this.sc,this.cam);
  const moving=this.drag||Math.abs(this.v)>.0004||Math.abs(this.target+idle-this.yaw)>.002||this.swap;
  if(this.vis&&(moving||!rm))this.kick()}
};
function fail(why){P.failed=true;stage.classList.add('nogl');svgLook(cur);PH.Q.log.push('paddle: '+why)}
function load(){if(P.ready||P.loading)return;P.loading=true;
 const go=()=>{try{const t=document.createElement('canvas');if(!(t.getContext('webgl2')||t.getContext('webgl')))return fail('no WebGL');P.init()}catch(e){fail(e.message)}};
 if(window.THREE)return go();
 // three.js comes from the jsDelivr copy of the npm package (pinned), through the import map in the page head
 Promise.all([import('three'),import('three/addons/environments/RoomEnvironment.js')]).then(([T,R])=>{window.THREE=Object.assign({},T,{RoomEnvironment:R.RoomEnvironment});go()},()=>fail('three.js did not load'))}
if(/nogl/.test(location.hash))fail('turned off by #nogl');
else new IntersectionObserver((es,o)=>{if(es[0].isIntersecting){o.disconnect();load()}},{rootMargin:'120% 0px'}).observe(stage);
show(cur,'instant');
return {P,show,get cur(){return cur},LOOK,load};
})();
