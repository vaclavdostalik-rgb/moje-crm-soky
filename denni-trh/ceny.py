"""Stáhne tržní ceny pro aplikaci Denní trh a zapíše ceny.json a historie.json do zadané složky.
Zdroje: CNBC (svět, jedním dotazem), Burza cenných papírů Praha, ČNB, ECB, ČTK (titulky). Bez klíčů a přihlášení."""
import csv, io, json, os, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from nastroje import CNBC, PSE, INFO, UA

OUT = sys.argv[1]
PRG = ZoneInfo('Europe/Prague')
NOW = datetime.now(PRG)
PDET = 'https://www.pse.cz/'


def raw(url):
    for i in (0, 1):  # jeden opakovaný pokus
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r: return r.read()
        except Exception:
            if i: raise


def get(url, enc='utf-8'): return raw(url).decode(enc, 'replace')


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


def put(k, v, chg, date, time='', note=None, ext=None):
    """Přijme hodnotu jen tehdy, když dává smysl proti předchozí a proti uvedené změně."""
    p = items.get(k)
    if not v > 0 or not re.fullmatch(r'\d{4}-\d\d-\d\d', date) or date > (NOW + timedelta(days=1)).strftime('%Y-%m-%d'):
        errors.append(f'{k}: neplatná hodnota'); return
    if p and date < p['date']:
        return
    lim = 0.35 if k in ('btc', 'eth', 'sol', 'gas', 'vix') else 0.25
    if p and k not in ('cnb', 'ecb') and abs(v / p['v'] - 1) > lim and not (chg is not None and abs(v / (1 + chg / 100) / p['v'] - 1) < 0.08):
        errors.append(f'{k}: skok z {p["v"]} na {v}, ponechána stará hodnota'); return
    x = {'v': round(v, 4), 'chg': None if chg is None else round(chg, 2), 'date': date}
    if time: x['time'] = time
    if note: x['note'] = note
    for a, b in (ext or {}).items():
        if b not in (None, ''): x[a] = b
    new[k] = items[k] = x


def f(s, nas=False):
    """Číslo z textu typu „1,234.5“, „12.3%“ nebo „3.404T“ (nas=True převede na celé jednotky)."""
    m = re.fullmatch(r'([+-]?[\d,]*\.?\d+)\s*([KMBT%]?)', str(s or '').strip())
    if not m: return None
    v = float(m[1].replace(',', ''))
    return v * {'K': 1e3, 'M': 1e6, 'B': 1e9, 'T': 1e12}.get(m[2], 1) if nas else v


def detail(q):
    o = {'o': f(q.get('open')), 'h': f(q.get('high')), 'l': f(q.get('low')), 'rh': f(q.get('yrhiprice')), 'rl': f(q.get('yrloprice')) or None, 'vol': f(q.get('volume_alt'), True), 'avol': f(q.get('tendayavgvol'), True)}
    if q.get('subType') == 'Common Stock' or q.get('pe'):
        o |= {'pe': f(q.get('pe')), 'fpe': f(q.get('fpe')), 'eps': f(q.get('eps')), 'cap': f(q.get('mktcapView'), True), 'beta': f(q.get('beta')), 'trz': f(q.get('revenuettm'), True), 'mar': f(q.get('NETPROFTTM')), 'roe': f(q.get('ROETTM')), 'dluh': f(q.get('DEBTEQTYQ')), 'ps': f(q.get('psales'))}
    o |= {'dy': f(q.get('dividendyield')), 'div': f(q.get('dividend')) if f(q.get('dividendyield')) else None}
    return o


def world():
    u = 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=0&output=json&symbols='
    S, Q = list(CNBC), []
    for i in range(0, len(S), 45):
        try: Q += json.loads(get(u + urllib.request.quote('|'.join(S[i:i + 45]), safe='')))['FormattedQuoteResult']['FormattedQuote']
        except Exception as e: errors.append(f'CNBC {i}: {e!r}'[:120])
    for q in Q:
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
        if k in ('us10y', 'de10y'): chg = None
        put(k, v, chg, date, time, ext=detail(q))


def prague():
    for k, isin in PSE.items():
        try:
            t = re.sub(r'<(script|style).*?</\1>', ' ', get(PDET + ('indexy/hodnoty-indexu/detail/' if k == 'px' else 'detail/') + isin), flags=re.S)
            t = re.sub(r'[\s|]*\|[\s|]*', '|', re.sub(r'<[^>]+>', '|', t)).replace('&nbsp;', ' ')
            m = re.search(r'Datum a čas\|(\d\d)\.(\d\d)\.(\d{4})\|(\d\d:\d\d):\d\d\|Aktuální (?:hodnota|cena)\|([\d\s\u00a0]+,\d+)(?: Kč)?\|Změna\|([+-]?[\d\s]+,\d+) %', t)

            def p(n, u=r'(?: Kč| mil\. Kč| ks)?'):
                x = re.search(re.escape(n) + r'\|([\d\s\u00a0]+(?:,\d+)?)' + u + r'\|', t)
                return num(x[1]) if x else None
            v, e = num(m[5]), {}
            if k != 'px':
                e = {'o': p('Otevírací cena'), 'h': p('Denní maximum'), 'l': p('Denní minimum'), 'rh': p('Roční maximum'), 'rl': p('Roční minimum'), 'vol': p('Celkový objem v ks'), 'cap': (p('Tržní kapitalizace') or 0) * 1e6 or None}
                x = re.search(r'Poslední dividenda\|([\d,]+)\|Měna dividendy\|(\w+)\|Dividenda ex date\|(\d+)\.\s*(\d+)\.\s*(\d{4})', t)
                if x:
                    d, ex = num(x[1]), f'{x[5]}-{int(x[4]):02}-{int(x[3]):02}'
                    fx = 1 if x[2] == 'CZK' else (items.get(x[2].lower() + 'czk') or {}).get('v')
                    e |= {'div': d, 'dm': x[2], 'ex': ex}
                    if fx and ex > (NOW - timedelta(days=400)).strftime('%Y-%m-%d'): e['dy'] = round(d * fx / v * 100, 2)
            put(k, v, num(m[6]), f'{m[3]}-{m[2]}-{m[1]}', m[4], ext=e)
        except Exception as e: errors.append(f'{k}: {e!r}'[:120])


def cnb():
    rows = get('https://www.cnb.cz/cs/financni-trhy/devizovy-trh/kurzy-devizoveho-trhu/kurzy-devizoveho-trhu/denni_kurz.txt').splitlines()
    d = datetime.strptime(rows[0].split(' #')[0].strip(), '%d.%m.%Y').strftime('%Y-%m-%d')
    for r in csv.reader(rows[2:], delimiter='|'):
        if len(r) == 5 and r[3] in ('EUR', 'USD', 'CHF', 'GBP', 'JPY'):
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


ZPR = [('ČTK, České noviny', 'https://www.ceskenoviny.cz/sluzby/rss/ekonomika.php', 9), ('iROZHLAS', 'https://www.irozhlas.cz/rss/irozhlas/section/ekonomika', 6), ('Kurzy.cz', 'https://www.kurzy.cz/zpravy/util/forext.dat?type=rss', 4)]


def news():
    good = re.compile(r'burz|akci[eíio]\b|index|investi|korun[aya]\b|kurz|dolar|euro\b|ČNB|ECB|Fed\b|sazb|hypoték|inflac|HDP|stavebn|stavař|bydlen|realit|nemovitost|rop[ay]\b|zlato|plyn|energ|ekonomik|bank[aouy]|cen[ya] |zisk|tržb|dividend', re.I)
    out, seen = [], set()
    for src, u, n in ZPR:
        try: L = list(ET.fromstring(raw(u).strip()).iter('item'))
        except Exception as e: errors.append(f'zprávy {src}: {e!r}'[:120]); continue
        c = 0
        for it in L:
            t, l = (it.findtext('title') or '').strip(), (it.findtext('link') or '').strip()
            if not good.search(t) or not l.startswith('https://') or t.lower()[:40] in seen: continue
            try: when = parsedate_to_datetime(it.findtext('pubDate')).astimezone(PRG)
            except Exception: when = None
            seen.add(t.lower()[:40]); c += 1
            out.append({'title': t, 'text': f'{when.day}. {when.month}. {when:%H:%M}' if when else '', 'source': src, 'url': l, 'ts': when.isoformat() if when else ''})
            if c == n: break
    return sorted(out, key=lambda x: x['ts'], reverse=True)


for krok in (cnb, world, prague, rates):
    try: krok()
    except Exception as e: errors.append(f'{krok.__name__}: {e!r}'[:150])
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
vals = {k: x['v'] for k, x in items.items() if k not in INFO}
day = NOW.strftime('%Y-%m-%d')
# dnešek zůstává celý, ze starších dnů stačí jedna cena za půl hodiny (ať soubor nenaroste)
ridke, posl = [], None
for t in hist['ticks']:
    d = datetime.fromisoformat(t['t'])
    if t['t'][:10] == day or posl is None or (d - posl).total_seconds() >= 1500: ridke.append(t); posl = d
hist['ticks'] = ridke
hist['ticks'] = [t for t in hist['ticks'] if t['t'][:10] >= (NOW - timedelta(days=5)).strftime('%Y-%m-%d')] + [{'t': stamp, **vals}]
if NOW.weekday() < 5: hist['close'][day] = vals
hist['close'] = dict(sorted(hist['close'].items())[-800:])
e = items.get('etf')
if e and 'eurczk' in items:
    fx = items['eurczk']
    if e['date'] >= max(hist['days'], default='0'): hist['days'][e['date']] = {'etf': e['v'], 'eurczk': fx['v']}
for n, o in (('ceny.json', {'updated': stamp, 'headline': head, 'summary': summ, 'items': items, 'news': nws, 'errors': errors}), ('historie.json', hist)):
    with open(os.path.join(OUT, n), 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
print('Nové:', sorted(new), '\nChyby:', errors); print([x['title'] for x in nws])

# samostatný virtuální účet aplikace Claude obchody; když selže, cen ani Autonomu se to nedotkne
try:
    import subprocess
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'claude-obchody', 'ucet.py'), OUT], timeout=60)
except Exception as e: print('Claude obchody se nepovedly:', repr(e)[:120])
