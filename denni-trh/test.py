import urllib.request,json,re,zipfile,io
UA={'User-Agent':'Mozilla/5.0 (compatible; denni-trh/1.0; osobni pouziti)'}
def g(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25) as r:return r.read()
for d in ['250102','261223']:
    z=zipfile.ZipFile(io.BytesIO(g(f'https://ftp.pse.cz/Results.ak/pl{d}.zip')));print('Z',z.namelist())
    for n in z.namelist():
        if n.upper().startswith('AK'):
            for l in z.read(n).decode('cp1250').splitlines():
                if any(k in l for k in ['CZ0005112300','CZ0008019106','AT0000652011','CZ0009008942','CZ1008000310','CZ0009000121','CZ0008040318','AT0000908504','CZ0005135970']):print('Z',l[:260])
print('P',g('https://ftp.pse.cz/Info.bas/Cz/px.csv').decode()[-120:].split())
t=json.loads(g('https://www.parcelaka.cz/data/opportunities.json'));L=t['opportunities'];print('O',len(L),[k for k in t if k!='opportunities'])
from collections import Counter
print('O',Counter(k for x in L for k in x))
for x in [x for x in L if x.get('fs') or x.get('f')][:3]+[x for x in L if x.get('cena_drive')][:2]+[x for x in L if x['type']=='drazba'][:1]:print('O',json.dumps(x,ensure_ascii=False)[:1100])
import collections
json.dump(L[::3],open('vz.json','w'),ensure_ascii=False)
