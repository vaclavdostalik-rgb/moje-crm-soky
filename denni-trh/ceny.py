"""Stáhne tržní ceny pro aplikaci Denní trh a zapíše ceny.json a historie.json do zadané složky.
Zdroje: CNBC (svět, jedním dotazem), Burza cenných papírů Praha, ČNB, ECB, ČTK (titulky). Bez klíčů a přihlášení."""
import csv, io, json, os, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

OUT = sys.argv[1]
PRG = ZoneInfo('Europe/Prague')
NOW = datetime.now(PRG)
UA = {'User-Agent': 'Mozilla/5.0 (compatible; denni-trh/1.0; osobni pouziti)'}
CNBC = {'.SPX': 'spx', '.NDX': 'ndx', 'NVDA': 'nvda', 'AAPL': 'aapl', 'MSFT': 'msft', 'TSLA': 'tsla', '.STOXX50E': 'sx5e',
        '.GDAXI': 'dax', 'XAU=': 'gold', '@LCO.1': 'brent', 'EUNL-DE': 'etf', 'SGO-FR': 'sgo', 'KRX-IE': 'krx', 'HOLN-CH': 'holn', 'BTC.CM=': 'btc'}
PSE = {'px': 'https://www.pse.cz/indexy/hodnoty-indexu/detail/XC0009698371', 'cez': 'https://www.pse.cz/detail/CZ0005112300', 'kb': 'https://www.pse.cz/detail/CZ0008019106'}


def get(url, enc='utf-8'):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode(enc, 'replace')


def num(s):
    return float(re.sub(r'[\s\u00a0]', '', str(s)).replace(',', '.'))


def load(name, default):
    try:
        with open(os.path.join(OUT, name), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


old = load('ceny.json', {'items': {}})
hist = load('historie.json', {'close': {}, 'days': {}, 'ticks': []})
items, errors, new = dict(old['items']), [], {}


def put(k, v, chg, date, time='', note=None):
    """Přijme hodnotu jen tehdy, když dává smysl proti předchozí a proti uvedené změně."""
    p = items.get(k)
    if not v > 0 or not re.fullmatch(r'\d{4}-\d\d-\d\d', date) or date > (NOW + timedelta(days=1)).strftime('%Y-%m-%d'):
        errors.append(f'{k}: neplatná hodnota'); return
    if p and date < p['date']:
        return
    lim = 0.35 if k == 'btc' else 0.25
    if p and k not in ('cnb', 'ecb') and abs(v / p['v'] - 1) > lim and not (chg is not None and abs(v / (1 + chg / 100) / p['v'] - 1) < 0.08):
        errors.append(f'{k}: skok z {p["v"]} na {v}, ponechána stará hodnota'); return
    x = {'v': round(v, 4), 'chg': None if chg is None else round(chg, 2), 'date': date}
    if time: x['time'] = time
    if note: x['note'] = note
    new[k] = items[k] = x


def world():
    u = 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' + '%7C'.join(urllib.request.quote(s) for s in CNBC) + '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=0&output=json'
    for q in json.loads(get(u))['FormattedQuoteResult']['FormattedQuote']:
        k = CNBC.get(q.get('symbol'))
        if not k or not q.get('last') or not q.get('last_time'): continue
        v = float(q['last'].replace(',', '').rstrip('%')); t = q['last_time']; time = ''
        if 'T' in t:
            d = datetime.fromisoformat(re.sub(r'([+-]\d\d)(\d\d)$', r'\1:\2', t)).astimezone(PRG)
            if d > NOW + timedelta(minutes=5): d, late = d - timedelta(days=1), True  # CNBC občas uvede čas v budoucnu
            else: late = False
            date, time = d.strftime('%Y-%m-%d'), '' if late else d.strftime('%H:%M')
        else: date = t[:10]
        c = q.get('change_pct') or ''
        m = re.fullmatch(r'([+-]?[\d.,]+)%', c)
        chg = float(m[1].replace(',', '')) if m else None
        p = items.get(k)
        if chg is None and p and p['date'] == date and abs(p['v'] - v) < 1e-6: chg = p['chg']
        if chg is None:  # „UNCH“: změnu dopočítáme z posledního závěru jiného dne
            prev = [h[k] for d, h in sorted(hist['close'].items()) if d < date and h.get(k)]
            chg = (v / prev[-1] - 1) * 100 if prev else 0.0
        put(k, v, chg, date, time)


def prague():
    for k, u in PSE.items():
        try:
            t = re.sub(r'<(script|style).*?</\1>', ' ', get(u), flags=re.S)
            t = re.sub(r'[\s|]*\|[\s|]*', '|', re.sub(r'<[^>]+>', '|', t))
            m = re.search(r'Datum a čas\|(\d\d)\.(\d\d)\.(\d{4})\|(\d\d:\d\d):\d\d\|Aktuální (?:hodnota|cena)\|([\d\s\u00a0]+,\d+)(?: Kč)?\|Změna\|([+-]?[\d\s]+,\d+) %', t)
            put(k, num(m[5]), num(m[6]), f'{m[3]}-{m[2]}-{m[1]}', m[4])
        except Exception as e: errors.append(f'{k}: {e!r}'[:120])


def cnb():
    rows = get('https://www.cnb.cz/cs/financni-trhy/devizovy-trh/kurzy-devizoveho-trhu/kurzy-devizoveho-trhu/denni_kurz.txt').splitlines()
    d = datetime.strptime(rows[0].split(' #')[0].strip(), '%d.%m.%Y').strftime('%Y-%m-%d')
    for r in csv.reader(rows[2:], delimiter='|'):
        if len(r) == 5 and r[3] in ('EUR', 'USD', 'CHF'):
            k, v = r[3].lower() + 'czk', num(r[4]) / num(r[2]); p = items.get(k)
            put(k, v, p['chg'] if p and p['date'] == d else (v / p['v'] - 1) * 100 if p else 0.0, d)


def rates():
    try:
        r = [x for x in csv.reader(io.StringIO(get('https://www.cnb.cz/cs/casto-kladene-dotazy/.galleries/vyvoj_repo_historie.txt')), delimiter='|') if re.fullmatch(r'\d{8}', x[0].strip())][-1]
        d = r[0].strip(); put('cnb', num(r[1]), None, f'{d[:4]}-{d[4:6]}-{d[6:]}', note=f'platí od {int(d[6:])}. {int(d[4:6])}. {d[:4]}')
    except Exception as e: errors.append(f'cnb: {e!r}'[:120])
    try:
        r = list(csv.DictReader(io.StringIO(get('https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV?lastNObservations=1&format=csvdata'))))[-1]
        put('ecb', float(r['OBS_VALUE']), None, r['TIME_PERIOD'], note='depozitní sazba')
    except Exception as e: errors.append(f'ecb: {e!r}'[:120])


def news():
    good = re.compile(r'burz|akci|index|investi|korun[aya]\b|kurz|dolar|euro\b|ČNB|ECB|Fed|sazb|hypoték|inflac|HDP|stavebn|stavař|bydlen|realit|nemovitost|rop[ay]|zlat|plyn|energ|ekonomik|banka|banky|cen[ya] ', re.I)
    out = []
    for it in ET.fromstring(get('https://www.ceskenoviny.cz/sluzby/rss/ekonomika.php').encode()).iter('item'):
        t, l = (it.findtext('title') or '').strip(), (it.findtext('link') or '').strip()
        if good.search(t) and l.startswith('https://'):
            try: when = parsedate_to_datetime(it.findtext('pubDate')).astimezone(PRG)
            except Exception: when = None
            out.append({'title': t, 'text': f'{when.day}. {when.month}. {when:%H:%M}' if when else '', 'source': 'ČTK, České noviny', 'url': l})
        if len(out) == 6: break
    return out


for f in (world, prague, cnb, rates):
    try: f()
    except Exception as e: errors.append(f'{f.__name__}: {e!r}'[:150])
try: nws = news() or old.get('news', [])
except Exception as e: nws = old.get('news', []); errors.append(f'news: {e!r}'[:120])
if not any(k in new for k in ('etf', 'spx', 'px', 'btc')): sys.exit('Nepodařilo se stáhnout nic: ' + '; '.join(errors))


def cz(x): return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.2f}'.replace('.', ',') + ' %'
def c(k): return (items.get(k) or {}).get('chg') or 0
us, eu = c('spx'), c('sx5e')
if us > .3 and eu > .3: head = 'Akcie v USA i Evropě rostou'
elif us < -.3 and eu < -.3: head = 'Akcie v USA i Evropě klesají'
elif abs(us) <= .3 and abs(eu) <= .3: head = 'Na burzách je klid'
elif us * eu > 0: head = 'Akcie v USA i Evropě mírně ' + ('rostou' if us > 0 else 'klesají')
else: head = f'Amerika {"nahoru" if us > 0 else "dolů"}, Evropa {"nahoru" if eu > 0 else "dolů"}'
summ = f'Poslední změny: americký S&P 500 {cz(us)}, evropský Euro Stoxx 50 {cz(eu)}, pražský PX {cz(c("px"))}, ropa {cz(c("brent"))} a bitcoin {cz(c("btc"))}.'

stamp = NOW.isoformat(timespec='seconds')
vals = {k: x['v'] for k, x in items.items() if k not in ('cnb', 'ecb')}
day = NOW.strftime('%Y-%m-%d')
hist['ticks'] = [t for t in hist['ticks'] if t['t'][:10] >= (NOW - timedelta(days=10)).strftime('%Y-%m-%d')] + [{'t': stamp, **vals}]
if NOW.weekday() < 5: hist['close'][day] = vals
hist['close'] = dict(sorted(hist['close'].items())[-800:])
e = items.get('etf')
if e and 'eurczk' in items:
    fx = items['eurczk']
    if e['date'] >= max(hist['days'], default='0'): hist['days'][e['date']] = {'etf': e['v'], 'eurczk': fx['v']}
for n, o in (('ceny.json', {'updated': stamp, 'headline': head, 'summary': summ, 'items': items, 'news': nws, 'errors': errors}), ('historie.json', hist)):
    with open(os.path.join(OUT, n), 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
print('Nové:', sorted(new), '\nChyby:', errors); print(json.dumps(items, ensure_ascii=False)); print([x['title'] for x in nws])
