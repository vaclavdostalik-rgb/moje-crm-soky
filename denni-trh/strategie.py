"""Claude hospodaří nanečisto: virtuální účet 100 000 Kč, který se řídí pevnými pravidly. Nic se skutečně nenakupuje.
Pravidla: 40 % světový fond, 40 % deset akcií, kterým nejvíc věří světoví brokeři (rozbor.json, denně ho sbírá Claude), po 10 % zlato a bitcoin,
jen když jsou nad průměrem 200 dní. Co zbude, jde do fondu. Pořadí akcií: 40 % kolik velkých bank ji má mezi svými tipy, 30 % podíl doporučení koupit,
30 % o kolik výš čekají cenu. Nutné je aspoň 60 % doporučení koupit, čekaný růst aspoň 5 %, cena nad průměrem 200 dní a nejvýš tři akcie z oboru.
Výběr se dělá jednou za 28 dní, ať se zbytečně neobchoduje. Pojistka: co je ke konci obchodního dne 15 % pod nákupní cenou (nebo kdykoli 25 % pod ní),
se hned prodá a peníze jdou do fondu. Fond pojistku nemá.
Co už účet drží, zůstává, dokud patří mezi 25 nejlepších. Akcie koupená před méně než 28 dny se neprodává (kromě pojistky, obratu analytiků a přechodu na nová pravidla),
jen se zmenší, když je o polovinu větší než cílový díl. Rozdíly pod 0,75 % účtu se nedorovnávají.
Když u držené akcie začne převažovat „prodat“ a čekaná cena je pod dnešní, prodá se hned a peníze jdou do fondu.
Obchody: jen za dnešní cenu a až se burza po otevření uklidní (Evropa od 10:00, USA od 16:30). Předtím se výběr jednou přepočítá
z čerstvých cen; akcie, která mezitím klesla pod průměr 200 dní, se nekoupí a její díl jde do fondu.
Volání: python3 strategie.py <složka s ceny.json, stat.json a graf/>"""
import json, os, re, sys
from bisect import bisect_right
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

OUT = sys.argv[1]
START, FEE, VERZE = 100000, 0.002, 6
DRZ_TOP, DRZ_DNI, VYBER_DNI, PRAH = 25, 28, 28, .0075
STOP, NOUZE = .15, .25
FOND, AKCIE, POCET, OBOR, NAVIC = .40, .40, 10, 3, {'gold': .10, 'btc': .10}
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
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rozbor.json'), encoding='utf-8') as _f: HOD = json.load(_f); TIPY, HOD = HOD.get('tipy') or {}, HOD.get('hodnoceni') or {}
except (OSError, ValueError, AttributeError): HOD, TIPY = {}, {}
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
    p.setdefault('od', DNES)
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
    """Růst za rok bez posledního měsíce, z denních cen podle data. None, když chybí data nebo jsou stará."""
    g = load(f'graf/{k}.json', {}); d, c = g.get('d', []), g.get('c', [])

    def pred(dni):
        i = bisect_right(d, (NOW - timedelta(days=dni)).strftime('%Y-%m-%d')) - 1
        return c[i] if i >= 0 else None
    if not d or d[-1] < (NOW - timedelta(days=12)).strftime('%Y-%m-%d') or not pred(364): return None
    return pred(28) / pred(364) - 1


def cerstva(k):
    """Akcie koupená před méně než DRZ_DNI dny. U starších záznamů bez data se bere poslední nákup."""
    od = S['pos'][k].get('od') or max((o['d'] for o in S['obchody'] if o['k'] == k and o['typ'] == 'nákup'), default='2000-01-01')
    return not S.get('prechod') and (datetime.fromisoformat(DNES) - datetime.fromisoformat(od)).days < DRZ_DNI


def nazor(k):
    """(podíl doporučení koupit, podíl prodat, čekaná změna ceny) nebo None, když údaje chybí, jsou starší než 30 dní nebo nedávají smysl."""
    try:
        h = HOD[k]
        if not 0 <= (datetime.fromisoformat(DNES) - datetime.fromisoformat(h['den'])).days <= 30: return None
        prostor = h['cil'] / h['cena'] - 1
        if not -.7 < prostor < 2: return None
        if h.get('kup') is None: return *{'koupit': (.8, 0), 'spis koupit': (.65, 0), 'drzet': (.4, .1), 'prodat': (.1, .6)}[h['verdikt']], prostor
        n = h['kup'] + (h.get('drz') or 0) + (h.get('prod') or 0)
        return h['kup'] / n, (h.get('prod') or 0) / n, prostor
    except (KeyError, TypeError, ValueError, ZeroDivisionError): return None


def body(k):
    """Kolik bodů ze 100 dávají akcii brokeři. None, když nesplňuje podmínky pro nákup."""
    n = nazor(k)
    if not n or n[0] < .6 or n[2] < .05: return None
    return 40 * min(len(set(TIPY.get(k) or [])), 4) / 4 + 30 * n[0] + 30 * min(n[2], .4) / .4


def proti(k):
    n = nazor(k)
    return bool(n) and n[1] > n[0] and n[2] < 0


def rusty(): return {k: rust(k) for k, x in I.items() if x[1] in ('akcie', 'stavba') and k in C}


def vyber():
    r = rusty()
    if sum(x is not None for x in r.values()) < 50: return None  # stará nebo neúplná data: raději nic neměnit
    if sum(nazor(k) is not None for k in r) < 15: return None  # chybí názory brokerů
    cil, pocty, duvod = {}, {}, {'etf': 'Základ: přes tisíc firem najednou. Je tu i to, co jinde nemá silný důvod.'}
    b = {k: body(k) for k in r}
    poradi = sorted((k for k in r if b[k] is not None and (odstup(k) or -1) > 0), key=lambda k: -b[k])
    dnes_prodane = {o['k'] for o in S['obchody'] if o['d'] == DNES and o['typ'] == 'prodej'}

    def pridej(k, w): cil[k] = w; pocty[SEK.get(k)] = pocty.get(SEK.get(k), 0) + 1
    for k in S['pos']:
        if k in r and cerstva(k):
            w = round(S['pos'][k]['qty'] * czk(k) / hodnota(), 4)
            pridej(k, w if w <= 1.5 * AKCIE / POCET else AKCIE / POCET)
            duvod[k] = 'Koupeno nedávno. Nechávám ji aspoň 4 týdny, ať se neplatí zbytečné poplatky. Hlídá ji pojistka.'
    for k in [k for k in poradi[:DRZ_TOP] if k in S['pos'] and not S.get('prechod')] + poradi:
        if len(cil) >= POCET: break
        if k in cil or k in dnes_prodane or pocty.get(SEK.get(k), 0) >= OBOR: continue
        pridej(k, AKCIE / POCET)
        n, t = nazor(k), sorted(set(TIPY.get(k) or []))
        duvod[k] = f'Koupit ji radí {cz(n[0] * 100)} % analytiků a do roka čekají o {cz(n[2] * 100)} % vyšší cenu.' if HOD[k].get('kup') is not None else f'Analytici ji většinou radí koupit a do roka čekají o {cz(n[2] * 100)} % vyšší cenu.'
        if t: duvod[k] += ' Mezi svými tipy ji má ' + ', '.join(t[:4]) + '.'
    for k, w in NAVIC.items():
        if (odstup(k) or -1) > 0 and 1 - sum(cil.values()) - w >= FOND - .001: cil[k] = w; duvod[k] = 'Drží se nad průměrem za 200 dní.'
    return {'etf': round(1 - sum(cil.values()), 4), **cil}, duvod


if any(k not in C for k in ('etf', 'eurczk', 'usdczk', 'chfczk')) or len(ST) < 50: sys.exit('Chybí ceny, strategie počká.')
if 'bench' not in S: S['bench'] = START / (1 + FEE) / czk('etf')
posl = S.get('vyber', '')
if S.get('verze') != VERZE or not posl or (NOW.weekday() < 5 and (NOW - datetime.fromisoformat(posl + 'T00:00:00').replace(tzinfo=NOW.tzinfo)).days >= VYBER_DNI):
    if S.get('verze') != VERZE and posl: S['prechod'] = True  # nová pravidla: jednou se přejde rovnou na nejlepší podle brokerů
    v = vyber()
    if v:
        S['cil'], S['duvod'] = v
        S['ceka'] = sorted(set(S['cil']) | set(S['pos'])); S['vyber'], S['verze'] = DNES, VERZE
        udalost('etf', 'termin', 'Nový výběr: ' + ', '.join(I[k][0] for k in S['cil']) + '. Nakoupí se, jakmile burzy otevřou.')
    elif 'cil' not in S: sys.exit('Chybí data pro výběr, strategie počká.')


def klid(k): return NOW.strftime('%H:%M') >= ('16:30' if I[k][2] == 'USD' and I[k][1] in ('akcie', 'stavba') else '10:00')


# před prvním obchodem se výběr jednou přepočítá z dnešních cen
if S['ceka'] and S.get('overeno') != S['vyber'] and NOW.weekday() < 5 and C['etf']['date'] == DNES and klid('etf'):
    v = vyber()
    if v:
        stare = set(S['cil']); S['cil'], S['duvod'] = v
        S['ceka'], S['overeno'] = sorted(set(S['cil']) | set(S['pos'])), S['vyber']
        if stare != set(S['cil']): udalost('etf', 'termin', 'Výběr upravený podle dnešních cen: ' + ', '.join(I[k][0] for k in S['cil']) + '.')


if S.get('overeno') == S['vyber']: S.pop('prechod', None)


def rozdil(k): return S['cil'].get(k, 0) * hodnota() - (S['pos'][k]['qty'] * czk(k) if k in S['pos'] else 0)


def konec_dne(k): return NOW.strftime('%H:%M') >= ('21:30' if I[k][2] == 'USD' else '17:00')


# pojistka proti velké ztrátě, kontroluje se při každém stažení cen
for k in [k for k in S['pos'] if k != 'etf']:
    p = S['pos'][k]; pad = C[k]['v'] / p.setdefault('vstup', C[k]['v']) - 1
    if C[k]['date'] == DNES and (pad <= -NOUZE or pad <= -STOP and konec_dne(k)):
        prodej(k, 1, f'Pojistka: cena klesla {cz(-pad * 100, 1)} % pod nákupní. Peníze jdou do světového fondu.')
        S['cil']['etf'] = round(S['cil'].get('etf', 0) + S['cil'].pop(k, 0), 4); S['ceka'] = sorted({j for j in S['ceka'] if j != k} | {'etf'})
# analytici se obrátili proti akcii, kterou účet drží: prodá se a peníze jdou do fondu
for k in [k for k in S['pos'] if k != 'etf' and proti(k)]:
    if C[k]['date'] != DNES or NOW.weekday() > 4 or not klid(k): continue
    prodej(k, 1, 'Analytici častěji radí prodat než koupit a čekají nižší cenu. Peníze jdou do světového fondu.')
    S['cil']['etf'] = round(S['cil'].get('etf', 0) + S['cil'].pop(k, 0), 4); S['ceka'] = sorted({j for j in S['ceka'] if j != k} | {'etf'})
# obchoduje se jen za dnešní cenu; nejdřív prodeje, pak nákupy z volných peněz
for k in [k for k in S['ceka'] if rozdil(k) < 0] + [k for k in S['ceka'] if rozdil(k) >= 0]:
    if C[k]['date'] != DNES or not klid(k) or S.get('overeno') != S['vyber'] or k in ('btc', 'gold') and NOW.weekday() > 4: continue
    if k != 'etf' and k in S['cil'] and k not in S['pos'] and (odstup(k) or -1) <= 0:  # mezitím klesla pod průměr
        S['cil']['etf'] = round(S['cil']['etf'] + S['cil'].pop(k), 4)
        S['ceka'] = sorted({j for j in S['ceka'] if j != k} | {'etf'}); continue
    x, tot = rozdil(k), hodnota()
    if k not in S['cil']: prodej(k, 1, 'Brokeři teď víc věří jiným akciím, uvolňuje místo.')
    elif x < -PRAH * tot: prodej(k, -x / (S['pos'][k]['qty'] * czk(k)), 'Přerostla svůj podíl, vracím ji na cílovou velikost.')
    elif x > PRAH * tot:
        if S['cash'] < x * .97 and any(rozdil(j) < -PRAH * tot for j in S['ceka'] if j != k): continue  # počká na peníze z prodejů
        kup(k, x, S['duvod'][k])
    S['ceka'] = [j for j in S['ceka'] if j != k]
S['stav'] = {}
for k in dict.fromkeys([*S['cil'], *S['pos']]):
    o, x, n = odstup(k), C[k], I[k][0]
    S['stav'][k] = {'n': n, 'podil': S['cil'].get(k, 0), 'proc': S['duvod'].get(k, 'Brokeři teď víc věří jiným akciím, prodá se.'), 'odstup': None if o is None else round(o * 100, 1), 's200': ST.get(k, {}).get('s200'), 'stop': round(S['pos'][k]['vstup'] * (1 - STOP), 4) if k in S['pos'] and k != 'etf' else None, 'ceka': ('nákup' if rozdil(k) > PRAH * hodnota() else 'prodej' if rozdil(k) < -PRAH * hodnota() else '') if k in S['ceka'] else ''}
    if x['date'] < (NOW - timedelta(days=1)).strftime('%Y-%m-%d'): continue
    c = x.get('chg')
    if c is not None and abs(c) >= MEZ.get(k, 6): udalost(k, 'pohyb', f'{n} {"vyrostl" if c > 0 else "klesl"} za den o {cz(abs(c), 1)} %.')
    s = ST.get(k, {})
    if s.get('lo') and x['v'] < s['lo']: udalost(k, 'min', f'{n} je na nejnižší ceně za rok.')
# pro denní rozbor: akcie, které jdou koupit, od nejstaršího názoru brokerů
S['kandidati'] = sorted((k for k, x in I.items() if x[1] in ('akcie', 'stavba') and k in C and (odstup(k) or -1) > 0), key=lambda k: (HOD.get(k) or {}).get('den') or '')
S['poradi'] = [[k, round(body(k))] for k in sorted((k for k in S['kandidati'] if body(k) is not None), key=lambda k: -body(k))]
S['dalsi'] = (datetime.fromisoformat(S['vyber']) + timedelta(days=VYBER_DNI)).strftime('%Y-%m-%d')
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
