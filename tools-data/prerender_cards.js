#!/usr/bin/env node
/* Pre-pinta las primeras tarjetas dentro del HTML (home, páginas de zona y landings) para que los operadores
   se vean con el propio HTML, sin esperar al JSON ni al JavaScript. El JS de la página las sustituye al cargar.
   Uso: node tools-data/prerender_cards.js <carpeta-raiz> <pagina.html> [n=12]
        node tools-data/prerender_cards.js <carpeta-raiz> --list lista.txt [n=12]   (una página por línea)
   Idempotente (bloque <!--pre--> … <!--/pre-->). Repetir después de cambiar datos o regenerar páginas.
   Requiere: npm i jsdom */
const fs = require('fs'), path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
process.on('uncaughtException', () => {}); process.on('unhandledRejection', () => {});
const a = process.argv.slice(2), ROOT = path.resolve(a[0]) + '/';
const files = a[1] === '--list' ? fs.readFileSync(a[2], 'utf8').split('\n').map(s => s.trim()).filter(Boolean) : [a[1]];
const N = +(a[1] === '--list' ? a[3] : a[2]) || 12;
const STUB = "<script>window.gtag=function(){};window.trackBookNow=function(){};window.__fits=[];(function(){ function chain(){var o=new Proxy(function(){},{get:function(t,p){ if(p==='then')return undefined; if(p===Symbol.toPrimitive||p==='toString')return function(){return 's'}; if(p==='getBounds')return function(){return {pad:function(){return this},isValid:function(){return true},contains:function(){return true},extend:function(){return this}}}; if(p==='getLatLng')return function(){return{lat:0,lng:0}}; if(p==='getCenter')return function(){return{lat:0,lng:0}}; if(p==='getZoom')return function(){return 11}; return function(){return o}; }, apply:function(){return o}, construct:function(){return o}}); return o;} function mkMap(){var h={};var m=new Proxy({},{get:function(t,p){   if(p==='on')return function(ev,fn){(ev||'').split(' ').forEach(function(e){(h[e]=h[e]||[]).push(fn)});return m;};   if(p==='setView'||p==='fitBounds'||p==='flyTo'||p==='flyToBounds')return function(){return m;};   if(p==='getBounds')return function(){return {pad:function(){return this},isValid:function(){return true},contains:function(){return true},extend:function(){return this}}};   if(p==='getCenter')return function(){return{lat:0,lng:0}}; if(p==='getZoom')return function(){return 11};   if(p==='then')return undefined;   return function(){return m;};}});   return m;} var L=chain(); window.L=new Proxy(L,{get:function(t,p){ if(p==='map')return function(){return mkMap()}; if(p==='then')return undefined; return chain(); }});})();</script>";
// contenedor de tarjetas por plantilla: [regex de la etiqueta de apertura, selector de tarjeta]
const BOX = [[/<div class="cards-grid" id="cardsGrid">/, '.op-card'], [/<div class="grid" id="grid">/, '.card'], [/<div class="grid" id="cards">/, '.card']];
const GUARD = ids => '<script>(function(){var g=document.currentScript.parentNode;if(/[?&](cat|zone|q|sort|search|area|near|page)=/.test(location.search)){g.innerHTML=""}else{g.setAttribute("data-pre","' + ids.join(',') + '")}})()</script>';

function one(file) {
  return new Promise(done => {
    const src = fs.readFileSync(ROOT + file, 'utf8');
    const box = BOX.find(b => b[0].test(src));
    if (!box) return done([file, 'sin contenedor']);
    const open = src.match(box[0]), start = open.index + open[0].length;
    const rest = src.slice(start);
    const m = rest.match(/^(?:\s*<!--pre-->[\s\S]*?<!--\/pre-->|(?:\s*<div class="sk"><\/div>)*)\s*(?=<\/div>)/);
    if (!m) return done([file, 'contenido inesperado en el contenedor']);
    // la página se ejecuta SIN el bloque anterior, para capturar lo que pinta el JS
    let html = (src.slice(0, start) + rest.slice(m[0].length)).replace(/<script([^>]*?)\ssrc="(\/[^"]+\.js)"([^>]*)><\/script>/g, (mm, x, s) => { const p = ROOT + s.slice(1); return fs.existsSync(p) ? '<script>' + fs.readFileSync(p, 'utf8').replace(/<\/script>/gi, '<\\/script>') + '</script>' : mm; });
    const slug = (/_OP_SLUG_MAP/.test(src) && fs.existsSync(ROOT + 'slug-map.js')) ? '<script>' + fs.readFileSync(ROOT + 'slug-map.js', 'utf8') + '</script>' : '';   // para que las tarjetas lleven "View details"
    html = html.replace(/<head[^>]*>/i, x => x + STUB + slug);
    let dom;
    try {
      dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: new VirtualConsole(), url: 'https://miamijetskiboatrentals.com/' + file.replace(/index\.html$/, '').replace(/\.html$/, ''),
        beforeParse(w) { w.dataLayer = []; w.innerWidth = 390; w.requestIdleCallback = cb => setTimeout(cb, 1); w.matchMedia = q => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} }); class IO { observe() {} unobserve() {} disconnect() {} } w.IntersectionObserver = IO; w.ResizeObserver = IO; w.scrollTo = () => {};
          w.fetch = u => { const p = String(u).replace(/^https?:\/\/[^/]+/, '').replace(/^\.?\//, '').split('?')[0]; if (/operators(-slim)?\.json$/.test(p)) return new Promise(() => {}); const fp = ROOT + p; return fs.existsSync(fp) ? Promise.resolve({ ok: true, json: () => Promise.resolve(JSON.parse(fs.readFileSync(fp, 'utf8'))), text: () => Promise.resolve(fs.readFileSync(fp, 'utf8')) }) : Promise.resolve({ ok: false, status: 404, json: () => Promise.resolve([]), text: () => Promise.resolve('') }); }; } });
    } catch (e) { return done([file, 'jsdom: ' + e.message.slice(0, 60)]); }
    const d = dom.window.document; const id = open[0].match(/id="([^"]+)"/)[1]; const t0 = Date.now();
    (function poll() {
      const cards = [...d.querySelectorAll('#' + id + ' > ' + box[1])];
      if (cards.length || Date.now() - t0 > 12000) {
        let res;
        if (!cards.length) res = [file, 'sin tarjetas'];
        else {
          const take = cards.slice(0, N);
          const ids = take.map(c => (c.id || '').replace(/^card-/, '')).filter(Boolean);
          const block = '<!--pre-->' + take.map(c => c.outerHTML).join('') + GUARD(ids) + '<!--/pre-->';
          if (/<\/script/i.test(take.map(c => c.outerHTML).join(''))) res = [file, 'tarjeta con script'];
          else { fs.writeFileSync(ROOT + file, src.slice(0, start) + block + rest.slice(m[0].length)); res = [file, 'ok ' + take.length]; }
        }
        try { dom.window.close(); } catch (e) {}
        return done(res);
      }
      setTimeout(poll, 60);
    })();
  });
}
(async () => { const st = {}; for (const f of files) { const r = await one(f); const k = r[1].replace(/\d+$/, '').trim(); st[k] = (st[k] || 0) + 1; if (!/^ok/.test(r[1]) || files.length < 5) console.log(r.join(' → ')); } console.log(JSON.stringify(st)); process.exit(0); })();
