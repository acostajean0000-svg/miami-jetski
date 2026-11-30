#!/usr/bin/env node
/* Auditor de contraste sin navegador (jsdom + css-tree): calcula color de texto y fondo efectivo con una
   cascada simplificada (especificidad, !important, orden, @media por ancho, var(), herencia de color) y lista
   los textos con contraste < umbral. No cubre :hover, ::before/::after ni texto sobre <img>.
   Uso: node tools-data/contrast_audit.js <carpeta-raiz> <pagina.html> [ancho=1280] [--run] [--min=3] [--all]
        --run  ejecuta los scripts de la página (tarjetas dinámicas); --all incluye elementos ocultos (display:none)
   Requiere: npm i jsdom css-tree */
const fs = require('fs'), path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const csstree = require('css-tree');
process.on('uncaughtException', () => {}); process.on('unhandledRejection', () => {});
const args = process.argv.slice(2), flags = args.filter(a => a.startsWith('--')), pos = args.filter(a => !a.startsWith('--'));
const ROOT = path.resolve(pos[0]) + '/', FILE = pos[1], W = +(pos[2] || 1280);
const RUN = flags.includes('--run'), ALL = flags.includes('--all');
const MIN = +((flags.find(f => f.startsWith('--min=')) || '--min=3').split('=')[1]);

const NAMED = { white: [255, 255, 255, 1], black: [0, 0, 0, 1], transparent: [0, 0, 0, 0], red: [255, 0, 0, 1], gold: [255, 215, 0, 1], orange: [255, 165, 0, 1],
  gray: [128, 128, 128, 1], grey: [128, 128, 128, 1], silver: [192, 192, 192, 1], navy: [0, 0, 128, 1], teal: [0, 128, 128, 1], yellow: [255, 255, 0, 1], green: [0, 128, 0, 1], blue: [0, 0, 255, 1] };
function parseColor(s) {
  if (!s) return null; s = s.trim().toLowerCase();
  let m;
  if ((m = s.match(/^#([0-9a-f]{3,8})$/))) { let h = m[1]; if (h.length <= 4) h = h.split('').map(c => c + c).join(''); return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16), h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1]; }
  if ((m = s.match(/^rgba?\(([^)]+)\)$/))) { const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(x => x.endsWith('%') ? parseFloat(x) * 2.55 : parseFloat(x)); if (p.length < 3 || p.some(isNaN)) return null; let a = p.length > 3 ? p[3] : 1; if (/%\s*\)?$/.test(m[1].trim()) && p.length > 3) a = parseFloat(m[1].split(/[\s,\/]+/).filter(Boolean)[3]) / 100; return [p[0], p[1], p[2], a]; }
  if (NAMED[s]) return NAMED[s].slice();
  return null;
}
const COLOR_RE = /#[0-9a-fA-F]{3,8}\b|rgba?\([^()]*\)|\b(?:white|black|transparent|red|gold|orange|gray|grey|silver|navy|teal|yellow|green|blue)\b/g;
const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
const over = (t, b) => { const a = t[3]; return [t[0] * a + b[0] * (1 - a), t[1] * a + b[1] * (1 - a), t[2] * a + b[2] * (1 - a), 1]; };
const ratio = (a, b) => { const A = lum(a), B = lum(b); return (Math.max(A, B) + .05) / (Math.min(A, B) + .05); };

let html = fs.readFileSync(ROOT + FILE, 'utf8');
const sheets = [];
html.replace(/<link[^>]+rel=["']?stylesheet["']?[^>]*>/gi, tag => { const h = (tag.match(/href=["']?([^"'\s>]+)/) || [])[1]; if (h && h.startsWith('/')) { const p = ROOT + h.slice(1).split('?')[0]; if (fs.existsSync(p)) sheets.push(fs.readFileSync(p, 'utf8')); } return tag; });
let dom;
if (RUN) {
  html = html.replace(/<script([^>]*?)\ssrc="(\/[^"]+\.js)"([^>]*)><\/script>/g, (m, a, s) => { const p = ROOT + s.slice(1); return fs.existsSync(p) ? '<script>' + fs.readFileSync(p, 'utf8').replace(/<\/script>/gi, '<\\/script>') + '</script>' : m; });
  const STUB = "<script>window.gtag=function(){};window.trackBookNow=function(){};window.__fits=[];(function(){ function chain(){var o=new Proxy(function(){},{get:function(t,p){ if(p==='then')return undefined; if(p===Symbol.toPrimitive||p==='toString')return function(){return 's'}; if(p==='getBounds')return function(){return {pad:function(){return this},isValid:function(){return true},contains:function(){return true},extend:function(){return this}}}; if(p==='getLatLng')return function(){return{lat:0,lng:0}}; if(p==='getCenter')return function(){return{lat:0,lng:0}}; if(p==='getZoom')return function(){return 11}; return function(){return o}; }, apply:function(){return o}, construct:function(){return o}}); return o;} function mkMap(){var h={};var m=new Proxy({},{get:function(t,p){   if(p==='on')return function(ev,fn){(ev||'').split(' ').forEach(function(e){(h[e]=h[e]||[]).push(fn)});return m;};   if(p==='__fire')return function(e){(h[e]||[]).forEach(function(fn){fn({})})};   if(p==='setView'||p==='fitBounds'||p==='flyTo'||p==='flyToBounds')return function(){window.__fits.push(p);return m;};   if(p==='getBounds')return function(){return {pad:function(){return this},isValid:function(){return true},contains:function(){return true},extend:function(){return this}}};   if(p==='getCenter')return function(){return{lat:0,lng:0}}; if(p==='getZoom')return function(){return 11};   if(p==='then')return undefined;   return function(){return m;};}});   window.__maps=(window.__maps||[]).concat([m]); return m;} var L=chain(); window.L=new Proxy(L,{get:function(t,p){ if(p==='map')return function(){return mkMap()}; if(p==='then')return undefined; return chain(); }});})();</script>";
  html = html.replace(/<head[^>]*>/i, m => m + STUB);
  dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: new VirtualConsole(), url: 'https://miamijetskiboatrentals.com/' + FILE.replace(/index\.html$/, '').replace(/\.html$/, ''),
    beforeParse(w) { w.dataLayer = []; w.innerWidth = W; w.requestIdleCallback = cb => setTimeout(cb, 1); w.matchMedia = q => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} }); class IO { observe() {} unobserve() {} disconnect() {} } w.IntersectionObserver = IO; w.ResizeObserver = IO; w.scrollTo = () => {};
      w.fetch = u => { const p = String(u).replace(/^https?:\/\/[^/]+/, '').replace(/^\.?\//, '').split('?')[0]; const fp = ROOT + p; return fs.existsSync(fp) ? Promise.resolve({ ok: true, json: () => Promise.resolve(JSON.parse(fs.readFileSync(fp, 'utf8'))), text: () => Promise.resolve(fs.readFileSync(fp, 'utf8')) }) : Promise.resolve({ ok: false, status: 404, json: () => Promise.resolve([]), text: () => Promise.resolve('') }); }; } });
  dom.window.document.dispatchEvent(new dom.window.Event('DOMContentLoaded', { bubbles: true }));
} else dom = new JSDOM(html);

function audit() {
  const d = dom.window.document;
  d.querySelectorAll('style').forEach(s => sheets.push(s.textContent));
  // ---- reglas
  const rules = []; let order = 0; const vars = {};
  const mediaOK = q => { q = q.toLowerCase(); if (/print|prefers-color-scheme:\s*dark|prefers-reduced-motion|prefers-contrast|hover:\s*none|pointer:\s*coarse/.test(q)) return false; let ok = true; q.replace(/\((min|max)-width:\s*([\d.]+)(px|em|rem)?\)/g, (m, k, v, u) => { v = parseFloat(v) * (u && u !== 'px' ? 16 : 1); if (k === 'min' && W < v) ok = false; if (k === 'max' && W > v) ok = false; }); return ok; };
  const WANT = /^(color|background|background-color|background-image|display|visibility|opacity|-webkit-text-fill-color|-webkit-background-clip|background-clip)$/;
  function addRule(node) {
    const decls = [];
    node.block.children.forEach(dn => { if (dn.type !== 'Declaration') return; const p = dn.property.toLowerCase(); const v = csstree.generate(dn.value).trim(); if (p.startsWith('--')) decls.push([dn.property, v, dn.important]); else if (WANT.test(p)) decls.push([p, v, !!dn.important]); });
    if (!decls.length) return;
    node.prelude.children.forEach(sel => {
      let a = 0, b = 0, c = 0, skip = false, key = '*';
      csstree.walk(sel, n => { if (n.type === 'IdSelector') a++; else if (n.type === 'ClassSelector' || n.type === 'AttributeSelector') b++; else if (n.type === 'PseudoClassSelector') { if (/^(hover|focus|active|visited|focus-within|focus-visible|checked|disabled|target|placeholder-shown|invalid|valid)$/.test(n.name)) skip = true; if (!/^(not|is|where)$/.test(n.name)) b++; } else if (n.type === 'PseudoElementSelector') skip = true; else if (n.type === 'TypeSelector' && n.name !== '*') c++; });
      if (skip) return;
      const s = csstree.generate(sel);
      // clave del último compuesto
      const parts = []; let cur = []; sel.children.forEach(n => { if (n.type === 'Combinator') { parts.push(cur); cur = []; } else cur.push(n); }); parts.push(cur);
      const last = parts[parts.length - 1]; const cl = last.find(n => n.type === 'ClassSelector'), id = last.find(n => n.type === 'IdSelector'), tg = last.find(n => n.type === 'TypeSelector');
      key = id ? '#' + id.name : cl ? '.' + cl.name : tg && tg.name !== '*' ? tg.name.toLowerCase() : '*';
      const isRoot = /^(:root|html|body)$/.test(s);
      decls.forEach(([p, v, imp]) => { if (p.startsWith('--')) { if (isRoot) vars[p] = v; } });
      rules.push({ s, spec: a * 10000 + b * 100 + c, order: order++, decls: decls.filter(x => !x[0].startsWith('--')), key });
    });
  }
  function walkList(list) { list.forEach(node => { if (node.type === 'Rule') addRule(node); else if (node.type === 'Atrule' && node.block) { const n = node.name.toLowerCase(); if (n === 'media') { if (mediaOK(node.prelude ? csstree.generate(node.prelude) : '')) walkList(node.block.children); } else if (n === 'supports' || n === 'layer') walkList(node.block.children); } }); }
  sheets.forEach(css => { try { walkList(csstree.parse(css, { parseValue: true, parseCustomProperty: false, onParseError() {} }).children); } catch (e) {} });
  const index = {}; rules.forEach(r => (index[r.key] = index[r.key] || []).push(r));
  const resolve = (v, depth = 0) => { if (!v || depth > 8 || !v.includes('var(')) return v; return resolve(v.replace(/var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\)[^()]*)*))?\)/g, (m, n, fb) => vars[n] != null ? vars[n] : (fb != null ? fb : 'initial')), depth + 1); };
  // ---- estilo por elemento
  const cache = new Map();
  function style(el) {
    if (cache.has(el)) return cache.get(el);
    const cand = [...(index['*'] || []), ...(index[el.tagName.toLowerCase()] || [])];
    if (el.id) cand.push(...(index['#' + el.id] || []));
    el.classList.forEach(c => { if (index['.' + c]) cand.push(...index['.' + c]); });
    const win = {};
    const put = (p, v, w) => { if (!win[p] || w >= win[p].w) win[p] = { v, w }; };
    cand.forEach(r => { let ok = false; try { ok = el.matches(r.s); } catch (e) {} if (!ok) return; r.decls.forEach(([p, v, imp]) => put(p, v, (imp ? 1e12 : 0) + r.spec * 1e5 + r.order)); });
    const inl = el.getAttribute('style');
    if (inl) inl.split(';').forEach(dc => { const i = dc.indexOf(':'); if (i < 0) return; const p = dc.slice(0, i).trim().toLowerCase(); let v = dc.slice(i + 1).trim(); const imp = /!important/.test(v); v = v.replace(/\s*!important/, ''); if (WANT.test(p)) put(p, v, (imp ? 2e12 : 5e11)); });
    const o = {}; for (const p in win) o[p] = { v: resolve(win[p].v), w: win[p].w };
    cache.set(el, o); return o;
  }
  function bgLayer(el) { // {c:[r,g,b,a]|null, img:bool}
    const st = style(el); let color = null, img = false, grad = null, wc = -1, wi = -1;
    const fromImage = v => { let im = /url\(/.test(v), g = null; if (/gradient\(/.test(v)) { const cs = (v.match(COLOR_RE) || []).map(parseColor).filter(Boolean); if (cs.length) { const a = cs.reduce((s, c) => s + c[3], 0) / cs.length; const wsum = cs.reduce((s, c) => s + c[3], 0) || 1; g = [0, 1, 2].map(i => cs.reduce((s, c) => s + c[i] * c[3], 0) / wsum).concat([a]); } } return { im, g }; };
    if (st.background) { const v = st.background.v; const f = fromImage(v); img = f.im; grad = f.g; wi = st.background.w; const flat = v.replace(/(?:repeating-)?(?:linear|radial|conic)-gradient\((?:[^()]|\([^()]*\))*\)/g, '').replace(/url\([^)]*\)/g, ''); const m = flat.match(COLOR_RE); color = m ? parseColor(m[m.length - 1]) : [0, 0, 0, 0]; wc = st.background.w; }
    if (st['background-color'] && st['background-color'].w > wc) { color = parseColor(st['background-color'].v) || color; }
    if (st['background-image'] && st['background-image'].w > wi) { const f = fromImage(st['background-image'].v); img = f.im; grad = f.g; }
    const clip = (st['-webkit-background-clip'] || st['background-clip'] || {}).v;
    if (clip === 'text') return { c: null, img: false, textGrad: grad };
    let c = color && color[3] > 0 ? color : null;
    if (grad && grad[3] > 0.02) c = c ? over(grad, c).slice(0, 3).concat([Math.max(c[3], grad[3])]) : grad;
    return { c, img };
  }
  function effBg(el) { const layers = []; let e = el, img = false; while (e && e.nodeType === 1) { const b = bgLayer(e); if (b.c) { layers.push(b.c); if (b.c[3] >= .98) break; } if (b.img) { img = true; break; } e = e.parentElement; } let base = [255, 255, 255, 1]; for (let i = layers.length - 1; i >= 0; i--) base = over(layers[i], base); const top = layers.length ? layers.reduce((a, c) => 1 - (1 - a) * (1 - c[3]), 0) : 0; return { c: base, img, cover: top }; }
  function textColor(el) { let e = el; const own = style(el); const tf = own['-webkit-text-fill-color']; const clipT = ((own['-webkit-background-clip'] || own['background-clip'] || {}).v) === 'text'; if ((tf && tf.v === 'transparent') || (clipT && own.color && own.color.v === 'transparent')) { const b = bgLayer(el); return b.textGrad ? b.textGrad.slice(0, 3).concat([1]) : null; } if (tf) { const c = parseColor(tf.v); if (c) return c; } while (e && e.nodeType === 1) { const st = style(e); if (st.color) { const v = st.color.v.toLowerCase(); if (!/^(inherit|currentcolor|unset|initial)$/.test(v)) { const c = parseColor(v); if (c) return c; } } e = e.parentElement; } return [0, 0, 0, 1]; }
  function hidden(el) { let e = el; while (e && e.nodeType === 1) { const st = style(e); if (st.display && st.display.v === 'none') return true; if (st.visibility && st.visibility.v === 'hidden') return true; if (e.hasAttribute('hidden')) return true; e = e.parentElement; } return false; }
  const out = {}; const tw = d.createTreeWalker(d.body, 4); let n; let checked = 0;
  while ((n = tw.nextNode())) {
    const t = n.nodeValue.replace(/\s+/g, ' ').trim(); if (t.length < 2) continue; const el = n.parentElement; if (!el || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|OPTION|TITLE)$/.test(el.tagName) || el.closest('svg')) continue;
    if (!/[\p{L}\p{N}]/u.test(t)) continue; // solo emojis/símbolos
    const hid = hidden(el); if (hid && !ALL) continue;
    const fg = textColor(el); if (!fg) continue; const bg = effBg(el); if (bg.img && bg.cover < .75) continue;
    const f = over(fg, bg.c), cr = ratio(f, bg.c); checked++;
    if (cr < MIN) { const cls = el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : ''; const pe = el.parentElement, pc = pe && typeof pe.className === 'string' && pe.className ? pe.className.trim().split(/\s+/)[0] : (pe ? pe.tagName.toLowerCase() : '');
      const k = (hid ? 'H ' : '') + pc + '>' + el.tagName.toLowerCase() + cls + ' | rgb(' + f.slice(0, 3).map(x => x | 0) + ') on rgb(' + bg.c.slice(0, 3).map(x => x | 0) + ')'; (out[k] = out[k] || { n: 0, t: t.slice(0, 26), cr: cr.toFixed(2) }).n++; }
  }
  const rows = Object.entries(out).sort((a, b) => a[1].cr - b[1].cr);
  if (process.env.COUNT) console.log('  elementos', process.env.COUNT, d.querySelectorAll(process.env.COUNT).length);
  console.log(`${FILE} @${W}px · textos revisados ${checked} · con contraste < ${MIN}: ${rows.reduce((s, r) => s + r[1].n, 0)} (${rows.length} tipos)`);
  rows.forEach(([k, v]) => console.log(`  ${v.n}x ${k} cr${v.cr} "${v.t}"`));
  process.exit(0);
}
if (RUN) setTimeout(audit, 7000); else audit();
