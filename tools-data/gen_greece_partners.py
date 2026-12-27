#!/usr/bin/env python3
"""Fichas de los dos socios de Halkidiki (Grecia): Rent a Boat Vourvourou y Rent a Boat Nikiti.
Datos tomados de sus webs (dic 2026). Reserva por WhatsApp del socio; no hay FareHarbor.
Genera rent-a-boat-vourvourou-halkidiki.html y rent-a-boat-nikiti-halkidiki.html (tema claro, operator.v3.css).
Uso: python3 tools-data/gen_greece_partners.py"""
import io, os, re, json, html, urllib.parse
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = 'https://miamijetskiboatrentals.com/'
WA = '359885044683'
BOATS = [('Small boat 4.5 m', 70, 5, 'No license needed'), ('Family boat 5.2 m', 85, 7, 'No license needed'),
         ('RIB 5.8 m', 170, 8, 'Speedboat license or skipper'), ('Sport boat 6.5 m', 220, 9, 'Speedboat license or skipper')]
FAQ = [('Do I need a boat license?', 'Not for the boats up to 30 hp: under Greek rules any adult (18+) can drive them with an ID card or passport. The RIB and the sport boat need a speedboat license, or you can book the operator\'s skipper.'),
       ('Is fuel included?', 'No. You get the boat with a full tank and pay only for the fuel you use.'),
       ('Is there a deposit?', 'Yes, a refundable deposit at pickup: €100 for the small boats and €300 for the medium boats.'),
       ('What happens in bad weather?', 'Boats only go out when the sea is safe. If it is not, the operator moves the booking to another day or refunds it in full.'),
       ('Can children come?', 'Yes. Life jackets in children\'s sizes are included; tell the operator their ages when you book.')]
P = [dict(slug='rent-a-boat-vourvourou-halkidiki', id='gr1', place='Vourvourou', site='https://rentaboatvourvourou.com/', img='https://rentaboatvourvourou.com/og-en.jpg',
          lat=40.1950, lng=23.7990, name='Rent a Boat Vourvourou — Self-Drive Boats to Diaporos',
          near='Diaporos island is 5–10 minutes away',
          about='Self-drive boat rental in Vourvourou, on the Sithonia peninsula of Halkidiki. You take the wheel yourself and cross to Diaporos island and the Blue Lagoon in a few minutes. The price is per boat, not per person, and the operator gives a short briefing on the controls, the route and where to anchor before you leave.',
          day=[('10:00', 'Briefing at the boat', 'About fifteen minutes on the controls, the route and the rules.'),
               ('10:30', 'Blue Lagoon', 'A narrow, shallow strait between Diaporos and the islet of Agios Isidoros. Busy around midday: go early or after 16:00.'),
               ('12:00', 'Myrsini beach (Hawaii)', 'White sand and bright blue water on the east side of Diaporos.'),
               ('13:30', 'Kryfto bay', 'A hidden cove that stays calm when there is a breeze. Anchor on sand, not on seagrass.'),
               ('15:30', 'Peristeri and Ampelitsi', 'Small rocky islets with clear water: the best snorkeling of the day.'),
               ('17:00', 'Karydi beach', 'Vourvourou\'s best-known beach. Stay outside the swimming buoys.'),
               ('17:45', 'Back at the dock', 'Return the keys.')],
          dist=[('Karydi beach', '5 min'), ('Diaporos island', '5–10 min'), ('Kryfto bay', '10–15 min'), ('Blue Lagoon', '15 min'), ('Myrsini beach (Hawaii)', '15–20 min'), ('Peristeri and Ampelitsi', '15–20 min')],
          note='There are no shops or beach bars on the islands: bring water, food and sunscreen.'),
     dict(slug='rent-a-boat-nikiti-halkidiki', id='gr2', place='Nikiti', site='https://rentaboatnikiti.com/', img='https://rentaboatnikiti.com/og-en.jpg',
          lat=40.2170, lng=23.6690, name='Rent a Boat Nikiti — Self-Drive Boats along Sithonia',
          near='Kalogria beach is 15–20 minutes away',
          about='Self-drive boat rental from Nikiti port, on the west coast of Sithonia in Halkidiki. You drive the boat yourself and stop at sandy coves that cannot be reached by road. The price is per boat, not per person, and the operator gives a short briefing on the controls, the route and where to anchor before you leave.',
          day=[('10:00', 'Briefing at the boat', 'About fifteen minutes on the controls, the route and the rules.'),
               ('10:30', 'Koviou', 'A quiet beach that cannot be seen from the main road. Anchor outside the swimmers.'),
               ('12:00', 'Spathies', 'Two separate bays, one small and one large. The small one fills up quickly.'),
               ('13:30', 'Elia', 'About 2 km of sand lined with pines, with beach bars for coffee or lunch.'),
               ('15:30', 'Lagomandra', 'Fine sand and natural shade; popular with families.'),
               ('17:00', 'Kalogria', 'A long crescent of fine sand with shallow, calm water. Slow right down near the shore.'),
               ('17:45', 'Back at the dock', 'Return the keys.')],
          dist=[('Agios Ioannis', '10–15 min'), ('Koviou', '15 min'), ('Kalogria', '15–20 min'), ('Spathies', '20 min'), ('Elia', '20–25 min'), ('Lagomandra', '30–40 min'), ('Kelyfos (Turtle Island)', '45–60 min')],
          note='Most coves have nothing on the shore; Elia has beach bars if you want lunch on land.')]

src = io.open('sea-ray-46-miami.html', encoding='utf-8').read()
TRACK = re.search(r'<script>function trackBookNow.*?</script>\s*<script>window\.dataLayer.*?</script>', src, re.S).group(0)
OVR = re.search(r'<style id="light-theme-overrides">.*?</style>', src, re.S).group(0)
CSSV = re.search(r'/operator\.v\d+\.css', src).group(0)
e = html.escape
EXTRA = ('<style>.gr-fig{margin:0;border-radius:14px;overflow:hidden;border:1px solid rgba(11,27,43,.12)}.gr-fig img{display:block;width:100%;height:auto}'
         '.gr-tbl{width:100%;border-collapse:collapse;font-size:.92rem}.gr-tbl th,.gr-tbl td{text-align:left;padding:10px 8px;border-bottom:1px solid rgba(11,27,43,.1)}.gr-tbl th{font-size:.72rem;text-transform:uppercase;letter-spacing:.5px;color:#3C4B5B}'
         '.gr-tbl td.p{font-weight:800;color:#0A6B74;white-space:nowrap}.gr-day{list-style:none;margin:0;padding:0}.gr-day li{display:flex;gap:14px;padding:10px 0;border-bottom:1px solid rgba(11,27,43,.08)}'
         '.gr-day .t{flex:0 0 52px;font-weight:800;color:#0A6B74}.gr-day strong{display:block}.gr-day span{color:#3C4B5B;font-size:.9rem}.gr-list{margin:0;padding-left:18px;line-height:1.9}'
         '.gr-faq dt{font-weight:800;margin-top:14px}.gr-faq dd{margin:4px 0 0;color:#3C4B5B}.gr-sub{color:#3C4B5B;font-size:.86rem;margin-top:10px}'
         '.gr-wa{display:block;text-align:center;margin-top:10px;font-size:.84rem;color:#0A6B74;font-weight:700}</style>')

for p in P:
    msg = "Hi! I'd like to rent a boat in %s. Is a boat available on ... ? (via MiamiJetskiBoatRentals.com)" % p['place']
    wa = 'https://wa.me/%s?text=%s' % (WA, urllib.parse.quote(msg))
    url = BASE + p['slug']
    title = 'Boat Rental %s, Halkidiki from €70 · No License Needed' % p['place']
    desc = 'Rent your own boat in %s, Halkidiki from €70 per boat for half a day. No license up to 30 hp, life jackets and briefing included. Book on WhatsApp.' % p['place']
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': p['name'], 'url': url, 'image': p['img'], 'description': desc, 'category': 'Boat rental',
          'offers': {'@type': 'AggregateOffer', 'priceCurrency': 'EUR', 'lowPrice': '70', 'highPrice': '220', 'offerCount': str(len(BOATS)), 'url': url, 'availability': 'https://schema.org/InStock'}}
    faq = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}
    bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': BASE}, {'@type': 'ListItem', 'position': 2, 'name': p['name'], 'item': url}]}
    book = lambda cls, label: '<a class="%s" href="%s" target="_blank" rel="noopener nofollow sponsored" onclick="trackBookNow(\'%s\',\'70\',\'boat\')">%s</a>' % (cls, e(wa), p['name'].replace("'", ''), label)
    out = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="color-scheme" content="light">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>%(title)s</title>
  <meta name="description" content="%(desc)s">
  <meta name="robots" content="index,follow">
  <link rel="canonical" href="%(url)s">
  <meta name="geo.placename" content="%(place)s, Halkidiki, Greece">
  <meta name="geo.position" content="%(lat)s;%(lng)s">
  <meta property="og:title" content="%(title)s">
  <meta property="og:description" content="%(desc)s">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Miami Jetski & Boat Rentals">
  <meta property="og:url" content="%(url)s">
  <meta property="og:image" content="%(img)s">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <meta name="theme-color" content="#F7F3EC">
  <link rel="preload" as="style" href="%(cssv)s" onload="this.onload=null;this.rel='stylesheet'"><noscript><link rel="stylesheet" href="%(cssv)s"></noscript>
  <script type="application/ld+json">%(ld)s</script>
  <script type="application/ld+json">%(faqld)s</script>
  <script type="application/ld+json">%(bc)s</script>
  %(track)s
%(ovr)s
%(extra)s
</head>
<body>
<nav class="nav">
  <a href="/" class="nav-logo">Miami<span>Jetski</span> & Boat Rentals</a>
  <div class="nav-links"><a href="/">Home</a><a href="/?zone=all&amp;q=Halkidiki">Halkidiki</a><a href="#book">Book Now</a></div>
</nav>
<div class="breadcrumb"><a href="/">Home</a> › Greece › %(h1)s</div>
<div class="content-wrap">
  <main>
    <div class="section">
      <h1 style="font-size:1.7rem;line-height:1.2;margin-bottom:6px">%(h1)s</h1>
      <div style="color:#3C4B5B;margin-bottom:14px">📍 %(place)s, Halkidiki, Greece · Partner operator</div>
      <figure class="gr-fig"><img src="%(img)s" alt="Map illustration of the boat rental area in %(place)s, Halkidiki" width="1200" height="630" fetchpriority="high"></figure>
    </div>
    <div class="section facts-bar" style="padding:0;">
      <div class="fact"><div class="fact-val">€70</div><div class="fact-lbl">From · per boat, half day</div></div>
      <div class="fact"><div class="fact-val">30 hp</div><div class="fact-lbl">No license needed</div></div>
      <div class="fact"><div class="fact-val">🇬🇷</div><div class="fact-lbl">1 May – 15 Oct</div></div>
    </div>
    <div class="section">
      <h2>About this boat rental</h2>
      <p class="desc-text">%(about)s</p>
      <div class="tags-row"><span class="tag">⛵ Self-drive boat</span><span class="tag">🪪 No license up to 30 hp</span><span class="tag">👨‍👩‍👧 Children welcome</span><span class="tag">📍 %(near)s</span></div>
    </div>
    <div class="section">
      <h2>Boats and prices</h2>
      <table class="gr-tbl"><thead><tr><th>Boat</th><th>Half day (4 h) from</th><th>Capacity</th><th>License</th></tr></thead><tbody>%(rows)s</tbody></table>
      <p class="gr-sub">Prices in euros, per boat, as published by the operator; full-day (8 h) prices on request. Fuel is not included: full tank at pickup, you pay only for what you use. A skipper costs extra on the RIB and the sport boat if nobody on board has a license.</p>
    </div>
    <div class="section">
      <h2>An example day on the water</h2>
      <ol class="gr-day">%(day)s</ol>
      <p class="gr-sub">%(note)s</p>
    </div>
    <div class="section">
      <h2>How far is each spot?</h2>
      <table class="gr-tbl"><thead><tr><th>Place</th><th>From the pickup point</th></tr></thead><tbody>%(dist)s</tbody></table>
      <p class="gr-sub">Approximate minutes at an easy cruising speed, according to the operator.</p>
    </div>
    <div class="section">
      <h2>Included in every rental</h2>
      <ul class="gr-list"><li>Briefing before you leave</li><li>Life jackets for all ages, children's sizes too</li><li>Sunshade, anchor, rope and swim ladder</li><li>Tips on the best coves, and the operator's phone all day</li><li>Free rebooking in bad weather</li></ul>
    </div>
    <div class="section">
      <h2>Good to know</h2>
      <ul class="gr-list"><li>Season: 1 May to 15 October, every day 09:00–18:00, when the sea is good.</li><li>The driver must be 18 or over and bring an ID card or passport.</li><li>Groups of up to 7 drive themselves without a license; bigger groups get the operator's skipper.</li><li>Refundable deposit at pickup: €100 for the small boats, €300 for the medium boats.</li><li>July and August book up first.</li></ul>
    </div>
    <div class="section">
      <h2>Frequently asked questions</h2>
      <dl class="gr-faq">%(faq)s</dl>
    </div>
  </main>
  <aside class="sidebar" id="book">
    <div class="book-card">
      <div class="price">From €70</div>
      <div class="price-sub">Per boat · half day · %(place)s</div>
      %(btn)s
      <div class="guarantee">💬 Booking is confirmed by the operator on WhatsApp. Send your date and group size.</div>
      <a class="gr-wa" href="%(site)s" target="_blank" rel="noopener nofollow sponsored">Operator website ↗</a>
    </div>
    <div class="book-card" style="padding:16px;">
      <div style="font-size:.82rem;color:var(--muted);margin-bottom:8px;">📍 Location</div>
      <div style="color:var(--light);font-size:.9rem;">%(place)s, Halkidiki, Greece</div>
      <a href="/%(other)s" style="display:block;margin-top:10px;font-size:.82rem;color:var(--teal);">Also in Halkidiki: %(otherplace)s →</a>
    </div>
  </aside>
</div>
<div class="mobile-book-bar">
  <div><div style="font-size:1.3rem;font-weight:800;color:var(--teal);">From €70</div></div>
  %(btn2)s
</div>
<footer class="footer"><p>© 2026 MiamiJetskiBoatRentals.com · <a href="/">Home</a> · <a href="/%(other)s">Boat rental %(otherplace)s</a></p></footer>
</body>
</html>
''' % dict(title=e(title), desc=e(desc), url=url, place=p['place'], lat=p['lat'], lng=p['lng'], img=p['img'], cssv=CSSV, h1=e(p['name']),
           ld=json.dumps(ld, ensure_ascii=False), faqld=json.dumps(faq, ensure_ascii=False), bc=json.dumps(bc, ensure_ascii=False), track=TRACK, ovr=OVR, extra=EXTRA,
           about=e(p['about']), near=e(p['near']), note=e(p['note']), site=p['site'],
           rows=''.join('<tr><td>%s</td><td class="p">€%d</td><td>Up to %d people</td><td>%s</td></tr>' % (e(n), pr, cap, e(lic)) for n, pr, cap, lic in BOATS),
           day=''.join('<li><div class="t">%s</div><div><strong>%s</strong><span>%s</span></div></li>' % (t, e(n), e(d)) for t, n, d in p['day']),
           dist=''.join('<tr><td>%s</td><td class="p">%s</td></tr>' % (e(n), m) for n, m in p['dist']),
           faq=''.join('<dt>%s</dt><dd>%s</dd>' % (e(q), e(a)) for q, a in FAQ),
           btn=book('btn-book', '💬 Check availability on WhatsApp'), btn2=book('btn-book', 'WhatsApp →').replace('class="btn-book"', 'class="btn-book" style="width:auto;padding:12px 20px"'),
           other=[x for x in P if x is not p][0]['slug'], otherplace=[x for x in P if x is not p][0]['place'])
    io.open(p['slug'] + '.html', 'w', encoding='utf-8').write(out)
    print('ok', p['slug'] + '.html', len(out))

# datos del marketplace (precio 0 = "See prices": los precios del socio están en euros)
def entry(p, wa):
    return {'id': p['id'], 'name': p['name'], 'addr': '%s, Halkidiki, Greece' % p['place'], 'zone': 'halkidiki', 'zl': p['place'], 'cat': 'boat', 'price': 0,
            'lat': p['lat'], 'lng': p['lng'], 'badge': '🇬🇷 Halkidiki', 'photo': p['img'], 'link': wa}
for f in ('operators.json', 'operators-slim.json'):
    raw = io.open(f, encoding='utf-8').read(); d = json.loads(raw); ids = {o['id'] for o in d}; n = 0
    for p in P:
        if p['id'] in ids: continue
        msg = "Hi! I'd like to rent a boat in %s. Is a boat available on ... ? (via MiamiJetskiBoatRentals.com)" % p['place']
        o = entry(p, 'https://wa.me/%s?text=%s' % (WA, urllib.parse.quote(msg)))
        if f == 'operators.json': o['desc'] = 'Self-drive boat rental in %s, Halkidiki. No license up to 30 hp. From €70 per boat for half a day.' % p['place']
        d.append(o); n += 1
    if n:
        compact = '\n' not in raw.strip()[:2000]
        io.open(f, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')) if compact else json.dumps(d, ensure_ascii=False, indent=1))
    print(f, '+%d' % n, len(d))
t = io.open('slug-map.js', encoding='utf-8').read()
for p in P:
    if '"%s":' % p['id'] not in t: t = t.replace('window._OP_SLUG_MAP={', 'window._OP_SLUG_MAP={"%s":"%s",' % (p['id'], p['slug']), 1)
io.open('slug-map.js', 'w', encoding='utf-8').write(t)
sm = io.open('sitemaps/static.xml', encoding='utf-8').read()
for p in P:
    if p['slug'] not in sm: sm = sm.replace('</urlset>', '  <url><loc>%s%s</loc><lastmod>2026-12-27</lastmod><changefreq>monthly</changefreq><priority>0.6</priority></url>\n</urlset>' % (BASE, p['slug']))
io.open('sitemaps/static.xml', 'w', encoding='utf-8').write(sm)
print('slug-map y sitemap actualizados')
