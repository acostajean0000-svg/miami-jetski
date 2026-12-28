#!/usr/bin/env python3
"""Tema claro de jetskirentalmiamibeach.com para el marketplace.
Paleta: arena #F7F3EC, tinta #0B1B2B / #3C4B5B, coral #D63A16 (botones), mar #0A6B74 (acentos), tarjetas blancas.
Tipografías: Bricolage Grotesque (títulos) + Figtree (texto). Mapa Esri claro.

Uso:  python3 tools-data/light_theme.py all            (todo el sitio, idempotente: convierte páginas oscuras y repara las v1)
      python3 tools-data/light_theme.py file a.html [b.html ...]
      como módulo: convert(texto, kind)  con kind = 'html' | 'css' | 'js'

v2 (nov 2026): tras la conversión se ejecuta repair(): cualquier fondo azul marino que quede pasa a claro y cada
"color:" se comprueba contra el fondo de su propio bloque (o del bloque antepasado si el selector lo indica):
texto claro sobre fondo claro -> tinta; texto oscuro sobre fondo de color oscuro -> blanco.
Comprobar siempre con:  node tools-data/contrast_audit.js . pagina.html [ancho] [--run] [--all]
"""
import io, re, sys, os, glob, colorsys, bisect

SAND, SAND2, PAPER, INK, INK2 = '#F7F3EC', '#EFE9DF', '#FFFFFF', '#0B1B2B', '#3C4B5B'
CORAL, CORALD, SEA, SEA2, SEAD = '#D63A16', '#B8300F', '#0A6B74', '#0E8590', '#07545B'
MARK, MARK1 = 'light-theme-v2', 'light-theme-v1'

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


# ───────────────────────── utilidades de color (repair) ─────────────────────────
COLOR_TOK = (r'#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^()]*\)|var\(\s*--[\w-]+\s*(?:,\s*(?:[^()]|\([^()]*\))*)?\)'
             r'|(?<![-\w#.])(?:white|black|transparent)(?![-\w(])')
_GRAD = re.compile(r'(?:repeating-)?(?:linear|radial|conic)-gradient\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)')
_DYN = re.compile(r"""['"]\s*\+|\+\s*['"]|\$\{""")
RGB = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (1.0,)
SAND_C, INK_C = RGB(SAND), RGB(INK)


def pcolor(tok, V, depth=0):
    """token CSS -> (r,g,b,a) o None. V = variables :root ya convertidas."""
    if tok is None: return None
    tok = tok.strip().lower()
    m = re.match(r'var\(\s*(--[\w-]+)\s*(?:,(.*))?\)$', tok, re.S)
    if m:
        v = V.get(m.group(1))
        if v is None: v = m.group(2)
        if v is None or depth > 6: return None
        mm = re.match(r'\s*(' + COLOR_TOK + r')\s*$', v, re.I)
        return pcolor(mm.group(1), V, depth + 1) if mm else None
    if tok.startswith('#'):
        h = tok[1:]
        if len(h) == 3: h = ''.join(c * 2 for c in h)
        try: return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16) / 255 if len(h) == 8 else 1.0)
        except ValueError: return None
    m = re.match(r'rgba?\(([^()]*)\)$', tok)
    if m:
        try: p = [float(x[:-1]) * 2.55 if x.endswith('%') else float(x) for x in re.split(r'[\s,/]+', m.group(1).strip()) if x]
        except ValueError: return None
        if len(p) < 3: return None
        return (p[0], p[1], p[2], p[3] if len(p) > 3 else 1.0)
    return {'white': (255, 255, 255, 1.0), 'black': (0, 0, 0, 1.0), 'transparent': (0, 0, 0, 0.0)}.get(tok)


def wl(c):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= .03928 else ((v / 255 + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])


def over(top, base):
    a = top[3]
    return (top[0] * a + base[0] * (1 - a), top[1] * a + base[1] * (1 - a), top[2] * a + base[2] * (1 - a), 1.0)


def contrast(a, b):
    A, B = wl(a), wl(b)
    return (max(A, B) + .05) / (min(A, B) + .05)


def bg_eval(body, V):
    """Fondo declarado en un bloque: None (sin fondo), 'dyn' (lo pone JS), 'photo' (imagen) o (r,g,b,a)."""
    color = grad = None; img = dyn = seen = False
    for m in re.finditer(r'(?<![-\w])background(-color|-image)?\s*:\s*([^;}]*)', body, re.I):
        seen = True; kind = (m.group(1) or '').lower(); v = m.group(2)
        if _DYN.search(v): dyn = True; continue
        if kind in ('', '-image'):
            img = 'url(' in v; grad = None
            if 'gradient(' in v:
                cs = [c for c in (pcolor(x, V) for x in re.findall(COLOR_TOK, ' '.join(_GRAD.findall(v)))) if c]
                if cs:
                    w = sum(c[3] for c in cs) or 1
                    grad = tuple(sum(c[i] * c[3] for c in cs) / w for i in range(3)) + (sum(c[3] for c in cs) / len(cs),)
        if kind in ('', '-color'):
            toks = re.findall(COLOR_TOK, re.sub(r'url\([^)]*\)', '', _GRAD.sub('', v)))
            if toks: color = pcolor(toks[-1], V)
            elif kind == '': color = None
    if not seen: return None
    if dyn: return 'dyn'
    c = color if (color and color[3] > 0) else None
    if grad and grad[3] > .02:
        c = over(grad, c)[:3] + (max(c[3], grad[3]),) if c else grad
    if c is None: return 'photo' if img else None
    if img and c[3] < .75: return 'photo'
    return c


def _dark_text(c):
    """Equivalente oscuro (legible sobre arena/blanco) de un color de texto claro."""
    r, g, b = (x / 255 for x in c[:3]); h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s > .4 and l > .25:
        if .05 < h < .17: return '#9A5B00'
        if h <= .05 or h > .9: return '#C2264B'
        if .25 < h < .45: return '#1E7A3C'
        if .45 <= h < .6: return SEA
        if .6 <= h < .72: return '#1D4FA3'
        if .72 <= h <= .9: return '#6B3FA0'
    return INK if (l > .8 and c[3] >= .9) else INK2


LOG = None   # poner una lista para registrar (tipo, selector, antes, después)


def repair(t, kind='html', V0=None, inline_only=False):
    """Pasada de seguridad sobre texto ya convertido (v1 o v2). No cambia nada que ya tenga contraste suficiente."""
    # 0) fondos azul marino que el mapa no conocía -> superficie clara
    def bgfix(m):
        def one(mm):
            tok = mm.group(0)
            if tok.lower().startswith('var('): return tok
            c = pcolor(tok, {})
            if not c or c[3] == 0: return tok
            if wl(c) >= .035 or (max(c[:3]) - min(c[:3])) < 14: return tok      # no es oscuro, o es negro neutro (velos, cabecera del modal)
            if tuple(int(x) for x in c[:3]) == INK_C[:3]: return tok            # la tinta del tema nuevo es intencionada
            if c[3] < .98: return ('rgba(255,255,255,%s)' % ('%.2f' % c[3]).rstrip('0').rstrip('.')) if strong else tok
            return SAND if wl(c) < .008 else PAPER
        if inline_only and any(s <= m.start() < e for s, e in pre): return m.group(0)
        cs = [c for c in (pcolor(x, {}) for x in re.findall(COLOR_TOK, m.group(2)) if not x.lower().startswith('var(')) if c]
        lim = .6 if 'gradient(' in m.group(2) else .3    # degradado suave = velo sobre foto (se deja); color plano semitransparente = tarjeta
        strong = any(c[3] >= lim and wl(c) < .035 and (max(c[:3]) - min(c[:3])) >= 14 for c in cs)
        new = re.sub(COLOR_TOK, one, m.group(2))
        if LOG is not None and new != m.group(2): LOG.append(('bg', '', m.group(2)[:90], new[:90]))
        return m.group(1) + new
    pre = [(m.start(1), m.end(1)) for m in re.finditer(r'<style[^>]*>(.*?)</style>', t, re.S | re.I)] if inline_only else []
    t = re.sub(r'((?<![-\w])background(?:-color|-image)?\s*:\s*)([^;}<]*)', bgfix, t, flags=re.I)

    # 1) variables
    V = dict(V0 or {})
    for rm in re.finditer(r':root\s*\{([^}]*)\}', t):
        for vm in re.finditer(r'(--[\w-]+)\s*:\s*([^;}]+)', rm.group(1)): V[vm.group(1)] = vm.group(2).strip()

    # 2) zonas CSS (dentro de <style> los bloques se delimitan solo con llaves)
    if kind == 'css': spans = [(0, len(t))]
    elif kind == 'html': spans = [(m.start(1), m.end(1)) for m in re.finditer(r'<style[^>]*>(.*?)</style>', t, re.S | re.I)]
    else: spans = []
    starts = [s for s, _ in spans]

    def in_css(p):
        i = bisect.bisect_right(starts, p) - 1
        return i >= 0 and p < spans[i][1]

    def block(ps, pe):
        """(selector|None, cuerpo) del bloque que contiene la declaración."""
        if in_css(ps):
            i = bisect.bisect_right(starts, ps) - 1; lo, hi = spans[i]
            s = t.rfind('{', lo, ps); e = t.find('}', pe, hi)
            if s < 0: return None, ''
            if e < 0: e = hi
            k = max(t.rfind('}', lo, s), t.rfind('{', lo, s), t.rfind('*/', lo, s) + 1, lo - 1)
            return re.sub(r'\s+', ' ', t[k + 1:s]).strip(), t[s + 1:e]
        s = max(t.rfind(c, 0, ps) for c in '{"\'`'); e = min([x for x in (t.find(c, pe) for c in '}"\'`') if x > 0] or [len(t)])
        body = t[s + 1:e]; sel = None
        if s >= 0 and t[s] == '{':      # CSS dentro de una cadena JS
            k = max(t.rfind(c, max(0, s - 300), s) for c in '}"\'`;')
            sel = re.sub(r'\s+', ' ', t[k + 1:s]).strip()
        return sel, body

    # 3) clases cuyo fondo sigue siendo oscuro / de color
    dark = {}
    for lo, hi in spans:
        for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', t[lo:hi]):
            if 'background' not in m.group(2): continue
            b = bg_eval(m.group(2), V)
            if not isinstance(b, tuple) or b[3] < .6: continue
            eff = over(b, SAND_C)
            if wl(eff) >= .30: continue
            for s in re.sub(r'/\*.*?\*/', '', m.group(1), flags=re.S).split(','):
                s = re.sub(r'\s+', ' ', s).strip()
                if s and not re.search(r':(hover|focus|active|before|after)|::', s) and re.search(r'[.#]', s): dark[s] = eff
    dkeys = sorted(dark, key=len, reverse=True)

    def anc_bg(sel, same_ok):
        """Fondo oscuro de un antepasado (.a .b) o, si el bloque no declara fondo, del mismo elemento en otro estado (.a:hover)."""
        if not sel or not dkeys: return None
        res = []
        for s in sel.split(','):
            s = re.sub(r'\s+', ' ', s).strip(); hit = None
            for k in dkeys:
                if s.startswith(k) and len(s) > len(k) and s[len(k)] in (' >:' if same_ok else ' >'): hit = dark[k]; break
            if hit is None: return None
            res.append(hit)
        return res[0] if res else None

    # 3b) títulos con degradado recortado al texto: cada tono debe leerse sobre fondo claro
    def gradtext(m):
        body = m.group(0)
        if not re.search(r'background-clip\s*:\s*text', body): return body
        def stop(mm):
            c = pcolor(mm.group(0), V)
            if not c or c[3] < .5 or contrast(c, SAND_C) >= 3: return mm.group(0)
            return _dark_text(c)
        return re.sub(r'((?<![-\w])background(?:-image)?\s*:\s*)([^;}]*)', lambda g: g.group(1) + re.sub(COLOR_TOK, stop, g.group(2)), body, flags=re.I)
    if 'background-clip' in t: t = re.sub(r'\{[^{}]*\}', gradtext, t)

    # 4) cada color de texto contra su fondo
    def fix(m):
        r = fix1(m)
        if LOG is not None and r != m.group(0):
            sb = block(m.start(), m.end())
            LOG.append(('color', sb[0] or '(inline) ' + re.sub(r'\s+', ' ', sb[1])[:70], m.group(0), r))
        return r

    def fix1(m):
        tok = m.group(2)
        if re.match(r'var\(\s*--(border|line|star)\b', tok, re.I): return m.group(0)          # decorativos (separadores, estrellas)
        c = pcolor(tok, V)
        if c is None or c[3] == 0: return m.group(0)
        if inline_only and in_css(m.start()): return m.group(0)
        sel, body = block(m.start(), m.end())
        if re.search(r'background-clip\s*:\s*text', body): return m.group(0)
        b = bg_eval(body, V)
        if b == 'dyn' or re.search(r'#25d366|#128c7e', body, re.I): return m.group(0)       # fondo puesto por JS, o botón de WhatsApp
        if b == 'photo':
            if tok.lower().startswith('var(') and wl(c) < .2: return m.group(1) + '#fff'     # variable de texto que ahora es tinta
            return m.group(0)
        if isinstance(b, tuple) and .25 <= b[3] < .9 and wl(b) < .05 and max(b[:3]) - min(b[:3]) < 14:   # velo negro translúcido (va sobre una foto)
            eff = over(b, (110, 110, 110, 1.0))
        elif b is None or b[3] < .5:                      # sin fondo propio (o solo un tinte): manda el antepasado si el selector lo indica
            base = anc_bg(sel, not re.search(r'(?<![-\w])background', body, re.I)) or SAND_C
            eff = over(b, base) if b else base
        else: eff = over(b, SAND_C)
        L = wl(eff); fg = over(c, eff)
        if L < .30:                                     # fondo oscuro o de color intenso -> texto claro
            return m.group(0) if (wl(fg) > L and contrast(fg, eff) >= 3) else m.group(1) + '#fff'
        if contrast(fg, eff) >= (3 if L >= .55 else 2.2): return m.group(0)        # sobre rojos/rosas medios se respeta el blanco original
        if L >= .55: return m.group(1) + _dark_text(c)  # fondo claro -> versión oscura del mismo tono
        return m.group(1) + ('#fff' if contrast((255, 255, 255, 1), eff) > contrast(INK_C, eff) else INK)
    t = re.sub(r'((?<![-\w])color\s*:\s*)(' + COLOR_TOK + r')', fix, t, flags=re.I)
    return t


OVR = ('/* %s */body{background:%s;color:%s}'
       '.op-book,.btn-book,.btn-primary,.featured-btn,.deal-book-btn,.map-popup-btn,.cmp-book-btn,.cmp-book,.fav-op-book,.nav-cta,.mob-cta-bar a,.mobile-book-bar a,.sticky-cta .btn,.fh-open,#loadMoreBtn button,.es-btn:not(.es-sec),.pp-book,.lp-book,.card .book,.bc-book'
       '{background:%s!important;background-image:none!important;color:#fff!important;border-color:%s!important}'
       '.op-book:hover,.btn-book:hover,.btn-primary:hover,.featured-btn:hover,.deal-book-btn:hover,.nav-cta:hover{background:%s!important}'
       '.op-card,.deal-card,.loc-card,.faq-item,.rv-card,.featured-banner,.card,.rel-card,.book-card{box-shadow:0 18px 40px -22px rgba(7,28,44,.35)}'
       '.cat-tab.active,.zone-tab.active,.cat-chip.active,.mp-cat-chip.active,.map-chip.active,.cat-nav-pill.active,.pg.cur{background:%s!important;color:#fff!important;border-color:%s!important}'
       '.cat-tab.active *,.zone-tab.active *{color:#fff!important}'
       '.cat-tab,.cat-tab .cat-label,.zone-tab{color:%s}.zone-tab{border-color:rgba(11,27,43,.18);background:#fff}'
       '.map-toggle-btn,.map-toggle-btn .btn-text{background:%s!important;color:#fff!important}'
       '.teal,.logo span,.nav-logo span,.hl{color:%s}h1,h2,h3,h4{letter-spacing:-.01em}'
       '.fh-modal-close,.fh-modal-title{color:#fff!important}.fh-modal-foot{background:%s!important;color:%s!important}.fh-modal-foot a{color:%s!important}#fhUnavailable,#fhUnavailable h3,#fhUnavailable p{color:%s!important}'
       '.nearme-btn,.near-btn,.near-me-btn{background:%s!important;background-image:none!important;color:#fff!important;box-shadow:0 3px 14px rgba(10,107,116,.3)!important}'
       '.lg-x{font:inherit;color:inherit}@media(max-width:560px){.lg-x{display:none}}'
       'img{background-color:transparent}') % (MARK, SAND, INK, CORAL, CORAL, CORALD, SEA, SEA, INK, SEA, SEA, SAND, INK, SEA, INK, SEA)

# Solo portada (EN/ES): barra de navegación en el flujo (ya no tapa la franja de confianza), idioma dentro de la barra,
# hamburguesa visible entre 901 y 1100 px, y corazón / comparar abajo para no tapar las etiquetas de la foto.
HOME = ('/* lt-home */.hero-cta{display:inline-flex;align-items:center;gap:8px;background:#D63A16;color:#fff!important;font-family:\'Bricolage Grotesque\',\'Figtree\',sans-serif;font-weight:800;font-size:1rem;padding:14px 30px;border-radius:50px;margin:0 0 26px;text-decoration:none;box-shadow:0 10px 24px -10px rgba(214,58,22,.6)}.hero-cta:hover{background:#B8300F}.hero-bw-btn{background:#D63A16!important;background-image:none!important;color:#fff!important}.hero-bw-btn:hover{background:#B8300F!important}body .map-toggle-btn{background:#fff!important;color:#0B1B2B!important;border:1.5px solid rgba(10,107,116,.55)!important}body .map-toggle-btn .btn-text{background:transparent!important;color:#0B1B2B!important}body .map-toggle-btn.map-active{background:#0A6B74!important;border-color:#0A6B74!important}body .map-toggle-btn.map-active .btn-text{color:#fff!important}@media(max-width:768px){.hero p{margin-bottom:18px}}.section-tag{color:#07545B}.hp-fact-value strong,.hp-authority h2{background-image:linear-gradient(135deg,#0A6B74,#07545B)!important}.nav{position:sticky;display:flex;align-items:center;justify-content:center;gap:12px}'
        '.nav-inner{flex:1 1 auto;min-width:0}.nav .lang-switch{flex:0 0 auto;margin-left:0}.hero{padding-top:36px}'
        '@media(max-width:1100px){.hamburger{display:block!important}.trust-bar{display:none}}'
        '@media(max-width:768px){.hero{padding-top:20px}}'
        '@media(max-width:600px){.nav{padding:0 12px;gap:8px}.nav .logo{font-size:.86rem;min-width:0;flex:1 1 auto;overflow:hidden}'
        '.nav .logo>div:last-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.nav .logo-icon{flex:0 0 auto}'
        '.nav .lang-switch{font-size:.68rem}.nav .lang-switch a,.nav .lang-switch span{padding:3px 6px}}'
        '.nearme-btn{align-self:flex-start}.op-card-img .fav-toggle{top:auto;bottom:9px}.op-card-img .compare-toggle{top:auto;bottom:9px;right:auto;left:49px}')


FICHA = '/* lt-ficha */@media(max-width:480px){nav .nav-logo{font-size:.95rem;white-space:nowrap;min-width:0;overflow:hidden;text-overflow:ellipsis}nav .nav-links{gap:12px;font-size:.8rem;white-space:nowrap;flex:0 0 auto}nav .nav-links a:first-child{display:none}}'   # cabecera de las fichas en una sola línea en móvil
LANDING = '/* lt-landing */.card .tag{background:rgba(255,255,255,.94)!important;color:#0B1B2B!important;box-shadow:0 2px 8px rgba(7,28,44,.18)}.price-pill{background:#fff!important;border-color:rgba(11,27,43,.18)!important;color:#0B1B2B!important}'


LOCAL_FONTS = '<link rel="preload" as="font" type="font/woff2" href="/fonts/figtree-latin-wght-normal.woff2" crossorigin><link rel="preload" as="font" type="font/woff2" href="/fonts/bricolage-grotesque-latin-wght-normal.woff2" crossorigin><style id="local-fonts" data-all="1">@font-face{font-family:\'Figtree\';font-style:normal;font-display:optional;font-weight:300 900;src:url(/fonts/figtree-latin-wght-normal.woff2) format(\'woff2\');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}@font-face{font-family:\'Figtree\';font-style:normal;font-display:optional;font-weight:300 900;src:url(/fonts/figtree-latin-ext-wght-normal.woff2) format(\'woff2\');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}@font-face{font-family:\'Bricolage Grotesque\';font-style:normal;font-display:optional;font-weight:200 800;src:url(/fonts/bricolage-grotesque-latin-wght-normal.woff2) format(\'woff2\');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}@font-face{font-family:\'Bricolage Grotesque\';font-style:normal;font-display:optional;font-weight:200 800;src:url(/fonts/bricolage-grotesque-latin-ext-wght-normal.woff2) format(\'woff2\');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}html body{font-family:\'Figtree\',-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif}html body h1,html body h2,html body h3,html body .nav-logo,html body .logo{font-family:\'Bricolage Grotesque\',\'Figtree\',-apple-system,BlinkMacSystemFont,\'Segoe UI\',sans-serif}</style>'   # tipografías propias en todas las páginas


def _ovr(t):
    return OVR + (HOME if ('class="trust-bar"' in t and 'id="navbar"' in t) else '') + (FICHA if ('class="nav-logo"' in t and re.search(r'/operator(\.v\d+)?\.css', t)) else '') + (LANDING if '.card .tag{' in t else '')


def _fonts(t):
    t = re.sub(r'family=Montserrat:wght@[0-9;]+(&family=Open\+Sans:wght@[0-9;]+)?', 'family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=Figtree:wght@400;500;600;700', t)
    t = re.sub(r'family=Inter:wght@[0-9;]+', 'family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=Figtree:wght@400;500;600;700', t)
    t = t.replace("'Montserrat'", "'Bricolage Grotesque','Figtree'").replace('"Montserrat"', "'Bricolage Grotesque','Figtree'").replace("'Open Sans'", "'Figtree'")
    return t.replace('Canvas/World_Dark_Gray_Base', 'Canvas/World_Light_Gray_Base')


def light_origin(t):
    """True si la página original ya tenía el fondo del body claro (plantilla '-fl'): no hay que invertir colores."""
    css = '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', t, re.S | re.I)); V = {}
    for rm in re.finditer(r':root\s*\{([^}]*)\}', css):
        for vm in re.finditer(r'(--[\w-]+)\s*:\s*([^;}]+)', rm.group(1)): V[vm.group(1)] = vm.group(2).strip()
    bg = None
    for m in re.finditer(r'(?:^|[},\s])(?:html\s*,\s*)?body\s*\{([^}]*)\}', css):
        b = bg_eval(m.group(1), V)
        if isinstance(b, tuple): bg = b
    return bg is not None and wl(bg) >= .2


def convert(t, kind='html', V0=None):
    if MARK in t: return t
    if MARK1 in t:                                      # ya convertida con la v1: solo reparar y actualizar la hoja de overrides
        t = repair(t, kind, V0)
        if kind == 'html': t = re.sub(r'<style id="light-theme-overrides">.*?</style>', lambda m: ('' if 'id="local-fonts"' in t else LOCAL_FONTS) + '<style id="light-theme-overrides">' + _ovr(t) + '</style>', t, count=1, flags=re.S)
        elif kind == 'css': t = re.sub(r'\n/\* light-theme-v1 \*/body\{[^\n]*\n?\s*$', lambda m: '\n' + OVR + '\n', t, count=1)
        return t.replace(MARK1, MARK)
    if kind == 'html' and light_origin(t):              # plantilla que ya era clara: solo tipografías, tinta en vez de negro y botones coral
        t = _fonts(t).replace('#0a0a0a', INK).replace('#0A0A0A', INK)
        t = repair(t, kind, V0, inline_only=True)       # solo estilos en línea (enlaces celestes sobre blanco, etc.)
        return t.replace('</head>', ('' if 'id="local-fonts"' in t else LOCAL_FONTS) + '<style id="light-theme-overrides">' + _ovr(t) + '</style></head>', 1) if '</head>' in t else t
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
    # texto oscuro del tema antiguo -> tinta (repair() lo pasa a blanco si su bloque tiene fondo de color oscuro)
    t = re.sub(r'((?<![-\w])color\s*:\s*)(?:#040d1a|#081525|#0a1e36|#0a1726|var\(--dark\)|var\(--bg\))', lambda m: m.group(1) + INK, t, flags=re.I)

    # 3) fondos y acentos
    for a, b in HEXMAP:
        t = re.sub(re.escape(a) + r'\b', b, t, flags=re.I)
    t = re.sub(r'rgba\(\s*(?:0,\s*210,\s*255|0,\s*212,\s*200|0,\s*238,\s*221|0,\s*240,\s*255|94,\s*158,\s*255)\s*,', 'rgba(10,107,116,', t)
    t = re.sub(r'rgba\(\s*(?:4,\s*13,\s*26|8,\s*21,\s*37|10,\s*20,\s*40|10,\s*30,\s*54|6,\s*15,\s*30)\s*,', 'rgba(255,255,255,', t)
    t = re.sub(r'rgba\(\s*255,\s*255,\s*255\s*,\s*(0?\.[012]\d*)\)', r'rgba(11,27,43,\1)', t)
    t = re.sub(r'(box-shadow\s*:[^;}"\']*?)rgba\(0,\s*0,\s*0,\s*0?\.?\d+\)', r'\1rgba(7,28,44,.16)', t)

    # 4) tipografías y mapa
    t = _fonts(t)

    # 5) pasada de seguridad
    t = repair(t, kind, V0)

    if kind == 'html':
        t = re.sub(r'(<meta name="theme-color" content=")[^"]*', r'\1' + SAND, t)
        t = re.sub(r'(<meta name="color-scheme" content=")[^"]*', r'\1light', t)
        if '</head>' in t: t = t.replace('</head>', ('' if 'id="local-fonts"' in t else LOCAL_FONTS) + '<style id="light-theme-overrides">' + _ovr(t) + '</style></head>', 1)
    elif kind == 'css':
        t = t + '\n' + OVR + '\n'
    else:
        t = '/* %s */' % MARK + t
    return t


SKIP = re.compile(r'^(partners\.html|miami-bloom-bar-flowers\.html|xtreme-car-rental-punta-cana(-en)?\.html|home-preview\.html|serralles305-site/|node_modules/|archive/)')


def root_vars(path):
    """Variables :root de la hoja compartida de las fichas (para resolver var() en páginas sin :root propio)."""
    V = {}
    if os.path.exists(path):
        for rm in re.finditer(r':root\s*\{([^}]*)\}', io.open(path, encoding='utf-8').read()):
            for vm in re.finditer(r'(--[\w-]+)\s*:\s*([^;}]+)', rm.group(1)): V[vm.group(1)] = vm.group(2).strip()
    return V


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    shared = sorted(glob.glob('operator.v*.css'))
    V0 = root_vars(shared[-1]) if shared else {}
    if sys.argv[1] == 'file':
        for f in sys.argv[2:]:
            t = io.open(f, encoding='utf-8').read(); io.open(f, 'w', encoding='utf-8').write(convert(t, 'css' if f.endswith('.css') else 'js' if f.endswith('.js') else 'html', V0)); print('ok', f)
    elif sys.argv[1] == 'all':
        n = 0
        for f in glob.glob('**/*.html', recursive=True):
            if SKIP.match(f): continue
            t = io.open(f, encoding='utf-8', errors='replace').read()
            if MARK in t: continue
            if MARK1 not in t and not re.search(r'#040d1a|#081525|#060f1e|operator(\.v\d+)?\.css', t, re.I): continue
            t2 = convert(t, 'html', V0)
            if t2 != t: io.open(f, 'w', encoding='utf-8').write(t2); n += 1
        print('páginas convertidas/reparadas', n)
