#!/usr/bin/env python3
"""Precios en moneda local (MXN, EUR, AUD, CAD) para los productos sin precio en dólares.
- Datos: añade el campo "pl" (texto ya formateado, p. ej. "MX$1,290") en todos los JSON de datos.
- Plantillas con JS (home, landings, páginas de zona, JS de zona): donde salía 'See prices' / 'Ver precios'
  se muestra op.pl si existe.
- Fichas propias de esos productos: dato "From", tarjeta lateral y barra móvil.
No cambia "price" (sigue en 0): el orden y el filtro por precio siguen siendo en dólares.
Uso: python3 tools-data/apply_local_prices.py [precios.json ...]   (por defecto los fh-prices-*/fh-availability-* de tools-data)"""
import json, glob, io, re, os, sys, collections
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SYM = {'MXN': 'MX$', 'EUR': '€', 'AUD': 'A$', 'CAD': 'CA$', 'GBP': '£'}
src = sys.argv[1:] or sorted(glob.glob('tools-data/fh-prices-*.json')) + sorted(glob.glob('tools-data/fh-availability-*.json'))
LOC = {}
for f in src:
    for k, v in json.load(open(f)).items():
        cur, p = v.get('currency'), v.get('price')
        if cur in SYM and p and float(p) > 0:
            p = float(p); LOC[k] = SYM[cur] + ('{:,.0f}'.format(p) if p == int(p) else '{:,.2f}'.format(p))
def iid(o):
    m = re.search(r'(?:/items/|^[^/:]+/)(\d+)', str(o.get('link') or ''))
    return m.group(1) if m else None
st = collections.Counter(); OPS = {}
for f in ['operators.json', 'operators-slim.json', 'operators-top.json'] + glob.glob('data/*.json') + glob.glob('data/cat/*.json'):
    raw = io.open(f, encoding='utf-8').read(); j = json.loads(raw); ch = [False]
    def fix(L):
        if not (isinstance(L, list) and L and isinstance(L[0], dict) and 'link' in L[0]): return
        for o in L:
            pl = LOC.get(iid(o)) if not o.get('price') else None
            if pl and o.get('pl') != pl: o['pl'] = pl; ch[0] = True; st['datos'] += 1
            if not pl and 'pl' in o: o.pop('pl'); ch[0] = True
            if f == 'operators.json' and pl: OPS[o['id']] = pl
    if isinstance(j, list): fix(j)
    else:
        for v in j.values(): fix(v)
    if ch[0]:
        compact = '\n' not in raw.strip()[:2000]
        io.open(f, 'w', encoding='utf-8').write(json.dumps(j, ensure_ascii=False, separators=(',', ':')) if compact else json.dumps(j, ensure_ascii=False, indent=1))

# plantillas: 'See prices' -> (X.pl||'See prices') usando la variable del precio más cercano
def patch_js(t):
    n = [0]
    def rep(m):
        pre = t[max(0, m.start() - 160):m.start()]
        vs = re.findall(r'\b(op|o)\.price\b', pre)
        if not vs: return m.group(0)
        n[0] += 1
        return '(%s.pl||%s)' % (vs[-1], m.group(0))
    t2 = re.sub(r"(?<!\.pl\|\|)'(?:See prices|Ver precios)'", rep, t)
    # literal dentro de plantilla `...` de la tarjeta de la home
    t2, k = re.subn(r'(<div class="op-price-num" style="font-size:\.85rem">)(See prices|Ver precios)(</div>`)', lambda m: m.group(1) + "${op.pl||'" + m.group(2) + "'}" + m.group(3), t2)
    return t2, n[0] + k
if __name__ == '__main__':
    files = [f for f in glob.glob('**/*.html', recursive=True) if not f.startswith(('node_modules/', 'archive/', 'serralles305-site/'))] + glob.glob('js/zone-*.js')
    sm = json.loads(re.search(r'=\s*(\{.*\})', io.open('slug-map.js', encoding='utf-8').read(), re.S).group(1))
    own = {sm[i] + '.html': pl for i, pl in OPS.items() if i in sm}
    for f in files:
        t = io.open(f, encoding='utf-8', errors='replace').read(); o = t
        if ("'See prices'" in t or "'Ver precios'" in t or 'op-price-num" style="font-size:.85rem">' in t):
            t, k = patch_js(t); st['plantillas'] += 1 if k else 0; st['sustituciones'] += k
        if f in own:
            pl = own[f]
            t = re.sub(r'<div class="fact-val">💲</div><div class="fact-lbl">(?:See prices|Ver precios)', '<div class="fact-val">' + pl + '</div><div class="fact-lbl">From', t, 1)
            t = re.sub(r'(<div class="price">)(?:See prices|Ver precios)', r'\1From ' + pl.replace('\\', ''), t, 1)
            t = re.sub(r'(font-weight:800;color:var\(--teal\);">)(?:See prices|Ver precios)', r'\1From ' + pl, t, 1)
            if t != o: st['fichas'] += 1
        if t != o: io.open(f, 'w', encoding='utf-8').write(t)
    print(dict(st), '| productos con precio local:', len(OPS))
