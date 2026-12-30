// 圖表工具：不依賴外部套件，全部畫成 SVG
const C={a:'var(--s1)',b:'var(--s2)',m:'var(--mute)',l:'var(--line)'};
const tip=document.getElementById('tip');
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function hook(root){root.querySelectorAll('[data-t]').forEach(e=>{
  const show=(x,y)=>{tip.textContent=e.dataset.t;tip.style.opacity=1;const w=tip.offsetWidth,h=tip.offsetHeight;tip.style.left=Math.max(6,Math.min(x+14,innerWidth-w-8))+'px';tip.style.top=Math.max(6,y-h-10)+'px'};
  e.addEventListener('mousemove',v=>show(v.clientX,v.clientY));
  e.addEventListener('focus',()=>{const r=e.getBoundingClientRect();show(r.right,r.top)});
  for(const n of ['mouseleave','blur'])e.addEventListener(n,()=>tip.style.opacity=0)})}
const legend=it=>'<div class="legend">'+it.map(([c,t])=>`<span><i style="background:${c}"></i>${esc(t)}</span>`).join('')+'</div>';
function nice(max){const p=10**Math.floor(Math.log10(max||1));for(const k of [1,2,2.5,5,10])if(max<=k*p)return k*p;return max}
function put(id,h){const e=document.getElementById(id);if(e){e.innerHTML=h;hook(e)}}
// 橫條圖：rows=[{label,vals:[],tip}]，series=[[顏色,名稱]]
function hbar(id,rows,series,fmt=v=>v){const L=190,W=760,k=series.length,bh=k>1?11:16,row=k*(bh+2)+12,H=rows.length*row+6,mx=Math.max(...rows.flatMap(r=>r.vals),1);
  let g='';rows.forEach((r,i)=>{const y=i*row+6;g+=`<text x="${L-10}" y="${y+(k*(bh+2))/2+4}" text-anchor="end">${esc(r.label)}</text>`;
    r.vals.forEach((v,j)=>{const w=v/mx*(W-L-70),yy=y+j*(bh+2);g+=`<rect x="${L}" y="${yy}" width="${Math.max(w,v?1.5:0)}" height="${bh}" rx="3" fill="${series[j][0]}"/><text class="val" x="${L+w+6}" y="${yy+bh-1}">${fmt(v)}</text>`});
    g+=`<rect x="0" y="${y-4}" width="${W}" height="${row-2}" fill="transparent" data-t="${esc(r.tip)}"/>`});
  put(id,(k>1?legend(series):'')+`<svg viewBox="0 0 ${W} ${H}" role="img">${g}</svg>`)}
// 分組分布：兩組各自換算成組內百分比，人數不同也能比較
function dist(id,d){const W=760,H=310,L=46,B=52,T=10,n=d.cats.length,pc=d.counts.map((c,g)=>c.map(v=>v/d.n[g]*100)),mx=nice(Math.max(...pc.flat())),bw=(W-L-8)/n,y=v=>H-B-(v/mx)*(H-B-T),st=n>10?3:1;let g='';
  for(let i=0;i<=4;i++){const v=mx*i/4;g+=`<line x1="${L}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="${C.l}"/><text x="${L-6}" y="${y(v)+4}" text-anchor="end">${+v.toFixed(2)}%</text>`}
  d.cats.forEach((c,i)=>{const x=L+i*bw+4,w=Math.min((bw-8)/2,46),x0=x+(bw-8-2*w)/2;[0,1].forEach(j=>g+=`<rect x="${x0+j*w}" y="${y(pc[j][i])}" width="${Math.max(w-2,1)}" height="${H-B-y(pc[j][i])}" rx="2" fill="${j?C.b:C.a}"/>`);
    if(i%st==0)g+=`<text x="${x+(bw-8)/2}" y="${H-B+18}" text-anchor="middle">${esc(c)}</text>`;
    const rate=d.counts[1][i]/(d.counts[0][i]+d.counts[1][i])*100;
    g+=`<rect x="${L+i*bw}" y="${T}" width="${bw}" height="${H-B-T}" fill="transparent" data-t="${esc(`${d.label}：${c}\n無 CHD ${d.counts[0][i]} 人（${pc[0][i].toFixed(1)}%）\n有 CHD ${d.counts[1][i]} 人（${pc[1][i].toFixed(1)}%）\n此區間 CHD 比例 ${isNaN(rate)?'—':rate.toFixed(1)+'%'}`)}"/>`});
  g+=`<text x="${(W+L)/2}" y="${H-8}" text-anchor="middle">${esc(d.label)}</text>`;
  put(id,legend([[C.a,`無 CHD（n=${d.n[0]}，平均 ${d.mean[0]}）`],[C.b,`有 CHD（n=${d.n[1]}，平均 ${d.mean[1]}）`]])+`<svg viewBox="0 0 ${W} ${H}" role="img">${g}</svg><p class="meta">縱軸為組內百分比；此欄缺值 ${d.missing} 筆未畫入。</p>`)}
function distPicker(sel,id,D){const s=document.getElementById(sel);if(!s)return;s.innerHTML=Object.entries(D).map(([k,v])=>`<option value="${k}">${esc(v.label)}</option>`).join('');s.onchange=()=>dist(id,D[s.value]);s.onchange()}
// 折線／散點座標圖：pts=[{x,y,t,c}]，line=[[x,y]]
function xy(id,o){const W=o.w||760,H=o.h||340,L=62,B=46,T=14,R=16,[x0,x1]=o.xr,[y0,y1]=o.yr,X=v=>L+(v-x0)/(x1-x0)*(W-L-R),Y=v=>H-B-(v-y0)/(y1-y0)*(H-B-T);let g='';
  o.yt.forEach(v=>g+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.l}"/><text x="${L-8}" y="${Y(v)+4}" text-anchor="end">${o.yf?o.yf(v):v}</text>`);
  o.xt.forEach(v=>g+=`<text x="${X(v)}" y="${H-B+18}" text-anchor="middle">${o.xf?o.xf(v):v}</text>`);
  (o.lines||[]).forEach(l=>g+=`<polyline fill="none" stroke="${l.c}" stroke-width="${l.w||2}" stroke-linejoin="round" points="${l.p.map(p=>X(p[0])+','+Y(p[1])).join(' ')}"/>`);
  (o.pts||[]).forEach(p=>{if(p.lo!==undefined)g+=`<line x1="${X(p.x)}" x2="${X(p.x)}" y1="${Y(p.lo)}" y2="${Y(p.hi)}" stroke="${p.c}" stroke-width="2"/>`;
    if(p.r!==0)g+=`<circle cx="${X(p.x)}" cy="${Y(p.y)}" r="5" fill="${p.c}" stroke="var(--card)" stroke-width="2"/>`;
    g+=`<circle cx="${X(p.x)}" cy="${Y(p.y)}" r="13" fill="transparent" ${p.r===0?'':'tabindex="0"'} data-t="${esc(p.t)}"/>`});
  g+=`<text x="${(L+W-R)/2}" y="${H-8}" text-anchor="middle">${esc(o.xl)}</text><text transform="translate(13 ${(H-B+T)/2}) rotate(-90)" text-anchor="middle">${esc(o.yl)}</text>`;
  put(id,(o.legend?legend(o.legend):'')+`<svg viewBox="0 0 ${W} ${H}" role="img" style="max-width:${W}px;margin:auto">${g}</svg>`)}
// 章節切換
const tabs=[...document.querySelectorAll('nav button')];
function go(id){document.querySelectorAll('main>section').forEach(s=>s.hidden=s.id!==id);tabs.forEach(b=>b.setAttribute('aria-selected',b.dataset.s===id))}
if(tabs.length){tabs.forEach(b=>b.onclick=()=>{go(b.dataset.s);history.replaceState(null,'','#'+b.dataset.s)});const h=location.hash.slice(1);go(tabs.some(b=>b.dataset.s===h)?h:tabs[0].dataset.s)}
if(typeof DATA.init==='string')window[DATA.init]();
function initDescribe(){hbar('c-miss',DATA.missing.map(m=>({label:m.label,vals:[m.n],tip:`${m.label}\n缺值 ${m.n} 筆（${m.pct}%）`})),[[C.a,'缺值']]);distPicker('pick','c-dist',DATA.dist)}
function initFinal(){
  hbar('c-miss',DATA.missing.map(m=>({label:m.label,vals:[m.before,m.after],tip:`${m.label}\n清理前缺值 ${m.before}\n清理後缺值 ${m.after}`})),[[C.a,'清理前'],[C.b,'清理後']]);
  distPicker('pick','c-dist',DATA.dist);
  hbar('c-rows',DATA.rows.map(r=>({label:r.label,vals:[r.n],tip:`${r.label}：${r.n} 列`})),[[C.a,'列數']]);
  const R=DATA.rounds,ys=R.map(r=>r.metric),lo=Math.floor((Math.min(...ys)-.002)*200)/200,hi=Math.ceil((Math.max(...ys)+.001)*200)/200,yt=[];for(let v=lo;v<=hi+1e-9;v+=.005)yt.push(+v.toFixed(3));
  const best=[];let b=R[0].metric;R.forEach((r,i)=>{if(i)best.push([r.i,b]);if(r.status==='keep')b=r.metric;best.push([r.i,b])});
  xy('c-loop',{xr:[-.4,R.length-.6],yr:[lo,hi],xt:R.map(r=>r.i),yt,yf:v=>v.toFixed(3),xl:'輪次（0 = 基準）',yl:'5-fold CV AUC',lines:[{p:best,c:C.a}],pts:R.map(r=>({x:r.i,y:r.metric,c:r.status==='discard'?C.m:C.a,t:`第 ${r.i} 輪：${r.zh}\nCV AUC ${r.metric.toFixed(6)}\n${r.desc}`})),legend:[[C.a,'基準／保留（線為目前最佳）'],[C.m,'放棄']]});
  const F=DATA.folds,fv=[...F.baseline,...F.final],f0=Math.floor(Math.min(...fv)*50)/50,f1=Math.ceil(Math.max(...fv)*50)/50,ft=[];for(let v=f0;v<=f1+1e-9;v+=.02)ft.push(+v.toFixed(2));
  xy('c-fold',{h:300,xr:[.5,5.5],yr:[f0,f1],xt:[1,2,3,4,5],yt:ft,yf:v=>v.toFixed(2),xf:v=>'第 '+v+' 折',xl:'交叉驗證的折',yl:'AUC',lines:F.final.map((f,i)=>({p:[[i+1,F.baseline[i]],[i+1,f]],c:C.m,w:2})),pts:F.final.flatMap((f,i)=>{const t=`第 ${i+1} 折\n基準 ${F.baseline[i].toFixed(4)}\n最終 ${f.toFixed(4)}\n差 ${(f-F.baseline[i]).toFixed(4)}`;return[{x:i+1,y:F.baseline[i],c:C.m,t},{x:i+1,y:f,c:C.a,t}]}),legend:[[C.m,'基準'],[C.a,'最終模型']]});
  const t=DATA.test,k=[0,.2,.4,.6,.8,1];
  xy('c-roc',{w:520,h:440,xr:[0,1],yr:[0,1],xt:k,yt:k,xl:'1 − 特異度（偽陽性率）',yl:'敏感度（真陽性率）',lines:[{p:[[0,0],[1,1]],c:C.m,w:1},{p:t.roc.map(r=>[r[0],r[1]]),c:C.a}],pts:t.roc.filter((_,i)=>i%Math.ceil(t.roc.length/45)===0).map(r=>({x:r[0],y:r[1],r:0,c:'transparent',t:`偽陽性率 ${(r[0]*100).toFixed(1)}%\n敏感度 ${(r[1]*100).toFixed(1)}%`})),legend:[[C.a,'最終模型（test）'],[C.m,'隨機猜測']]});
  const m=nice(Math.max(...t.calibration.flatMap(c=>[c.pred,c.obs]))),q=[0,.25,.5,.75,1].map(v=>v*m),pf=v=>+(v*100).toFixed(1)+'%';
  xy('c-cal',{w:520,h:400,xr:[0,m],yr:[0,m],xt:q,yt:q,xf:pf,yf:pf,xl:'平均預測風險',yl:'實際 CHD 比例',lines:[{p:[[0,0],[m,m]],c:C.m,w:1}],pts:t.calibration.map((c,i)=>({x:c.pred,y:c.obs,c:C.a,t:`第 ${i+1} 組（n=${c.n}）\n預測 ${pf(c.pred)}\n實際 ${pf(c.obs)}`})),legend:[[C.a,'依預測風險分成 5 組'],[C.m,'完全校準']]})}
