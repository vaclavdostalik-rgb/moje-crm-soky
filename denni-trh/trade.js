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
btc:['Bitcoin','kryptoměna','komodita','USD',0,'Extrémně kolísavý, propady o desítky procent už několikrát přišly.'],
dji:['Dow Jones','30 známých firem z USA','fond','USD',0,'Index. Doopravdy se kupuje přes fond, který ho kopíruje.'],
ftse:['FTSE 100','100 velkých firem v Británii','fond','GBP',0,'Index. Doopravdy se kupuje přes fond, který ho kopíruje.'],
n225:['Nikkei 225','225 velkých firem v Japonsku','fond','JPY',0,'Index. Doopravdy se kupuje přes fond, který ho kopíruje.'],
vwce:['Celosvětový fond','Vanguard FTSE All-World (VWCE)','fond','EUR',2,'Velké a střední firmy z vyspělých i rozvíjejících se zemí v jednom fondu.'],
sxr8:['Fond S&P 500','iShares Core S&P 500 (SXR8)','fond','EUR',2,'Skutečný fond, který kopíruje index S&P 500 a zisk nechává uvnitř.'],
is3n:['Rozvíjející se trhy','iShares MSCI EM IMI (IS3N)','fond','EUR',2,'Čína, Indie, Tchaj-wan, Brazílie a další. Větší výkyvy než vyspělé trhy.'],
exsa:['Fond Evropa 600','iShares STOXX Europe 600 (EXSA)','fond','EUR',2,'600 firem z Evropy. Dividendy vyplácí.'],
xdwt:['Technologie světa','Xtrackers MSCI World IT (XDWT)','fond','EUR',2,'Jen technologické firmy, takže větší výkyvy než celý svět.'],
iqqh:['Čistá energie','iShares Global Clean Energy (IQQH)','fond','EUR',2,'Úzké téma. Umí vyletět i spadnout o desítky procent.'],
euna:['Dluhopisy světa','iShares Global Aggregate Bond (EUNA)','fond','EUR',2,'Státní a firemní dluhopisy zajištěné do eura. Klidnější než akcie, klesají, když sazby rostou.'],
xeon:['Peněžní trh v eurech','Xtrackers EUR Overnight (XEON)','fond','EUR',2,'Přirůstá zhruba podle sazby ECB. Pro Čecha ale zůstává riziko kurzu eura.'],
googl:['Alphabet (Google)','vyhledávač, reklama, cloud; USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
amzn:['Amazon','e-shop a cloud, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
meta:['Meta','Facebook a Instagram, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
avgo:['Broadcom','čipy a software, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
amd:['AMD','procesory a čipy, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
intc:['Intel','procesory, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
pltr:['Palantir','analýza dat, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
nflx:['Netflix','filmy a seriály online, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
dis:['Disney','filmy a zábavní parky, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
jpm:['JPMorgan Chase','největší banka v USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
visa:['Visa','platební karty, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
brk:['Berkshire Hathaway','pojišťovny a podíly ve firmách, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
ko:['Coca-Cola','nápoje, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
mcd:['McDonald’s','rychlé občerstvení, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
wmt:['Walmart','obchodní řetězec, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
cost:['Costco','velkoobchodní řetězec, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
pg:['Procter & Gamble','drogerie, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
nke:['Nike','sportovní oblečení, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
jnj:['Johnson & Johnson','léky a zdravotnická technika, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
pfe:['Pfizer','léky a vakcíny, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
lly:['Eli Lilly','léky, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
xom:['ExxonMobil','ropa a plyn, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
ba:['Boeing','letadla, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
cat:['Caterpillar','stavební stroje, USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
tsm:['TSMC','výroba čipů; Tchaj-wan, obchoduje se v USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
nvo:['Novo Nordisk','léky na cukrovku a obezitu; Dánsko, obchoduje se v USA','akcie','USD',2,'Jedna firma, takže větší výkyvy než fond. Cena je v dolarech.'],
asml:['ASML','stroje na výrobu čipů, Nizozemsko','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
sap:['SAP','podnikový software, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
sie:['Siemens','průmyslová technika, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
vow:['Volkswagen','auta včetně Škodovky, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
bmw:['BMW','auta, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
mbg:['Mercedes-Benz','auta, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
alv:['Allianz','pojišťovna, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
dte:['Deutsche Telekom','telefony a internet, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
ifx:['Infineon','čipy pro auta a průmysl, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
ads:['Adidas','sportovní oblečení, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
bas:['BASF','chemie, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
rhm:['Rheinmetall','zbrojní průmysl, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
eoan:['E.ON','energetické sítě, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
rwe:['RWE','výroba elektřiny, Německo','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
mc:['LVMH','luxusní zboží, Francie','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
orl:['L’Oréal','kosmetika, Francie','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
air:['Airbus','letadla, Francie','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
tte:['TotalEnergies','ropa, plyn a elektřina, Francie','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
omv:['OMV','ropa a plyn, Rakousko','akcie','EUR',2,'Jedna firma, takže větší výkyvy než fond. Cena je v eurech.'],
nesn:['Nestlé','potraviny, Švýcarsko','akcie','CHF',2,'Jedna firma, takže větší výkyvy než fond. Cena je ve švýcarských francích.'],
novn:['Novartis','léky, Švýcarsko','akcie','CHF',2,'Jedna firma, takže větší výkyvy než fond. Cena je ve švýcarských francích.'],
erste:['Erste Group','majitel České spořitelny, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
moneta:['Moneta','banka, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
vig:['VIG','pojišťovny Kooperativa a ČPP, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
colt:['Colt CZ','zbraně a střelivo, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
kofola:['Kofola','nápoje, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
doosan:['Doosan Škoda Power','turbíny pro elektrárny, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond.'],
primoco:['Primoco UAV','bezpilotní letouny, Praha','akcie','CZK',2,'Jedna firma, takže větší výkyvy než fond. Málo obchodovaná, cena umí skákat.'],
hei:['Heidelberg Materials','cement a beton; Německo','stavba','EUR',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
sika:['Sika','stavební chemie; Švýcarsko','stavba','CHF',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
wie:['Wienerberger','cihly a střechy Porotherm, Tondach; Rakousko','stavba','EUR',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
gebn:['Geberit','sanitární technika; Švýcarsko','stavba','CHF',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
crh:['CRH','kamenivo, cement, asfalt; Irsko, obchoduje se v USA','stavba','USD',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
oc:['Owens Corning','izolace a střechy; USA','stavba','USD',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
jci:['Johnson Controls','technika budov; USA','stavba','USD',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
shw:['Sherwin-Williams','barvy a nátěry; USA','stavba','USD',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
hd:['Home Depot','hobby markety; USA','stavba','USD',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
bldr:['Builders FirstSource','stavebniny; USA','stavba','USD',2,'Stavebnictví jde nahoru a dolů podle toho, kolik se staví a jaké jsou úroky.'],
silver:['Stříbro','trojská unce','komodita','USD',2,'Kolísá víc než zlato, velkou část spotřebuje průmysl.'],
gas:['Zemní plyn','americký plyn, milion BTU','komodita','USD',3,'Extrémně kolísavý. Doopravdy se obchoduje přes termínované smlouvy.'],
copper:['Měď','libra','komodita','USD',3,'Spotřeba mědi jde s průmyslem a stavbami. Doopravdy se obchoduje přes termínované smlouvy.'],
eth:['Ethereum','kryptoměna','komodita','USD',2,'Extrémně kolísavé, propady o desítky procent už několikrát přišly.'],
sol:['Solana','kryptoměna','komodita','USD',2,'Extrémně kolísavá, ještě víc než bitcoin.']};
const SEC={"Technologie":"aapl msft nvda googl meta avgo amd intc pltr tsm asml sap ifx","Spotřeba a média":"amzn tsla nflx dis ko mcd wmt cost pg nke vow bmw mbg ads mc orl nesn kofola","Finance":"jpm visa brk alv kb erste moneta vig","Zdraví":"jnj pfe lly nvo novn","Energie":"xom eoan rwe tte omv cez","Průmysl":"ba cat sie dte bas rhm air colt doosan primoco","Stavebnictví":"sgo krx holn hei sika wie gebn crh oc jci shw hd bldr","Fondy a indexy":"etf vwce sxr8 is3n exsa xdwt iqqh euna xeon spx ndx dji sx5e dax ftse n225 px","Komodity":"gold silver brent gas copper","Krypto":"btc eth sol"},ZEM={"USA":"aapl msft nvda googl meta avgo amd intc pltr amzn tsla nflx dis ko mcd wmt cost pg nke jpm visa brk jnj pfe lly xom ba cat oc jci shw hd bldr spx ndx dji sxr8","Česko":"cez kb moneta colt kofola doosan primoco px","Rakousko":"erste vig wie omv","Německo":"sap sie vow bmw mbg alv dte ifx ads bas rhm eoan rwe hei dax","Francie":"mc orl air tte sgo","Švýcarsko":"nesn novn holn sika gebn","Irsko":"krx crh","Nizozemsko":"asml","Dánsko":"nvo","Británie":"ftse","Japonsko":"n225","Tchaj-wan":"tsm","Eurozóna":"sx5e xeon","Evropa":"exsa","Svět":"etf vwce is3n xdwt iqqh euna gold silver brent gas copper btc eth sol"};
const inv=o=>Object.fromEntries(Object.entries(o).flatMap(([n,l])=>l.split(' ').map(k=>[k,n]))),sec=inv(SEC),zem=inv(ZEM);
const fxOf=(k,v)=>({CZK:1,EUR:v.eurczk,USD:v.usdczk,CHF:v.chfczk,GBP:v.gbpczk,JPY:v.jpyczk})[I[k][3]];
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
 const all=p.qty*px;if(!o.ks&&!o.all&&!(o.amt>0))return{err:'Zadej částku.'};if(!o.all&&o.amt>all+1)return{err:'Tolik jí nemáš.'};
 const qty=o.ks?Math.min(o.ks,p.qty):o.all||o.amt>=all-1?p.qty:o.amt/px,fee=qty*px*FEE;return{qty,fee,czk:qty*px-fee,px:v[o.key],fx:fxOf(o.key,v)};
}
const hit=(o,x)=>x>0&&(o.type=='limit'?(o.side=='buy'?x<=o.trig:x>=o.trig):o.type=='stop'?x<=o.trig:false);
// prodej v plusu: cílová cena kusu v Kč, při které po nákupním i prodejním poplatku zbude čistých z procent
const cil=(naklad,ks,z)=>naklad/ks*(1+z/100)/(1-FEE);
// spustí se až na cíli a nikdy pod průměrnou nákupní cenou držených kusů; když už nic nedrží, příkaz se zruší
const lze=(o,c,a)=>{if(o.type!='plus')return hit(o,c[o.key]);const x=czk(o.key,c),p=a.pos[o.key];return x>0&&(!p||x>=o.cil*(1-1e-9)&&x>=cil(p.cost,p.qty,0)*(1-1e-9))};
// k provedeným nákupům s přáním „prodat v plusu“ doplní čekající prodej
const plusy=trades=>{const m=new Set(trades.map(t=>t.id));return trades.filter(t=>t.status=='done'&&t.side=='buy'&&t.plus>0&&!m.has('plus-'+t.id)).map(t=>({id:'plus-'+t.id,side:'sell',key:t.key,type:'plus',ks:t.qty,z:t.plus,cil:cil(t.czk,t.qty,t.plus),ts:t.ts,day:t.day,status:'open',note:`Prodej v plusu, čistě aspoň ${String(t.plus).replace('.',',')} %`}))};
// čekající příkazy: který se podle pozdějších cen provede. closes=[{d,ts,...hodnoty}] vzestupně podle ts. Vrací změny k uložení.
function settle(trades,closes){
 const T=trades.map(t=>({...t})),out=[];
 for(const c of closes)for(const o of sortT(T)){if(o.status!='open'||c.ts<=(o.ts0||o.ts)||!lze(o,c,account(T)))continue;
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
// pravidelné nákupy: které měsíční termíny nastaly od založení plánu a za jakou první další cenu se provedou
const den=(r,m,d)=>`${r}-${String(m).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
function planuj(plans,trades,closes,today){
 const out=[];let T=trades.map(t=>({...t}));
 for(const p of plans){if(!I[p.key]||p.stop)continue;let [r,m]=p.od.split('-').map(Number);
  for(let i=0;i<240;i++){const d=den(r,m,p.den);if(d>today)break;if(++m>12){m=1;r++}
   if(d<p.od)continue;const id='plan-'+p.id+'-'+d;if(T.some(t=>t.id==id))continue;
   const c=closes.find(c=>c.d>=d&&c.ts>p.ts&&czk(p.key,c)>0);if(!c)continue;
   const o={id,side:'buy',key:p.key,type:'plan',amt:p.amt,note:'Pravidelný nákup'},f=fill(account(T),o,c),t=f.err?{...o,status:'cancel',why:f.err,ts:c.ts,day:c.d}:{...o,status:'done',ts:c.ts,day:c.d,...f};T.push(t);out.push(t)}}
 return out;
}
// autopilot: přenese obchody strategie na uživatelův účet ve stejném poměru a za stejnou cenu.
// od = jen obchody od tohoto času; srovnat = teď dokoupit, co strategie drží, a prodat, co už nedrží (po zapnutí nebo restartu)
// prodává jen kusy, které autopilot sám koupil. Hospodaří s volnými penězi a s tím, co sám koupil; co si uživatel koupil sám, do toho nepočítá,
// takže když je volných peněz míň, koupí všechno, jen v menším. Když strategie na nic nečeká, dorovná se účet na její podíly.
function autopilot(S,trades,v,od,srovnat,now){
 const out=[],drz={};let T=trades.map(t=>({...t}));const cas=o=>Date.parse(o.ts||o.d+'T18:08:00+01:00');
 const auto=k=>T.filter(t=>t.status=='done'&&t.key==k&&String(t.id).startsWith('auto-')).reduce((s,t)=>s+(t.side=='buy'?t.qty:-t.qty),0);
 const mam=k=>Math.min(auto(k),account(T).pos[k]?.qty||0);
 const zaklad=()=>{const a=account(T);return a.cash+Object.keys(a.pos).reduce((s,k)=>s+Math.max(0,mam(k))*(czk(k,v)||0),0)};
 const add=(id,side,k,x,vv,ts,day,note)=>{const a=account(T),px=czk(k,vv),amt=side=='buy'?Math.min(x,a.cash):x*px;if(!px||amt<(side=='buy'?100:1))return;const o={side,key:k,type:'strat',amt,note},f=fill(a,o,vv);if(f.err)return;const t={...o,id,status:'done',ts,day,...f};T.push(t);out.push(t)};
 const M={EUR:'eurczk',USD:'usdczk',CHF:'chfczk'};
 S.obchody.forEach((o,i)=>{const n=o['typ']=='nákup',k=o.k,pred=drz[k]||0;drz[k]=pred+(n?o.qty:-o.qty);const id='auto-'+o.d+'-'+k+'-'+i;if(cas(o)<od||!I[k]||T.some(t=>t.id==id))return;
  const fx=o.fx||o.czk/(n?1.002:.998)/o.qty/o.cena,vv={...v,[k]:o.cena,...(M[I[k][3]]?{[M[I[k][3]]]:fx}:{})},ts=cas(o)+i;
  if(n){const h=S.hist.find(h=>h.d==o.d);add(id,'buy',k,o.czk/(h?.v||START)*zaklad(),vv,ts,o.d,o.proc)}else add(id,'sell',k,mam(k)*Math.min(1,o.qty/(pred||o.qty)),vv,ts,o.d,o.proc)});
 if(srovnat){const sv=S.cash+Object.entries(S.pos).reduce((s,[k,p])=>s+p.qty*(czk(k,v)||0),0),d=new Date(now).toLocaleDateString('sv-SE');
  for(const k in S.stav){const m=mam(k),p=S.pos[k];if(!I[k])continue;if(!p&&m>1e-9)add('auto-s'+now+k,'sell',k,m,v,now,d,'Srovnání se strategií');if(p&&m<1e-9)add('auto-s'+now+k,'buy',k,p.qty*czk(k,v)/sv*zaklad(),v,now,d,'Srovnání se strategií')}}
 // když strategie teprve čeká na burzy, nakoupí se hned aspoň to, co drží teď a bude držet i po výměně; peníze pak neleží zbytečně
 {const cekam=!!S.ceka?.length,d=new Date(now).toLocaleDateString('sv-SE'),z=zaklad(),K=[...new Set([...Object.keys(S.pos),...T.filter(t=>String(t.id).startsWith('auto-')).map(t=>t.key)])].filter(k=>I[k]&&czk(k,v)),sv=S.cash+Object.entries(S.pos).reduce((s,[k,p])=>s+p.qty*(czk(k,v)||0),0);
  if(sv>0&&Object.keys(S.pos).every(k=>czk(k,v))){const R=K.map(k=>{const w=S.pos[k]?S.pos[k].qty*czk(k,v)/sv:0;return{k,x:(cekam?Math.min(w,S.cil?.[k]||0):w)*z-Math.max(0,mam(k))*czk(k,v)}}).filter(r=>cekam?r.x>.015*z:Math.abs(r.x)>.015*z||!S.pos[r.k]&&r.x<-1).sort((a,b)=>a.x-b.x);
   R.forEach(({k,x},i)=>x<0?add('auto-d'+now+k,'sell',k,S.pos[k]?-x/czk(k,v):mam(k),v,now+i,d,'Dorovnání podle strategie'):add('auto-d'+now+k,'buy',k,x,v,now+i,d,S.stav[k]?.proc||'Dorovnání podle strategie'))}}
 return out;
}
// jednorázový převod: prodá, co si uživatel koupil sám, a zruší čekající prodeje těch položek; peníze pak rozdělí autopilot. null = chybí cena, zkusí se příště
function prevod(trades,v,now){
 const a=account(trades),d=new Date(now).toLocaleDateString('sv-SE'),out=[];let T=trades.slice();
 for(const k in a.pos){const au=trades.filter(t=>t.status=='done'&&t.key==k&&String(t.id).startsWith('auto-')).reduce((s,t)=>s+(t.side=='buy'?t.qty:-t.qty),0),ks=a.pos[k].qty-Math.max(0,au);
  if(ks<=a.pos[k].qty*1e-6)continue;if(!czk(k,v))return null;
  const o={side:'sell',key:k,type:'strat',ks,note:'Převod do strategie'},f=fill(account(T),o,v);if(f.err)return null;
  const t={...o,id:'prevod-'+now+k,status:'done',ts:now-1000+out.length,day:d,...f};T.push(t);out.push(t);
  for(const q of trades)if(q.status=='open'&&q.key==k&&q.side=='sell')out.push({...q,status:'cancel',why:'převedeno do strategie',ts:now,day:d})}
 return out;
}
// úspěšnost uzavřených obchodů a největší propad účtu
function statist(trades,H){
 const a=account(trades),z=a.closed.filter(x=>x.gain>0),l=a.closed.filter(x=>x.gain<=0),s=x=>x.reduce((n,y)=>n+y.gain,0);let top=0,dd=0;for(const h of H){top=Math.max(top,h.me);dd=Math.min(dd,h.me/top-1)}
 return{n:a.closed.length,usp:a.closed.length?z.length/a.closed.length*100:null,zisk:z.length?s(z)/z.length:null,ztrata:l.length?s(l)/l.length:null,pf:l.length&&s(l)<0?s(z)/-s(l):null,dd:dd*100,nej:a.closed.slice().sort((x,y)=>y.gain-x.gain)};
}
return{sec,zem,cil,plusy,planuj,autopilot,prevod,statist,START,FEE,I,czk,fxOf,flat,account,value,fill,settle,history,sortT};
})();
if(typeof module!='undefined')module.exports=ACC;
