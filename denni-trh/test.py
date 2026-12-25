import urllib.request,json
UA={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15'}
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25) as r:return r.status,r.read().decode('utf-8','replace')
    except Exception as e:return 'ERR',repr(e)[:150]
for s in ['EUNL.DE','%5EGSPC','%5ENDX','%5ESTOXX50E','%5EGDAXI','%5EPX','PX.PR','FPXAA.PR','CEZ.PR','KOMB.PR','NVDA','AAPL','MSFT','TSLA','SGO.PA','KRX.IR','HOLN.SW','GC=F','XAUUSD=X','BZ=F','BTC-USD','EURCZK=X','USDCZK=X','CHFCZK=X']:
    st,t=g(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=5d&interval=1d')
    try:
        r=json.loads(t)['chart']['result'][0];m=r['meta'];print(s,st,m.get('regularMarketPrice'),m.get('chartPreviousClose'),m.get('previousClose'),m.get('regularMarketTime'),m.get('currency'),m.get('exchangeTimezoneName'),r.get('timestamp'),r['indicators']['quote'][0].get('close'))
    except Exception as e:print(s,st,t[:120])
for u in ['https://stooq.com/q/l/?s=%5Epx+eunl.de+cez.cz&f=sd2t2ohlcp&h&e=csv','https://www.cnb.cz/cs/financni-trhy/devizovy-trh/kurzy-devizoveho-trhu/kurzy-devizoveho-trhu/denni_kurz.txt','https://www.kurzy.cz/akcie-cz/burza/index-px/','https://www.pse.cz/indexy/hodnoty-indexu/detail/XC0009698371','https://www.fxstreet.cz/rss.xml','https://ct24.ceskatelevize.cz/rss/tema/ekonomika-17','https://www.ceskenoviny.cz/sluzby/rss/ekonomika.php','https://www.kurzy.cz/zpravy/util/forext.dat?type=rss','https://www.irozhlas.cz/rss/irozhlas/section/ekonomika','https://www.patria.cz/rss/zpravy.xml']:
    st,t=g(u);print('\n##',st,len(t),u,'\n',t[:500])
