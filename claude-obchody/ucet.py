"""Účet aplikace Claude obchody: virtuálních 100 000 Kč, o kterých rozhoduje jen Claude. Nic se skutečně nenakupuje.
Rozhodnutí píše Claude do větve claude/obchody (rozhodnuti.json). Tenhle program je jen provede za skutečné ceny a spočítá účet.
Poctivost: příkaz se provede jen za cenu, která vznikla až po rozhodnutí. Jednou přijatý příkaz ani zápis už nejde změnit ani smazat.
Volání: python3 ucet.py <složka s ceny.json>; pro zkoušku lze přidat cestu k rozhodnuti.json a čas."""
import json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

OUT, PRG = sys.argv[1], ZoneInfo('Europe/Prague')
NOW = datetime.fromisoformat(sys.argv[3]).replace(tzinfo=PRG) if len(sys.argv) > 3 else datetime.now(PRG)
DNES = NOW.strftime('%Y-%m-%d')
URL = 'https://raw.githubusercontent.com/vaclavdostalik-rgb/moje-crm-soky/refs/heads/claude/obchody/rozhodnuti.json'
START, FEE, PLATI_DNI = 100000, .002, 4
INDEXY = {'spx', 'ndx', 'sx5e', 'dax', 'px', 'dji', 'ftse', 'n225'}  # index se koupit nedá, jen fond
KOMODITY = {'gold': .3, 'btc': .1, 'eth': .1}
_js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'denni-trh', 'trade.js'), encoding='utf-8').read()
I = {m[1]: (m[2], m[3], m[4]) for m in re.finditer(r"^(\w+):\['([^']*)','[^']*','(\w+)','([A-Z]{3})'", _js, re.M)}


def load(n, d):
    try:
        with open(os.path.join(OUT, n), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return d


def limit(k):
    """Největší povolený podíl účtu. None = s položkou se neobchoduje."""
    g = I.get(k, (0, 0, 0))[1]
    if k in INDEXY or k not in C: return None
    return KOMODITY.get(k) if g == 'komodita' else {'fond': 1, 'akcie': .2, 'stavba': .2}.get(g)


def fx(k):
    m = I[k][2]
    return 1 if m == 'CZK' else C[m.lower() + 'czk']['v']


def czk(k): return C[k]['v'] * fx(k)
def hodnota(): return S['cash'] + sum(p['qty'] * czk(k) for k, p in S['pos'].items())
def cas(x): d = datetime.fromisoformat(x); return d if d.tzinfo else d.replace(tzinfo=PRG)
def text(x, n): return str(x or '').strip()[:n]


def otevreno(k):
    if NOW.weekday() > 4 or C[k]['date'] != DNES or not C[k].get('time'): return False
    us = I[k][2] == 'USD' and I[k][1] in ('akcie', 'stavba')
    return ('15:45' if us else '09:15') <= NOW.strftime('%H:%M') <= ('22:00' if us else '17:35')


def cena_po(k, ts): return cas(f"{C[k]['date']}T{C[k]['time']}:59") > ts  # cena musí být novější než rozhodnutí


def obchod(k, dq, proc, pid=None):
    """dq = o kolik kusů víc (nákup) nebo míň (prodej)."""
    c = abs(dq) * czk(k); z = None
    if dq > 0:
        p = S['pos'].setdefault(k, {'qty': 0, 'cost': 0, 'od': DNES}); castka = c * (1 + FEE)
        p['qty'] += dq; p['cost'] += castka; S['cash'] -= castka
    else:
        p = S['pos'][k]; cast = min(1, -dq / p['qty']); castka = c * (1 - FEE); z = castka - p['cost'] * cast
        p['cost'] *= 1 - cast; p['qty'] += dq; S['cash'] += castka
        if cast > .9999: del S['pos'][k]
    S['poplatky'] += c * FEE
    S['obchody'].append({'ts': NOW.isoformat(timespec='seconds'), 'k': k, 'n': I[k][0], 'typ': 'nákup' if dq > 0 else 'prodej', 'qty': abs(dq), 'cena': C[k]['v'], 'mena': I[k][2], 'cas': C[k]['time'], 'czk': round(castka, 2), 'zisk': None if z is None else round(z, 2), 'proc': proc, 'prikaz': pid})


C = load('ceny.json', {'items': {}})['items']
if any(k not in C for k in ('etf', 'eurczk', 'usdczk', 'chfczk')): sys.exit('Claude obchody: chybí ceny')
R = load('strategie.json', None)


def robot():
    try: return R['cash'] + sum(p['qty'] * czk(k) for k, p in R['pos'].items())
    except (TypeError, KeyError): return None


S = load('claude.json', None) or {'start': NOW.isoformat(timespec='seconds'), 'cash': START, 'poplatky': 0, 'pos': {}, 'prikazy': [], 'obchody': [], 'zapisy': [], 'hist': [], 'dnes': [],
                                  'fond_ks': START / (1 + FEE) / czk('etf'), 'robot0': robot()}

# 1) nová rozhodnutí
try:
    if len(sys.argv) > 2 and sys.argv[2]: Z = json.load(open(sys.argv[2], encoding='utf-8'))
    else:
        with urllib.request.urlopen(f'{URL}?t={int(time.time())}', timeout=20) as r: Z = json.loads(r.read())
except Exception as e: Z = {}; print('Rozhodnutí nejdou načíst:', repr(e)[:100])
znam, znamp = {z['id'] for z in S['zapisy']}, {p['id'] for p in S['prikazy']}
for z in Z.get('zapisy') or []:
    try:
        i, ts = text(z['id'], 40), cas(z['ts'])
        if i in znam: continue
        if ts > NOW + timedelta(minutes=2): continue  # rozhodnutí z budoucnosti počká
        # zápis starší než dva dny se přijme jen jako text, příkazy z něj už ne
        S['zapisy'].append({'id': i, 'ts': ts.isoformat(timespec='seconds'), 'nadpis': text(z.get('nadpis'), 120), 'nazor': text(z.get('nazor'), 1500), 'zdroje': [{'n': text(q.get('n'), 80), 'u': q['u']} for q in (z.get('zdroje') or [])[:8] if str(q.get('u', '')).startswith('https://')]})
        znam.add(i)
        for j, p in enumerate(z.get('prikazy') or []):
            k, pid, podil, stop = p.get('k'), f'{i}-{j + 1}', p.get('podil'), p.get('stop')
            if pid in znamp: continue
            q = {'id': pid, 'ts': ts.isoformat(timespec='seconds'), 'k': k, 'n': I.get(k, (text(k, 20),))[0], 'podil': podil, 'stop': stop, 'proc': text(p.get('proc'), 500), 'omyl': text(p.get('omyl'), 300), 'jistota': p.get('jistota'), 'stav': 'čeká'}
            m = limit(k)
            cislo = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
            if m is None: q |= {'stav': 'zamítnut', 'duvod': 'S touhle položkou se tu neobchoduje.'}
            elif podil is not None and not (cislo(podil) and 0 <= podil <= m): q |= {'stav': 'zamítnut', 'duvod': f'Podíl musí být od 0 do {m * 100:.0f} %.'}
            elif stop is not None and not (cislo(stop) and 0 < stop < C[k]['v']): q |= {'stav': 'zamítnut', 'duvod': 'Pojistka musí být pod současnou cenou.'}
            elif podil is None and stop is None: q |= {'stav': 'zamítnut', 'duvod': 'Příkaz nic neříká.'}
            elif not q['proc']: q |= {'stav': 'zamítnut', 'duvod': 'Chybí důvod.'}
            elif NOW - ts > timedelta(days=2): q |= {'stav': 'propadl', 'duvod': 'Přišel pozdě.'}
            S['prikazy'].append(q); znamp.add(pid)
    except (KeyError, TypeError, ValueError, AttributeError) as e: print('Vadný zápis:', repr(e)[:100])

# 2) pojistky
for k in list(S['pos']):
    st = S['pos'][k].get('stop')
    if st and otevreno(k) and C[k]['v'] <= st:
        obchod(k, -S['pos'][k]['qty'], f'Pojistka: cena klesla na hranici, kterou jsem si předem určil.')

# 3) čekající příkazy, nejdřív prodeje
CEKA = [p for p in S['prikazy'] if p['stav'] == 'čeká']


def rozdil(p): k = p['k']; return p['podil'] * hodnota() - (S['pos'][k]['qty'] * czk(k) if k in S['pos'] else 0)


for p in sorted(CEKA, key=lambda p: p['podil'] is not None and rozdil(p) > 0):
    k = p['k']
    if any(q['k'] == k and q['ts'] > p['ts'] for q in CEKA): p |= {'stav': 'nahrazen', 'duvod': 'Nahradilo ho novější rozhodnutí.'}; continue
    if NOW - cas(p['ts']) > timedelta(days=PLATI_DNI): p |= {'stav': 'propadl', 'duvod': 'Do čtyř dnů se neobchodovalo.'}; continue
    if not otevreno(k) or not cena_po(k, cas(p['ts'])): continue
    if p['podil'] is not None:
        x = rozdil(p)
        if x > 0:
            if S['cash'] < x * .97 and any(q is not p and q['stav'] == 'čeká' and q['podil'] is not None and rozdil(q) < 0 for q in CEKA): continue  # počká na peníze z prodejů
            x = min(x, S['cash'] - 1) / (1 + FEE)
            if x < 500: p |= {'stav': 'neproveden', 'duvod': 'Změna je menší než 500 Kč nebo nejsou volné peníze.'}
            else: obchod(k, x / czk(k), p['proc'], p['id'])
        elif k in S['pos'] and (p['podil'] == 0 or -x >= 500): obchod(k, -S['pos'][k]['qty'] if p['podil'] == 0 else x / czk(k), p['proc'], p['id'])
        else: p |= {'stav': 'neproveden', 'duvod': 'Změna je menší než 500 Kč.'}
    if k in S['pos'] and p['stop'] is not None: S['pos'][k]['stop'] = p['stop']
    if p['stav'] == 'čeká': p |= {'stav': 'proveden', 'hotovo': NOW.isoformat(timespec='seconds')}

# 4) hodnota a srovnání
r = robot(); v = hodnota()
bod = {'v': round(v), 'fond': round(S['fond_ks'] * czk('etf')), 'robot': round(START / (1 + FEE) * r / S['robot0']) if r and S.get('robot0') else None}
S['hist'] = [h for h in S['hist'] if h['d'] != DNES] + [{'d': DNES, **bod}]
S['dnes'] = ([h for h in S['dnes'] if h['t'][:10] == DNES] + [{'t': NOW.isoformat(timespec='minutes'), **bod}])[-300:]
S['stav'] = {k: {'n': I[k][0], 'cena': C[k]['v'], 'mena': I[k][2], 'chg': C[k].get('chg'), 'czk': round(p['qty'] * czk(k), 2), 'podil': round(p['qty'] * czk(k) / v, 4)} for k, p in S['pos'].items()}
S['hodnota'], S['updated'] = round(v, 2), NOW.isoformat(timespec='seconds')
with open(os.path.join(OUT, 'claude.json.tmp'), 'w', encoding='utf-8') as f: json.dump(S, f, ensure_ascii=False, separators=(',', ':'))
os.replace(os.path.join(OUT, 'claude.json.tmp'), os.path.join(OUT, 'claude.json'))
print('claude', bod, 'drží', list(S['pos']), 'hotovost', round(S['cash']), 'čeká', [p['id'] for p in S['prikazy'] if p['stav'] == 'čeká'])
