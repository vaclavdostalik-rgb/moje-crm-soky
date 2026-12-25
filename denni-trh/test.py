import urllib.request,json,re
UA={'User-Agent':'Mozilla/5.0 (compatible; denni-trh/1.0; osobni pouziti)'}
def g(u,h={},enc='utf-8'):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={**UA,**h}),timeout=25) as r:return r.status,r.read().decode(enc,'replace')
    except Exception as e:return 'ERR',repr(e)[:150]
for u in ['https://ftp.pse.cz/Results.ak/AK261223.csv','http://ftp.pse.cz/Results.ak/AK261223.csv','https://ftp.pse.cz/Results.ak/','https://ftp.pse.cz/Info.bas/Cz/px.csv','https://ftp.pse.cz/Info.bas/Cz/PX.CSV','http://ftp.pse.cz/Info.bas/Cz/','https://ftp.pse.cz/']:
    st,t=g(u,enc='cp1250');print('P',st,len(t),u,repr(t[:700]))
st,t=g('https://www.pse.cz/indexy/hodnoty-indexu/detail/XC0009698371')
for k in ['ajax','istorick','chart','endpoint','fetch(','csv','xlsx']:
    for m in list(re.finditer(re.escape(k),t))[:4]:print('K',k,repr(t[max(0,m.start()-150):m.start()+200]))
for u in ['zlevneni','zmizele','index']:
    st,t=g('https://www.parcelaka.cz/data/%s.json'%u);print('Z',u,st,len(t),t[:1500])
