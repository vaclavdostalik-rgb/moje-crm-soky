import urllib.request,json,re
UA={'User-Agent':'Mozilla/5.0 (compatible; denni-trh/1.0; osobni pouziti)'}
def g(u,h={},enc='utf-8'):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={**UA,**h}),timeout=25) as r:return r.status,r.read().decode(enc,'replace')
    except Exception as e:return 'ERR',repr(e)[:150]
def tx(t):
    x=re.sub(r'<(script|style).*?</\1>',' ',t,flags=re.S);x=re.sub(r'<[^>]+>','|',x);return re.sub(r'[\s|]*\|[\s|]*','|',x)
st,t=g('https://www.cnb.cz/cs/cnb-news/aktuality/Terminy-jednani-bankovni-rady-CNB-vnbsproce-2027/');x=tx(t);print('CNB',re.findall(r'(\d+\. \d+\. 2027)\|[^|]*měnověpol',x))
st,t=g('https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html');print('ECB',re.findall(r'(\d\d/\d\d/20\d\d)\|Governing Council of the ECB: monetary[^|]*Day 2',tx(t)))
for u in ['https://www.hypoindex.cz/','https://www.hypoindex.cz/hypoindex-vyvoj/','https://www.hypoindex.cz/feed/','https://cbamonitor.cz/statistika/hypotecni-trh']:
    st,t=g(u);x=tx(t);print('W',st,len(t),u)
    for m in list(re.finditer(r'\d[,.]\d\d ?(?:&nbsp;)?%|Hypoindex',x))[:12]:print('   ',x[max(0,m.start()-70):m.start()+60].replace('\n',' '))
    for m in re.findall(r'["\']([^"\' ]*(?:json|csv|xlsx|/api/|ajax)[^"\' ]*)["\']',t)[:12]:print('   L',m[:150])
for u in ['https://api.nasdaq.com/api/calendar/earnings?date=2027-01-28','https://api.nasdaq.com/api/calendar/dividends?date=2027-01-08','https://api.nasdaq.com/api/calendar/economicevents?date=2026-12-30']:
    st,t=g(u,{'Accept':'application/json'});print('N',st,len(t),t[:900])
st,t=g('https://www.pse.cz/detail/CZ0005112300')
for m in list(re.finditer(r'<form.*?</form>',t,flags=re.S))[:6]:print('FORM',re.sub(r'\s+',' ',m[0])[:900])
for m in set(re.findall(r'["\'](/[^"\' ]*(?:ajax|api|histor|chart|export)[^"\' ]*)',t)):print('PL',m[:200])
for m in set(re.findall(r'data-[a-z-]*(?:url|src|ajax)[a-z-]*="[^"]+"',t)):print('PD',m[:220])
S='CEZ-DE|KONN-DE|EBS-DE|EBO-DE|NVO|WIB-DE|RHM-DE|LLY|WMT|COST|AVGO|PLTR|NKE|BA|CAT|PG|TSM|SHEL-GB|OR-FR|DTE-DE|IFX-DE|ADS-DE|MBG-DE|BAS-DE|RACE|4GLD-DE|IUSQ-DE|EUNA-DE|IQQH-DE|PKN-PL|OMV-DE|SOL.CM=|XPT=|@W.1|.FCHI|.HSI|US2Y|CZK=|EURCZK=|.STOXX|HD|SHW|OC|BLDR|JCI|KGX-DE|SRT3-DE|RWE-DE|EOAN-DE|LIN|IWDA-NL|VWRL-NL|EXS1-DE|XEON-DE|GEBN-CH|ROG-CH'
B='https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=0&output=json&symbols='
st,t=g(B+urllib.request.quote(S,safe=''))
for x in json.loads(t)['FormattedQuoteResult']['FormattedQuote']:print('Q',x.get('symbol'),x.get('code'),x.get('name'),x.get('last'),x.get('last_time'),x.get('currencyCode'),x.get('dividendyield'))
for s in ['.SPX','EUNL-DE','SGO-FR','KRX-IE','XAU=','@LCO.1','BTC.CM=','CEZ-DE','.GDAXI','HOLN-CH']:
  for r in ['1Y','5Y','ALL']:
    st,t=g('https://ts-api.cnbc.com/harmony/app/charts/%s.json?symbol=%s'%(r,urllib.request.quote(s,safe='')))
    try:b=json.loads(t)['barData']['priceBars'];print('H',s,r,len(b),b[0]['tradeTime'],b[-1]['tradeTime'],b[-1]['close'],b[1]['tradeTime'])
    except Exception as e:print('H',s,r,st,repr(e)[:80],t[:100])
