// Pickleball Hub build: joins src/parts into one page, inlines the content, ball path and pins, and a plain
// weekly schedule for browsers without JavaScript. three.js loads from jsDelivr only near the paddle.
import {readFileSync,writeFileSync} from 'node:fs';
const d=new URL('.',import.meta.url).pathname,rd=f=>readFileSync(d+f,'utf8');
const guard=(f,s)=>{if(/<\/script/i.test(s))throw new Error(f+' contains </script');return s};
const js=f=>`<script>\n${guard(f,rd('src/parts/'+f))}\n</script>`;
const C=JSON.parse(rd('src/content.json'));
const round=m=>({w:m.w,h:m.h,ball:m.ball.map(a=>a.map(v=>+v.toFixed(4))),pins:Object.fromEntries(Object.entries(m.pins).map(([k,a])=>[k,a.map(p=>p.map(v=>+(+v).toFixed(4)))]))});
const data=JSON.stringify({content:C,meta_d:round(JSON.parse(rd('src/meta_d.json'))),meta_p:round(JSON.parse(rd('src/meta_p.json')))}).replace(/</g,'\\u003c');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const DN=['Sundays','Mondays','Tuesdays','Wednesdays','Thursdays','Fridays','Saturdays'],ORD=['','First','Second','Third','Fourth'];
const t=hm=>{let [h,m]=hm.split(':').map(Number);const ap=h>=12?'PM':'AM';h=h%12||12;return m?`${h}:${String(m).padStart(2,'0')} ${ap}`:`${h} ${ap}`};
const when=s=>s.days?(s.days.length===7?'Every day':s.days.map(x=>DN[x]).join(', ')):s.nth?`${ORD[s.nth[0]]} ${DN[s.nth[1]].slice(0,-1)} of the month`:`Last ${DN[s.last].slice(0,-1)} of the month`;
const staticEvents=`<noscript>${C.sessions.map(s=>`<li class="card"><div class="dt" aria-hidden="true"><span>${esc(s.type==='tournament'?'Monthly':'Weekly')}</span><b>${esc(t(s.start).split(' ')[0])}</b><span>${esc(t(s.start).split(' ')[1])}</span></div><div><h3>${esc(s.title)}</h3><p class="tm">${esc(when(s))}, ${t(s.start)} to ${t(s.end)} · ${esc(s.court)}</p><div class="tags"><span class="tag">${esc(s.level)}</span></div></div></li>`).join('')}</noscript>`;
let html=rd('src/parts/a_page.html');
for(const m of ['<!--DATA-->','<!--VENDOR-->','<!--STATIC-EVENTS-->'])if(!html.includes(m))throw new Error('missing '+m);
html=html.replace('<!--STATIC-EVENTS-->',()=>staticEvents)
 .replace('<!--DATA-->',()=>`<script type="application/json" id="ph-data">${data}</script>`)
 .replace('<!--VENDOR-->',()=>`<script>/* Lenis (MIT), smooth wheel scrolling on PC */\n${guard('lenis',rd('vendor/lenis.min.js'))}\n</script>\n`+['b_core.js','c_builder.js','e_harness.js'].map(js).join('\n'))+'\n</body>\n</html>\n';
writeFileSync(d+'dist/index.html',html);
console.log('dist/index.html',(html.length/1024).toFixed(0)+' KB');
