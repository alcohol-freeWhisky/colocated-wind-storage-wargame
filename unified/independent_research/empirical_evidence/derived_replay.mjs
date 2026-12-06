// Recompute descriptive derived-table statistics (Node >=18; run with internet access).
const ref="87159d76237b3c96dd163a33024ae6678dafadb9";
const base="https://raw.githubusercontent.com/kwwaleszczynski-del/nem-battery-behaviour/"+ref+"/results/";
const csv=s=>{const lines=s.trim().split(/\r?\n/);const parse=x=>[...x.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map(m=>m[1]!==undefined?m[1].replace(/""/g,'"'):m[2]);const h=parse(lines.shift());return lines.map(l=>Object.fromEntries(parse(l).map((v,i)=>[h[i],v])))};
const get=async p=>{const r=await fetch(base+p);if(!r.ok)throw Error(r.status+" "+p);return csv(await r.text())};
const [f,d]=await Promise.all([get("fleet_summary.csv"),get("daily_selected.csv")]);
const med=x=>{const a=x.slice().sort((a,b)=>a-b),i=Math.floor(a.length/2);return a.length%2?a[i]:(a[i-1]+a[i])/2};
console.log(JSON.stringify({fleet_units:f.length,duration_h_range:[Math.min(...f.map(r=>+r.duration_h)),Math.max(...f.map(r=>+r.duration_h))],median_duration_h:med(f.map(r=>+r.duration_h)),median_fcas_share:med(f.map(r=>+r.fcas_share)),median_observed_throughput_ratio:med(f.map(r=>+r.observed_rte)),selected_daily_rows:d.length,selected_daily_units:[...new Set(d.map(r=>r.duid))],valid_daily_rows:d.filter(r=>+r.valid_share>=.99&&+r.n_intervals===288).length,fpr_zero_event_sample_sizes:Object.fromEntries([.01,.005,.001,.0001].map(p=>[p,Math.ceil(Math.log(.05)/Math.log(1-p))]))},null,2));
