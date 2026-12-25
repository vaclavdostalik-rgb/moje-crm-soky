"""Vzorová strategie nanečisto: virtuální účet 100 000 Kč, který se řídí pevnými pravidly. Nic se skutečně nenakupuje.
Pravidla: základ (světový fond) se drží pořád. Ostatní se kupují, jen když je cena aspoň 3 % nad průměrem za 200 dní,
a prodávají, když klesne 3 % pod něj. První vyhodnocení v měsíci ořízne položku, která přerostla 1,5násobek svého podílu.
Vyhodnocuje se jednou za obchodní den. Volání: python3 strategie.py <složka s ceny.json a stat.json>"""
import json, os, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

OUT = sys.argv[1]
START, FEE, PAS = 100000, 0.002, 0.03
# klíč: (název, podíl, mez pohybu za den v %, měna, proč)
CIL = {
    'etf': ('Světový fond', .40, 2.5, 'EUR', 'Základ. Přes tisíc firem najednou, drží se pořád.'),
    'holn': ('Holcim', .10, 4, 'CHF', 'Cement a stavební materiály.'),
    'msft': ('Microsoft', .10, 4, 'USD', 'Software a cloud.'),
    'colt': ('Colt CZ (Česká zbrojovka)', .10, 4, 'CZK', 'Zbraně a střelivo, pražská burza.'),
    'nesn': ('Nestlé', .10, 4, 'CHF', 'Přidáno kvůli klidu. Jídlo se kupuje i v krizi.'),
    'btc': ('Bitcoin', .05, 7, 'USD', 'Jen malý podíl, protože kolísá nejvíc.'),
    'gold': ('Zlato', .05, 3, 'USD', 'Přidáno jako protiváha k akciím.'),
}
NOW = datetime.now(ZoneInfo('Europe/Prague'))
DNES = NOW.strftime('%Y-%m-%d')


def load(n, d):
    try:
        with open(os.path.join(OUT, n), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return d


C, ST, KA = load('ceny.json', {'items': {}})['items'], load('stat.json', {'items': {}})['items'], load('kalendar.json', {'items': []})['items']
S = load('strategie.json', None) or {'start': DNES, 'cash': START, 'pos': {}, 'obchody': [], 'hist': [], 'udalosti': [], 'stav': {}, 'den': '', 'mesic': DNES[:7]}


def fx(k):
    m = CIL[k][3]
    return 1 if m == 'CZK' else C[m.lower() + 'czk']['v']


def czk(k): return C[k]['v'] * fx(k)
def cz(x, d=0): return f'{x:,.{d}f}'.replace(',', ' ').replace('.', ',')
def hodnota(): return S['cash'] + sum(p['qty'] * czk(k) for k, p in S['pos'].items())


def udalost(k, typ, text):
    i = f'{k}-{typ}-{C[k]["date"] if k in C and typ != "termin" else DNES}'
    if all(u['id'] != i for u in S['udalosti']): S['udalosti'].append({'id': i, 'ts': NOW.isoformat(timespec='minutes'), 'k': k, 'typ': typ, 'text': text})


def kup(k, castka, proc):
    castka = min(castka, S['cash'])
    if castka < 500: return
    q = castka / (1 + FEE) / czk(k); p = S['pos'].setdefault(k, {'qty': 0, 'cost': 0})
    p['qty'] += q; p['cost'] += castka; S['cash'] -= castka
    S['obchody'].append({'d': DNES, 'ts': NOW.isoformat(timespec='seconds'), 'fx': fx(k), 'k': k, 'typ': 'nákup', 'qty': q, 'cena': C[k]['v'], 'czk': castka, 'proc': proc})
    udalost(k, 'nakup', f'Strategie koupila {CIL[k][0]} za {cz(castka)} Kč. {proc}')


def prodej(k, cast, proc):
    p = S['pos'][k]; q = p['qty'] * cast; c = q * czk(k) * (1 - FEE); z = c - p['cost'] * cast
    p['qty'] -= q; p['cost'] *= 1 - cast; S['cash'] += c
    if cast == 1: del S['pos'][k]
    S['obchody'].append({'d': DNES, 'ts': NOW.isoformat(timespec='seconds'), 'fx': fx(k), 'k': k, 'typ': 'prodej', 'qty': q, 'cena': C[k]['v'], 'czk': c, 'zisk': z, 'proc': proc})
    udalost(k, 'prodej', f'Strategie prodala {CIL[k][0]} za {cz(c)} Kč, {"zisk" if z >= 0 else "ztráta"} {cz(abs(z))} Kč. {proc}')


def odstup(k):
    s = ST.get(k, {}).get('s200')
    return C[k]['v'] / s - 1 if s else None


if any(k not in C for k in CIL) or any(m not in C for m in ('eurczk', 'usdczk', 'chfczk')): sys.exit('Chybí ceny, strategie počká.')
prvni = not S['hist'] and not S['obchody']
if prvni: S['bench'] = START / (1 + FEE) / czk('etf')
tot = hodnota()
# rozhoduje se v obchodní den jednou, až po ranním přepočtu průměrů; úplně první nákup proběhne hned
if S['den'] != DNES and (NOW.weekday() < 5 or prvni):
    for k, (n, w, _, _, _) in CIL.items():
        o = odstup(k)
        if k == 'etf':
            if k not in S['pos']: kup(k, tot * w, 'Základ portfolia.')
        elif o is None: continue
        elif k in S['pos'] and o < -PAS: prodej(k, 1, f'Cena klesla {cz(-o * 100, 1)} % pod průměr za 200 dní.')
        elif k not in S['pos'] and o > PAS: kup(k, tot * w, f'Cena je {cz(o * 100, 1)} % nad průměrem za 200 dní.')
    if S['mesic'] != DNES[:7]:
        S['mesic'] = DNES[:7]
        for k in list(S['pos']):
            v, c = S['pos'][k]['qty'] * czk(k), tot * CIL[k][1]
            if v > c * 1.5: prodej(k, 1 - c / v, 'Přerostla svůj podíl, vracím ji na původní velikost.')
    S['den'] = DNES
S['stav'] = {}
for k, (n, w, mez, _, proc) in CIL.items():
    o, x = odstup(k), C[k]
    S['stav'][k] = {'n': n, 'podil': w, 'proc': proc, 'odstup': None if o is None else round(o * 100, 1), 's200': ST.get(k, {}).get('s200')}
    if x['date'] < (NOW - timedelta(days=1)).strftime('%Y-%m-%d'): continue
    c = x.get('chg')
    if c is not None and abs(c) >= mez: udalost(k, 'pohyb', f'{n} {"vyrostl" if c > 0 else "klesl"} za den o {cz(abs(c), 1)} %.')
    s = ST.get(k, {})
    if s.get('hi') and x['v'] > s['hi']: udalost(k, 'max', f'{n} je na nejvyšší ceně za rok.')
    if s.get('lo') and x['v'] < s['lo']: udalost(k, 'min', f'{n} je na nejnižší ceně za rok.')
zitra = (NOW + timedelta(days=1)).strftime('%Y-%m-%d')
for x in KA:
    if x['d'] != zitra: continue
    if x['t'] == 'sazby': udalost(x['kdo'], 'termin', f'Zítra rozhoduje {x["kdo"]} o úrokových sazbách.')
    elif x.get('k') in CIL: udalost(x['k'], 'termin', f'{CIL[x["k"]][0]}: zítra ' + ('zveřejní výsledky.' if x['t'] == 'vysledky' else 'je rozhodný den pro dividendu.'))
h = {'d': DNES, 'v': round(hodnota()), 'fond': round(S['bench'] * czk('etf'))}
S['hist'] = [x for x in S['hist'] if x['d'] != DNES][-1500:] + [h]
S['udalosti'] = S['udalosti'][-80:]
S['updated'] = NOW.isoformat(timespec='seconds')
with open(os.path.join(OUT, 'strategie.json'), 'w', encoding='utf-8') as f: json.dump(S, f, ensure_ascii=False, separators=(',', ':'))
print('strategie', h, 'drží', list(S['pos']), 'hotovost', round(S['cash']))
