#!/usr/bin/env python3
"""Añade al marketplace el producto propio "Raccoon Island Jet Ski Adventure" (Miami Style Rentals, FareHarbor 783229),
con los datos publicados en jetskirentalmiamibeach.com/raccoon-island-jet-ski/ (dic 2026). Idempotente.
Crea la ficha clonando la del jet ski (js225) y añade el operador a los JSON de datos, slug-map y sitemap."""
import io, os, re, json
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ID, ITEM, SLUG = 'js274', '783229', 'raccoon-island-jet-ski-adventure-miami'
NAME = 'Raccoon Island Jet Ski Adventure'
PRICE = 180
IMG = 'https://www.jetskirentalmiamibeach.com/images/jet-ski-island-beach-stop.webp'
LINK = 'https://fareharbor.com/embeds/book/miamistylerentals/items/%s/?asn=fhdn&asn-ref=miamistylerentals&ref=miamistylerentals&bookable-only=yes&full-items=yes&marketplace=yes&flow=no&branding=no' % ITEM
DESC = ('Follow a guide by jet ski to Raccoon Island (Sandspur Island) in North Biscayne Bay, spend about 40 minutes on the island with the wild raccoons and ride back. '
        'About 1 hour in total, with around 20 minutes of riding. $180 per jet ski for one rider; a second rider on the same jet ski is $20. '
        'Guide, gas, life jackets and safety briefing included. The driver must be 18 or older; drivers born on or after January 1, 1988 need a Florida boater certificate.')
SRC, SRCNAME, SRCITEM = 'jetski-rentals-miami-haulover-park-in-north-miami-miami.html', 'Jetski Rentals Miami - Haulover Park in North Miami', '326919'

# ── ficha
t = io.open(SRC, encoding='utf-8').read()
t = re.sub(r'<link rel="preload" as="image"[^>]*>', '<link rel="preload" as="image" href="%s">' % IMG, t, 1)
t = re.sub(r'(<div class="hero">\s*<img )src="[^"]*" srcset="[^"]*" sizes="[^"]*"', r'\1src="%s"' % IMG, t, 1)
t = re.sub(r'https://cdn\.filestackcontent\.com/CE61syeCQCp4cJjjqG2A/convert\?[^"\s]*', IMG, t)
t = t.replace(SRCNAME, NAME).replace(SRCITEM, ITEM).replace('jetski-rentals-miami-haulover-park-in-north-miami-miami', SLUG).replace("item_id:'js225'", "item_id:'%s'" % ID)
t = re.sub(r', "aggregateRating": \{[^}]*\}', '', t)
t = re.sub(r'"description": "[^"]*"', lambda m: '"description": ' + json.dumps('Guided jet ski trip to Raccoon Island in North Biscayne Bay, Miami. About 1 hour, $180 per jet ski.'), t, 1)
t = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Guided jet ski trip to Raccoon Island in Miami: about 20 minutes of riding and 40 minutes on the island with wild raccoons. $180 per jet ski, second rider $20.">', t, 1)
t = re.sub(r'(<meta (?:property="og:description"|name="twitter:description") content=")[^"]*', r'\1Guided jet ski trip to Raccoon Island in Miami. About 1 hour, $180 per jet ski, second rider $20.', t)
t = re.sub(r'<p class="desc-text">[^<]*</p>', '<p class="desc-text">' + DESC + '</p>', t, 1)
t = re.sub(r'<div class="tags-row">.*?</div>', '<div class="tags-row"><span class="tag">🌊 Jet Ski</span><span class="tag">🦝 Raccoon Island</span><span class="tag">🧭 Guided</span><span class="tag">⏱️ About 1 hour</span><span class="tag">🌴 North Miami</span></div>', t, 1, flags=re.S)
t = re.sub(r'<div class="fact fact-rating">.*?</div>\s*</div>', '', t, 1, flags=re.S)        # sin valoraciones: producto nuevo
t = re.sub(r'<div class="trust-item"><div class="trust-icon">⭐</div><strong>[\d.]+ / 5 Rating</strong><span>[^<]*</span></div>', '', t, 1)
_i = t.find('sp9-related'); _i = _i if _i > 0 else len(t)        # no tocar precios de las tarjetas "similares"
t = t[:_i].replace('$160', '$%d' % PRICE).replace('"price": "160"', '"price": "%d"' % PRICE) + t[_i:]
t = t.replace('From $160', 'From $%d' % PRICE)
t = re.sub(r'data-fh-price="\d+"', 'data-fh-price="%d"' % PRICE, t); t = re.sub(r'data-op-price="\d+"', 'data-op-price="%d"' % PRICE, t)
t = re.sub(r"(item_category2:'miami',price:)\d+", r'\g<1>%d' % PRICE, t); t = re.sub(r'(ecommerce:\{currency:"USD",value:)\d+', r'\g<1>%d' % PRICE, t)
assert SRCNAME not in t and SRCITEM not in t and ITEM in t
io.open(SLUG + '.html', 'w', encoding='utf-8').write(t); print('ficha', SLUG + '.html', len(t))

# ── datos
def add(f, entry, after='js225'):
    raw = io.open(f, encoding='utf-8').read(); d = json.loads(raw)
    if any(o['id'] == ID for o in d): return print(f, 'ya estaba')
    i = next((k for k, o in enumerate(d) if o['id'] == after), len(d) - 1)
    d.insert(i + 1, entry)
    compact = '\n' not in raw.strip()[:2000]
    io.open(f, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')) if compact else json.dumps(d, ensure_ascii=False, indent=1))
    print(f, '+1', len(d))
base = {'id': ID, 'name': NAME, 'addr': 'North Miami, FL', 'zone': 'miami', 'zl': 'North Miami', 'cat': 'jetski', 'price': PRICE, 'lat': 25.9202, 'lng': -80.1437}
full = dict(base, photo=IMG, link=LINK, badge='Jet Ski')
add('operators.json', dict(full, desc='Guided jet ski trip to Raccoon Island in North Biscayne Bay. About 1 hour. $180 per jet ski, second rider $20.'))
add('operators-slim.json', full)
add('data/miami.json', dict(base, photo=IMG, link='miamistylerentals/' + ITEM, badge='Jet Ski'))
add('data/miami-jetski.json', {'id': ID, 'name': NAME, 'lat': base['lat'], 'lng': base['lng'], 'price': PRICE, 'photo': IMG, 'link': 'miamistylerentals/' + ITEM, 'zl': 'North Miami'})
for f, pat in (('slug-map.js', 'window._OP_SLUG_MAP={'), ('slug-map/miami.js', 'window._OP_SLUG_MAP=Object.assign(window._OP_SLUG_MAP||{},{')):
    s = io.open(f, encoding='utf-8').read()
    if '"%s":' % ID not in s:
        assert pat in s; io.open(f, 'w', encoding='utf-8').write(s.replace(pat, pat + '"%s":"%s",' % (ID, SLUG), 1))
sm = io.open('sitemaps/zone-miami.xml', encoding='utf-8').read()
if SLUG not in sm:
    io.open('sitemaps/zone-miami.xml', 'w', encoding='utf-8').write(sm.replace('</urlset>', '  <url><loc>https://miamijetskiboatrentals.com/%s</loc><lastmod>2026-12-28</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>\n</urlset>' % SLUG))
print('slug-map y sitemap ok')
