import fs from 'node:fs';
function unzip(b64){
 const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",b=[];let v=0,n=0;for(const c of b64){let i=alphabet.indexOf(c);if(i<0)continue;v=(v<<6)|i;n+=6;if(n>=8){n-=8;b.push((v>>n)&255)}}const a=Uint8Array.from(b),dv=new DataView(a.buffer),u16=o=>dv.getUint16(o,true),u32=o=>dv.getUint32(o,true);
 if(u32(0)!==0x04034b50||u16(8)!==8)throw Error("not deflate zip");
 const size=u32(22),start=30+u16(26)+u16(28),compressed=u32(18),expected=u32(14);let pos=start*8;const out=new Uint8Array(size);let o=0;
 const bits=k=>{let x=0;for(let i=0;i<k;i++,pos++)x|=((a[pos>>3]>>(pos&7))&1)<<i;return x};
 const tree=lengths=>{let cnt=Array(16).fill(0),next=Array(16).fill(0),m=new Map(),code=0;for(const l of lengths)if(l)cnt[l]++;for(let l=1;l<=15;l++){code=(code+cnt[l-1])<<1;next[l]=code;}lengths.forEach((l,i)=>{if(l)m.set(l*65536+next[l]++,i)});return m};
 const sym=t=>{let c=0;for(let l=1;l<=15;l++){c=(c<<1)|bits(1);let k=l*65536+c;if(t.has(k))return t.get(k)}throw Error("invalid huffman")};
 const lb=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],le=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0],db=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577],de=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
 let last;do{last=bits(1);let type=bits(2);if(type===0){pos=(pos+7)&~7;let l=bits(16),nl=bits(16);if((l^nl)!==65535)throw Error("stored");for(let i=0;i<l;i++)out[o++]=bits(8);continue}let lt,dt;
 if(type===1){lt=tree(Array.from({length:288},(_,i)=>i<144?8:i<256?9:i<280?7:8));dt=tree(Array(32).fill(5))}
 else if(type===2){let hl=bits(5)+257,hd=bits(5)+1,hc=bits(4)+4,order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15],cl=Array(19).fill(0);for(let i=0;i<hc;i++)cl[order[i]]=bits(3);let ct=tree(cl),l=[];while(l.length<hl+hd){let s=sym(ct);if(s<16)l.push(s);else{let count=s===16?bits(2)+3:s===17?bits(3)+3:bits(7)+11,val=s===16?l.at(-1):0;while(count--)l.push(val)}}lt=tree(l.slice(0,hl));dt=tree(l.slice(hl));}
 else throw Error("bad type");
 for(;;){let s=sym(lt);if(s<256)out[o++]=s;else if(s===256)break;else{let k=s-257,l=lb[k]+bits(le[k]),d=sym(dt),dist=db[d]+bits(de[d]);if(dist>o)throw Error("distance");while(l--){out[o]=out[o-dist];o++}}if(o>size)throw Error("overrun")}
 }while(!last);
 let crc=0xffffffff;for(const x of out){crc^=x;for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}crc=(crc^0xffffffff)>>>0;
 if(o!==size||crc!==expected||pos>8*(start+compressed))throw Error("CRC/length mismatch "+[o,size,crc,expected]);let s="";for(let i=0;i<out.length;i+=8192)s+=String.fromCharCode(...out.slice(i,i+8192));return {s,crc,size};
}
function parse(s){
 const lines=s.trim().split(/\r?\n/),h=lines[1].split(",");
 return lines.filter(x=>x.startsWith("D,")).map(l=>{const a=l.split(",");if(a.length!==h.length)throw Error("CSV quoted field?");return Object.fromEntries(h.slice(4).map((k,i)=>[k,a[i+4]]))});
}
function analyze(data){
 const num=x=>x!==undefined&&x!==""&&Number.isFinite(+x)?+x:null;
 const ms=x=>Date.parse(x.replaceAll("/","-").replace(" ","T")+"Z");
 const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
 const quant=(a,p)=>a.length?[...a].sort((x,y)=>x-y)[Math.floor(p*(a.length-1))]:null;
 const unique=(rs,key)=>{let m=new Map(),dup=new Set();for(const r of rs){let k=key(r);if(m.has(k))dup.add(k);m.set(k,r)}for(const k of dup)m.delete(k);return [m,dup.size]};
 const out=[],coverage=[],daily=[];
 for(const [month,x] of Object.entries(data)){
  const load=x.DISPATCHLOAD.filter(r=>r.DUID==="HDWF2"&&r.INTERVENTION==="0"),price=x.DISPATCHPRICE.filter(r=>r.REGIONID==="SA1"&&r.INTERVENTION==="0"),scada=x.DISPATCH_UNIT_SCADA.filter(r=>r.DUID==="HDWF2");
  const [L,ld]=unique(load,r=>ms(r.SETTLEMENTDATE)),[P,pd]=unique(price,r=>ms(r.SETTLEMENTDATE)),[S,sd]=unique(scada,r=>ms(r.SETTLEMENTDATE));
  let rr=[],missing=0;
  for(const [t,l] of L){
   const p=P.get(t),s=S.get(t),sn=S.get(t+300000),ln=L.get(t+300000);if(!p||!s||!sn||!ln){missing++;continue}
   let target=num(l.TOTALCLEARED),initial=num(l.INITIALMW),actual=num(s.SCADAVALUE),next=num(sn.SCADAVALUE),nextInitial=num(ln.INITIALMW),price=num(p.RRP);
   if([target,initial,actual,next,nextInitial,price].some(v=>v===null)){missing++;continue}
   const avail=num(l.AVAILABILITY),uigf=num(l.UIGF),regUp=num(l.RAISEREG),regDown=num(l.LOWERREG),upCap=num(l.RAISEREGACTUALAVAILABILITY),downCap=num(l.LOWERREGACTUALAVAILABILITY);
   const enabled=[regUp,regDown,...["RAISE6SEC","RAISE60SEC","RAISE5MIN","LOWER6SEC","LOWER60SEC","LOWER5MIN","RAISE1SEC","LOWER1SEC"].map(k=>num(l[k]))].some(v=>v!==null&&v>0.01);
   rr.push({month,date:l.SETTLEMENTDATE.slice(0,10),t,target,initial,actual,next,nextInitial,price,avail,uigf,regUp,regDown,upCap,downCap,enabled,err:target-next,errSame:target-actual,errNextInitial:target-nextInitial,initialGap:initial-actual});
  }
  out.push(...rr);coverage.push({month,load:load.length,price:price.length,scada:scada.length,duplicates:[ld,pd,sd],missingOrBoundary:missing,joined:rr.length,enabled:rr.filter(r=>r.enabled).length});
 }
 const summary=r=>({n:r.length,days:new Set(r.map(x=>x.date)).size,priceMean:mean(r.map(x=>x.price)),targetMean:mean(r.map(x=>x.target)),actualMean:mean(r.map(x=>x.next)),maeNext:mean(r.map(x=>Math.abs(x.err))),maeSame:mean(r.map(x=>Math.abs(x.errSame))),maeNextInitial:mean(r.map(x=>Math.abs(x.errNextInitial))),initialScadaMAE:mean(r.map(x=>Math.abs(x.initialGap))),short5:mean(r.map(x=>+(x.err>5))),short10:mean(r.map(x=>+(x.err>10))),signedMean:mean(r.map(x=>x.err)),p95Abs:quant(r.map(x=>Math.abs(x.err)),.95),enabled: r.filter(x=>x.enabled).length,regEnabled:r.filter(x=>(x.regUp??0)>0.01||(x.regDown??0)>0.01).length,regCapabilityFlags:r.filter(x=>(x.regUp!==null&&x.upCap!==null&&x.regUp>x.upCap+.1)||(x.regDown!==null&&x.downCap!==null&&x.regDown>x.downCap+.1)).length,validRegCap:r.filter(x=>x.regUp!==null&&x.upCap!==null&&x.regDown!==null&&x.downCap!==null).length});
 const groups={all:summary(out),negative:summary(out.filter(x=>x.price<0)),nonnegative:summary(out.filter(x=>x.price>=0)),high100:summary(out.filter(x=>x.price>=100)),enabled:summary(out.filter(x=>x.enabled)),notEnabled:summary(out.filter(x=>!x.enabled))};
 for(const date of [...new Set(out.map(x=>x.date))].sort()){const rr=out.filter(x=>x.date===date);const hi=rr.filter(x=>x.price>=100),lo=rr.filter(x=>x.price<100);daily.push({date,...summary(rr),hiN:hi.length,loN:lo.length,hiShort5:mean(hi.map(x=>+(x.err>5))),loShort5:mean(lo.map(x=>+(x.err>5)))})}
 const monthSummary=Object.keys(data).map(month=>({month,...summary(out.filter(x=>x.month===month))}));
 const diffs=daily.filter(d=>d.hiN>=12&&d.loN>=12).map(d=>d.hiShort5-d.loShort5);
 let seed=6974;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};const boot=Array.from({length:5000},()=>mean(Array.from({length:diffs.length},()=>diffs[Math.floor(rnd()*diffs.length)])));
 return {coverage,groups,monthSummary,daily,withinDayHighLow:{days:diffs.length,meanDifference:mean(diffs),descriptiveInterval:[quant(boot,.025),quant(boot,.975)]}};
}
const manifest=JSON.parse(fs.readFileSync(new URL('aemo_manifest.json',import.meta.url),'utf8'));const data={};for(const f of manifest){const url='https://raw.githubusercontent.com/UNSW-CEEM/NEMOSIS/8e6c006485fd6c500c0e89ae1ce859deb9142f0b/'+f.path.split('/').map(encodeURIComponent).join('/');const res=await fetch(url);if(!res.ok)throw Error(url+' '+res.status);const zip=unzip(Buffer.from(await res.arrayBuffer()).toString('base64'));if(zip.crc!==f.crc32||zip.size!==f.uncompressed)throw Error('source mismatch');(data[f.month]??={})[f.type]=parse(zip.s);}
const result=analyze(data);fs.writeFileSync(new URL('aemo_results.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
