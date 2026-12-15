// Read existing aggregates only; no data downloads, training or test execution.
// Run from repository root: node docs/research/S3_aggregate_check.js
const fs=require("node:fs");
const read=n=>JSON.parse(fs.readFileSync("docs/research/"+n+".json","utf8"));
const audit=(v,f,freeze)=>{
 const key=r=>[r.model,r.view??null,r.augmentation??null].join("|");
 const assert=(x,m)=>{if(!x)throw Error(m)};
 let checks=0;const ck=(x,m)=>{checks++;assert(x,m)};
 const expected=["clean","clip2","clip4","no_gyro","no_speed"];
 const close=(a,b)=>Math.abs(a-b)<1e-10;
 for(const [j,s] of [[v,"validation"],[f,"test"]]){
  const count=j[s].class_counts,p=count[0],n=count[1]+count[2];
  ck(p+n===j[s].rows,s+" class count");
  ck(j.results.length===11&&new Set(j.results.map(key)).size===11,s+" configs");
  ck(j[s].shards.reduce((a,r)=>a+r.rows,0)===j[s].rows,s+" shard rows");
  for(const cls of ["0","1","2"])ck(j[s].shards.reduce((a,r)=>a+(r.class_counts[cls]||0),0)===count[cls],s+" shard class counts");
  for(const r of j.results){
   ck(Object.keys(r.conditions).sort().join()===expected.slice().sort().join(),key(r)+" conditions");
   for(const c of expected){
    const m=r.conditions[c];ck([m.tp,m.fp,m.fn,m.tn].every(x=>Number.isInteger(x)&&x>=0),c+" nonnegative integers");
    ck(m.tp+m.fn===p&&m.fp+m.tn===n,c+" denominators");
    ck(close(m.recall,m.tp/p)&&close(m.fpr,m.fp/n),c+" rates");
    ck([m.ap,m.roc_auc,m.recall,m.fpr,m.near_miss_fpr,m.normal_fpr].every(x=>Number.isFinite(x)&&x>=0&&x<=1),c+" metric range");
    ck(Math.abs(m.near_miss_fpr*count[1]+m.normal_fpr*count[2]-m.fp)<1e-7,c+" subgroup false positives");
   }
   if(r.mean_stress_ap!=null)ck(close(r.mean_stress_ap,expected.slice(1).reduce((a,c)=>a+r.conditions[c].ap,0)/4),"stress average");
  }
 }
 ck(f.revision===v.revision&&v.revision===freeze.revision,"revision");
 ck(v.event_id_overlap===0&&f.event_id_overlap===0,"reported overlap");
 ck(freeze.models.length===11,"frozen count");
 ck(JSON.stringify(v.train.class_counts)===JSON.stringify(f.train.class_counts)&&v.train.rows===f.train.rows,"train totals");
 for(let i=0;i<11;i++){const a=v.results[i],b=f.results[i],c=freeze.models[i];ck(key(a)===key(b)&&key(b)===key(c),"config identity");ck(a.threshold===b.threshold&&b.threshold===c.threshold,"frozen threshold")}
 const clean=v.results.reduce((a,r)=>a.conditions.clean.ap>r.conditions.clean.ap?a:r);
 const stress=v.results.filter(r=>r.mean_stress_ap!=null).reduce((a,r)=>a.mean_stress_ap>r.mean_stress_ap?a:r);
 ck(key(clean)==="hist_tree|fusion|false"&&key(stress)==="hist_tree|fusion|true","validation selection");
 ck(f.results[0].conditions.clip2.recall===0&&freeze.models[0].threshold>Math.sqrt(8),"clipped peak threshold");
 const totals=[0,1,2].map(k=>v.train.class_counts[k]+v.validation.class_counts[k]+f.test.class_counts[k]);ck(totals.reduce((a,b)=>a+b,0)===189303,"release total");
 return {checks,validationRows:55,testRows:55,totals,primary:key(stress),secondary:key(clean)};
};
console.log(JSON.stringify(audit(read("s2_vzcrash_aggregate"),read("s2_final_aggregate"),read("s2_final_freeze")),null,2));
