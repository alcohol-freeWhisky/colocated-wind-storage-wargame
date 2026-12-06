import fs from 'node:fs';
const read=(p)=>fs.readFileSync(new URL('../violation_drivers/'+p,import.meta.url),'utf8').trim().split('\n').slice(1).map(l=>l.split(','));
const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
const rows=read('daily.csv').map(([site,date,operator,mech,P,N,profit,gain,deficit,hours,extra_d,extra_c,rival_gain,wind_cf,price_max,price_spread])=>({site,date,i:+operator,mech,N:+N,y:+deficit>1e-5?1:0,wind:+wind_cf,pmax:+price_max,spread:+price_spread,gain:+gain})).filter(x=>x.site==='Anchor'&&x.mech==='C0');
const day={};for(const [d,h,w1,w2,w3,w4,w5,rt,da] of read('wind_verification/anchor_hourly.csv'))(day[d]??=[]).push(+da);
for(const r of rows){r.daMax=Math.max(...day[r.date]);r.daSpread=r.daMax-Math.min(...day[r.date]);}
const train=rows.filter(r=>r.date<'2025-04-01'),test=rows.filter(r=>r.date>='2025-04-01');
function fit(fields){
 const m=fields.map(k=>avg(train.map(r=>r[k]))),s=fields.map((k,j)=>Math.sqrt(avg(train.map(r=>(r[k]-m[j])**2)))||1);
 const vector=r=>[1,...fields.map((k,j)=>(r[k]-m[j])/s[j])],xs=train.map(vector);
 let b=Array(fields.length+1).fill(0);const sig=x=>1/(1+Math.exp(-Math.max(-40,Math.min(40,x)))),dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
 for(let z=0;z<1500;z++){let g=Array(b.length).fill(0);for(let i=0;i<xs.length;i++){let e=sig(dot(b,xs[i]))-train[i].y;for(let j=0;j<g.length;j++)g[j]+=e*xs[i][j]/xs.length}b=b.map((x,j)=>x-.1*(g[j]+(j?0.02*x:0)))}
 const ranked=test.map(r=>({y:r.y,p:sig(dot(b,vector(r)))})).sort((a,b)=>b.p-a.p),pos=ranked.filter(r=>r.y),neg=ranked.filter(r=>!r.y);
 const auc=avg(pos.map(a=>avg(neg.map(b=>a.p>b.p?1:a.p===b.p?.5:0)))),tp=ranked.slice(0,30).reduce((s,r)=>s+r.y,0);
 return {fields,auc,brier:avg(ranked.map(r=>(r.p-r.y)**2)),top30TP:tp,precision:tp/30,recall:tp/pos.length};
}
const models=[fit(['pmax','spread']),fit(['pmax','spread','wind','N']),fit(['daMax','daSpread']),fit(['daMax','daSpread','N'])];
const A=read('penalty_sensitivity.csv').map(([site,date,operator,penalty,deficit,net,gross])=>({site,date,i:+operator,rate:+penalty,d:+deficit,net:+net,gross:+gross})).filter(x=>x.site==='Anchor');
const dates=[...new Set(A.map(x=>x.date))].sort(),tr=dates.slice(0,30),te=dates.slice(30),ids=[1,2,3,4,5],by=new Map(A.map(x=>[[x.date,x.i,x.rate].join('/'),x]));
const get=(d,i,r)=>by.get([d,i,r].join('/'));
const scores=(lo,hi)=>ids.map(i=>({i,s:avg(tr.map(d=>get(d,i,lo).d-get(d,i,hi).d))})).sort((a,b)=>b.s-a.s);
const totals=rr=>({shortfall:rr.reduce((s,x)=>s+x.d*.922,0),active:rr.filter(x=>x.d>1e-5).length,net:rr.reduce((s,x)=>s+x.net,0),gross:rr.reduce((s,x)=>s+x.gross,0)});
const mean=out=>Object.fromEntries(Object.keys(out[0]).map(k=>[k,avg(out.map(x=>x[k]))]));
const uniform=(rate,ds=te)=>mean(ds.map(d=>totals(ids.map(i=>get(d,i,rate)))));
function policies(lo,hi,count){
 const ranking=scores(lo,hi);
 const targeted=mean(te.map((d,j)=>totals(ids.map(i=>get(d,i,ranking.findIndex(x=>x.i===i)<count(j)?hi:lo)))));
 const random=mean(te.map((d,j)=>{const l=totals(ids.map(i=>get(d,i,lo))),h=totals(ids.map(i=>get(d,i,hi))),f=count(j)/5;return Object.fromEntries(Object.keys(l).map(k=>[k,(1-f)*l[k]+f*h[k]]))}));
 return {ranking,targeted,random};
}
const output={trainN:train.length,testN:test.length,testPositive:test.filter(r=>r.y).length,models,uniform25:uniform(25),uniform100:uniform(100),equalBudget25:policies(0,50,j=>2+j%2),higherBaseline:policies(100,400,()=>1),fullSample:[0,5,10,25,50,100,400,1600].map(r=>[r,uniform(r,dates)])};
fs.writeFileSync(new URL('screen_enforce_results.json',import.meta.url),JSON.stringify(output,null,2)+'\n');
console.log(JSON.stringify(output,null,2));
