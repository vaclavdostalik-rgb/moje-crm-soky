import urllib.request,re,json,time
UA={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15','Accept':'application/json,text/html'}
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25) as r:return r.status,r.read().decode('utf-8','replace')
    except Exception as e:return 'ERR',repr(e)[:150]
st,t=g('https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=.SPX%7C.NDX%7CNVDA%7CAAPL%7CMSFT%7CTSLA%7C.STOXX50E%7C.GDAXI%7C%40GC.1%7CXAU%3D%7C%40LCO.1%7CEUNL-DE%7CSGO-FR%7CKRX-IE%7CHOLN-CH%7CBTC.CM%3D&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=0&output=json')
print('CNBC',st,len(t))
try:
    for q in json.loads(t)['FormattedQuoteResult']['FormattedQuote']:print('C',q.get('symbol'),q.get('name'),q.get('last'),q.get('change_pct'),q.get('last_time'),q.get('currencyCode'),q.get('curmktstatus'),q.get('previous_day_closing'),q.get('exchange'))
except Exception as e:print(e,t[:300])
S='EUNL.DE,%5EGSPC,%5ENDX,%5ESTOXX50E,%5EGDAXI,SGO.PA,KRX.IR,HOLN.SW,GC%3DF,BZ%3DF,NVDA,AAPL,MSFT,TSLA'
for h in('query2','query1'):
    st,t=g(f'https://{h}.finance.yahoo.com/v7/finance/spark?symbols={S}&range=5d&interval=1d');print('Y',h,st,t[:500])
    if st==200:break
    time.sleep(8)
for u in ['https://www.pse.cz/detail/CZ0005112300','https://www.pse.cz/detail/CZ0008019106']:
    st,t=g(u);x=re.sub(r'<(script|style).*?</\1>',' ',t,flags=re.S);x=re.sub(r'<[^>]+>','|',x);x=re.sub(r'[\s|]*\|[\s|]*','|',x);i=x.find('Změna');print('P',u,st,len(t),x[max(0,i-300):i+300])
for u in ['https://api.frankfurter.dev/v1/latest?base=CZK&symbols=EUR,USD,CHF','https://api.coinbase.com/v2/prices/BTC-USD/spot','https://api.exchange.coinbase.com/products/BTC-USD/stats','https://api.gold-api.com/price/XAU']:print('A',u,*[str(z)[:300] for z in g(u)])
