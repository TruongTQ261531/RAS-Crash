// P02.10 aggregate-only audit; run from repository root: node docs/research/P02_10_aggregate_audit.js
// Numeric plain CSV produced by r2a.py; intentionally no external data access.
const fs=require("node:fs");
const read=n=>{const [h,...lines]=fs.readFileSync("docs/research/r2a_"+n+".csv","utf8").trim().split(/\r?\n/);const keys=h.split(",");return lines.map(l=>Object.fromEntries(l.split(",").map((v,i)=>[keys[i],v===""?null:Number.isNaN(Number(v))?v:Number(v)])));};
const o=read("outcomes"),d=read("order"),m=read("matched");
const key=(r,ks)=>ks.map(k=>r[k]).join("|");
const ks=["hz","k","rail_g","order","rule","mode","deadline_ms"],ds=ks.filter(x=>x!=="order");
const idx=new Map(o.map(r=>[key(r,ks),r]));let err=[],checks=0;
const ck=(v,msg)=>{checks++;if(!v)err.push(msg)};
const eq=(a,b)=>Math.abs(a-b)<.0002;
for(const r of o){const q=2000/r.hz,start=(r.k+(r.rule!=="peak"?1:0))*q,end=50+2*r.deadline_ms;const counts=Array(q).fill(0);for(let i=Math.max(50,start);i<=end;i++)counts[i%q]++;const av=counts.filter(x=>x>0).length;
ck(r.phases===q&&r.available===av&&r.min_n===Math.min(...counts)&&r.max_n===Math.max(...counts),"geometry "+key(r,ks));
if(av){ck(r.hit_all<=r.hit_avg&&r.hit_avg<=r.hit_any&&r.hit_any<=180&&r.hit_all>=0,"bounds");ck(r.phase_min<=r.hit_avg&&r.hit_avg<=r.phase_max,"phase");ck(r.hit_avg+r.early<=180.0001,"latch");const native=idx.get(key({...r,hz:2000,k:0,rail_g:0,order:"native"},ks));ck(eq(r.hit_avg,native.hit_avg*av/q-r.lost+r.gained),"discordance");ck(r.normal>=0&&r.normal<=2756&&r.random>=0&&r.random<=250&&r.obstacle>=0&&r.obstacle<=100,"normal");if(r.hit_avg>0)ck(r.alarm_min>=r.first_min&&r.alarm_min<=r.alarm_median&&r.alarm_median<=r.alarm_p90&&r.alarm_p90<=r.deadline_ms,"time");}else ck(r.hit_avg===null&&r.hit_all===null&&r.hit_any===null,"unavailable");}
for(const r of d){const a=idx.get(key({...r,order:"before"},ks)),b=idx.get(key({...r,order:"after"},ks));ck(!!a&&!!b&&a.available>0&&eq(a.hit_avg-b.hit_avg,r.before_only-r.after_only),"order delta");ck(r.reversal<=r.switch_sources&&r.switch_sources<=180&&r.before_only>=0&&r.after_only>=0,"order bounds");}
for(const r of m){ck(r.kept<=180&&r.reversal<=Math.min(r.before_only_any,r.after_only_any,r.kept)&&r.unique_reversal<=r.reversal&&r.unique_cross<=r.interior_cross&&r.unique_cross<=r.unshared_prefix,"matched bounds");ck(r.before_avg<=r.kept&&r.after_avg<=r.kept,"matched average");ck(r.pre_n+r.post_n>0&&r.phase_count<=2000/r.hz,"matched phase");}
const local=o.filter(r=>r.mode==="local"&&r.rule==="paired_peak"&&r.hz!==2000&&r.available>0);
const pairs=local.map(p=>({p,j:idx.get(key({...p,rule:"jerk"},ks))}));
const summary=[12,50].map(deadline=>{const a=pairs.filter(x=>x.p.deadline_ms===deadline);return {deadline,pairs:a.length,peakBetterAll:a.filter(x=>x.p.hit_all>x.j.hit_all).length,jerkBetterAll:a.filter(x=>x.j.hit_all>x.p.hit_all).length,ties:a.filter(x=>x.j.hit_all===x.p.hit_all).length,peakBetterMean:a.filter(x=>x.p.hit_avg>x.j.hit_avg).length,jerkBetterMean:a.filter(x=>x.j.hit_avg>x.p.hit_avg).length,meanTie:a.filter(x=>x.j.hit_avg===x.p.hit_avg).length};});
const early=pairs.filter(({p,j})=>p.deadline_ms===12&&j.hit_all>p.hit_all);
const unique=[idx.size,new Set(d.map(r=>key(r,ds))).size,new Set(m.map(r=>key(r,["hz","k","rail_g","quantile"]))).size];
console.log(JSON.stringify({counts:[o.length,d.length,m.length],unique,checks,errors:err,summary,jerkEarlyWins:early.length,jerkEarlyWinsLowerPremature:early.filter(({p,j})=>j.early<p.early).length,jerkEarlyWinsNoMoreNormal:early.filter(({p,j})=>j.normal<=p.normal).length,peakFixedUnavailable:o.filter(r=>r.rule==="peak"&&r.mode==="fixed"&&r.hz!==2000&&!r.available).length,peakFixedAfterUnderRail:o.filter(r=>r.rule==="peak"&&r.mode==="fixed"&&r.order==="after"&&r.available&&r.rail_g*9.80665<r.threshold).length,matchedQuantiles:[.9,.95,.99].map(q=>({q,nonzero:m.filter(r=>r.quantile===q&&r.reversal>0).length,total:m.filter(r=>r.quantile===q).length,max:Math.max(...m.filter(r=>r.quantile===q).map(r=>r.reversal))}))},null,2));
if(err.length||unique.some((v,i)=>v!==[o,d,m][i].length))process.exitCode=1;
