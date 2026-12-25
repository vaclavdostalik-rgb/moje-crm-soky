"""Jednou denně: historie cen pro grafy, výkonnost, kalendář událostí a úrokové sazby.
Zdroje: CNBC, Burza cenných papírů Praha, Nasdaq (kalendář), ČNB, ECB, Swiss Life Hypoindex (Hypoindex.cz), ČBA Hypomonitor.
Volání: python3 data.py <složka s ceny.json> [znovu]"""
import csv, html, io, json, math, os, re, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from nastroje import CNBC, PSE, UA

OUT = sys.argv[1]
G = os.path.join(OUT, 'graf')
os.makedirs(G, exist_ok=True)
NOW = datetime.now(ZoneInfo('Europe/Prague'))
DNES = NOW.strftime('%Y-%m-%d')
errors = []


def raw(url, h={}):
    with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **h}), timeout=40) as r:
        return r.read()


def get(url, h={}): return raw(url, h).decode('utf-8', 'replace')


def load(n, d):
    try:
        with open(os.path.join(OUT, n), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return d


def save(n, o):
    with open(os.path.join(OUT, n), 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, separators=(',', ':'))


def text(t):
    t = re.sub(r'<(script|style).*?</\1>', ' ', t, flags=re.S)
    return html.unescape(re.sub(r'[\s|]*\|[\s|]*', '|', re.sub(r'<[^>]+>', '|', t)))


stat = load('stat.json', {'den': '', 'items': {}})
if stat['den'] == DNES and 'znovu' not in sys.argv:
    print('Dnes už hotovo.'); sys.exit()


# ---------- historie cen ----------
def bars(sym, r):
    b = json.loads(get(f'https://ts-api.cnbc.com/harmony/app/charts/{r}.json?symbol=' + urllib.request.quote(sym, safe='')))['barData']['priceBars']
    m = {}
    for x in b:
        v, t = float(x['close']), x['tradeTime']
        if v > 0: m[f'{t[:4]}-{t[4:6]}-{t[6:8]}'] = v
    return m


def rnd(v): return float(f'{v:.6g}')


def pack(day, week):
    day, week = dict(sorted(day.items())[-520:]), dict(sorted(week.items())[-525:])
    return {'d': list(day), 'c': [rnd(v) for v in day.values()], 'wd': list(week), 'wc': [rnd(v) for v in week.values()]}


def svet(a):
    sym, k = a
    try:
        d, w = bars(sym, '1Y'), bars(sym, '5Y')
        if len(d) < 50: raise ValueError(f'jen {len(d)} dní')
        save(f'graf/{k}.json', pack(d, w))
    except Exception as e: errors.append(f'graf {k}: {e!r}'[:110])


def praha():
    old = {k: load(f'graf/{k}.json', {'d': [], 'c': []}) for k in PSE if k != 'px'}
    day = {k: dict(zip(o['d'], o['c'])) for k, o in old.items()}
    last = max((max(x) for x in day.values() if x), default='')
    names = sorted(set(re.findall(r'/Results\.ak/(pl(\d{6})\.zip)', get('https://ftp.pse.cz/Results.ak/'))))
    todo = [(n, f'20{s[:2]}-{s[2:4]}-{s[4:]}') for n, s in names if f'20{s[:2]}-{s[2:4]}-{s[4:]}' > last]
    isin = {i: k for k, i in PSE.items()}

    def one(a):
        n, d = a
        try:
            z = zipfile.ZipFile(io.BytesIO(raw('https://ftp.pse.cz/Results.ak/' + n)))
            f = next(x for x in z.namelist() if x.upper().startswith('AK'))
            return [(isin[r[0]], d, float(r[4])) for r in csv.reader(io.StringIO(z.read(f).decode('cp1250'))) if r and r[0] in isin and float(r[4]) > 0]
        except Exception as e: errors.append(f'{n}: {e!r}'[:90]); return []
    with ThreadPoolExecutor(4) as p:
        for rows in p.map(one, todo):
            for k, d, v in rows: day[k][d] = v
    for k, m in day.items():
        if len(m) > 20: save(f'graf/{k}.json', pack(m, tyden(m)))
    m = {}
    for r in csv.reader(io.StringIO(get('https://ftp.pse.cz/Info.bas/Cz/px.csv'))):
        if len(r) > 1 and re.fullmatch(r'\d\d\.\d\d\.\d{4}', r[0]): m['-'.join(reversed(r[0].split('.')))] = float(r[1])
    save('graf/px.json', pack(m, tyden(m)))


def tyden(m):
    w = {}
    for d, v in sorted(m.items()): w[date.fromisoformat(d).isocalendar()[:2]] = (d, v)
    return dict(w.values())


def vykon(k):
    g = load(f'graf/{k}.json', None)
    if not g or len(g['c']) < 21: return None
    d, c = g['d'], g['c']; n = date.fromisoformat(d[-1])

    def pred(dni):  # změna proti poslednímu závěru před daným počtem dní
        t = (n - timedelta(days=dni)).isoformat()
        i = [j for j, x in enumerate(d) if x <= t]
        if i: return round((c[-1] / c[i[-1]] - 1) * 100, 2)
        i = [j for j, x in enumerate(g['wd']) if x <= t]
        return round((c[-1] / g['wc'][i[-1]] - 1) * 100, 2) if i else None
    y0 = [j for j, x in enumerate(d) if x < f'{n.year}-01-01']
    rok = [(x, v) for x, v in zip(d, c) if x > (n - timedelta(days=365)).isoformat()]
    rv = [v for _, v in rok]; ret = [math.log(b / a) for a, b in zip(rv, rv[1:])]
    m = sum(ret) / len(ret); sd = math.sqrt(sum((x - m) ** 2 for x in ret) / max(1, len(ret) - 1))
    top, dd = rv[0], 0
    for v in rv: top = max(top, v); dd = min(dd, v / top - 1)
    perrok = len(rv) / max(1, (n - date.fromisoformat(rok[0][0])).days) * 365
    o = {'t': pred(7), 'm': pred(30), 'm3': pred(91), 'm6': pred(182), 'r': pred(365), 'r5': pred(1826), 'r10': pred(3640), 'ytd': round((c[-1] / c[y0[-1]] - 1) * 100, 2) if y0 else None,
         'vol': round(sd * math.sqrt(perrok) * 100, 1), 'dd': round(dd * 100, 1), 'hi': max(rv), 'lo': min(rv), 'sp': [rnd(v) for v in c[-30:]]}
    if len(c) >= 50: o['s50'] = rnd(sum(c[-50:]) / 50)
    if len(c) >= 200: o['s200'] = rnd(sum(c[-200:]) / 200)
    return o


# ---------- kalendář ----------
US = {s: k for s, k in CNBC.items() if re.fullmatch(r'[A-Z.]+', s) and not s.startswith('.')}
EV = [(r'^(Core )?CPI|Consumer Price Index', 'Inflace (spotřebitelské ceny)'), (r'^PPI|Producer Price', 'Ceny výrobců'), (r'Nonfarm Payrolls', 'Nová pracovní místa (NFP)'), (r'^Unemployment Rate', 'Nezaměstnanost'),
      (r'^GDP', 'Růst ekonomiky (HDP)'), (r'^(Core )?PCE Price', 'Inflace podle PCE'), (r'^(Core )?Retail Sales', 'Maloobchodní tržby'), (r'ISM Manufacturing PMI|Manufacturing PMI$', 'Nálada v průmyslu (PMI)'),
      (r'Services PMI|Non-Manufacturing PMI', 'Nálada ve službách (PMI)'), (r'Industrial Production', 'Průmyslová výroba'), (r'Initial Jobless Claims', 'Nové žádosti o podporu'), (r'Consumer Confidence', 'Důvěra spotřebitelů'),
      (r'Crude Oil Inventories', 'Zásoby ropy'), (r'Building Permits', 'Stavební povolení'), (r'Housing Starts', 'Zahájené stavby'), (r'New Home Sales|Existing Home Sales', 'Prodeje domů'), (r'Ifo Business Climate', 'Index nálady Ifo'), (r'ZEW Economic Sentiment', 'Index očekávání ZEW')]
ZEM = {'United States': 'USA', 'Euro Zone': 'Eurozóna', 'Germany': 'Německo', 'Czech Republic': 'Česko'}


def zisk(s):  # „($0.46)“ je ztráta
    m = re.search(r'[\d.]+', s or '')
    return ('-' if m and '(' in s else '') + m[0] if m else ''


def usd(s):
    d = re.fullmatch(r'(\d+)/(\d+)/(\d{4})', s or '')
    return f'{d[3]}-{int(d[1]):02}-{int(d[2]):02}' if d else ''


def cas(d, t):  # čas je v New Yorku, převedeme na pražský
    try: return datetime.fromisoformat(f'{d}T{t}').replace(tzinfo=ZoneInfo('America/New_York')).astimezone(ZoneInfo('Europe/Prague')).strftime('%H:%M')
    except ValueError: return ''


def nasdaq(a):
    typ, d = a
    q = (date.fromisoformat(d) + timedelta(days=1)).isoformat() if typ == 'economicevents' else d  # tenhle kalendář vede události o den později
    try: j = json.loads(get(f'https://api.nasdaq.com/api/calendar/{typ}?date={q}', {'Accept': 'application/json'}))['data'] or {}
    except Exception as e: errors.append(f'{typ} {d}: {e!r}'[:90]); return []
    out = []
    if typ == 'earnings':
        for r in j.get('rows') or []:
            if r['symbol'] in US: out.append({'d': d, 't': 'vysledky', 'k': US[r['symbol']], 'odh': zisk(r.get('epsForecast')), 'loni': zisk(r.get('lastYearEPS'))})
    elif typ == 'dividends':
        for r in (j.get('calendar') or {}).get('rows') or []:
            if r['symbol'] in US: out.append({'d': usd(r['dividend_Ex_Date']) or d, 't': 'dividenda', 'k': US[r['symbol']], 'cas': '', 'odh': f"{r['dividend_Rate']} USD", 'loni': usd(r.get('payment_Date'))})
    else:
        for r in j.get('rows') or []:
            if r['country'] not in ZEM: continue
            n = html.unescape(r['eventName']).strip(); cz = next((c for p, c in EV if re.search(p, n, re.I)), None)
            if not cz: continue
            q = re.search(r'\((MoM|YoY|QoQ)\)', n); q = {'MoM': ', měsíčně', 'YoY': ', meziročně', 'QoQ': ', čtvrtletně'}.get(q[1], '') if q else ''
            f = lambda s: html.unescape(s or '').replace('\u00a0', ' ').strip()
            out.append({'d': d, 't': 'data', 'zem': ZEM[r['country']], 'n': ('Jádrová ' + cz[0].lower() + cz[1:] if n.startswith('Core') else cz) + q, 'cas': cas(d, r['gmt']), 'odh': f(r['consensus']), 'loni': f(r['previous']), 'skut': f(r['actual'])})
    return out


def banky(old):
    o = [x for x in old if x['t'] == 'sazby' and x['d'] >= DNES]
    def nove(kdo, ds):
        nonlocal o
        ds = [d for d in ds if d >= DNES]
        if ds: o = [x for x in o if x['kdo'] != kdo] + [{'d': d, 't': 'sazby', 'kdo': kdo} for d in ds]
    try:
        r = []
        for y in (NOW.year, NOW.year + 1):
            try: t = text(get(f'https://www.cnb.cz/cs/cnb-news/aktuality/Terminy-jednani-bankovni-rady-CNB-vnbsproce-{y}/'))
            except Exception: continue
            r += [f'{m[3]}-{int(m[2]):02}-{int(m[1]):02}' for m in re.finditer(r'(\d+)\. (\d+)\. (20\d\d)\|[^|]*měnověpol', t)]
        nove('ČNB', sorted(set(r)))
    except Exception as e: errors.append(f'kalendář ČNB: {e!r}'[:100])
    try:
        r = set()
        for m in re.finditer(r'(\d\d)/(\d\d)/(20\d\d)\|((?:(?!\d\d/\d\d/20\d\d).)*)', text(get('https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html')), re.S):
            x = date(int(m[3]), int(m[2]), int(m[1]))
            if 'ECB: monetary policy meeting' in m[4]: r.add((x + timedelta(days='Day 1' in m[4])).isoformat())
        nove('ECB', sorted(r))
    except Exception as e: errors.append(f'kalendář ECB: {e!r}'[:100])
    # Fed: tiskové zprávy z 12. 11. 2026, jednání 26.–27. 10. 2027 je bez rozhodnutí o sazbách
    nove('Fed', ['2027-01-27', '2027-03-17', '2027-04-28', '2027-06-09', '2027-07-28', '2027-09-15', '2027-11-17', '2028-01-26'])
    return o


def kalendar():
    old = load('kalendar.json', {'items': []})['items']
    days = [(NOW + timedelta(days=i)) for i in range(0, 46)]; days = [d.strftime('%Y-%m-%d') for d in days if d.weekday() < 5]
    jobs = [('earnings', d) for d in days] + [('dividends', d) for d in days[:26]] + [('economicevents', d) for d in days[:8]]
    with ThreadPoolExecutor(4) as p: L = [x for r in p.map(nasdaq, jobs) for x in r]
    if not L: L = [x for x in old if x['t'] != 'sazby' and x['d'] >= DNES]
    seen, U = set(), []
    for x in L + banky(old):
        i = (x['d'], x['t'], x.get('k') or x.get('kdo') or x.get('zem', '') + x['n'])  # stejný údaj jen jednou
        if i not in seen: seen.add(i); U.append(x)
    save('kalendar.json', {'den': DNES, 'items': sorted(U, key=lambda x: (x['d'], x['t']))}); return len(U)


# ---------- úrokové sazby pro Pozemky a kalkulačky ----------
MES = 'leden únor březen duben květen červen červenec srpen září říjen listopad prosinec'.split()


def sazby():
    s = load('sazby.json', {})
    try:
        t = get('https://www.hypoindex.cz/'); v = float(re.search(r'<p>%<b>\s*([\d.,]+)\s*</b>\s*<span>Aktuální výše Swiss Life Hypoindexu', t)[1].replace(',', '.'))
        rada = [float(x) for x in re.findall(r"data-value='([\d.]+)'", t)]
        if not 1 < v < 15: raise ValueError(v)
        o = s.get('hypoindex') or {}
        s['hypoindex'] = {'v': v, 'rada': rada, 'zmena': DNES if o and o.get('v') != v else o.get('zmena', ''), 'zdroj': 'Swiss Life Hypoindex, Hypoindex.cz', 'url': 'https://www.hypoindex.cz/', 'overeno': DNES}
    except Exception as e: errors.append(f'hypoindex: {e!r}'[:110])
    try:
        t = text(get('https://cbamonitor.cz/statistika/hypotecni-trh'))
        m = re.search(r'ČBA Hypomonitor:[^|]*?(\d,\d\d) ?%', t); w = next((x for x in MES if re.search({'září': 'zář', 'květen': 'květn', 'červenec': 'července|červencov', 'červen': 'červn|června', 'únor': 'únor', 'leden': 'ledn', 'říjen': 'říj', 'prosinec': 'prosin', 'duben': 'dubn', 'březen': 'březn', 'srpen': 'srpn'}.get(x, x), m[0], re.I)), '')
        v = float(m[1].replace(',', '.'))
        if not 1 < v < 15: raise ValueError(v)
        s['cba'] = {'v': v, 'mesic': w, 'zdroj': 'ČBA Hypomonitor', 'url': 'https://cbamonitor.cz/statistika/hypotecni-trh', 'overeno': DNES}
    except Exception as e: errors.append(f'čba: {e!r}'[:110])
    c = load('ceny.json', {'items': {}})['items']
    for k in ('cnb', 'ecb'):
        if k in c: s[k] = {'v': c[k]['v'], 'note': c[k].get('note', ''), 'overeno': DNES}
    s['den'] = DNES; save('sazby.json', s); return s


def krok(n, f):
    try: return f()
    except Exception as e: errors.append(f'{n}: {e!r}'[:150])


print('sazby', krok('sazby', sazby))
with ThreadPoolExecutor(5) as p: list(p.map(svet, CNBC.items()))
krok('praha', praha)
for k in list(CNBC.values()) + list(PSE):
    x = krok('výkon ' + k, lambda: vykon(k))
    if x: stat['items'][k] = x
print('kalendář', krok('kalendář', kalendar))
stat.update(den=DNES, errors=errors); save('stat.json', stat)
print('grafů', len(os.listdir(G)), 'výkonnost', len(stat['items']), 'chyby', errors)
