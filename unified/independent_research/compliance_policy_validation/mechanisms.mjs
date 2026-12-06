import fs from 'node:fs';
function physical(){
 let seed=6974;const rng=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296};const u=(a,b)=>a+(b-a)*rng(),clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
 const eta=.922,cap=(dir,P,E,s,b,x,Kout,Kin,tau)=>Math.max(0,Math.min(dir===1?P-b:P+b,dir===1?eta*s/tau-b:(E-s)/(eta*tau)+b,dir===1?Kout-x:Kin+x));
 const results=[];
 for(const prev of [.01,.1])for(const mode of ["bounded","missing","bias"]){
  const c={n:20000,pos:0,negative:0,tp:0,fp:0,tn:0,fn:0,indeterminate:0,unknown:0,positiveUnresolved:0,naiveTP:0,naiveFP:0};
  for(let j=0;j<c.n;j++){
   const P=u(5,50),E=P*u(1,4),tau=[.25,1,2][Math.floor(rng()*3)],s=u(0,E),b=u(-Math.min(P,(E-s)/(eta*tau)),Math.min(P,eta*s/tau)),x=u(0,2*P)+b,Kout=Math.max(x,0)+u(0,P),Kin=Math.max(-x,0)+u(0,P),dir=rng()<.5?1:-1,real=cap(dir,P,E,s,b,x,Kout,Kin,tau),bad=rng()<prev,H=bad?real+u(.01,.25)*P:real*u(0,1);
   const se=.025*E,be=.025*P,xe=.025*P,sm=clamp(s+u(-se,se)+(mode==="bias"?.08*E:0),0,E),bm=b+u(-be,be),xm=x+u(-xe,xe);
   const naive=cap(dir,P,E,sm,bm,xm,Kout,Kin,tau)<H-1e-9;
   if(bad)c.pos++;else c.negative++;if(naive){if(bad)c.naiveTP++;else c.naiveFP++}
   const missing=mode==="missing"&&rng()<.1;if(missing){c.unknown++;if(bad)c.positiveUnresolved++;continue}
   const sl=clamp(sm-se,0,E),sh=clamp(sm+se,0,E);
   const lo=dir===1?cap(dir,P,E,sl,bm+be,xm+xe,Kout,Kin,tau):cap(dir,P,E,sh,bm-be,xm-xe,Kout,Kin,tau);
   const hi=dir===1?cap(dir,P,E,sh,bm-be,xm-xe,Kout,Kin,tau):cap(dir,P,E,sl,bm+be,xm+xe,Kout,Kin,tau);
   if(lo>hi+1e-8)throw Error("interval reversed");
   if(mode!=="bias"&&(real<lo-1e-8||real>hi+1e-8))throw Error("true capability not enclosed");
   if(hi<H-1e-9){if(bad)c.tp++;else c.fp++}else if(lo>=H-1e-9){if(bad)c.fn++;else c.tn++}else{c.indeterminate++;if(bad)c.positiveUnresolved++}
  }
  results.push({prev,mode,...c,recall:c.tp/c.pos,falsePositiveRate:c.fp/c.negative,naiveRecall:c.naiveTP/c.pos,naiveFpr:c.naiveFP/c.negative});
 }
 return results;
}
function market(){
 const rows=[];for(const n of [5,10,25,50])for(const b of [0,.5,2,4])for(const lam of [0,20,60]){
  const p0=100,c=20,x=100/n,cap=20/n,margin=p0-c-lam;
  const r=b===0?(margin>0?cap:0):Math.max(0,Math.min(cap,(margin-b*x)/(b*(n+1))));
  const Q=n*r,p=p0-b*Q;
  const payoff=(z,others)=>p0*z-b*(others+z)*(x+z)-(c+lam)*z;
  const br=b===0?(margin>0?cap:0):Math.max(0,Math.min(cap,(margin-b*((n-1)*r+x))/(2*b)));
  const gap=payoff(br,(n-1)*r)-payoff(r,(n-1)*r);if(gap>1e-8)throw Error("not equilibrium");
  rows.push({n,b,lam,Q,price:p,netGain:n*payoff(r,(n-1)*r),gap});
 }return rows
}
const r={detector:physical(),endogenous:market()};fs.writeFileSync(new URL('mechanism_results.json',import.meta.url),JSON.stringify(r,null,2)+'\n');console.log(JSON.stringify(r,null,2));
