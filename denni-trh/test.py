import urllib.request,json,re
UA={'User-Agent':'Mozilla/5.0 (compatible; denni-trh/1.0; osobni pouziti)'}
def g(u,enc='utf-8'):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25) as r:return r.status,r.read().decode(enc,'replace')
    except Exception as e:return 'ERR',repr(e)[:150]
B='https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=0&output=json&symbols='
st,t=g(B+'NVDA%7CSGO-FR%7CEUNL-DE');q=json.loads(t)['FormattedQuoteResult']['FormattedQuote']
for x in q:print('F',json.dumps(x)[:2600])
S='GOOGL|AMZN|META|JPM|V|KO|MCD|JNJ|PFE|XOM|BRK.B|NFLX|DIS|INTC|AMD|ASML-NL|SAP-DE|SIE-DE|VOW3-DE|BMW-DE|ALV-DE|HEI-DE|MC-FR|AIR-FR|TTE-FR|NESN-CH|NOVN-CH|SIKA-CH|WIE-AT|EBS-AT|VIG-AT|ROCK.B-DK|CRH|NOVO.B-DK|VUSA-DE|SXR8-DE|IS3N-DE|VWCE-DE|EXSA-DE|XDWT-DE|@SI.1|@HG.1|@NG.1|XAG=|ETH.CM=|EUR=|US10Y|DE10Y|.VIX|.N225|.FTSE|.DJI'
st,t=g(B+urllib.request.quote(S,safe='').replace('%7C','%7C'));print('M',st)
try:
    for x in json.loads(t)['FormattedQuoteResult']['FormattedQuote']:print('Q',x.get('symbol'),x.get('code'),x.get('name'),x.get('last'),x.get('change_pct'),x.get('last_time'),x.get('currencyCode'),x.get('yrhiprice'),x.get('pe'),x.get('dividendyield'))
except Exception as e:print(e,t[:300])
for u in ['https://ts-api.cnbc.com/harmony/app/charts/1Y.json?symbol=NVDA','https://ts-api.cnbc.com/harmony/app/charts/5Y.json?symbol=EUNL-DE','https://ts-api.cnbc.com/harmony/app/bars/NVDA/1D/20251201000000/20261225000000/adjusted/EST5EDT.json']:
    st,t=g(u);print('H',st,len(t),t[:700])
for u in ['https://www.pse.cz/udaje-o-trhu/akcie/prime-market','https://www.pse.cz/detail/CZ0005112300','https://www.hypoindex.cz/hypoindex-vyvoj/','https://www.kurzy.cz/hypoteky/hypoindex/','https://cbamonitor.cz/statistika/hypotecni-trh','https://www.kurzy.cz/~nr/hypoteky/','https://www.cnb.cz/arad/']:
    st,t=g(u);x=re.sub(r'<(script|style).*?</\1>',' ',t,flags=re.S);x=re.sub(r'<[^>]+>','|',x);x=re.sub(r'[\s|]*\|[\s|]*','|',x);print('W',st,len(t),u);i=[m.start() for m in re.finditer(r'\d,\d\d ?%',x)][:4];print([x[max(0,k-160):k+30] for k in i]);
    if 'pse.cz' in u:k=x.find('Obchodní data|') if 'detail' in u else x.find('ČEZ');print('  ..',x[k:k+1500])
