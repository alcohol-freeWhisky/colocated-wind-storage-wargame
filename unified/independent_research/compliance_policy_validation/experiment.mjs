import fs from 'node:fs';
function experiment(pen,day,anchor){
 const read=s=>s.trim().split("\n").slice(1).map(x=>x.split(","));
 const mean=x=>x.reduce((a,b)=>a+b,0)/x.length;
 const dates=[...new Set(read(anchor).map(r=>r[0]))].sort();
 const train=dates.slice(0,30),test=dates.slice(30);
 const da={};for(const [d,h,a,b,c,e,f,rt,p] of read(anchor))(da[d]??=[]).push(+p);
 const feature={};for(const d of dates){const p=da[d];feature[d]={daMax:Math.max(...p),daSpread:Math.max(...p)-Math.min(...p)}}
 const rows=read(day).map(([site,date,i,mech,P,N,profit,gain,deficit,hours,extra_d,extra_c,rival_gain,wind_cf,price_max,price_spread])=>({site,date,i:+i,mech,N:+N,y:+deficit>1e-5?1:0,wind:+wind_cf,pmax:+price_max,spread:+price_spread,...feature[date]})).filter(x=>x.mech==="C0");
 const lag=new Map(rows.map(r=>[`${r.site}/${r.date}/${r.i}`,r.wind]));
 for(const r of rows){let j=dates.indexOf(r.date);r.lagWind=j>0&&new Date(r.date)-new Date(dates[j-1])===86400000?lag.get(`${r.site}/${dates[j-1]}/${r.i}`):undefined}
 const usable=rows.filter(r=>Number.isFinite(r.lagWind)),tr=usable.filter(r=>r.site==="Anchor"&&train.includes(r.date));
 const sigmoid=x=>1/(1+Math.exp(-Math.max(-40,Math.min(40,x))));
 function classifier(fields){
  const m=fields.map(k=>mean(tr.map(r=>r[k]))),s=fields.map((k,j)=>Math.sqrt(mean(tr.map(r=>(r[k]-m[j])**2)))||1);
  const v=r=>[1,...fields.map((k,j)=>(r[k]-m[j])/s[j])],dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
  let b=Array(fields.length+1).fill(0),xs=tr.map(v);
  for(let z=0;z<1500;z++){let g=Array(b.length).fill(0);for(let i=0;i<xs.length;i++){let e=sigmoid(dot(b,xs[i]))-tr[i].y;for(let j=0;j<g.length;j++)g[j]+=e*xs[i][j]/xs.length}b=b.map((x,j)=>x-.1*(g[j]+(j?.02*x:0)))}
  const predict=r=>sigmoid(dot(b,v(r)));
  const neg=tr.filter(r=>!r.y).map(predict).sort((a,b)=>b-a);
  const threshold=neg[Math.floor(.05*neg.length)] + 1e-10;
  function evaluate(data){
   const x=data.map(r=>({y:r.y,p:predict(r)})),pos=x.filter(r=>r.y),neg=x.filter(r=>!r.y);
   const auc=mean(pos.map(a=>mean(neg.map(b=>a.p>b.p?1:a.p===b.p?.5:0))));
   const tpr=mean(pos.map(r=>+(r.p>=threshold))),fpr=mean(neg.map(r=>+(r.p>=threshold)));
   const ppv01=.01*tpr/(.01*tpr+.99*fpr);
   return {n:x.length,positive:pos.length,auc,tpr,fpr,ppv01:Number.isFinite(ppv01)?ppv01:null,brier:mean(x.map(r=>(r.p-r.y)**2))};
  }
  return {fields,trainN:tr.length,threshold,anchorApril:evaluate(usable.filter(r=>r.site==="Anchor"&&test.includes(r.date))),vortexApril:evaluate(usable.filter(r=>r.site==="Vortex"&&test.includes(r.date)))};
 }
 const classifiers=[classifier(["pmax","spread"]),classifier(["pmax","spread","wind","N"]),classifier(["daMax","daSpread","N","lagWind"]),classifier(["daMax","daSpread"])];
 const ar=read(pen).map(([site,date,i,rate,d,net,gross])=>({site,date,i:+i,rate:+rate,d:Math.max(0,+d),gross:+gross})).filter(r=>r.site==="Anchor");
 const ids=[1,2,3,4,5],lib=new Map();
 for(const r of ar){const k=`${r.date}/${r.i}`;if(!lib.has(k))lib.set(k,[{d:0,gross:0,rate:null}]);lib.get(k).push(r)}
 const best=(d,i,p,F,q,discount=1,recover=0,fixed=0)=>{
  const eff=p*q*discount;
  const a=lib.get(`${d}/${i}`).map(r=>({...r,u:r.gross-eff*(F*r.d+(r.d>1e-5?recover*r.gross+fixed:0))}));
  const m=Math.max(...a.map(r=>r.u));return a.filter(r=>r.u>=m-1e-5).sort((a,b)=>b.d-a.d)[0];
 };
 let maxGap=0;for(const r of ar){let b=best(r.date,r.i,1,r.rate,1);maxGap=Math.max(maxGap,b.u-(r.gross-r.rate*r.d))}
 const sorted=train.map(d=>feature[d].daSpread).sort((a,b)=>a-b),cuts=[sorted[9],sorted[19]],bin=d=>+(feature[d].daSpread>cuts[0]) + +(feature[d].daSpread>cuts[1]);
 const grid=Array.from({length:20},(_,j)=>(j+1)/20);
 function allocate(cost,budget){
  const units=Math.round(20*budget);let dp=new Map([[0,{val:0,ps:[]}]]);
  for(let i=0;i<5;i++){let next=new Map();for(const [used,x] of dp)for(let j=1;j<=20&&used+j<=units;j++){const key=used+j,val=x.val+cost[i][j-1];if(!next.has(key)||val<next.get(key).val-1e-10)next.set(key,{val,ps:[...x.ps,j/20]})}dp=next}
  return dp.get(units).ps;
 }
 function evalPolicy(ds,fn,F,q,discount,recover,fixed){
  let r=ds.map(d=>{const ps=fn(d);const a=ids.map((i,j)=>best(d,i,ps[j],F,q,discount,recover,fixed));return {d:a.reduce((s,r)=>s+.922*r.d,0),n:a.filter(r=>r.d>1e-5).length,gross:a.reduce((s,r)=>s+r.gross,0),net:a.reduce((s,r)=>s+r.u,0),inspect:ps.reduce((s,p)=>s+p,0),caught:a.reduce((s,r,j)=>s+(r.d>1e-5?ps[j]*q:0),0)}});
  return Object.fromEntries(Object.keys(r[0]).map(k=>[k,mean(r.map(x=>x[k]))]));
 }
 const policy=[];
 for(const F of [100,400,1600])for(const q of [1,.5])for(const budget of [.5,1,2]){
  const discount=1,recover=0,fixed=0;
  const cost=ds=>ids.map(i=>grid.map(p=>mean(ds.map(d=>best(d,i,p,F,q,discount,recover,fixed).d))));
  const staticP=allocate(cost(train),budget),conditional=[0,1,2].map(k=>allocate(cost(train.filter(d=>bin(d)===k)),budget));
  const uniform=evalPolicy(test,()=>ids.map(()=>budget/5),F,q,discount,recover,fixed),staticRisk=evalPolicy(test,()=>staticP,F,q,discount,recover,fixed),conditionalRisk=evalPolicy(test,d=>conditional[bin(d)],F,q,discount,recover,fixed),oracle=evalPolicy(test,d=>allocate(cost([d]),budget),F,q,discount,recover,fixed);
  policy.push({F,q,budget,uniform,staticRisk,conditionalRisk,oracle,staticP,conditional});
 }
 const robustness=[];
 for(const [label,q,discount,recover,fixed] of [["base",1,1,0,0],["delay",1,.8,0,0],["evidence_loss",.5,.8,0,0],["disgorgement",.5,.8,1,0],["fixed_sanction",.5,.8,1,100]]){
  const F=400,budget=1,cost=ds=>ids.map(i=>grid.map(p=>mean(ds.map(d=>best(d,i,p,F,q,discount,recover,fixed).d))));
  const staticP=allocate(cost(train),budget),conditional=[0,1,2].map(k=>allocate(cost(train.filter(d=>bin(d)===k)),budget));
  robustness.push({label,q,discount,recover,fixed,uniform:evalPolicy(test,()=>ids.map(()=>.2),F,q,discount,recover,fixed),conditionalRisk:evalPolicy(test,d=>conditional[bin(d)],F,q,discount,recover,fixed),oracle:evalPolicy(test,d=>allocate(cost([d]),budget),F,q,discount,recover,fixed)});
 }
 return {classifiers,library:{rows:ar.length,operatorDays:lib.size,maxArchivedUtilityGap:maxGap,dates:dates.length},cuts,policy,robustness};
}
const read=p=>fs.readFileSync(new URL('../violation_drivers/'+p,import.meta.url),'utf8');
const result=experiment(read('penalty_sensitivity.csv'),read('daily.csv'),read('wind_verification/anchor_hourly.csv'));
fs.writeFileSync(new URL('results.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));
