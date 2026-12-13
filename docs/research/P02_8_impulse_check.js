// Finite analytical check; no external data. node docs/research/P02_8_impulse_check.js
const r=2,H=5,obs=[null,-2,-1,0,1,2],vals=Array.from({length:11},(_,i)=>i-5);
const I=y=>y===null?[-H,H]:y===r?[r,H]:y===-r?[-H,-r]:[y,y];
let n=0,empty=0,tight=0,err=0;
for(const y of obs)for(const z of obs)for(let v=-10;v<=10;v++)for(let e=0;e<=2;e++){
 const a=I(y),b=I(z),lo=a[0]+b[0],hi=a[1]+b[1],l=Math.max(lo,v-e),u=Math.min(hi,v+e);
 const possible=vals.filter(x=>x>=a[0]&&x<=a[1]).flatMap(x=>vals.filter(t=>t>=b[0]&&t<=b[1]).map(t=>x+t)).filter(s=>s>=v-e&&s<=v+e);
 n++;if(l>u)empty++;else if(u-l<hi-lo)tight++;
 if((l>u)!==(possible.length===0)||possible.length&&(Math.min(...possible)!==l||Math.max(...possible)!==u))err++;
}
console.log(JSON.stringify({cases:n,incompatible:empty,strictlyNarrowed:tight,extremaMismatches:err}));if(err)throw Error("Mismatch");
