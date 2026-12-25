// Čistý výpočet účtu z obchodů. Žádné ukládání, žádné volání ven.
const ACC=(()=>{
const START=100000,FEE=.002;
// klíč: [název, popis, skupina, měna, desetinná místa, vysvětlení]
const I={
etf:['Světový fond','iShares MSCI World (EUNL)','fond','EUR',2,'Jeden nákup = zhruba 1 300 velkých firem z vyspělých zemí.'],
spx:['S&P 500','500 velkých firem v USA','fond','USD',0,'Index. Doopravdy se kupuje přes fond, který ho kopíruje.'],
ndx:['Nasdaq 100','hlavně technologie z USA','fond','USD',0,'Index. Doopravdy se kupuje přes fond, který ho kopíruje.'],
sx5e:['Euro Stoxx 50','velké firmy eurozóny','fond','EUR',0,'Index. Doopravdy se kupuje přes fond, který ho kopíruje.'],
dax:['DAX','40 největších německých firem','fond','EUR',0,'Index. Doopravdy se kupuje přes fond, který ho kopíruje.'],
px:['PX','pražská burza','fond','CZK',0,'Index pražské burzy, velkou váhu mají banky a energetika.'],
cez:['ČEZ','energetika, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
kb:['Komerční banka','banka, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
aapl:['Apple','iPhony a služby, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
msft:['Microsoft','software a cloud, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
nvda:['Nvidia','čipy pro umělou inteligenci, USA','akcie','USD',2,'Velmi kolísavá akcie, pohyby o několik procent denně jsou běžné.'],
tsla:['Tesla','elektromobily, USA','akcie','USD',2,'Velmi kolísavá akcie, pohyby o několik procent denně jsou běžné.'],
sgo:['Saint-Gobain','Rigips, Isover; Francie','stavba','EUR',2,'Výrobce sádrokartonu a izolací. Závisí na tom, kolik se staví.'],
krx:['Kingspan','izolace a panely; Irsko','stavba','EUR',2,'Výrobce izolačních panelů. Závisí na tom, kolik se staví.'],
holn:['Holcim','cement a beton; Švýcarsko','stavba','CHF',2,'Výrobce cementu. Cena je ve švýcarských francích.'],
gold:['Zlato','trojská unce','komodita','USD',0,'Nevyplácí nic, vydělat jde jen na růstu ceny.'],
brent:['Ropa Brent','barel','komodita','USD',2,'Doopravdy se obchoduje přes termínované smlouvy, které jsou složitější a rizikovější.'],
btc:['Bitcoin','kryptoměna','komodita','USD',0,'Extrémně kolísavý, propady o desítky procent už několikrát přišly.']};
const fxOf=(k,v)=>({CZK:1,EUR:v.eurczk,USD:v.usdczk,CHF:v.chfczk})[I[k][3]];
const czk=(k,v)=>v[k]>0&&fxOf(k,v)>0?v[k]*fxOf(k,v):null;
const flat=m=>Object.fromEntries(Object.entries(m?.items||{}).map(([k,x])=>[k,+x.v]));
const sortT=a=>a.slice().sort((x,y)=>(x.ts-y.ts)||(x.id<y.id?-1:1));
// účet po všech provedených obchodech (volitelně jen do dne d včetně)
function account(trades,d){
 let cash=START,fees=0,real=0;const pos={},closed=[];
 for(const t of sortT(trades)){if(t.status!='done'||(d&&t.day>d)||!I[t.key])continue;
  const p=pos[t.key]||(pos[t.key]={qty:0,cost:0});fees+=t.fee;
  if(t.side=='buy'){cash-=t.czk;p.qty+=t.qty;p.cost+=t.czk}
  else{const share=Math.min(1,t.qty/p.qty)||0,c=p.cost*share,g=t.czk-c;cash+=t.czk;p.cost-=c;p.qty-=t.qty;real+=g;closed.push({id:t.id,gain:g});if(p.qty<1e-9)delete pos[t.key]}}
 return{cash,fees,real,pos,closed};
}
const value=(a,v)=>Object.entries(a.pos).reduce((s,[k,p])=>s+p.qty*(czk(k,v)??p.cost/p.qty),a.cash);
// nákup: amt = kolik Kč z účtu odejde včetně poplatku; prodej: amt = hodnota prodaných kusů před poplatkem
function fill(a,o,v){
 const px=czk(o.key,v);if(!px)return{err:'Pro tuhle položku teď není cena.'};
 if(o.side=='buy'){if(!(o.amt>=100))return{err:'Nejmenší nákup je 100 Kč.'};if(o.amt>a.cash+.005)return{err:'Na účtu není dost volných peněz.'};
  const fee=o.amt*FEE/(1+FEE);return{qty:(o.amt-fee)/px,fee,czk:o.amt,px:v[o.key],fx:fxOf(o.key,v)}}
 const p=a.pos[o.key];if(!p)return{err:'Tuhle položku nevlastníš.'};
 const all=p.qty*px;if(!o.all&&!(o.amt>0))return{err:'Zadej částku.'};if(!o.all&&o.amt>all+1)return{err:'Tolik jí nemáš.'};
 const qty=o.all||o.amt>=all-1?p.qty:o.amt/px,fee=qty*px*FEE;return{qty,fee,czk:qty*px-fee,px:v[o.key],fx:fxOf(o.key,v)};
}
const hit=(o,x)=>x>0&&(o.type=='limit'?(o.side=='buy'?x<=o.trig:x>=o.trig):o.type=='stop'?x<=o.trig:false);
// čekající příkazy: který se podle pozdějších cen provede. closes=[{d,ts,...hodnoty}] vzestupně podle ts. Vrací změny k uložení.
function settle(trades,closes){
 const T=trades.map(t=>({...t})),out=[];
 for(const c of closes)for(const o of sortT(T)){if(o.status!='open'||c.ts<=(o.ts0||o.ts)||!hit(o,c[o.key]))continue;
  const f=fill(account(T),o,c),ts=c.ts+out.length;
  const ch=f.err?{status:'cancel',why:f.err,ts,day:c.d}:{status:'done',ts,day:c.d,...f};Object.assign(o,ch);out.push({id:o.id,ch})}
 return out;
}
function history(trades,closes,now,today){
 const done=trades.filter(t=>t.status=='done');if(!done.length)return[];
 const first=done.reduce((m,t)=>t.day<m?t.day:m,'9999');
 const cs=closes.filter(c=>c.d>=first),base=closes.filter(c=>c.d<=first).at(-1)||cs[0]||now,bpx=czk('etf',base);
 const hold=v=>{const p=czk('etf',v);return p&&bpx?START/(1+FEE)*p/bpx:START};
 const pts=[{d:first,me:START,hold:START}];
 for(const c of cs)if(c.d>first)pts.push({d:c.d,me:value(account(trades,c.d),c),hold:hold(c)});
 const l=pts.at(-1);if(today>l.d)pts.push({d:today,me:value(account(trades),now),hold:hold(now)});else if(l.d==today){l.me=value(account(trades),now);l.hold=hold(now)}
 return pts;
}
return{START,FEE,I,czk,fxOf,flat,account,value,fill,settle,history,sortT};
})();
if(typeof module!='undefined')module.exports=ACC;
