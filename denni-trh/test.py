import urllib.request,json,re,zipfile,io
UA={'User-Agent':'Mozilla/5.0 (compatible; denni-trh/1.0; osobni pouziti)'}
def g(u,h={},enc='utf-8'):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={**UA,**h}),timeout=25) as r:
            b=r.read();return r.status,b if enc is None else b.decode(enc,'replace')
    except Exception as e:return 'ERR',repr(e)[:150]
def ls(u):
    st,t=g(u);return [(re.sub(r'<[^>]+>','',l)).strip() for l in t.split('<br>')]
L=ls('https://ftp.pse.cz/Results.ak/');print('P root',len(L),L[:22],L[-12:])
print('P 2025',ls('https://ftp.pse.cz/Results.ak/2025/')[:3],ls('https://ftp.pse.cz/Results.ak/2025/')[-3:])
print('P info',ls('https://ftp.pse.cz/Info.bas/Cz/'))
for f in ['ak261223','AK261223','pl261223']:
  for e in ['csv','zip','txt','']:pass
names=re.findall(r'HREF="(/Results\.ak/[^"]+\.(?:csv|zip|txt|CSV))"',g('https://ftp.pse.cz/Results.ak/')[1],re.I)
print('P names',len(names),names[:3],names[-6:])
if names:
    st,b=g('https://ftp.pse.cz'+names[-1],enc=None);print('P file',st,len(b),b[:900])
st,t=g('https://www.hypoindex.cz/');i=t.find('Aktuální výše');print('HY',repr(t[i-500:i+300]));
for m in re.findall(r'data-[a-z]+="[^"]*(?:2026|4\.91)[^"]*"',t)[:4]:print('HY2',m[:400])
i=t.find('4.91%');print('HY3',repr(t[i-900:i+500]))
