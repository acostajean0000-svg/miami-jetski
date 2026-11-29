#!/usr/bin/env python3
"""Tema claro de jetskirentalmiamibeach.com para el marketplace.
Paleta: arena #F7F3EC, tinta #0B1B2B / #3C4B5B, coral #D63A16 (botones), mar #0A6B74 (acentos), tarjetas blancas.
Tipografías: Bricolage Grotesque (títulos) + Figtree (texto). Mapa Esri claro.

Uso:  python3 tools-data/light_theme.py all            (todo el sitio, idempotente)
      python3 tools-data/light_theme.py file a.html [b.html ...]
      como módulo: convert(texto, kind)  con kind = 'html' | 'css' | 'js'
"""
import io, re, sys, os, glob, colorsys

SAND, SAND2, PAPER, INK, INK2 = '#F7F3EC', '#EFE9DF', '#FFFFFF', '#0B1B2B', '#3C4B5B'
CORAL, CORALD, SEA, SEA2, SEAD = '#D63A16', '#B8300F', '#0A6B74', '#0E8590', '#07545B'
MARK = 'light-theme-v1'

DARK_BG = ['#040d1a', '#081525', '#0a1e36', '#0a1428', '#0a1e35', '#041020', '#071828', '#112340', '#0d1e35', '#0f2038', '#162038',
           '#0a1726', '#0b1e3a', '#060f1e', '#0b1829', '#132846', '#0a1628', '#0e2a45', '#0c1a2e', '#07182b', '#0b1a2f', '#0a1a30', '#061222', '#0a1929']
HEXMAP = [('#040d1a', SAND), ('#081525', SAND), ('#060f1e', SAND), ('#041020', SAND), ('#071828', SAND), ('#061222', SAND),
          ('#0a1726', SAND2), ('#0b1829', SAND2), ('#112340', SAND2), ('#0d1e35', SAND2), ('#0e2a45', SAND2), ('#0c1a2e', SAND2),
          ('#0a1e36', PAPER), ('#0a1428', PAPER), ('#0a1e35', PAPER), ('#0f2038', PAPER), ('#162038', PAPER), ('#0b1e3a', PAPER), ('#132846', '#FBF8F3'),
          ('#07182b', PAPER), ('#0a0a0f', PAPER), ('#0b1a2f', PAPER), ('#0a1a30', PAPER), ('#0a1929', PAPER), ('#0a1628', PAPER), ('#1c3a58', '#D9D2C5'),
          ('#00d2ff', SEA), ('#00d4c8', SEA), ('#00eedd', SEA2), ('#00f0ff', SEA), ('#5e9eff', SEA2), ('#00c4b8', SEA), ('#009e99', SEAD),
          ('#00a89e', SEAD), ('#00b5aa', SEAD), ('#7fb4ff', SEA), ('#00e5d8', SEA2), ('#00b8d4', SEA), ('#00c2ff', SEA)]


def _lum(hx):
    hx = hx.lstrip('#')
    if len(hx) == 3: hx = ''.join(c * 2 for c in hx)
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b, colorsys.rgb_to_hls(r, g, b)


def convert(t, kind='html'):
    if MARK in t: return t
    DARKSET = set(DARK_BG)

    def chunk(pos_s, pos_e):
        s = max(t.rfind(c, 0, pos_s) for c in '{"\'`'); e = min([x for x in (t.find(c, pos_e) for c in '}"\'`') if x > 0] or [len(t)])
        return t[s:e]

    def colored_bg(ch):
        """True si el bloque tiene un fondo de color (acento, foto oscurecida, negro) que seguirá siendo oscuro/vivo."""
        m = re.search(r'background(?:-color|-image)?\s*:\s*([^;]*)', ch, re.I)
        if not m: return False
        v = m.group(1).lower()
        if any(d in v for d in DARKSET) or re.search(r'var\(--(dark|bg|card|navy)', v) or re.search(r'rgba\(\s*(4,\s*13,\s*26|8,\s*21,\s*37|10,\s*20,\s*40|255,\s*255,\s*255)', v): return False
        if re.search(r'#fff\b|#ffffff|transparent|none\b', v) and 'gradient' not in v: return False
        return bool(re.search(r'gradient|var\(--(teal|cyan|coral|sea|red|pink|gold|ok|green)|#[0-9a-f]{3,6}|rgba?\(\s*0,\s*0,\s*0|url\(', v))

    # 1) variables :root según su nombre
    def root(m):
        def var(mm):
            name, val = mm.group(1), mm.group(2).strip()
            n = name.lower()
            if re.match(r'--(dark|bg)$', n): return '%s:%s' % (name, SAND)
            if re.match(r'--(dark|bg)[23]$', n): return '%s:%s' % (name, SAND2)
            if re.match(r'--(card|card-bg)$', n): return '%s:%s' % (name, PAPER)
            if n == '--card-hover': return '%s:#FBF8F3' % name
            if re.match(r'--(text|white|light)$', n): return '%s:%s' % (name, INK)
            if n == '--text-light': return '%s:#22364A' % name
            if re.match(r'--(muted|text-muted)$', n): return '%s:%s' % (name, INK2)
            if re.match(r'--(border|line)$', n): return '%s:rgba(11,27,43,.14)' % name
            if re.match(r'--(teal|cyan)$', n): return '%s:%s' % (name, SEA)
            if re.match(r'--(teal2|cyan2)$', n): return '%s:%s' % (name, SEA2)
            if n == '--teal-dark': return '%s:%s' % (name, SEAD)
            if re.match(r'--(teal-glow|tg)$', n): return '%s:rgba(10,107,116,.12)' % name
            if n == '--star' or n == '--gold': return '%s:#E0A100' % name
            if n == '--shadow': return '%s:0 18px 40px -18px rgba(7,28,44,.35)' % name
            return mm.group(0)
        body = re.sub(r'(--[a-zA-Z0-9-]+)\s*:\s*([^;}]+)', var, m.group(1))
        return ':root{' + body.rstrip(';') + ';--coral:%s;--ink:%s;--sand:%s;--lt:1}' % (CORAL, INK, SAND)
    t = re.sub(r':root\s*\{([^}]*)\}', root, t)

    # 2) texto blanco/pálido: se queda si el bloque tiene fondo de color; si no, pasa a tinta
    def txt(m):
        val = m.group(2)
        ch = chunk(m.start(), m.end())
        if val.lower().startswith('rgba'):
            return m.group(0) if colored_bg(ch) else m.group(1) + 'rgba(11,27,43,' + m.group(3) + ')'
        lum, (h, l, sat) = _lum(val)
        if lum < 0.5: return m.group(0)
        if colored_bg(ch): return m.group(0)
        if lum > 0.93: return m.group(1) + INK
        if sat > 0.6 and 0.05 < h < 0.17: return m.group(1) + '#9A5B00'
        if sat > 0.6 and (h < 0.05 or h > 0.9): return m.group(1) + '#C2264B'
        if sat > 0.5 and 0.25 < h < 0.45: return m.group(1) + '#1E7A3C'
        if sat > 0.5 and 0.45 <= h < 0.6: return m.group(1) + SEA
        return m.group(1) + (INK if lum > 0.8 else INK2)
    t = re.sub(r'((?<![-\w])color\s*:\s*)(#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba\(\s*255,\s*255,\s*255,\s*(0?\.\d+|1)\))', txt, t)
    # texto oscuro (pensado para ir sobre acento brillante) -> blanco
    t = re.sub(r'((?<![-\w])color\s*:\s*)(?:#040d1a|#081525|#0a1e36|#0a1726|var\(--dark\)|var\(--bg\))', r'\1#fff', t, flags=re.I)

    # 3) fondos y acentos
    for a, b in HEXMAP:
        t = re.sub(re.escape(a) + r'\b', b, t, flags=re.I)
    t = re.sub(r'rgba\(\s*(?:0,\s*210,\s*255|0,\s*212,\s*200|0,\s*238,\s*221|0,\s*240,\s*255|94,\s*158,\s*255)\s*,', 'rgba(10,107,116,', t)
    t = re.sub(r'rgba\(\s*(?:4,\s*13,\s*26|8,\s*21,\s*37|10,\s*20,\s*40|10,\s*30,\s*54|6,\s*15,\s*30)\s*,', 'rgba(255,255,255,', t)
    t = re.sub(r'rgba\(\s*255,\s*255,\s*255\s*,\s*(0?\.[012]\d*)\)', r'rgba(11,27,43,\1)', t)
    t = re.sub(r'(box-shadow\s*:[^;}"\']*?)rgba\(0,\s*0,\s*0,\s*0?\.?\d+\)', r'\1rgba(7,28,44,.16)', t)

    # 4) tipografías y mapa
    t = re.sub(r'family=Montserrat:wght@[0-9;]+(&family=Open\+Sans:wght@[0-9;]+)?', 'family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=Figtree:wght@400;500;600;700', t)
    t = re.sub(r'family=Inter:wght@[0-9;]+', 'family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=Figtree:wght@400;500;600;700', t)
    t = t.replace("'Montserrat'", "'Bricolage Grotesque','Figtree'").replace('"Montserrat"', "'Bricolage Grotesque','Figtree'").replace("'Open Sans'", "'Figtree'")
    t = t.replace('Canvas/World_Dark_Gray_Base', 'Canvas/World_Light_Gray_Base')

    OVR = ('/* %s */body{background:%s;color:%s}'
           '.op-book,.btn-book,.btn-primary,.featured-btn,.deal-book-btn,.map-popup-btn,.cmp-book-btn,.cmp-book,.fav-op-book,.nav-cta,.mob-cta-bar a,.mobile-book-bar a,.sticky-cta .btn,.fh-open,#loadMoreBtn button,.es-btn:not(.es-sec),.pp-book,.lp-book,.card .book'
           '{background:%s!important;background-image:none!important;color:#fff!important;border-color:%s!important}'
           '.op-book:hover,.btn-book:hover,.btn-primary:hover,.featured-btn:hover,.deal-book-btn:hover,.nav-cta:hover{background:%s!important}'
           '.op-card,.deal-card,.loc-card,.faq-item,.rv-card,.featured-banner,.card,.rel-card,.book-card{box-shadow:0 18px 40px -22px rgba(7,28,44,.35)}'
           '.cat-tab.active,.zone-tab.active,.cat-chip.active,.mp-cat-chip.active,.map-chip.active,.cat-nav-pill.active,.pg.cur{background:%s!important;color:#fff!important;border-color:%s!important}'
           '.cat-tab.active *,.zone-tab.active *{color:#fff!important}'
           '.cat-tab,.cat-tab .cat-label,.zone-tab{color:%s}.zone-tab{border-color:rgba(11,27,43,.18);background:#fff}'
           '.map-toggle-btn,.map-toggle-btn .btn-text{background:%s!important;color:#fff!important}'
           '.teal,.logo span,.nav-logo span,.hl{color:%s}h1,h2,h3,h4{letter-spacing:-.01em}'
           '.fh-modal-close,.fh-modal-title{color:#fff!important}.fh-modal-foot{background:%s!important;color:%s!important}.fh-modal-foot a{color:%s!important}#fhUnavailable,#fhUnavailable h3,#fhUnavailable p{color:%s!important}'
           'img{background-color:transparent}') % (MARK, SAND, INK, CORAL, CORAL, CORALD, SEA, SEA, INK, SEA, SEA, SAND, INK, SEA, INK)
    if kind == 'html':
        t = re.sub(r'(<meta name="theme-color" content=")[^"]*', r'\1' + SAND, t)
        t = re.sub(r'(<meta name="color-scheme" content=")[^"]*', r'\1light', t)
        if '</head>' in t: t = t.replace('</head>', '<style id="light-theme-overrides">' + OVR + '</style></head>', 1)
    elif kind == 'css':
        t = t + '\n' + OVR + '\n'
    else:
        t = '/* %s */' % MARK + t
    return t


SKIP = re.compile(r'^(partners\.html|miami-bloom-bar-flowers\.html|xtreme-car-rental-punta-cana(-en)?\.html|home-preview\.html|serralles305-site/|node_modules/|archive/)')

if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if sys.argv[1] == 'file':
        for f in sys.argv[2:]:
            t = io.open(f, encoding='utf-8').read(); io.open(f, 'w', encoding='utf-8').write(convert(t, 'css' if f.endswith('.css') else 'js' if f.endswith('.js') else 'html')); print('ok', f)
    elif sys.argv[1] == 'all':
        n = 0
        for f in glob.glob('**/*.html', recursive=True):
            if SKIP.match(f): continue
            t = io.open(f, encoding='utf-8', errors='replace').read()
            if MARK in t: continue
            if not re.search(r'#040d1a|#081525|#060f1e|operator(\.v\d+)?\.css', t, re.I): continue
            t2 = convert(t, 'html')
            if t2 != t: io.open(f, 'w', encoding='utf-8').write(t2); n += 1
        print('páginas convertidas', n)
