"""Claude hospodaří nanečisto: virtuální účet 100 000 Kč, který se řídí pevnými pravidly. Nic se skutečně nenakupuje.
Pravidla: 30 % světový fond, 50 % deset nejsilnějších akcií (růst za rok bez posledního měsíce, cena nad průměrem 200 dní,
nejvýš tři z jednoho oboru), po 10 % zlato a bitcoin, jen když jsou nad průměrem 200 dní. Co zbude, jde do fondu.
Výběr se dělá jednou za 28 dní. Pojistka: co je ke konci obchodního dne 15 % pod nákupní cenou (nebo kdykoli 25 % pod ní),
se hned prodá a peníze čekají na další výběr. Fond pojistku nemá.
Obchody: Obchod proběhne až při první dnešní ceně, tedy když má burza otevřeno.
Volání: python3 strategie.py <složka s ceny.json, stat.json a graf/>"""
import json, os, re, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

OUT = sys.argv[1]
START, FEE, VERZE = 100000, 0.002, 2
STOP, NOUZE = .15, .25
FOND, AKCIE, POCET, OBOR, NAVIC = .30, .50, 10, 3, {'gold': .10, 'btc': .10}
MEZ = {'etf': 2.5, 'gold': 3, 'btc': 7}  # od jakého denního pohybu v % se píše událost, akcie 6
_js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trade.js'), encoding='utf-8').read()
I = {m[1]: (m[2], m[3], m[4]) for m in re.finditer(r"^(\w+):\['([^']*)','[^']*','(\w+)','([A-Z]{3})'", _js, re.M)}
SEK = {k: n for n, l in json.loads(re.search(r'SEC=(\{.*?\})', _js)[1]).items() for k in l.split()}
NOW = datetime.now(ZoneInfo('Europe/Prague'))
DNES = NOW.strftime('%Y-%m-%d')


def load(n, d):
    try:
        with open(os.path.join(OUT, n), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return d


C, ST, KA = load('ceny.json', {'items': {}})['items'], load('stat.json', {'items': {}})['items'], load('kalendar.json', {'items': []})['items']
S = load('strategie.json', None) or {'start': DNES, 'cash': START, 'pos': {}, 'obchody': [], 'hist': [], 'udalosti': [], 'stav': {}}


def fx(k):
    m = I[k][2]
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
    p['vstup'] = (p.get('vstup', C[k]['v']) * p['qty'] + C[k]['v'] * q) / (p['qty'] + q)
    p['qty'] += q; p['cost'] += castka; S['cash'] -= castka
    S['obchody'].append({'d': DNES, 'ts': NOW.isoformat(timespec='seconds'), 'fx': fx(k), 'k': k, 'typ': 'nákup', 'qty': q, 'cena': C[k]['v'], 'czk': castka, 'proc': proc})
    udalost(k, 'nakup', f'Strategie koupila {I[k][0]} za {cz(castka)} Kč. {proc}')


def prodej(k, cast, proc):
    p = S['pos'][k]; q = p['qty'] * cast; c = q * czk(k) * (1 - FEE); z = c - p['cost'] * cast
    p['qty'] -= q; p['cost'] *= 1 - cast; S['cash'] += c
    if cast == 1: del S['pos'][k]
    S['obchody'].append({'d': DNES, 'ts': NOW.isoformat(timespec='seconds'), 'fx': fx(k), 'k': k, 'typ': 'prodej', 'qty': q, 'cena': C[k]['v'], 'czk': c, 'zisk': z, 'proc': proc})
    udalost(k, 'prodej', f'Strategie prodala {I[k][0]} za {cz(c)} Kč, {"zisk" if z >= 0 else "ztráta"} {cz(abs(z))} Kč. {proc}')


def odstup(k):
    s = ST.get(k, {}).get('s200')
    return C[k]['v'] / s - 1 if s else None


def rust(k):
    """Růst za rok bez posledního měsíce. None, když chybí data nebo jsou stará."""
    g = load(f'graf/{k}.json', {}); c, d = g.get('wc', []), g.get('wd', [])
    if len(c) < 53 or d[-1] < (NOW - timedelta(days=14)).strftime('%Y-%m-%d'): return None
    return c[-5] / c[-53] - 1


def vyber():
    r = {k: rust(k) for k, x in I.items() if x[1] in ('akcie', 'stavba') and k in C}
    if sum(x is not None for x in r.values()) < 50: return None  # stará nebo neúplná data: raději nic neměnit
    cil, pocty, duvod = {'etf': FOND}, {}, {'etf': 'Základ: přes tisíc firem najednou. Je tu i to, co jinde nemá silný důvod.'}
    for k in sorted((k for k in r if r[k] is not None), key=lambda k: -r[k])[:POCET * 2]:
        if sum(pocty.values()) == POCET: break
        if r[k] <= 0 or (odstup(k) or -1) <= 0 or pocty.get(SEK.get(k), 0) >= OBOR: continue
        pocty[SEK.get(k)] = pocty.get(SEK.get(k), 0) + 1; cil[k] = AKCIE / POCET
        duvod[k] = f'Patří k nejsilnějším: {cz(r[k] * 100)} % za rok bez posledního měsíce. Obor: {SEK.get(k)}.'
    for k, w in NAVIC.items():
        if (odstup(k) or -1) > 0: cil[k] = w; duvod[k] = 'Drží se nad průměrem za 200 dní.'
    cil['etf'] = round(cil['etf'] + 1 - sum(cil.values()), 4)
    return cil, duvod


if any(k not in C for k in ('etf', 'eurczk', 'usdczk', 'chfczk')) or len(ST) < 50: sys.exit('Chybí ceny, strategie počká.')
if 'bench' not in S: S['bench'] = START / (1 + FEE) / czk('etf')
posl = S.get('vyber', '')
if S.get('verze') != VERZE or not posl or (NOW.weekday() < 5 and (NOW - datetime.fromisoformat(posl + 'T00:00:00').replace(tzinfo=NOW.tzinfo)).days >= 28):
    v = vyber()
    if v:
        S['cil'], S['duvod'] = v
        S['ceka'] = sorted(set(S['cil']) | set(S['pos'])); S['vyber'], S['verze'] = DNES, VERZE
        udalost('etf', 'termin', 'Nový výběr: ' + ', '.join(I[k][0] for k in S['cil']) + '. Nakoupí se, jakmile burzy otevřou.')
    elif 'cil' not in S: sys.exit('Chybí data pro výběr, strategie počká.')


def rozdil(k): return S['cil'].get(k, 0) * hodnota() - (S['pos'][k]['qty'] * czk(k) if k in S['pos'] else 0)


def konec_dne(k): return NOW.strftime('%H:%M') >= ('21:30' if I[k][2] == 'USD' else '17:00')


# pojistka proti velké ztrátě, kontroluje se při každém stažení cen
for k in [k for k in S['pos'] if k != 'etf']:
    p = S['pos'][k]; pad = C[k]['v'] / p.setdefault('vstup', C[k]['v']) - 1
    if C[k]['date'] == DNES and (pad <= -NOUZE or pad <= -STOP and konec_dne(k)):
        prodej(k, 1, f'Pojistka: cena klesla {cz(-pad * 100, 1)} % pod nákupní. Peníze počkají na další výběr.')
        S['cil'].pop(k, None); S['ceka'] = [j for j in S['ceka'] if j != k]
# obchoduje se jen za dnešní cenu; nejdřív prodeje, pak nákupy z volných peněz
for k in [k for k in S['ceka'] if rozdil(k) < 0] + [k for k in S['ceka'] if rozdil(k) >= 0]:
    if C[k]['date'] != DNES or k in ('btc', 'gold') and NOW.weekday() > 4: continue
    x, tot = rozdil(k), hodnota()
    if k not in S['cil']: prodej(k, 1, 'Už nepatří k nejsilnějším, uvolňuje místo lepším.')
    elif x < -.01 * tot: prodej(k, -x / (S['pos'][k]['qty'] * czk(k)), 'Přerostla svůj podíl, vracím ji na cílovou velikost.')
    elif x > .01 * tot:
        if S['cash'] < x * .97 and any(rozdil(j) < -.01 * tot for j in S['ceka'] if j != k): continue  # počká na peníze z prodejů
        kup(k, x, S['duvod'][k])
    S['ceka'] = [j for j in S['ceka'] if j != k]
S['stav'] = {}
for k in dict.fromkeys([*S['cil'], *S['pos']]):
    o, x, n = odstup(k), C[k], I[k][0]
    S['stav'][k] = {'n': n, 'podil': S['cil'].get(k, 0), 'proc': S['duvod'].get(k, 'Už nepatří k nejsilnějším, prodá se.'), 'odstup': None if o is None else round(o * 100, 1), 's200': ST.get(k, {}).get('s200'), 'stop': round(S['pos'][k]['vstup'] * (1 - STOP), 4) if k in S['pos'] and k != 'etf' else None, 'ceka': ('nákup' if rozdil(k) > .01 * hodnota() else 'prodej' if rozdil(k) < -.01 * hodnota() else '') if k in S['ceka'] else ''}
    if x['date'] < (NOW - timedelta(days=1)).strftime('%Y-%m-%d'): continue
    c = x.get('chg')
    if c is not None and abs(c) >= MEZ.get(k, 6): udalost(k, 'pohyb', f'{n} {"vyrostl" if c > 0 else "klesl"} za den o {cz(abs(c), 1)} %.')
    s = ST.get(k, {})
    if s.get('lo') and x['v'] < s['lo']: udalost(k, 'min', f'{n} je na nejnižší ceně za rok.')
S['dalsi'] = (datetime.fromisoformat(S['vyber']) + timedelta(days=28)).strftime('%Y-%m-%d')
zitra = (NOW + timedelta(days=1)).strftime('%Y-%m-%d')
for x in KA:
    if x['d'] != zitra: continue
    if x['t'] == 'sazby': udalost(x['kdo'], 'termin', f'Zítra rozhoduje {x["kdo"]} o úrokových sazbách.')
    elif x.get('k') in S['pos']: udalost(x['k'], 'termin', f'{I[x["k"]][0]}: zítra ' + ('zveřejní výsledky.' if x['t'] == 'vysledky' else 'je rozhodný den pro dividendu.'))
h = {'d': DNES, 'v': round(hodnota()), 'fond': round(S['bench'] * czk('etf'))}
S['hist'] = [x for x in S['hist'] if x['d'] != DNES][-1500:] + [h]
S['udalosti'] = S['udalosti'][-80:]
S['updated'] = NOW.isoformat(timespec='seconds')
with open(os.path.join(OUT, 'strategie.json'), 'w', encoding='utf-8') as f: json.dump(S, f, ensure_ascii=False, separators=(',', ':'))
print('strategie', h, 'drží', list(S['pos']), 'hotovost', round(S['cash']))
