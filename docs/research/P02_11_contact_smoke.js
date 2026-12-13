// P02.11 original 1-D contact physics smoke. No dependencies, no dataset.
// Run: node docs/research/P02_11_contact_smoke.js
// Technical numerical verification only. NOT validated vehicle crash data.
function sim(m1,m2,k,u,z,h){
 const mu=m1*m2/(m1+m2), c=2*z*Math.sqrt(k*mu);
 const force=(x,w)=>x>=0?k*x+c*Math.max(w,0):0;
 const f=y=>{const [x,v1,v2]=y,w=v1-v2,F=force(x,w);return [w,-F/m1,F/m2,x>=0?c*Math.max(w,0)**2:0,F]};
 const add=(a,b,s)=>a.map((v,i)=>v+s*b[i]);let y=[0,u,0,0,0],t=0,peak=0,maxE=0,maxP=0,dur=null;
 const E0=.5*m1*u*u,P0=m1*u;
 while(t<.5-1e-12){const old=y;let a=f(y),b=f(add(y,a,h/2)),d=f(add(y,b,h/2)),e=f(add(y,d,h));y=y.map((v,i)=>v+h*(a[i]+2*b[i]+2*d[i]+e[i])/6);t+=h;
 const [x,v1,v2,loss,J]=y;peak=Math.max(peak,force(x,v1-v2)/m1,force(old[0],old[1]-old[2])/m1);
 maxE=Math.max(maxE,Math.abs(.5*m1*v1*v1+.5*m2*v2*v2+.5*k*Math.max(x,0)**2+loss-E0)/E0);
 maxP=Math.max(maxP,Math.abs(m1*v1+m2*v2-P0)/P0);
 if(dur===null&&x<0&&old[0]>=0)dur=t-h+h*old[0]/(old[0]-x);
 }
 return {dur,peak,dv:y[1]-u,restitution:(y[2]-y[1])/u,energy:maxE,momentum:maxP,impulse:Math.abs(y[4]+m1*(y[1]-u))/(m1*u),analyticDuration:Math.PI*Math.sqrt(mu/k)};
}
let n=0,maxE=0,maxP=0,maxJ=0,maxD=0,maxV=0,maxElasticD=0,maxElasticR=0,minDur=Infinity,maxDur=0,minR=1,maxR=0;const examples=[];
for(const k of [1e5,3e5,9e5])for(const u of [5,10,15])for(const z of [0,.2,.5]){const a=sim(200,1400,k,u,z,.0005),b=sim(200,1400,k,u,z,.00025),d=sim(200,1400,k,u,z,.000125);
 if([a,b,d].some(r=>r.dur===null||Object.values(r).some(v=>!Number.isFinite(v))))throw Error("Invalid contact integration");
 n++;maxE=Math.max(maxE,d.energy);maxP=Math.max(maxP,d.momentum);maxJ=Math.max(maxJ,d.impulse);maxD=Math.max(maxD,Math.abs(b.dur-d.dur));maxV=Math.max(maxV,Math.abs(b.dv-d.dv));minDur=Math.min(minDur,d.dur);maxDur=Math.max(maxDur,d.dur);minR=Math.min(minR,d.restitution);maxR=Math.max(maxR,d.restitution);if(z===0){maxElasticD=Math.max(maxElasticD,Math.abs(d.dur-d.analyticDuration));maxElasticR=Math.max(maxElasticR,Math.abs(d.restitution-1));}if(k===3e5&&u===10)examples.push({z,...d,coarseDuration:a.dur,mediumDuration:b.dur});}
console.log(JSON.stringify({scenarios:n,runs:n*3,maxE,maxP,maxJ,maxD,maxV,maxElasticD,maxElasticR,minDur,maxDur,minR,maxR,examples},null,2));
// Smoke tolerances are numerical checks, not model validity tolerances.
if(maxE>1e-4||maxP>1e-10||maxJ>1e-10||maxD>1e-5||maxV>1e-3||maxElasticD>1e-5||maxElasticR>1e-4||minR<0||maxR>1.0001)throw Error("Numerical smoke tolerance exceeded");
