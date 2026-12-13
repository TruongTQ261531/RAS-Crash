// P02.7 finite analytical verification. No external data. Run: node docs/research/P02_7_analytical_check.js
let checks=0,bounded=0,differences=0,violations=0;
for(let r=1;r<=5;r++)for(let p=-8;p<=8;p++)for(let x=-10;x<=10;x++){
 const y=Math.max(-r,Math.min(r,x));
 const d=y===r?Math.max(r-p,0):y===-r?Math.max(p+r,0):Math.abs(y-p);
 checks++;if(d>Math.abs(x-p))violations++;
 if(Math.abs(p)<=r){bounded++;if(d!==Math.abs(y-p))differences++;}
}
let windows=0,errors=0;const H=3,r=2,vals=Array.from({length:2*H+1},(_,i)=>i-H);
const interval=y=>y===null?[-H,H]:y===r?[r,H]:y===-r?[-H,-r]:[y,y];
const bounds=(p,[a,b])=>[Math.max(a-p,p-b,0),Math.max(Math.abs(a-p),Math.abs(b-p))];
for(const y1 of [null,-2,-1,0,1,2])for(const y2 of [null,-2,-1,0,1,2])for(let p1=-4;p1<=4;p1++)for(let p2=-4;p2<=4;p2++){
 const i1=interval(y1),i2=interval(y2),b1=bounds(p1,i1),b2=bounds(p2,i2);
 const scores=vals.filter(x=>x>=i1[0]&&x<=i1[1]).flatMap(x=>vals.filter(z=>z>=i2[0]&&z<=i2[1]).map(z=>Math.abs(x-p1)+2*Math.abs(z-p2)));
 windows++;if(Math.min(...scores)!==b1[0]+2*b2[0]||Math.max(...scores)!==b1[1]+2*b2[1])errors++;
}
console.log(JSON.stringify({scalarChecks:checks,boundedPredictionChecks:bounded,boundedDifferences:differences,lowerBoundViolations:violations,twoSampleCases:windows,extremaMismatches:errors}));
if(differences||violations||errors)throw Error("Analytical check failed");
