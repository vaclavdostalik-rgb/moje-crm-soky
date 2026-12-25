import urllib.request,re
UA={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15'}
t=urllib.request.urlopen(urllib.request.Request('https://www.pse.cz/indexy/hodnoty-indexu/detail/XC0009698371',headers=UA),timeout=25).read().decode()
t=re.sub(r'<(script|style).*?</\1>',' ',t,flags=re.S);t=re.sub(r'<[^>]+>','|',t);t=re.sub(r'[\s|]*\|[\s|]*','|',t)
i=t.find('PX');print(len(t));[print('>>',t[m.start()-150:m.start()+250]) for m in list(re.finditer(r'2[\s\u00a0]?[56]\d\d[,.]\d\d',t))[:3]]
