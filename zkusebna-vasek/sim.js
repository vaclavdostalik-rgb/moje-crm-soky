// Výpočet portfolií. Vstup: denní závěry fondu EUNL (€) a kurz ČNB EUR/CZK.
// M = měsíční závěry EUNL v €, září 2009 až listopad 2026 (digrin.com). Novější měsíce se berou z denních záznamů.
const SIM=(()=>{
const M=[17.21,16.75,16.86,18.01,
17.94,18.37,19.67,20.09,19.56,19.02,19.21,19.40,19.44,19.56,20.49,21.50,
21.34,21.88,21.04,20.97,21.19,20.73,20.59,19.09,18.71,19.89,19.99,20.80,
21.58,22.21,22.53,22.39,21.84,22.41,23.45,23.54,23.55,23.19,23.44,23.39,
24.06,25.01,26.07,26.16,26.86,26.01,26.86,26.25,26.97,27.99,28.41,28.51,
28.06,28.92,28.92,29.02,30.10,30.56,30.83,31.97,32.56,32.95,33.89,34.32,
36.07,38.44,39.52,38.84,39.58,38.14,39.28,36.08,34.78,38.17,39.66,38.03,
35.45,35.59,35.99,36.05,37.56,37.14,38.57,38.67,38.71,38.91,41,42.18,
41.77,43.86,44.07,43.80,43.31,42.90,42.55,42.20,43.41,44.89,44.80,45.43,
45.87,45.05,43.40,45.10,46.74,46.84,48,48.90,49.26,46.84,47.04,43.10,
46.50,48.35,49.56,51.36,48.90,50.81,52.64,51.78,53.45,53.40,55.75,56.61,
56.75,51.71,46.11,50.56,51.82,52.70,52.53,55.66,54.97,53.46,58.59,59.71,
59.97,61.89,65.69,66.97,66.77,69.93,71.22,73.43,72.01,75.71,76.20,79.25,
74.93,73.65,77.10,75.09,72.49,67.89,74.85,73.43,69.26,72.40,72.62,68.48,
71.82,72.24,72.38,72.57,74.34,77.20,79.01,78.55,77.28,74.61,78.97,82.26,
85.04,88.20,91.45,89.58,90.73,95.19,95.37,95.13,96.40,97.57,104.80,103.59,
108.18,105.52,97.18,93.36,99.31,100.16,104.99,104.58,107.20,111.84,111.46,111.78,
112.28,113.54,108.06,117.04,123.42,125.04,124.29,126.76,129.14,129.68,128.70];
const FEE=.002,START=1e5;
const ym=i=>{const m=8+i;return [2009+Math.floor(m/12),m%12+1]};
const key=i=>{const [y,m]=ym(i);return y+'-'+String(m).padStart(2,'0')};
const months=M.map((p,i)=>[key(i),p]);
const signal=(list,upTo)=>{const l=list.filter(x=>x[0]<=upTo).slice(-10),avg=l.reduce((s,x)=>s+x[1],0)/l.length,px=l.at(-1)[1];return{px,avg,on:px>avg}};
const book=()=>({cash:START,u:0,p:[]});
const buy=(q,amt,px)=>{amt=Math.min(amt,q.cash);q.cash-=amt;q.u+=amt*(1-FEE)/px;return amt};
const sell=(q,px)=>{const v=q.u*px*(1-FEE);q.cash+=v;q.u=0;return v};
function run(days){
 const D=days.filter(x=>x.etf>0&&x.eurczk>0&&/^\d{4}-\d\d-\d\d$/.test(x.d)).sort((a,b)=>a.d<b.d?-1:1);
 const a=book(),b=book(),c=book(),trades=[];let prev='',parts=0,sig;const list=months.slice();
 const T=(d,k,s,czk)=>{if(czk>.5)trades.push({d,k,s,czk})};
 D.forEach((x,i)=>{const px=x.etf*x.eurczk,mo=x.d.slice(0,7);
  if(i==0)T(x.d,'a','nákup',buy(a,START,px));
  if(mo!=prev){ // nový měsíc: další díl a kontrola trendu z posledního uzavřeného měsíce
   if(i>0&&!list.some(l=>l[0]==prev))list.push([prev,D[i-1].etf]);
   if(parts<10){parts++;T(x.d,'b','nákup',buy(b,START/10,px))}
   const pm=list.filter(l=>l[0]<mo).at(-1)[0];sig=signal(list,pm);
   if(sig.on&&c.u==0)T(x.d,'c','nákup',buy(c,c.cash,px));
   if(!sig.on&&c.u>0)T(x.d,'c','prodej',sell(c,px));
   prev=mo}
  for(const q of [a,b,c])q.p.push(q.cash+q.u*px)});
 return{days:D.map(x=>x.d),a,b,c,trades,sig};
}
function backtest(){
 const a=book(),b=book(),c=book(),lab=[];let n=0;
 for(let i=9;i<M.length;i++){const px=M[i],s=signal(months,key(i));
  if(i==9)buy(a,START,px);if(i<19)buy(b,START/10,px);
  if(s.on&&c.u==0){buy(c,c.cash,px);n++}else if(!s.on&&c.u>0){sell(c,px);n++}
  for(const q of [a,b,c])q.p.push(q.cash+q.u*px);lab.push(ym(i)[0])}
 const y=(a.p.length-1)/12;
 for(const q of [a,b,c]){let h=0;q.dd=0;for(const v of q.p){h=Math.max(h,v);q.dd=Math.min(q.dd,(v/h-1)*100)}q.cagr=((q.p.at(-1)/START)**(1/y)-1)*100}
 const f=i=>ym(i)[1]+'/'+ym(i)[0];return{a,b,c,lab,n,from:f(9),to:f(M.length-1)};
}
return{run,backtest,months};
})();
if(typeof module!='undefined')module.exports=SIM;
