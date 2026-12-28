# Guía de mantenimiento — miamijetskiboatrentals.com

*Última actualización: 26 julio 2026. Documento generado tras la gran sesión de expansión y auditoría.*

## Arquitectura

Sitio estático (~12.000 HTML) en **Vercel**, con `cleanUrls: true` y `trailingSlash: false`.

**Datos maestros (fuente de verdad):**
| Archivo | Contenido |
|---|---|
| `operators.json` | 11.076 operadores, todos los campos (7.7 MB) |
| `operators-slim.json` | Igual sin `desc` — lo cargan las páginas (3.2 MB) |
| `operators-top.json` | Top ~1.100 (3 por zona×categoría) — **fase 1 del home** (326 KB). REGENERAR si cambian operadores |
| `slug-map.js` | `window._OP_SLUG_MAP = {id: slug}` — 11.076 entradas |
| `data/{zona}.json` | Operadores de una zona (para páginas -activities) |
| `data/{zona}-{cat}.json` | Operadores de zona+categoría (para landings) |
| `data/cat/{cat}.json` | **Se olvida siempre.** 7 archivos por categoría global que usan 5 landings ES (snorkel-tours, yacht-charters, sunset-cruises, everglades-airboat-tours, miami-exotic-cars). Están fuera del patrón `data/*.json`, así que los scripts de propagación no los tocan |

**Regla de oro:** los data files y las páginas son DERIVADOS de operators.json.
Si cambias un operador (precio, rating, categoría), hay que propagar a: operators-slim,
operators-top, data/*, y los valores horneados en HTML (conteos, ratings, ItemList).

## Tipos de página

| Tipo | Ejemplo | Cuántas |
|---|---|---|
| Home | `index.html`, `es/index.html` | 2 |
| Zona | `{zona}-activities.html` (+`es/`) | 45 + 45 |
| Landing de categoría | `{ciudad}-{categoria}.html` (+`es/`) | 131 + 131 |
| Operador | `{slug}.html` | 11.076 |
| Blog | `blog/*.html` | 87 + índice |
| Legales/infra | about, contact, privacy, terms, 404, offline | — |

**Links de FareHarbor:** siempre con `asn-ref=miamistylerentals&ref=miamistylerentals`.
Formato shortcode en data files flagship: `"shortname/itemid"` — la página lo expande con LINK_TPL.

## Generadores (en la carpeta outputs de la sesión Cowork)

- `catgen2.py` — landings EN por categoría. Config `ZONES` + umbral 20 ops. Deriva TODO de los datos (conteos, áreas con umbral ≥3 ops y ≥5%, centroide, ItemList).
- `es_catgen.py` — versiones ES de landings de categoría (tabla GEN + frames con variables).
- `es_gen.py` — versiones ES de flagships jet ski (config por ciudad con FAQ de licencia).
- `oggen.py` — imágenes OG 1200×630 por landing (actualizar su lista BASES al añadir zonas).
- `fix_desc.py` — meta descriptions únicas de operadores desde el dato.

## Checklist al añadir una zona/landing nueva

1. Operadores en operators.json con: id único (prefijo de zona), zone, cat, zl, coords VÁLIDAS (¡lat>0, lng<0 en América!), link con ref, price
2. Generar data files + landing (catgen2) + versión ES (es_catgen)
3. Post-fixes obligatorios (los bugs históricos): footer con destinos correctos, cross-links a la MISMA categoría, H1 según categoría, emoji según categoría
4. Imagen OG propia + og:image apuntándola
5. hreflang recíproco EN↔ES + toggles 🇪🇸/🇺🇸 en topbar
6. Registrar en `sitemaps/landing.xml` y `sitemaps/es.xml` con lastmod real
7. Enlazar desde el hub de zona (bloque CAT_LANDING_LINKS) y home (bloque CATEGORY_CITY_LINKS)

## Validación estándar (los 9 puntos)

Por cada página nueva/modificada:
- `node --check` del script principal · JSON-LD parsea · conteo declarado == len(data file)
- sin residuo de plantilla (Miami/Key West fuera de sus páginas) · geo correcta (no 25.7617 fuera de Miami)
- tracking `value:'+(o.price||100)+'` presente · og:image existe · links internos existen · ES sin inglés visible

## Deploy

```
script: ~/Desktop/update repos/miamijetskiboat.command
flujo:  rsync miami-jetski-main → iCloud…/GitHub/miami-jetski → commit → push → Vercel
```
- Credencial del push: token classic (scope repo) de **acostajean0000-svg** en Keychain (helper osxkeychain).
- Si el push falla con "Invalid username or token": el token caducó → github.com/settings/tokens (cuenta acostajean0000-svg, token CLASSIC, scope repo).
- GitHub Desktop usa credencial propia (sign-in por navegador) — sirve de plan B para push manual.
- El repo de trabajo (miami-jetski-main) tiene su propio git local SIN remote; el commit ahí es solo checkpoint.

## Convenciones y trampas conocidas

- **Zonas con clave interna ≠ slug**: broward→fort-lauderdale, nefl→northeast-florida, westfl→west-florida, keywest→key-west, laketahoe→lake-tahoe, etc.
- **cat `walking_tour`** usa guion bajo (el data file es `-walking_tour.json` renombrado a `-walking-tour.json` en algunos casos — verificar).
- **`/gulf-activities` y `/keywest-activities`** son URLs históricas: viven como 301 en vercel.json. No enlazarlas internamente.
- Página especial: `miami-bloom-bar-flowers` reserva por WhatsApp (sin ref FareHarbor — correcto).
- `swamp-cottage-rental-…-everglades` es huérfana intencional (operador retirado, aún convierte).
- Los 4 productos Cozumel cross-listados en Cancún canonicalizan a la versión Cozumel y están FUERA del sitemap.
- Cache: HTML no-cache; data/*.json 1h+SWR; og/, icons/, vendor/ inmutables. Al cambiar lógica del SW, subir versión en `sw.js` (CACHE_NAME/RUNTIME_CACHE).


## ⚠️ Dos reglas aprendidas a golpes (26 jul)

1. **Todo cambio de datos se propaga a AMBOS idiomas.** Al reclasificar 5 jet skis se actualizaron
   las landings EN pero no las ES (y en el arreglo posterior, al revés). La paridad EN↔ES
   (conteos, floor, offerCount, mapCount, data file) debe verificarse en cada cambio:
   comparar `N verified operators` vs `N operadores verificados` de cada par.

2. **$50 es el precio placeholder de las importaciones masivas** (80% de los registros `to*`).
   Al reclasificar un operador importado, revisar su precio contra la mediana de su zona+categoría
   — un jet ski a $50 en Tahoe (nativos a $130) es placeholder, no ganga. Nunca dejar que un
   placeholder se convierta en el "desde $X" de una landing.

## ⚠️ Reglas añadidas (28 jul)

3. **El "desde $X" de una landing se calcula EXCLUYENDO los `to*` a $50.** El mínimo crudo
   incluye placeholders de importación y hunde el precio anunciado. Fórmula correcta:
   `min([p for p in precios if not (p==50 and id.startswith('to'))])`.
   Yo mismo rebajé 3 landings a $50 usando el mínimo crudo antes de detectarlo.
   Si TODOS los precios del data file son `to*`-$50, no hay dato: el "$50" es desconocido,
   no barato (afecta a 48 landings de categoría `tour` — se arregla refrescando FareHarbor).

4. **Las tarjetas `rel-card` se reparten por anillo, no por top.** El generador antiguo ponía
   siempre los mismos 3 mejores de la zona: 49.192 enlaces concentrados en 2.740 destinos y
   8.045 operadores sin ningún enlace interno rastreable. Ahora cada operador enlaza a sus
   3 vecinos en el orden por rating dentro de zona+categoría (con caída a zona si el grupo
   es pequeño): cobertura 10.981/11.076, ~3 entrantes cada uno, 0 autoenlaces.
   Script: recrea el anillo tras CUALQUIER reclasificación de categoría.

5. **Reclasificar un operador toca 8 sitios**: operators.json, operators-slim, operators-top,
   `data/{zona}.json`, `data/{zona}-{cat_vieja}.json` (quitar), `data/{zona}-{cat_nueva}.json`
   (añadir, ojo al formato de `link` de cada archivo: unos usan shortcode y otros URL completa),
   los conteos horneados de AMBAS landings EN+ES, y el "View all X in Y" de su propia página.

6. **`/blog` lo sirve `blog.html`, NO `blog/index.html`.** Con `cleanUrls`, `/blog` resuelve
   a `blog.html`; `blog/index.html` solo se serviría en `/blog/`, que con `trailingSlash:false`
   redirige a `/blog`. Existían las dos y divergieron: la servida listaba 75 de 87 guías.
   Al publicar un post nuevo hay que enlazarlo en **`blog.html`** (y en `sitemaps/blog.xml`).
   Cuidado con `grep -c` en estos archivos: están minificados en una línea y cuenta 1.

7. **`<meta charset>` va inmediatamente después de `<head>`.** La plantilla metía antes un
   `<script>` con los TPL y en `index.html` el charset caía en el byte 1257 — pasado el
   límite de 1024 que garantiza la decodificación (riesgo de mojibake en acentos).

8. **El campo `photo` tiene DOS formatos y hay que soportar los dos.** 9.641 operadores lo
   guardan como URL completa y 1.435 como **clave suelta** (`SAGFuZPvQRQUqwevup8Y`).
   Regla: `url = photo if photo.startswith('http') else PHOTO_TPL % photo`.
   Esta suposición ha roto cosas dos veces: el generador de `og:image` dejó 1.339 páginas con
   una foto genérica de Unsplash teniendo foto propia, y mi generador de `rel-card` produjo
   4.005 `src` relativos (imágenes rotas). Hay además URLs del dominio antiguo
   `www.filepicker.io` (88): son válidas, no las trates como error.

9. **Los conteos viven en 6 sitios por landing, no en 2.** Además de `N verified operators` y
   `offerCount` están: `og:description` y `twitter:description` (con la variante
   `N verified <categoría> operators`), el chip `id="mapCount"`, y el precio del FAQ
   (`start around $X`). Verificar los seis o el desajuste sobrevive en el snippet de Google.

10. **Nunca sustituir conteos con regex de texto plano sobre toda la página.** Una landing de
    categoría contiene DOS conteos legítimos: el de su categoría (meta, mapCount) y el de su
    zona (dentro del nodo JSON-LD `TouristDestination`). Un `re.sub` global machaca uno con el
    otro — me pasó. Los nodos de zona se editan parseando el JSON, no por texto.

11. **Fuga de la plantilla de Naples en JSON-LD de zona** (43 páginas): `"264 verified activity
    operators"` (conteo de Naples), `"url": ".../gulf-activities"` (URL legacy 301) y
    `"Florida Watersports Marketplace"` en destinos de Texas, Nevada, Bahamas y Carolina del Sur.
    Al clonar una zona, revisar SIEMPRE los nodos `TouristDestination`/`WebSite`.

12. **La página partner `xtreme-car-rental-punta-cana-en` se tradujo a medias.** Los detectores
    de idioma por "3+ palabras funcionales en un nodo de texto" no ven: `alt` de imagen, mensajes
    pre-rellenados de `wa.me`, cadenas dentro del JS y frases cortas ("Sí, 0% prepago").
    Al auditar idioma hay que mirar esos cuatro sitios además del texto visible.

13. **Una traducción automática rompió el JavaScript de `es/index.html`** (28 jul): `classList`
    → `classLista` (83 veces) y `addEventListener` → `addEventListaener` (15), sin ningún
    `addEventListener` correcto en el archivo. La home española no enganchaba ni un evento:
    filtros, buscador, mapa, comparador y favoritos estaban muertos. **El `node --check` NO lo
    detecta**: es sintaxis válida, falla en tiempo de ejecución. Al traducir, la lista negra de
    identificadores intocables es: `classList, addEventListener, removeEventListener,
    querySelector(All), getElementById, textContent, innerHTML, dataset, Map, Date, List, Name`.
    Comprobación rápida tras cualquier traducción:
    `grep -c '\.addEventListener(' archivo` debe ser > 0.

14. **`vercel.json`: la regla `no-cache` de HTML no cubría las URLs reales.** Era
    `source: "/(.*\\.html)"`, pero con `cleanUrls` se sirve `/miami-jet-ski-rentals` sin
    extensión. Añadida `"/:path((?!.*\\.[a-zA-Z0-9]+$).*)"` al final de `headers` — coge solo
    rutas sin extensión, así que no toca `/data/`, `/og/`, `/vendor/` ni el CSS.

15. **Al auditar en vivo, usar siempre un parámetro anticaché** (`?nocache=fecha`). Una lectura
    normal me devolvió una copia antigua de la landing de Miami y me hizo pensar que faltaba el
    selector de idioma, que sí estaba publicado.

16. **`data/cat/*.json` llevaba 2 meses sin regenerarse** (fechados 30 mayo): 570 de 648
    registros con coordenadas obsoletas — uno situaba un operador en Cancún estando en Cozumel,
    80 km de error — más 10 precios y 1 categoría. Causa: el glob de propagación es `data/*.json`
    y estos viven en `data/cat/`. **Al propagar datos, usar `data/**/*.json`.**
    Siguen sin contener las zonas importadas después de mayo (snorkel 282 de 461, sunset 167 de
    219, yacht 129 de 153): decidir si esas 5 landings ES deben ampliar su alcance o no.

17. **Comprobación de la regla de oro, para repetir tras cada cambio de datos:** cada registro de
    `data/**/*.json`, `operators-slim.json` y `operators-top.json` debe coincidir con
    `operators.json` en lat, lng, price, cat, rating, reviews, name, zl y zone; y `slug-map.js`
    debe ser una biyección con el maestro, con página HTML para cada slug.
    Estado al 28 jul: 177 data files, ambos derivados y las 11.076 entradas del slug-map, en sincronía.

18. **Nunca recortes el NOMBRE del operador para que quepa la meta description.** Mi primer
    `fix_desc.py` acortaba el nombre y dejó 1.146 descripciones tipo *"South Beach Private… in
    Miami Beach"* — perdiendo justo "Kayak Tour", la palabra por la que se busca. Orden correcto:
    nombre y categoría primero, relleno al final, y se recorta el relleno. Google trunca la cola,
    así que lo importante debe ir delante. Ojo al medir longitud: hazlo sobre el texto **ya
    escapado**, porque `&quot;` y `&#x27;` cuentan como 6 caracteres.

19. **`numberOfItems` de un ItemList debe igualar el número de elementos que enumera**, no el
    total de la zona. 32 páginas declaraban el total (y 30 de ellas heredaban el 448 de Miami)
    mientras listaban 30 ítems. Además 38 tenían el `url` del ItemList apuntando a
    `/miami-activities`. Fuente: la plantilla ES de zona se clonó de Miami.

20. **Checklist al publicar un post de blog** (los 12 últimos se quedaron a medias en todo esto):
    enlazarlo en **`blog.html`** y en `sitemaps/blog.xml`; bloque `related-posts` con los posts
    hermanos de su destino; CTA a la **landing** concreta, no a `/?cat=X&zone=Y` (la home filtrada);
    y `BreadcrumbList` en JSON-LD. Faltaban breadcrumbs en 75 de 87 posts.

21. **El bloque `related-posts` se enlazaba a sí mismo en los 75 posts** que lo tenían. Al generar
    listas de "relacionados", excluir siempre la propia página.

22. **La zona `keywest` tiene DOS prefijos de slug**: `keys-activities` para la página de zona y
    `key-west-*` para las landings de categoría. Cualquier mapeo automático zona→slug falla aquí.

## Medición (revisado 28 jul)

- **Propiedad GA4 única: `G-CMH3XLRFH6`.** Había una segunda, `G-4KJ2DD0HB1`, en 2.889 páginas de
  operador: los datos estaban partidos entre dos propiedades. Unificadas todas a la primera.
- **Google Ads: `AW-16509204378`**, etiqueta de conversión `AW-16509204378/Od7PCNePlKAcEJrvmcA9`.
- El bloque de etiqueta canónico está en `miami-activities.html`: carga diferida de `gtag.js` al
  primer scroll/click, `config` de GA4 y de Ads, y un listener global que registra `conversion`
  en **cualquier** enlace a `fareharbor.com/embeds/book/`, leyendo el importe de `data-fh-price`.
- **Por eso todo `<a>` a FareHarbor debe llevar `data-fh-price="<precio>"`**; sin él la conversión
  llega a Ads con valor 0. Las 22 flagships de jet ski no lo tenían.
- Las flagships además disparan `lp_book` y `lp_book_pin` con `value` y `currency`. Ojo: en el
  código van dentro de una cadena JS con comillas escapadas (`\'lp_book\'`), así que un grep de
  `'lp_book'` NO los encuentra — a mí me hizo creer que faltaban.
- Estado: home, 101 zonas, 88 posts y las 22 flagships con etiqueta. **Siguen sin medir 215
  landings de categoría y 931 páginas de operador** — pendiente de decisión.
- `data-fh-price` cubierto en 11.063 páginas de operador (29.363 enlaces), las 2 homes, 99 zonas,
  263 landings y los 88 posts. Antes lo tenían solo 53 landings y 88 zonas: **3.879 páginas de
  operador con Ads enviaban la conversión con valor 0**.
- En las 5 páginas de categoría global (snorkel-tours, yacht-charters, sunset-cruises,
  everglades-airboat-tours, miami-exotic-cars) las tarjetas enlazan a la **página interna** del
  operador y FareHarbor es solo fallback: ahí `data-fh-price` no aplica, la conversión se mide
  en la página de operador.

## Secuela del bug de slug-map (at119)

`swamp-cottage-rental-clyde-butchers-big-cypress-gallery-everglades` es la página huérfana
intencional. Cuando el slug de **at119** (Orlando ATV Polk City) apuntaba aquí, `fix_desc.py`
escribió en ella la ficha del ATV. Se arregló el slug-map pero **no la página**, que durante
semanas anunció "ATV adventure in Polk City, near Orlando. From $187" bajo el H1 "Swamp Cottage
Rental", con etiquetas de ATV, tarjetas de ATV de Central FL y `var ITEM = {item_id:'at119',
item_category:'atv', price:0}` en la analítica. Restaurada al producto real (Ochopee, Big Cypress,
$45, `clydebutcher/256631`).
**Lección: arreglar el índice no arregla las páginas que ya se generaron con el índice roto.**

Comprobación para detectar esta clase de daño: comparar el H1 de cada página con el sujeto de su
meta description. Al 28 jul, 0 páginas de operador discrepan (las 120 que salta el detector son
landings donde el H1 es una frase comercial — "Rent a Boat in Austin" — y es correcto).

## Enlazado interno de operadores: 11.076/11.076 (28 jul)

Hay **tres marcados distintos** de bloque "relacionados" en las páginas de operador, y cualquier
script que solo conozca uno deja fuera al resto:
1. `rel-grid` + `rel-card` con imagen (10.900 páginas) — el que gestiona el script de anillo.
2. Chips con estilos en línea, sin CSS propio (50 páginas de plantilla antigua).
3. 67 páginas que no tenían ningún bloque; se les añadió el formato de chips, porque **esa
   plantilla no carga el CSS de `rel-card`** y las tarjetas saldrían sin estilo.

Los 69 huérfanos finales se resolvieron insertando cada uno como tarjeta extra en un vecino de su
zona que sí tuviera `rel-grid`. Al hacerlo en bucle, varios huérfanos de una misma zona caen en el
mismo anfitrión: hay que deduplicar después (a mí me dejó 6 tarjetas repetidas en una página).

**`rosé-fireworks-sail-hiltonhead` (bt99) es el único slug con carácter no ASCII.** Funciona
—canonical, og:url, sitemap y sus 5 enlaces entrantes usan todos la forma con tilde, así que no hay
URL duplicada— pero cualquier regex `[a-z0-9-]+` lo pierde y lo cuenta como huérfano. No renombrar:
es una URL ya indexada y el beneficio sería marginal.

## `partners.html` — página de un socio, NO del sitio (28 jul)

Es la página co-marcada de **Jhon Doyle**: sus 16 enlaces internos llevan `?ref=jhondoyle` y su
enlace a FareHarbor va con `asn-ref=miamistylerentals&ref=jhondoyle`. Los `ref` son intencionados
y **no se tocan**. Lo que estaba mal era su alcance: aparecía en `sitemaps/static.xml`, era
indexable y se enlazaba como "Partners" desde el pie de `about.html` y desde `contact.html`, así
que el tráfico orgánico del sitio acababa acreditando comisión al socio.
Ahora: `noindex,follow`, fuera del sitemap y sin enlaces entrantes.
**Si algún día se crea una página real de reclutamiento de afiliados, que sea otra URL.**

## ⚠️ PARÁMETROS DUPLICADOS = COMISIÓN PERDIDA (29 jul)

Una reserva real (cliente Jesse Morones, Bruschi Boat Rental, $529,56) **no generó comisión**.
Soporte de FareHarbor identificó la causa: el enlace llevaba los parámetros de seguimiento
**repetidos literalmente**:

```
?flow=48216&asn=fhdn&asn-ref=X&asn-ref=X&ref=X&ref=X      ← ROTO, no atribuye
?asn=fhdn&asn-ref=X&ref=X&…                                ← correcto
```

**Llevar `asn-ref` Y `ref` a la vez es CORRECTO.** Lo que rompe la atribución es que cualquiera de
ellos aparezca **dos veces** en la misma URL.

Auditado el sitio a raíz de esto: **58 enlaces en 20 páginas** (todas de la tanda `*-fl.html`)
tenían los parámetros duplicados, porque el bloque de tracking se añadió dos veces al construirlas.
Cada reserva salida de esas páginas perdía la comisión. Corregidos deduplicando y conservando el
orden original; los 46.177 enlaces del sitio están ahora limpios.

### Calendario con fecha fija = cliente en un mes pasado

Otro fallo de la misma auditoría: **104 enlaces llevaban `/calendar/2026/05/`** (y 2 con `2026/04`)
incrustado en la ruta. En agosto de 2026 el cliente pulsaba "reservar" y aterrizaba en el calendario
de FareHarbor abierto en **mayo**, sin disponibilidad. 30 páginas y 34 registros del dato.
Eliminado el segmento: sin fecha, FareHarbor abre en el mes actual y no vuelve a caducar.
**Nunca fijes el mes en la URL.**

**Comprobación obligatoria antes de cada deploy:**
```python
ks=[k for k,_ in urllib.parse.parse_qsl(urlparse(u).query)]
assert len(ks)==len(set(ks)), 'parámetro duplicado: comisión perdida'
```
Excepción legítima: `partners.html` usa `ref=jhondoyle` (página del socio, ver más arriba).

## Parámetros de los enlaces de FareHarbor (42.221 enlaces)

Combinación estándar: `asn=fhdn&asn-ref=miamistylerentals&ref=miamistylerentals&bookable-only=yes&full-items=yes&marketplace=yes&flow=no`
Variantes legítimas encontradas:
- `asn=fhdn-mxn` (2.806), `fhdn-eur` (105), `fhdn-aud` (65) — variantes de divisa por operador.
- `branding=no` (668) y `flow=613885` (88) — flujos concretos, no tocar sin comprobar.
- 172 enlaces con solo `asn/asn-ref/ref` (les faltan `full-items`, `marketplace`, `flow`,
  `bookable-only`): pendiente de decidir si conviene homogeneizarlos.
El único `ref` distinto de `miamistylerentals` en todo el sitio es el del socio, en `partners.html`.

## Conteos: los cinco sitios del BODY (además de los seis del head)

Corregir el `<head>` no basta. En las páginas de zona el total propio aparece también en:
1. el pie `© 2026 … · N+ operators in X` (35 con conteo viejo, y **43 pies en inglés dentro de
   páginas ES**), 2. el encabezado `All operators in X (N)`, 3. el enlace de la guía
   `(N+ operators) →`, 4. el chip `id="mapCount"`, 5. las respuestas del FAQ.
Cuidado con el regex del pie: entre `©` y el conteo hay un `<a>`, así que `[^<]{0,80}` **no
coincide** — y si usas el mismo patrón para verificar, te dará un "limpio" falso. A mí me pasó.
Los conteos de otras zonas y de categorías en la misma página son legítimos: no los toques.

## Paridad de contenido EN↔ES (28 jul)

Ratio de palabras ES/EN: mediana 1,08 (el español ocupa algo más, es lo normal). 26 pares por
debajo de 0,70 merecen revisión; el caso extremo era **`es/daytona-activities` con 196 palabras
frente a 631 y cero preguntas frecuentes**: le faltaban la guía SEO, el FAQ y el bloque FAQPage.
Portados y traducidos (ratio 0,72). El resto de pares bajos son de plantilla distinta, no
traducciones incompletas — comprobar antes de "arreglar".

## Los enlaces internos de /es/ deben quedarse en /es/ (28 jul)

Las 182 páginas ES tenían **1.438 enlaces en el cuerpo apuntando a la versión inglesa** de páginas
que sí existen en español: el visitante hispanohablante salía del idioma al primer clic. Corregidos.
Al generar o tocar una página ES:
- Todo `href="/X"` del **body** debe ser `href="/es/X"` si existe `es/X.html`.
- **Excepción: el selector de idioma**, que se identifica por `hreflang="en"` o el emoji 🇺🇸.
  Son 137 y deben seguir apuntando a la raíz. Si los reescribes, el usuario no puede volver al inglés.
- Los `<link rel="alternate">` viven en el `<head>`: no tocar el head en esta operación.
- Comprobación inversa: 139 enlaces EN→`/es/` y todos son el selector 🇪🇸. Correcto.
- El blog solo existe en inglés y **ninguna página ES lo enlaza**: si algún día se traduce, habrá
  que añadir esos enlaces.

## ⚠️ El campo `price` NO es el precio del producto (hallazgo 28 jul)

**105 de los 130 data files de zona+categoría tienen UN ÚNICO precio para todos sus operadores**
(austin-boat: 235 operadores todos a $95; cabo-tour: 241 todos a $50). En los 11.076 registros del
maestro solo existen **47 precios distintos**, y `50` aparece 4.538 veces. Es decir: `price` es una
**estimación asignada por categoría**, no el precio real de cada producto.

Consecuencias que hay que tener presentes:
- El "desde $X" de cada landing es una estimación de categoría, no el mínimo real.
- Todas las tarjetas de una landing muestran el mismo precio.
- El `data-fh-price` que alimenta el valor de conversión de Google Ads lleva esa estimación.
- `lowPrice`/`offers` del JSON-LD declaran ese mismo número.
- Mi trabajo previo sobre "placeholders de $50" estaba alineando páginas con un número sintético:
  $50 no es el placeholder de unas importaciones, es el valor de la categoría `tour` entera.

**Para tener precios reales hay que traerlos de FareHarbor.** Hasta entonces, no interpretar las
diferencias de precio entre operadores de una misma categoría como información real.

### 64 precios reales recuperados de la home (28 jul)

La lista estática del pie de `index.html` conservaba los precios ORIGINALES: **87 valores distintos
en 156 operadores**, frente a los 11 del maestro para ese mismo grupo. Es anterior al aplanamiento
por categoría. Cruzando por el item de FareHarbor se recuperaron 64 precios que contradecían al
maestro, algunos de forma grave:

| operador | real | decía el maestro |
|---|---|---|
| Pretender Multi-Day Private Luxury Charter | $4.000 | $75 |
| 38' Top Shelf Private Coastal Day Yacht | $2.399 | $150 |
| 65 ALISA | $2.000 | $100 |
| Cowgirl 45' Premium Offshore Fishing | $1.050 | $150 |

Restaurados y propagados a los ocho sitios: 3 maestros, 119 registros en data files, 64 fichas de
operador (191 `data-fh-price`, 158 textos, 192 metas, 63 `Offer.price`), 176 tarjetas rel-card en
166 archivos y 32 landings (20 `lowPrice`, 18 `highPrice`, 86 textos, 20 respuestas de FAQ).

**Quedan ~11.000 operadores con la estimación de categoría.** Si aparece otra fuente con precios
reales (un export de FareHarbor, o HTML antiguo sin regenerar), cruzar por
`shortname/item-id` del enlace, que es la clave estable — no por nombre ni por slug.

## Bloque `lp-insights` de las landings (creado 28 jul)

250 landings (EN+ES) llevan una sección `class="lp-insights"` **generada desde su data file**, para
que cada página tenga contenido propio en vez de plantilla compartida:
- reparto real de operadores por área (`zl`), 2. los 5 mejor valorados con enlace a su ficha,
  rating y nº de reseñas, 3. total de reseñas y valoración media.

Efecto medido: palabras propias mediana 326 → 444; similitud entre hermanas (Jaccard de 5-gramas)
boat-rentals 0,52 → 0,38 (máx 0,70 → 0,50), jet-ski 0,47 → 0,38. Añade además ~1.250 enlaces
internos a fichas de operador.

**Reglas al regenerarlo:**
- **NO usa el campo `price`**, que es una estimación por categoría (ver sección anterior).
  Sí usa `reviews` (392 valores distintos, varía de verdad) y `rating` (8 niveles).
- Los enlaces a operador van **siempre a la raíz**, nunca a `/es/`: las fichas no tienen versión ES.
  Mi primer intento generó `/es/{slug}` y habrían sido 1.250 enlaces roots.
- Ancla de inserción: antes de la sección del FAQ; si no hay, antes de `</main>`; si no, antes de
  `<footer`. Buscar el FAQ **solo después de `</head>`**, porque "Preguntas frecuentes" aparece
  también en la meta description y el `find` te devuelve la posición del head.
- Guardarse de `str.find()` devolviendo −1: insertar en `h[:-1]` rompe el HTML. Verificar siempre
  que el archivo siga cerrando en `</html>`. A mí me pasó en la flagship de Miami.

## Auditar idioma: los CINCO escondites (barrido completo 28 jul)

Un detector que solo mire el texto visible deja pasar la mayoría. Hay que revisar los cinco:
1. **Texto visible** entre etiquetas.
2. **`alt` y `title`** de imágenes.
3. **`aria-label` y `placeholder`** — invisibles en pantalla pero es lo que **lee un lector de
   pantalla**: había 74 páginas ES con `aria-label="Show operators near me"`, `"Close booking"`,
   `"Clear"`, 21 con `"Quick booking bar"`, y un placeholder en spanglish
   (*"Buscar operadores **and** locations"*).
4. **Mensajes pre-rellenados de `wa.me`** (el texto que aparece escrito en WhatsApp del usuario).
5. **Cadenas dentro del JS**, y en particular **el HTML generado con `innerHTML`**: ahí vivían
   `'Book Now'` (82), `>Compare Operators<` (76), `"No favorites yet. Click ❤️ on any operator
   pin…"` (76) y `"Free cancellation · Instant booking"` (31). Un regex que excluya cadenas con
   `<>{}` para "evitar código" se salta justo este escondite — fue mi error en el primer barrido.

Cuidado al filtrar: los **nombres de producto de los operadores sí están en inglés** y no se
traducen ("Chassahowitzka River Clear Kayak Tour"). Estado final: 0 residuos salvo esos nombres.

## Idioma en el sentido inverso, y jerarquía de encabezados (28 jul)

Aplicando el método de los cinco escondites a las páginas **inglesas** buscando español:
- 315 coincidencias en texto visible y `alt` son **nombres de producto en español** de operadores
  de Cabo, Cancún y Tulum ("Tour de Puesta de Sol en Caborey"). Legítimos, no traducir.
- `CAT_KEYWORDS` de la home incluye a propósito términos en español (`moto de agua`, `lancha`)
  para que una búsqueda en español encuentre la categoría. **No tocar.**
- Un único fallo real: la home **inglesa** tenía el botón `Ver más (${remaining} restantes) ▼`.

Jerarquía de encabezados, ahora correcta en las 11.546 páginas:
- 57 páginas tenían un `<h2>` de subtítulo **antes** del `<h1>` (el banner superior va sobre el
  hero). Convertidos a `<p>` conservando sus estilos en línea: mismo aspecto, esquema correcto.
- 21 saltaban de `h1` a `h3` (el `h3` del widget de reserva, "📅 Check Availability & Book").
  Renivelados a `h2` **con los estilos del h3 en línea**, porque `h3{font-size:1.1rem;
  font-weight:800}` sí tiene regla propia y un cambio de etiqueta a secas habría alterado el diseño.

## Validez HTML y accesibilidad de controles (28 jul)

- **`id` duplicados: ninguno** en las 11.546 páginas. Ojo al comprobarlo: el patrón `\bid="` también
  coincide con `data-id="`, y esos SÍ pueden repetirse — me dio 4 falsos positivos. Usar
  `(?<=[\s"\'])id="`.
- **251 botones sin nombre accesible** (los ✕/× de cerrar modales, paneles y lightbox) en 127
  archivos: un lector de pantalla los anunciaba solo como "botón". Etiquetados con `aria-label`
  según el idioma de la página ("Close"/"Cerrar"). Incluye los botones generados dentro de
  plantillas JS, que también los necesitan; verificados los 1.444 scripts afectados sin errores.
- Inputs sin etiqueta: ninguno (todos tienen `placeholder` o `aria-label`).

## Ampliación de `data/cat/*.json` (28 jul) y el sexto escondite del idioma

Estado tras revisar el alcance declarado de cada página:
- `everglades-airboat-tours` (32/32) y `miami-exotic-cars` (27/27): **ya completas**.
- `snorkel-tours` decía "Florida, Hawaii **& Caribbean**" y le faltaban 84 de Puerto Rico, 5 de
  Cozumel y 2 de Nassau — todos caribeños, **dentro** de su alcance. Añadidos: 282 → 373.
  Regeneradas las pestañas de zona (había una de "Gulf Coast" con 0 operadores y varios conteos
  viejos), el precio mínimo ($65 → $55, real del dato), el `priceRange` del JSON-LD y las metas.
- `yacht-charters` y `sunset-cruises` dicen "Florida & Caribbean" y lo que les falta es Austin,
  Myrtle, Havasu y Lake Mead — **fuera** de ese alcance. No ampliadas: primero habría que decidir
  si esas páginas pasan a ser globales y reescribir su título y descripción.

**Sexto escondite del idioma: una frase en inglés con un nombre propio acentuado.**
Mi filtro descartaba como "español" cualquier texto con á/é/í/ó/ú/ñ. Eso ocultó frases como
*"Explore the reefs, wrecks and marine life of Hawaii, **Cancún**, Key West…"* — inglesa, en la
página ES. Al quitar los topónimos antes de aplicar el filtro aparecieron **105 fragmentos más** en
37 páginas ES: párrafos de guía completos y spanglish de plantilla
(*"La temporada alta en Newport Beach es May-Oct, with the most pleasant weather"*,
*"Los precios en the Florida Keys comienzan alrededor de $91 per person for most tours"*,
*"operadores verificados en Fort Lauderdale **and** Broward — luxury yacht charters"*).
Traducidos todos; 997 scripts ES verificados sin errores.

## Séptimo escondite: el CONTENIDO del JSON-LD (28 jul)

Validar que el JSON-LD *parsea* no dice nada de lo que declara. Al revisar el texto de cada campo:
- **226 campos en inglés dentro de páginas ES** (`description`, `@graph/description`,
  `mainEntity/acceptedAnswer/text`, `mainEntity/name`). Es lo que Google lee para los resultados
  enriquecidos, así que un usuario buscando en español veía el fragmento en inglés.
- **20 páginas ES declaraban un FAQPage entero sobre Miami** — Bar Harbor, Seattle, Park City,
  Lake Tahoe… con preguntas como *"What are the best things to do in Miami on the water?"*.
  Tenían DOS bloques: el correcto en español y este heredado de la plantilla de Miami. Eliminado
  el de Miami en las 20.
- **20 FAQPage vacíos** (`mainEntity: []`) en páginas EN: ruido inútil, eliminados.
- **22 páginas con dos FAQPage, ambos con preguntas válidas y distintas.** Google pide uno por
  página. **Fusionados** en lugar de borrar: la home pasa de 5+6 a 11 preguntas,
  northeast-florida de 2+6 a 8. Deduplicadas 6 preguntas repetidas (una la introduje yo al
  añadir el FAQ de Daytona).

Regla: **un solo FAQPage por página, sin `mainEntity` vacío, y en el idioma de la página.**

## Semántica del JSON-LD, no solo que parsee (28 jul)

Que un bloque parsee no dice nada de si Google lo entiende. Revisando tipos, propiedades y valores:

**Tipos y propiedades corrompidos por la traducción — todo en `es/index.html`:**
`"@type":"ListaItem"` ×61, `"BreadcrumbLista"`, `"ItemLista"` y la propiedad
`"itemListaElement"` ×2. Con el tipo Y la propiedad inválidos, **la ItemList de 60 operadores y
los breadcrumbs de la home española eran completamente invisibles para Google.** Es el mismo
daño que `classList`→`classLista`: al traducir, la lista negra debe incluir los tipos y
propiedades de schema.org, no solo los identificadores de JavaScript.

**Valores que no cuadraban con el dato** (lo que Google compara con la página):
- 66 `Offer.price`, 7 `reviewCount` y 2 `ratingValue` en páginas de operador. **Causa: mis propias
  correcciones de precio de esta sesión llegaron al data file y al texto visible, pero no al
  JSON-LD.** El JSON-LD es el séptimo sitio donde vive un precio.
- 154 `offerCount`, 116 `lowPrice` y 140 `highPrice` en `AggregateOffer` de landings; varios
  llevaban el total de la zona en lugar del de su categoría (bar-harbor-bike-rentals declaraba
  124, el total de Bar Harbor, en vez de sus 23 bicicletas).

Comprobación a repetir tras cualquier cambio de datos o precios:
recorrer los nodos y verificar `Offer.price`, `AggregateRating.ratingValue`/`reviewCount` contra
`operators.json`, y `AggregateOffer.lowPrice`/`highPrice`/`offerCount` contra el data file de la
página. Estado: 24.050 bloques, 0 rotos, 0 problemas semánticos.

## La propiedad `image` del JSON-LD es el OCTAVO sitio donde vive una imagen

Al arreglar las fotos genéricas actualicé `og:image` y `twitter:image`, pero **no la propiedad
`image` del JSON-LD**, que es la que Google usa para los resultados enriquecidos. Resultado:
1.352 páginas seguían declarando una foto de stock de Unsplash. Corregidas, más:
- 210 landings cuyo `image` era el logo genérico `/og-image.png` teniendo su OG propia en `/og/`.
- 81 páginas de operador con **dos fotos válidas distintas** en `image` y `og:image`; alineadas
  con la del maestro.

También sincronizados: 121 nodos sin `inLanguage` (ahora `es-ES`/`en-US` según la página),
37 `PostalAddress` sin `addressLocality`, 4 `GeoCoordinates` que no coincidían con `operators.json`.

**Los ocho sitios donde vive el mismo dato** (comprobar los ocho tras cualquier cambio):
data file · maestros (operators/slim/top) · texto visible · meta description · og · twitter ·
JSON-LD (`Offer.price`, `AggregateRating`, `AggregateOffer`, `image`, `geo`) · `data-fh-price`.

## Camino de reserva en la ficha de operador (unificado 29 jul)

Cada ficha tenía hasta **cinco mecanismos de reserva** compitiendo, y de forma desigual entre
páginas. Estado anterior: 4.760 fichas con DOS barras fijas solapadas en móvil, 3.891 sin ninguna,
67 solo con la de JavaScript. Ahora **las 11.076 tienen exactamente una**.

**Mecanismos que se conservan, en este orden de prioridad:**
1. `fh-widget` — iframe de FareHarbor con el calendario. Es la reserva de verdad (10.998 fichas).
2. `fh-fallback` — "Calendar not loading?" con enlace directo. Red de seguridad, ocupa poco.
3. `book-card` en el lateral (escritorio) y `mobile-book-bar` fija abajo (móvil).
4. `fh-modal` — solo donde ya existía; abre FareHarbor en capa sin salir de la página.

**Eliminado:** el `<script>` que creaba una segunda barra `mob-cta` por JavaScript. Duplicaba la
barra estática, la tapaba (z-index 99000 sobre 200), dependía de JS y **generaba el botón sin
`data-fh-price`**, así que esas conversiones llegaban a Google Ads con valor 0.

**La barra que se conserva es la estática** porque funciona sin JavaScript, lleva el precio y el
`data-fh-price` correcto. Si hay que regenerarla, el marcado es:
`<div class="mobile-book-bar">` + precio + `<a data-fh-price data-fh-name href={link FH} class="btn-book">`.
Verificado: 11.076 con una sola barra, precio coincidente con `operators.json`, 0 sin enlace.

### El modal, ahora en las 11.074 fichas con reserva FareHarbor (29 jul)

Antes solo lo tenían 6.254; en las otras 4.822 los botones abrían FareHarbor en pestaña nueva y
**no se disparaba el evento `book_now_click`**, así que ese clic no se medía.

Cómo funciona: un listener en `document` (fase de captura) intercepta **cualquier**
`a[href*="fareharbor.com/embeds/book/"]` de la página, hace `preventDefault` y abre el iframe en
capa. Por eso unifica de golpe el CTA del hero, la tarjeta lateral, la barra móvil y el enlace de
respaldo. Respeta cmd/ctrl/shift para abrir en pestaña nueva, cierra con Escape o clic fuera, y
tiene detección de "catálogo vacío" que muestra un aviso si el operador ya no tiene items.

**Piezas necesarias — las tres o no funciona:**
1. HTML: `<div class="fh-modal" id="fhModal">` con los ids `fhModalIframe`, `fhModalLoading`,
   `fhModalTitle` y `fhUnavailable`.
2. JS: la IIFE con `openFhModal` / `window.closeFhModal`.
3. CSS: las 14 reglas `.fh-modal*` + `@keyframes fhspin`. Están en `operator.css`, **pero 105
   fichas no lo cargan** y llevan su CSS en línea: a esas hay que inyectarles también las reglas.

Excepciones legítimas: `miami-bloom-bar-flowers` y `xtreme-car-rental-punta-cana` reservan por
WhatsApp y no tienen ancla a FareHarbor, así que no llevan modal.

## JavaScript común de las páginas de zona en archivo externo (29 jul)

Las 90 páginas de zona llevaban ~50 KB de JS **idéntico** cada una (bloques "SPRINT 11-15", mapa,
buscador). Extraído a dos archivos cacheados:

| archivo | KB | páginas |
|---|---|---|
| `/js/zone-en.<hash>.js` | 50,7 | 45 |
| `/js/zone-es.<hash>.js` | 47,8 | 42 |

Peso mediano de una página de zona: **138 KB → 80 KB (-42%)**; 5,6 MB menos de HTML en el sitio.
En la segunda visita el archivo ya está en caché y no se descarga.

**Reglas para no romperlo:**
- Los bloques comunes van **seguidos al final** de la secuencia de scripts, después del bloque
  propio de cada zona (`ZONE_KEY`, `ZONE_NAME`). El `<script src>` va **en esa misma posición y
  sin `async`/`defer`**: son IIFE que dependen del orden de ejecución.
- El bundle debe ser **byte a byte** la concatenación de lo que había en línea. Comprobarlo antes
  de desplegar; así el comportamiento es idéntico por construcción.
- **El nombre lleva el hash del contenido** porque la cabecera es `immutable` con un año. Si
  editas el bundle, hay que regenerar el hash y actualizar las 45/42 referencias, o los
  navegadores nunca verán el cambio.
- Regla en `vercel.json`: `/js/(.*)` → `max-age=31536000, immutable`.

**3 páginas siguen en línea** (`es/keys`, `es/jacksonville`, `es/daytona`) porque su secuencia de
scripts difiere: jacksonville y daytona vienen de la plantilla de **operador** (llevan
`openFhModal` y un bloque `BASE MAP jacksonville` — ojo, daytona también lo lleva con ese nombre).

De paso, cadenas en inglés encontradas en el JS español: `🔍 No matches`, `Compare →`, `Clear`,
`No results` en el bundle (42 páginas) y 8 más en `es/keys-activities`. Un barrido que exija dos
palabras inglesas no las ve: son de una sola palabra.

## Auditoría de cierre (29 jul) — qué comprobar y qué NO son errores

**Estado: 11.546 páginas sin un solo problema** de estructura, head, JSON-LD, recursos, datos,
enlaces internos ni ruta de reserva. 6.812 scripts únicos (39.815 instancias) sin errores.

**Cómo verificar la sintaxis JS de todo el sitio en segundos**: deduplicar por hash MD5 y validar
los únicos con `new vm.Script(code)` en UN proceso de node. Lanzar `node --check` por script
(39.815 procesos) no termina nunca.

**Falsos positivos recurrentes — comprobarlos antes de "arreglar":**
- `/_vercel/insights/script.js` "no existe": está dentro de un comentario HTML y además lo sirve
  Vercel en runtime.
- Una landing de categoría contiene DOS conteos correctos: el suyo en las metas y el de su zona
  dentro del nodo `TouristDestination`. Excluir el JSON-LD al comparar contra el data file.
- `twitter:description` distinta de `og:description` suele ser solo una variante más larga.
- Los nombres de producto de operadores están en inglés en páginas ES (y en español en páginas EN)
  y **no se traducen**.

**Fugas encontradas y corregidas en esta auditoría** (todas ya publicadas como limpias antes):
- 89 páginas ES con `Instant online booking with free cancellation.` en el JSON-LD.
- 74 con `✓ Verified FareHarbor operators` y `⚡ Instant booking` en `innerHTML`.
- 76 con las plantillas `N verified activity operators in`, `Compare and book N+ verified
  watersports operators`, `Marketplace of N+ watersports operators`, `Watersports Marketplace —`.
- 4 cadenas en el bundle `zone-es.js` (afectaban a 42 páginas) y 8 en `es/keys-activities`.
- **14 páginas con la fuga de Naples en `twitter:description`**: *"Compara 388+ verified operators
  on Austin y Lake Travis, Texas — Austin, Austin, **Sanibel, Fort Myers**. Pontoon rentals..."*
  en Austin, Havasu, Lake Mead, Ozarks, Myrtle y Nassau. Corregido igualando a `og:description`.
- `yacht-charters` declaraba 130 con 129 en el dato (quedó de eliminar un registro huérfano).

**Lección:** cada barrido de idioma que hice dio "cero residuos" y el siguiente, con el umbral o el
filtro ajustado, encontró más. Un detector que exige 2 palabras inglesas no ve `Loading…`; uno que
descarta textos con tilde no ve una frase inglesa que mencione *Cancún*.

## Historial de la gran sesión (jul 2026) — para contexto

Corregido: 991 coords invertidas (Charleston/Hilton Head), 8.565 geo de páginas de operador,
4.511 meta descriptions genéricas→únicas, 228 títulos duplicados (diferenciados con ⭐rating),
142 etiquetas tras reclasificar tour→bike/jetski, JSON-LD de zonas (ItemList/FAQ/@id/geo),
hreflang roto en 64 landings, traducción completa de /es/, JS roto en 4 páginas ({{ }}),
550 rel-cards fantasma, slug-map corrupto (at119). Construido: 131 pares de landings bilingües,
176 OG, carga en 2 fases del home (86% menos primer render), 77 CTAs de blog.

---

## ⚠️ CONVERSIONES DE GOOGLE ADS — las tres formas de perderlas

Auditoría de ago 2026. El 65% del sitio no reportaba conversiones a Ads. Tres causas
independientes, y hay que comprobar las tres por separado:

**1. El evento sin `send_to`.** `gtag('event','conversion',{value,currency})` sin `send_to`
NO llega a Google Ads. Se queda en GA4 como un evento suelto llamado "conversion".
La llamada correcta lleva siempre la etiqueta:

    gtag('event','conversion',{send_to:'AW-16509204378/Od7PCNePlKAcEJrvmcA9',
                               value:parseFloat(p)||0,currency:'USD'});

**2. El `config` que falta.** Aunque el evento lleve `send_to`, si la página nunca ejecuta
`gtag('config','AW-16509204378')` no hay destino configurado. El bloque bueno lleva DOS
config seguidos (GA4 y Ads) y el loader pide `?id=AW-16509204378`, no el de GA4.

**3. `window.gtag` inexistente.** 1.146 páginas no cargaban gtag.js. Como el código va
protegido con `if(window.gtag)`, no falla: **se salta en silencio**. No hay error en consola,
no hay nada que ver. Solo se detecta contando páginas sin `G-CMH3XLRFH6`.

### Comprobación de despliegue

    páginas con G-CMH3XLRFH6                       == total
    páginas con gtag('config','AW-16509204378')    == total   (y nunca >1 por página)
    eventos 'conversion' sin send_to               == 0

## ⚠️ APÓSTROFOS EN `onclick` — el fallo que ningún linter ve

`onclick="trackBookNow('Focused Mahi Sailfish on 33' Stuart Angler','79','boat')"` es un
**error de sintaxis**: el handler no compila, no se registra la conversión, y el enlace sigue
funcionando — así que parece que todo va bien. 320 páginas lo tenían.

Dos orígenes distintos, y el segundo se me escapó en la primera pasada:

- **Apóstrofo sin escapar** en el JS: marcas de pies (`33'`, `63'`), posesivos
  ("St. Augustine's", "World's"). Rompe la cadena JS.
- **Comilla doble sin escapar** en el atributo HTML: `6'0" Libtech`, `"Sandy" • Captain
  Included`. El JS es válido pero el navegador **cierra el atributo** en la comilla.
  Un test que solo parsee el JS da estas por buenas. Hay que mirar además el HTML crudo.

`node --check` NO sirve aquí (el handler no es un fichero JS). La prueba autoritativa es
extraer cada `onclick`, deshacer las entidades y pasarlo por `new Function(code)`.

**Al reconstruir un `onclick`, reconstruye el atributo entero** desde `operators.json`
(clave estable `shortname/itemid` sacada del `href`). No parchees con regex: un patrón
`trackBookNow\(.*?\)` se corta en el paréntesis de nombres como "(Walk Up)" y deja basura
detrás — así pasé de 320 rotos a 904 y tuve que restaurar de copia.

El escapador debe hacer las dos cosas, en este orden: primero JS (`\` y `'`), luego HTML
(`&`, `<`, `>`, `"`). La función `esc()` de las portadas escapa `& < > "` pero **no el
apóstrofo**, así que no vale para meter texto dentro de una cadena JS.

## Valor y categoría de la conversión

- `value` iba a **0 en el 30,6%** de las llamadas. Un 0 le enseña a Smart Bidding que ese
  clic no vale nada. Se recupera de `operators.json` cruzando por `shortname/itemid`.
- `boat` funcionaba como **categoría por defecto**: 62% de las llamadas. Tras corregir,
  22% y 31 categorías reales. Un "Four Day Bike Rentals" declarado como `boat` contamina
  cualquier segmentación por tipo de actividad.
- Recuerda que `price` sigue siendo una **constante por categoría** salvo en 64 casos. El
  valor enviado es un proxy, no el precio real, hasta que se cargue el export de FareHarbor.

## Falsos positivos recurrentes al auditar (no los persigas)

- `\bid="..."` captura también `data-id="..."` — el guion cuenta como límite de palabra.
- `t.count('<head')` cuenta `<header`. Y en index.html hay un `<head>` dentro de un comentario.
- `expand` invocado como `.map(expand)` no lo ve un patrón `expand\s*\(`.
- Nombres de producto dentro de strings: `trackBookNow('Tour (Private)'...)` parece una
  llamada a una función `Tour(`.
- `/_vercel/insights/script.js` no existe en el repo: lo sirve Vercel en runtime.
- `href="/'+slug+'"` dentro de JS parece un enlace interno roto.
- `bookUrl` en `boat-rentals-florida.html` es una **variable local**, no la función global.

---

## ⚠️ EL LISTENER EN CAPTURA QUE SE TRAGABA TODAS LAS CONVERSIONES

El fallo más caro encontrado, y sólo aparece **ejecutando la página**, nunca leyéndola.

En 11.139 páginas el listener del modal de FareHarbor está registrado así:

    document.addEventListener('click', function(e){ ... e.preventDefault(); e.stopPropagation(); ... }, true);
                                                                                                        ^^^^ captura

Al ser **fase de captura sobre `document`**, corre *antes* de que el evento llegue al `<a>`.
El `stopPropagation()` detiene ahí el evento, así que el `onclick="trackBookNow(...)"` del
propio botón **nunca se ejecuta**. El modal abre, el cliente reserva, la comisión entra —
y Google Ads no se entera de nada.

Lección: `stopPropagation()` en captura **cancela a los handlers del propio destino**, no
sólo a los ancestros. Si un handler global intercepta el clic, la analítica tiene que
dispararse *dentro de ese handler*, no en el elemento.

La corrección dispara la conversión dentro del propio handler, justo antes de abrir el modal,
tomando el precio de `data-fh-price` y la categoría del `onclick` ya corregido.

## Los cuatro caminos de conversión (no dupliques)

Tras la auditoría hay exactamente un mecanismo por página. Antes de tocar nada, mira cuál usa:

| Mecanismo | Páginas | Cómo dispara |
|---|---|---|
| Handler global en captura | 231 | Lee `data-fh-price` de cualquier enlace FH. **Ya lo cubre todo** |
| Handler del modal | 11.139 | Llama a `trackBookNow` antes de `openFhModal` |
| `onclick` en el botón | mayoría de páginas de operador | Sólo si nada intercepta el clic |
| Listener delegado inyectado | 221 | Para páginas sin ninguno de los anteriores |

**Regla: si la página ya tiene el handler global en captura, NO añadas nada más** — se cuenta
dos veces. Me pasó en 22 landings de jet ski y en las 88 del blog, y sólo lo vi simulando el
clic y contando cuántos eventos `conversion` salían. Un clic = exactamente una conversión.

## El evento `lp_book` no es una conversión

231 landings disparaban `gtag('event','lp_book',{op,value,currency})`. Nombre propio, sin
`send_to`: **Google Ads no lo reconoce**. Sirve para GA4, no para pujar. Ahora esas páginas
disparan además la conversión real.

## ⚠️ La portada /es no expandía los enlaces

`es/index.html` renderizaba `href="miamiaquatours/221278"` — URL **relativa**. Cada clic iba
a `/es/miamiaquatours/221278` → 404. Los 20 botones y las 20 imágenes de la portada española
estaban rotos. Causa: la home inglesa define `window._expandOp` (con `_OP_LINK_A/B/C` y
`_OP_PH_A/B`) y lo aplica en `_applyLoadedData`; la española nunca recibió ese bloque.
Recuerda que `operators-top.json` trae 1.111 de 1.114 enlaces en formato corto.

**Comprobación:** tras cargar la home, ningún `a[data-fh-price]` debe tener un `href` que no
empiece por `https://fareharbor.com/`, y ninguna `img` de tarjeta un `src` relativo.

## Banco de pruebas en jsdom (lo único que ve los fallos de ejecución)

`node run.js` carga páginas reales con jsdom, intercepta `fetch` sirviendo los JSON del disco,
simula un clic en el primer enlace de FareHarbor y comprueba:

- que no haya errores de ejecución (con polyfills de `matchMedia`, `IntersectionObserver` y Leaflet)
- que el clic dispare **una** conversión, con `send_to` correcto y valor > 0
- que el botón apunte de verdad a `fareharbor.com`
- que el contenedor de tarjetas no quede vacío tras cargar los datos

Sin esto no se detecta ninguno de los fallos de esta sección: todos se leen perfectamente
bien en el HTML.

---

## ⚠️ MAPAS DE SLUGS DE ZONA — seis páginas clonadas sin cambiar el mapa

`austin-activities`, `myrtle-beach-activities`, `lake-havasu-activities`,
`lake-of-the-ozarks-activities`, `lake-mead-activities` y `nassau-activities` cargaban
**`/slug-map/naples.js`**: se clonaron de la página de Naples y sólo se actualizó el
`fetch(data/...)`, no el `<script src>` del mapa.

Consecuencia: sin entrada en el mapa, el código genera el slug a partir del nombre y la zona,
produciendo rutas como `/afternoon-charter-miss-b-haven-westfl` cuando la ficha real es
`afternoon-charter-miss-b-haven-destin`. **587 tarjetas llevaban a un 404** — en Austin,
las 388 de la página.

Los seis mapas ni siquiera existían. Se generan desde el maestro filtrando por los ids del
fichero de datos de la zona:

    slug-map/<zona>.js  =  { id: MASTER[id] }  para cada id en data/<datos>.json

**Regla al clonar una página de zona: hay que cambiar TRES cosas** — el `fetch(data/X.json)`,
el `<script src="/slug-map/X.js">` y el mapa debe existir y cubrir todos los ids de X.

### Comprobación (estática, sin navegador)

Para cada página que cargue un mapa: todo id de su fichero de datos debe estar en el mapa, y
todo slug del mapa debe existir como `.html`. Hoy: 132 páginas, 14.938 entradas, 0 huecos.

Además había 344 operadores de `westfl` y algunos de `hawaii`, `keywest` y `puntacana`
ausentes de su mapa, y 12 slugs que apuntaban a páginas inexistentes.

## Cargar los `<script src>` locales al auditar con jsdom

jsdom **no descarga** los scripts locales, así que `window._OP_SLUG_MAP` nunca existe y toda
página de zona parece tener miles de enlaces rotos. Sin insertarlos me salían 1.860 destinos
inexistentes; insertándolos, 362 (los reales); tras arreglarlos, 0.

Antes de parsear hay que sustituir cada `<script src="/x.js"></script>` por su contenido.
Y al comparar rutas con el disco, **decodifica antes**: hay una ficha con tilde
(`rosé-fireworks-sail-hiltonhead.html`) que aparece como `%C3%A9` y parece rota sin serlo.

## Lo que sí quedó verificado ejecutando

- El iframe del modal carga la URL correcta de FareHarbor: mismo item, atribución intacta,
  sin parámetros duplicados y sin calendario fijo (119/120 páginas; la restante no tiene
  enlaces FH porque es un directorio que enlaza a fichas).
- 26.550 enlaces internos generados en runtime: 0 rotos.
- Las páginas tipo directorio (`san-diego-activities` y similares) no llevan botón de reserva
  a propósito: la tarjeta va a la ficha del operador y allí se reserva. No es un fallo.

---

## ⚠️ REDIRECTS QUE TAPAN PÁGINAS EXISTENTES

**En Vercel los `redirects` se evalúan ANTES del sistema de ficheros; los `rewrites`, DESPUÉS.**
De ahí se sigue todo lo demás:

- Un **redirect** cuyo `source` coincide con una página existente **gana**: la página queda
  inalcanzable aunque el `.html` esté ahí.
- Un **rewrite** cuyo `source` coincide con una página existente es inofensivo: gana el fichero.

Había **64 redirects tapando fichas de operador reales**. Las 64 tenían widget de reserva y
estaban en el sitemap; 56 eran `permanent: true`. Google las rastreaba, recibía un 301 y las
desindexaba cediendo autoridad a `/naples-activities` — que además era la zona equivocada
(eran de Tampa y Destin). Restos de una limpieza de 404 anterior a que esas fichas existieran.

**Regla: al generar páginas nuevas, comprueba que ningún redirect tenga ese slug como
`source`.** Un redirect a una zona genérica es el patrón típico de limpieza de 404 y hay que
retirarlo en cuanto la ficha exista.

## Rewrites huérfanos: `gulf-activities` nunca existió

40 rewrites apuntaban a `/gulf-activities`, una página que no existe — incluidos comodines
`(.*)-destin`, `(.*)-tampa`, `(.*)-naples`, `(.*)-sarasota`, `(.*)-pensacola`, `(.*)-westfl`.
Efecto: `/destin-activities`, `/tampa-activities` y `/fort-myers-activities` devolvían 404, y
cualquier ruta inexistente terminada en `-tampa` servía una página rota en vez del 404 propio.
Reapuntados a `/west-florida-activities`, que cubre esa costa con 1.630 operadores.

### Comprobación de despliegue del enrutado

    ningún redirect.source coincide con una página existente
    todo redirect.destination y rewrite.destination existe como .html
    0 bucles, 0 sources duplicados, 0 cadenas

## Lo que estaba bien (no lo toques)

- **Canónicas**: 11.546 páginas, 0 ausentes, 0 duplicadas, 0 relativas, 0 apuntando a un 404.
  Las 4 de Cozumel que apuntan a otra URL lo hacen **a propósito**: existen las variantes
  `-cancun` y `-cozumel` del mismo producto y la canónica consolida hacia una. Por eso el
  sitemap las excluye. No es un fallo.
- **hreflang**: 366 páginas, 0 destinos rotos, 0 idiomas duplicados, 0 sin `x-default`,
  reciprocidad completa. Ojo: **no todo lo que está fuera de `/es/` es inglés** —
  `xtreme-car-rental-punta-cana` es español en la raíz y su par inglés es `...-en`.
  Una comprobación que asuma "raíz = inglés" da un falso positivo aquí.
- **Sitemap**: `sitemap.xml` es un **índice** de 48 sitemaps hijos en `/sitemaps/`, no una
  lista de URLs. Suman 11.538 URLs únicas para 11.546 páginas. Excluye correctamente
  `404`, `offline`, `partners`, los índices servidos por otra ruta y las 4 canonicalizadas.
  Quedan 80 URLs repetidas entre sitemaps de zonas solapadas (Cancún/Playa del Carmen/Tulum/
  Isla Mujeres): Google lo tolera, es cosmético.

## filepicker.io es el dominio MUERTO-EN-VIDA de Filestack

898 URLs en 287 páginas usaban `www.filepicker.io/api/file/HANDLE` — el dominio antiguo de
Filestack. Hoy aún resuelve, pero es legacy sin garantía. El handle es el mismo en ambos:

    https://www.filepicker.io/api/file/HANDLE[/convert?...]  →  https://cdn.filestackcontent.com/HANDLE[/convert?...]

Migradas las 898 (sustitución de prefijo, mismos parámetros de convert). Verificado cargando
12 handles aleatorios en el CDN nuevo: 12/12 OK.

Quedan 5 og:image en dominios de operadores ajenos (rippleeffectecotours, wsimg, floridawatertour,
civitatis, luxepartyshop). Hoy cargan las 5 (verificado en navegador), pero dependen de sitios que
no controlamos: si un operador rediseña su web, su og:image muere sin aviso. Candidatas a re-hostear.

## El modal decía "catálogo vacío" al primer clic (y funcionaba al segundo)

`openFhModal` pone el iframe en `about:blank`, luego asigna la URL de FareHarbor. El `onload`
de `about:blank` se dispara cuando `src` ya es la URL real, pasa el filtro y arranca un timer de
3,5 s que lee `iframe.contentDocument.body.innerText`. Si FareHarbor aún no cargó (primer clic,
sin caché), lo que lee es **todavía el documento about:blank**: 0 caracteres → `showUnavailable()`.
Al segundo clic FareHarbor carga en <3,5 s, el documento ya es cross-origin (inaccesible) y no salta.

Esa detección **nunca** puede ver un catálogo vacío real: FareHarbor siempre es cross-origin. Solo
produce falsos positivos. Guarda añadida: si `contentDocument` es accesible y su `location` es
`about:blank`, no evaluar. 11.089 páginas; las 50 restantes usan una variante sin detección.

## ⚠️ MODAL v3 — determinista, sin temporizadores de "vacío"

Tras desplegar la guarda anterior el usuario reportó que iba PEOR (hasta 4 clics). Al reproducirlo
en vivo aparecieron dos cosas que el HTML no mostraba:

1. **La CSP bloqueaba `analytics.google.com`, `stats.g.doubleclick.net` y `ad.doubleclick.net`**
   (`connect-src` solo permitía `*.google-analytics.com`, el dominio antiguo). Todas las
   conversiones reparadas en esta sesión morían en el navegador con "Refused to connect".
   Nunca hubo error visible: la consola no la mira nadie. Añadidos a la CSP.
2. `index.html` ya tenía escrito *"la auto-detección de iframe vacío se removió — daba falsos
   positivos"*. Esa corrección se hizo una vez, en la portada, y nunca se propagó a las otras
   11.138 páginas con modal. **Cuando arregles algo en la portada, búscalo en el resto.**

Nueva `openFhModal` (una sola variante para las 11.139 páginas, antes había 8):
- `iframe.src=url` directo. Sin `about:blank` previo ni `requestAnimationFrame` (que no se
  ejecuta con la pestaña oculta y creaba la carrera de `onload`).
- `onload` solo oculta el spinner si `src` es la URL pedida.
- Sin detección de "catálogo vacío": FareHarbor es cross-origin, es físicamente imposible.
- A los 12 s sin `onload`: panel "está tardando → abrir en pestaña nueva" con **la misma URL**
  (atribución intacta). Antes mandaba a `/` con "Browse similar operators" — el cliente se
  perdía y la comisión también.

Queda el banner gris "Don't see availability? Browse similar operators" (11.205 páginas), que
sigue enlazando a `/`. Es una fuga de conversión manual; candidato a apuntar a la misma URL.

## ⚠️ OPERADORES MUERTOS EN FAREHARBOR ("Page not found" dentro del modal)

FareHarbor no avisa cuando un operador se da de baja o archiva un producto. La ficha sigue
viva en nuestro sitio, con su botón, y el cliente ve "Page not found" o un modal vacío.

### Cómo comprobarlo (desde una pestaña abierta en fareharbor.com, mismo origen)

- **Empresa:** `GET /embeds/book/{shortname}/items/` → 404 = empresa dada de baja.
  (`fareharbor.com/{shortname}/` devuelve "Company not found".)
- **Producto:** `GET /api/v1/companies/{shortname}/items/{id}/` → JSON. Campos que importan:
  - `is_archived: true` → muerto
  - `is_private: true` → **muerto para nosotros**: el embed de marketplace lo renderiza vacío
    aunque exista (verificado con captura)
  - `is_unlisted: true` solo → **vivo**, se reserva por enlace directo (verificado)
- **NO uses el estado HTTP de `/embeds/book/.../items/{id}/`**: devuelve 200 aunque el ítem
  no exista. Es una SPA que decide en el cliente.

### Límite de peticiones
FareHarbor bloquea con **WAF-429 tras ~3.400 peticiones rápidas**, sin `Retry-After`, durante
varios minutos. Ritmo seguro: ~6 workers con 150 ms de pausa y retroceso exponencial al 429.
Y **no navegues la pestaña mientras corre**: se pierde todo el estado en memoria (me pasó).

### Retirar un operador toca ocho sitios (script: /tmp/retire.py, guárdalo en tools/)
operators.json · operators-slim.json · operators-top.json · data/*.json · data/cat/*.json ·
slug-map.js y slug-map/*.js · la página .html (mover, no borrar) · redirect 301 a su zona
en vercel.json · sitemaps/*.xml · enlaces entrantes en tres formas (`rel-card`, lista
"Related operators" con separador `·`, `<li>` de "Highest rated"). Tras retirar: biyección
slug-map ↔ operators.json y cero `href` al slug retirado.

Ago 2026: 23 empresas muertas de 2.030 (103 operadores), entre ellas Miami Aqua Tours (11).

### Resultado del barrido completo (3 sep 2026)
- 2.030 empresas: **23 dadas de baja** → 103 operadores
- 10.964 productos: **118 archivados + 136 privados + 3 inexistentes** = 257
- **Total retirados: 360 de 11.076 (3,3%)**. operators.json queda en 10.716, biyectivo con slug-map.js.
- Cada uno tiene redirect 301 a su zona (la del **breadcrumb JSON-LD**, no el primer enlace
  `-activities` de la página: ese suele ser el menú y mandaba 141 fichas de St. Augustine,
  Charleston o Galveston a Miami).
- Logs con ids, slugs y zona en `retired/_log_*.json`. HTML original en /tmp/retired (no versionado).
- Script: `tools/retire-operators.py <ids.json> <motivo>`.

**Esto hay que repetirlo periódicamente** (mensual): los operadores se dan de baja sin avisar.
El script de comprobación corre desde una pestaña en fareharbor.com; ~20 min a ritmo seguro.

## "Atrás" no retrocedía — el iframe del modal llenaba el historial

Asignar `src` a un iframe **ya existente** añade una entrada al historial de sesión. El modal
lo hacía dos veces por reserva (abrir = URL, cerrar = `about:blank`), más las navegaciones
internas de FareHarbor. Al pulsar Atrás el navegador deshacía el iframe, no la página.

Modal v4:
- Cada apertura **crea un iframe nuevo** con `src` fijado antes de insertarlo (la carga inicial
  de un iframe nuevo NO crea entrada). Al cerrar se reemplaza por uno vacío: al descartar el
  iframe, sus entradas de historial desaparecen con él.
- `history.pushState({fhModal:1})` al abrir → **Atrás cierra el modal** (comportamiento estándar).
  El botón ✕ hace `history.back()`, y `popstate` desmonta. Sin bucles: `_fhHist` se apaga antes.
- Verificado en jsdom: abrir +1 entrada, ✕ la consume, Atrás con modal abierto lo cierra y la
  URL no cambia.

Regla: **nunca reutilices un iframe cambiándole el `src`** si te importa el botón Atrás.

## Modal en las landings dinámicas (312 páginas)

`miami-jet-ski-rentals` y otras 242 landings abrían FareHarbor con `target="_blank"`; 69
páginas de zona tenían el markup del modal sin su JS. Ahora las 312 llevan el paquete completo:
`<style id="fh-modal-style">` (de `boat-rentals-florida`) + bloque `FH_BOOKING_MODAL_v2` con
la función v4. El listener global en captura intercepta también los enlaces que el JS genera,
así que no hubo que tocar los generadores de tarjetas.

**Doble conteo evitado dos veces.** 143 de esas páginas ya tenían el handler global de
conversión (el bloque multilínea `gtag('event','conversion',{`). En ellas el bloque del modal
va **sin** la llamada a `trackBookNow`. La primera pasada solo limpió 91: mi regex no cruzaba
el salto de línea de la variante en español. Comprobación: `PRE && '_fhp='` debe dar 0.

## El enlace de referral modelo (ago 2026)

    https://fareharbor.com/embeds/book/{sn}/items/{id}/?asn=fhdn&asn-ref=miamistylerentals&ref=miamistylerentals&bookable-only=yes&full-items=yes&marketplace=yes&flow=no&branding=no

`branding=no` se añadió a todas las superficies (12.113 estáticos, 17.770 en datos, 43.680
apariciones en HTML/JS, las 2 plantillas y `_OP_LINK_C`). No afecta a la comisión — la
atribución la llevan `asn`, `asn-ref` y `ref` — pero es el modelo que da FareHarbor.

**Trampa al añadir un parámetro en masa:** `_OP_LINK_A='https://fareharbor.com/embeds/book/'`
es un PREFIJO, no un enlace. Un regex de "URL de FareHarbor" lo captura y le cuelga
`?branding=no`, y la portada genera `…/book/?branding=nowalksnyc/items/…` — rota. Excluye
siempre las constantes `_OP_LINK_A/B/C` y `LINK_TPL`, y verifica en runtime (`brand.js`), no
solo en el HTML.

## Fichas de operador: `Product` + `TouristTrip` (ago 2026)

10.682 fichas pasaron de `TouristAttraction`/`LocalBusiness` a `["Product","TouristTrip"]`, el
tipo que activa el rich result de precio + estrellas (el que usa GetYourGuide).

Estructura: `name, url, description, image, sku, brand, aggregateRating, offers`.
- `sku` = `shortname-itemid` (la clave estable).
- `offers.url` = el enlace de reserva con atribución; `offers.price` del propio nodo o de `operators.json`.
- `geo` y `address` NO son propiedades de `Product`: van dentro de `offers.availableAtOrFrom`
  (`Place`), que sí es válido. `priceRange` y `areaServed` se eliminan por la misma razón.
- Las 131 landings de categoría ya eran `Product` con `AggregateOffer`; no se tocan.
- 916 fichas no tienen `aggregateRating` porque no tienen rating en los datos. Product sigue
  siendo válido solo con `offers`; no se inventa rating.

Tras desplegar: pasar 3–4 fichas por la prueba de resultados enriquecidos de Google y vigilar
en Search Console → Mejoras → "Fragmentos de producto".

## El aviso de cookies salía dos veces

La portada tenía DOS banners: `cookieBar` (viejo: guarda '1'/'0', no hace nada más) y
`cookie-banner` (nuevo: alimenta Consent Mode v2 con `gtag('consent','update')`, aria, enlace a
/privacy). Compartían la clave `cookie_consent`, así que en la primera visita salían los dos.

Peor que la duplicidad: quien aceptó con la barra vieja tenía `'1'` guardado. El lector nuevo
solo entiende `all`/`analytics`/`reject` → no reaplicaba el consentimiento **y** el banner
tampoco volvía a preguntar. Analítica denegada para siempre en esos navegadores, en silencio.

Corregido: barra vieja eliminada en ambas portadas; valores heredados migrados al leer
(`'1'`→`all`, `'0'`→`reject`); el banner solo da por válido uno de los tres valores conocidos;
`es/index.html` recibió el banner traducido Y el bloque de Consent Mode que solo tenía la inglesa.

Pendiente de decisión: **solo las dos portadas tienen Consent Mode**. Las otras 11.544 páginas
cargan gtag sin puerta de consentimiento. Es una inconsistencia legal (GDPR/CCPA) más que
técnica; unificar significa poner el bloque de consent default + banner en todas.

## SEO ago 2026 — cuatro piezas nuevas

**Títulos.** 2.040 títulos >65 chars recortados por plantilla: `Nombre · Ciudad (4.8★, N reviews)`;
sin "Book Now", sin estado. 59 quedaron duplicados al recortar → desempate por precio y reseñas;
16 parejas casi idénticas (mismo nombre, precio y ciudad) reescritas a mano. Hoy: 0 >65, 0 dup.
**Trampa:** recortar por longitud crea duplicados y "…" feos (`· Au`, `ack)`). Verifica siempre
unicidad Y estética tras un recorte masivo.

**FAQ "People Also Ask".** 323 páginas (106 zonas + 217 landings) llevan como PRIMERA pregunta
"What are the best-rated activities in X?" con los 5 mejores operadores enlazados (≥4.5★ y ≥20
reseñas, ordenados por rating y reseñas), en HTML y en FAQPage. 1.603 enlaces internos nuevos.
25 landings sin 3 candidatos que cumplan el umbral se quedaron fuera: no se baja el listón.

**Landings de localidad** (`tools-gen-localities.py`). 60 páginas `/{localidad}-activities` desde
el campo `zl` (localidad real del operador), solo con ≥15 operadores y sin página previa.
Tarjetas horneadas (≤48, por rating·log(reseñas)), chips de categoría, FAQ top-5, ItemList +
BreadcrumbList + FAQPage, modal y trackBookNow. Enlazadas desde su zona ("Browse by town") y en
`sitemaps/localities.xml`. 4 reglas de vercel.json que tapaban esos slugs (destin, tampa,
key-west, fort-lauderdale) retiradas. Regenerar tras cambiar operators.json.

**Paginación horneada** (`tools-gen-pagination.py`). 33 zonas con >60 operadores → 190 páginas
`/{zona}/2 … /N`, 50 por página, canónica propia, `rel=prev/next`, ItemList con posiciones
globales. La página 1 es la de zona (recibe la nav + `<link rel=next>`). `sitemaps/pagination.xml`.
Fichero `zona.html` + directorio `zona/` conviven con cleanUrls; `trailingSlash:false` normaliza.

Recuento tras esto: 11.436 páginas HTML (10.916 raíz + 182 es + 88 blog + 60 localidades + 190 paginación).

## Auditoría de cierre (sep 2026) — lo que la batería encontró tras el trabajo SEO

- **Volví a cometer el fallo del apóstrofo** en los dos generadores nuevos: `esc(name).replace("'","\\'")`
  no escapa nada porque `esc()` ya convirtió `'` en `&#x27;`; el navegador lo decodifica y el
  `onclick` queda roto. Orden correcto: **primero escapar para JS (`\` y `'`), después para HTML.**
  20 handlers rotos en 6 páginas nuevas; regenerado, 10.855 handlers válidos.
- `<style id="fh-modal-style">` duplicado en 139 páginas ES (la referencia ES ya lo traía dentro
  del bloque del modal y yo lo antepuse otra vez). Retirado el segundo.
- Un "Similar in Space Coast" enlazaba a una ficha inexistente (operador borrado). Eliminado.
- 360 fichas borradas respecto a HEAD, todas con redirect a su zona y sin enlaces entrantes:
  consolidación de duplicados. El maestro `slug-map.js` quedó en 10.716 (antes 11.076), sin
  slugs huérfanos. Es coherente, no una pérdida.
- Falsos positivos ya conocidos que reaparecen en cada batería: el prefijo `_OP_LINK_A` de las
  portadas, `ref=jhondoyle` en partners, "valor 0" en CTAs de portada sin precio, y rewrites
  con destino `/` (la home).

## Retirada de slingshot Miami — slingshotmia.com gana la canibalización (sep 2026)

Decisión de negocio: en "slingshot rental miami" y variantes gana **slingshotmia.com** (margen
directo), no el marketplace (comisión). GSC confirmó que la posición media de slingshotmia pasó
de ~7 a ~28 justo cuando el marketplace se expandió.

Retirado del marketplace:
- **8 páginas** borradas: las 7 de slingshot Miami/Broward + `es/miami-slingshot-rentals`.
- **9 redirects 301** a slingshotmia (los dos slugs equivalentes van a su página homóloga:
  `/6-seaters-slingshot-polaris-miami` → `/6-seaters-slingshot-miami`).
- **27 registros** (sl47–sl52) fuera de operators.json, slim, top, data/ y data/cat/.
- Slug-maps, sitemaps, chips de categoría en `miami-activities` (EN+ES) y enlaces internos.
- Portada: título `Jet Ski, Slingshot & Boat Rentals Florida` → `Jet Ski, Boat & Water Sports
  Rentals Florida`; "slingshots" fuera de metas y hero; los dos destacados de Miami Style
  Rentals ahora enlazan a slingshotmia.com (dofollow, sin `nofollow sponsored`).

**Lo que NO se tocó:** los 38 operadores de slingshot fuera de Miami (Galveston, West Florida,
Seattle, NE Florida, Palm Beach, San Diego, Myrtle). La retirada es geográfica, no de categoría.

**Error propio a recordar:** al borrar los `ListItem` del JSON-LD, mi patrón quitó el objeto
`item` pero dejó el envoltorio → `{"@type":"ListItem","position":11,"item": }`, JSON inválido en
23 páginas. Al eliminar un elemento de un `ItemList` hay que **quitar el ListItem entero,
renumerar `position` y recalcular `numberOfItems`** (regla 19). Reparado y verificado: 0 JSON-LD
rotos, 0 posiciones descuadradas en 11.428 páginas.

## El banner del modal mandaba a la portada (oct 2026)

"Don't see availability? **Browse similar operators**" enlazaba a `href="/"` en 9.943 páginas
(1.387 ya apuntaban a su zona). Aparece justo cuando el cliente duda: mandarlo a la portada es
perderlo. Banner nuevo en 11.330 páginas, con dos salidas:

- **"More in {Zona}"** → la zona real, sacada del `BreadcrumbList` (posición 2) de cada ficha.
  Sin autoenlaces (292 retirados) y respetando el idioma (74 páginas `/es` iban a la zona EN).
- **"Open booking in new tab ↗"** → `openFhModal` le fija la MISMA URL del iframe, con
  atribución intacta. Resuelve el caso real más común: el iframe tarda y el cliente cree que
  no hay disponibilidad.

Verificado en ejecución: `fhOpenNewTab.href === iframe.src`, con `ref`/`asn-ref`/`branding`
correctos, en fichas, landings y páginas ES.

## La home escondía el 60% del catálogo y mentía en los recuentos (oct 2026)

**Recuentos erróneos** en ambas portadas, horneados en momentos distintos y nunca resincronizados:
Cancún decía **7** operadores (reales 418), West Florida **299** (reales **1.576**), Florida Keys
**1.448** (reales 450), Orlando 499 (177), Palm Beach 479 (109). Corregidos los 8 `loc-card` y las
17 tarjetas de destino en EN, y los 10 de ES, leyendo cada `data/{zona}.json`.

**Filtro de zonas solo-Florida.** Los 22 botones del mapa eran de Florida + Punta Cana, mientras
14 destinos fuera de Florida superan los 200 operadores (San Diego 494, Hawái 491, Hilton Head
478, Charleston 468, Puerto Rico 466, Lake Tahoe 434, Cancún 418, Savannah 415, Austin 382,
Seattle 312, Cape Cod 305, Cabo 300, Galveston 280, Catalina 244). Añadidos los 14 (verificado:
los 14 códigos devuelven operadores en `operators-slim.json`), más una sección "Beyond Florida"
con sus tarjetas. "All Florida" → "All destinations".

**Decisión de marca:** se mantiene Florida en `<title>` y H1 (donde ya hay posiciones ganadas);
el resto del catálogo se hace visible sin repositionar la marca.

**Bug preexistente encontrado de paso:** el botón `gulf` no estaba en `SUBZONE_MATCH` ni era un
`zone`, así que devolvía cero. Definido como `naples + westfl` (1.838 operadores). `gainesville`
tenía 1 solo operador: botón retirado (la home ya ocultaba sola los chips vacíos).

## El mapa dejó de funcionar: CARTO ahora exige API key (oct 2026)

Las teselas `{s}.basemaps.cartocdn.com/rastertiles/voyager/` siguen devolviendo 200 pero con la
marca de agua **"API KEY REQUIRED carto.com/basemaps/apikey"** estampada encima. No hay error en
consola ni fallo de red: el mapa simplemente se ve inservible. Afectaba a **353 archivos**.

Sustituido por **Esri Dark Gray Canvas** (sin clave, ya permitido en la CSP porque el satélite
usa el mismo host):

    https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}

**⚠️ El orden de coordenadas es distinto:** CARTO usa `{z}/{x}/{y}`, Esri usa **`{z}/{y}/{x}`**.
Invertirlo no da error — muestra teselas del lugar equivocado. Verificado: 619 capas Esri, 0 con
el orden incorrecto. `subdomains` se elimina (Esri no los usa) y `maxZoom` baja a 16, que es el
máximo de Dark Gray Canvas. Atribución actualizada a Esri/HERE/Garmin/OSM.

## La cabecera se partía en dos filas entre 900 y 1300px

`.nav-links` solo se ocultaba por debajo de 900px, pero los 10 enlaces (Miami, Cancún, Punta
Cana, Puerto Rico, Cabo, Cozumel, San Diego, Blog, Reviews, Book Now) con `gap:28px` en
mayúsculas no caben hasta ~1300px. Entre medias la barra envolvía a dos filas y el selector
EN/ES y el botón Share acababan encima del contenido.

Arreglado: `nowrap` en `.nav-inner` y `.nav-links`, gap y tipografía reducidos por debajo de
1180px, y el punto de corte del hamburguesa subido de 900px a **1100px**. El `position:fixed`
sobre el hero es intencional y no se toca.

## Rating visible sobre el pliegue (oct 2026)

El 4,8★ con 246 reseñas existía en el JSON-LD y en el cuerpo, pero aparecía en el **carácter 786
del texto** — muy por debajo del pliegue en móvil, que es la mayoría del tráfico. En la primera
pantalla el cliente veía precio, ciudad y aforo; ninguna prueba social.

Añadido como primer elemento de la barra de datos en **9.761 fichas**, con el valor leído del
propio JSON-LD de cada página (0 descuadres). Las 926 sin `ratingValue` se quedan sin él: no se
inventa valoración.

**Cuatro variantes de marcado** para la misma barra, encontradas una tras otra al verificar:
`facts-bar` con `style="padding:0"`, `facts-bar` a secas, `facts-bar` con hijos sueltos, y
`facts-inner` con `fact-icon`. Cada pasada parecía completa hasta volver a contar. Al tocar un
componente a escala, **cuenta cuántas páginas deberían tenerlo y compara**, no te fíes de que la
primera sustitución cubra todo.

## El mapa perdía tu encuadre al cambiar de categoría (oct 2026)

`updateMapMarkers()` reencuadraba el mapa en **cada** cambio de filtro. Con la zona en "all", el
usuario hacía zoom a Miami, pulsaba "Snorkel" y el mapa saltaba al bbox de Florida entero
(`fitBounds([[24.4,-87.6],[31.0,-79.8]])`). Inutilizaba el mapa como herramienta de exploración.

Arreglado distinguiendo quién movió el mapa:
- `_userMovedMap` se activa en `dragend`/`zoomend` **solo si el movimiento no fue nuestro**
  (contador `_progMove`, que `_mapProg()` incrementa alrededor de cada `setView`/`fitBounds`
  propio y decrementa a los 600 ms).
- Con la bandera activa, `updateMapMarkers` no reencuadra → **cambiar de categoría respeta la vista**.
- `filterZone()` pone la bandera a `false`: **cambiar de zona sí reencuadra**, que es lo esperado
  cuando el usuario pide ir a otro sitio.

Verificado con un Leaflet simulado que registra cada reencuadre: 0 al cambiar de categoría tras
mover el mapa, 1 al cambiar de zona.

**Nota de método:** el parche a `es/index.html` rompió el JS a la primera (sustituciones encadenadas
sin comprobar). Restaurado de copia y rehecho **paso a paso con `node --check` después de cada
sustitución**; solo se escribe el fichero si el último paso valida.

## La home abre en Miami, ordenada por calidad con el agua primero (oct 2026)

Antes: filtro en "All destinations" (contador 10.710) pero mapa y lista mostraban solo barcos de
Miami **por precio ascendente** — un crucero de $16 y once barcos a $100 (precio de relleno).
Mapa, lista y contador decían cosas distintas.

Ahora: `activeZone = 'miami'` por defecto (botón Miami activo). Orden por defecto =
`rating × log10(reseñas+1)`, y con categoría "all" las categorías de agua van primero
(boat, jetski, yacht, sunset, watersports, snorkel, fishing, kayak, airboat, jetcar). Sin
priorizar agua, las 12 primeras eran tours de donuts y paseos a caballo: bien valorados pero
fuera de marca para "Jetski & Boat Rentals".

Verificado ejecutando: home → Miami, 428 operadores, 12 primeras todas de agua; `?zone=hawaii`
sigue mandando (Hawaii, 491); "All destinations" → 10.710 con el mismo orden; los órdenes por
precio/rating/reseñas no cambian.

`es/index.html` tiene identificadores corrompidos por la traducción (`activeOrdenarBy`,
`getFiltrared`, `updateMapaMarkers`, `initMapa`, `compareLista`). Son coherentes dentro del
fichero y funcionan; no renombrar sin probar. **Usa patrones que no dependan de esos nombres.**

## Navegación de la home reorganizada (oct 2026)

Había **cinco sitios para elegir destino** (7 enlaces sueltos en la barra, 36 botones de zona y
tres secciones de tarjetas: "37 Top Destinations", "Florida's Top Activity Hubs" y "Beyond
Florida"), 73 controles antes del primer resultado y **dos secciones de FAQ**.

1. **Barra:** los 7 destinos sueltos (que incluían Punta Cana con 87 y no Hawái con 491) pasan
   a un desplegable **"Destinations ▾"** en tres columnas — Florida / Resto de EE. UU. / México y
   Caribe, 6 por grupo — más Miami directo, Blog, Reviews y Book Now. Hover en escritorio, clic
   en táctil, cierra al pulsar fuera. El menú móvil usa los mismos grupos (4 por grupo).
2. **Una sola sección de destinos** (`#destinations`): los **37** destinos con ≥40 operadores
   (justo los que promete el titular), agrupados en las mismas tres regiones con recuentos reales.
   Retirados la rejilla `hp-zones-grid` de `hpAuthority` y la sección "Beyond Florida".
3. **Filtros compactos:** 8 zonas visibles (All, Miami, Broward, Keys, West Florida, Orlando,
   Hawaii, Cancún) + selector "More destinations…" con las 27 restantes; 8 categorías de agua +
   "More categories…" con 13. Los botones ocultos **siguen existiendo** (clase `zone-extra`/
   `cat-extra`): el selector les hace `.click()`, así toda la lógica de filtros queda intacta.
4. **Una sola FAQ** con 13 preguntas, y el `FAQPage` JSON-LD reconstruido **idéntico** a lo
   visible (antes declaraba 11 preguntas de las que 4 no aparecían en la página — Google exige
   que coincidan). Reescrita honestamente "Are these prices the best available?": al reservar
   pagas el precio del operador sin recargo; el precio de la tarjeta es orientativo. Retirada la
   de "actividad más barata" (cifras inverificables). "¿Qué zonas de Florida cubren?" → 37 destinos.

Scripts en `tools-navbuild/` (build.py, faq.py, tabs.py, extra_en/es.json). Cada paso valida
JS con `node --check` y JSON-LD antes de escribir.

## Home: solo actividades de Miami por defecto (14 oct 2026)
- 17 productos de Key West (day trips / "from Key West") estaban etiquetados `zone: miami`; movidos a `keywest` en operators*.json, data/miami*.json → data/keywest*.json, data/cat/snorkel.json y slug-map/miami.js → slug-map/keywest.js. Miami = 411, Florida Keys = 467. Backups en /tmp/bk_kw (sesión).
- Contadores de categorías (`updateCatCounts`, EN/ES) ahora cuentan dentro de la zona activa y se recalculan en `filterZone`. Una pestaña activa nunca se oculta aunque su conteo sea 0.
- Chips de categoría del mapa (SPRINT 14, solo EN): `applyMapCatFilter` usaba todos los operadores del país → el mapa saltaba a otras zonas. Ahora usa `zoneOpsLocal()` (respeta `activeZone`); conteos vía `window._mpChipCounts()`.
- Pendiente (no tocado): fichas de esos 17 productos aún con breadcrumb/"Similar in Miami"; páginas de paginación de Miami/Keys (rerun `tools-gen-pagination.py`).

## Modal de reserva: carga lenta de FareHarbor (16 oct 2026)
- Medido en producción: el iframe de FareHarbor tarda ~9 s en frío (primera visita: ~450 KB de JS de FareHarbor + Stripe y ~18 dominios de terceros) y 2–3 s con caché. El retraso es del lado de FareHarbor; los enlaces y parámetros son correctos.
- Bug: la barra "Don't see availability? / Open booking in new tab" estaba dentro de `.fh-modal-body`, tapada por el iframe y el spinner (ambos `position:absolute`). Invisible en 11.333 páginas. Ahora es `<div class="fh-modal-foot">` hijo directo de `.fh-modal-card` (pie fijo y oscuro, siempre visible). Se añadió a 3 páginas ES que no la tenían.
- El temporizador de 12 s que ocultaba el iframe y mostraba "taking a while" (aunque fuera a cargar) se sustituyó: a los 5 s aparece bajo el spinner el enlace `.fh-slow` "Still loading… open booking in a new tab ↗" / "Sigue cargando…", sin ocultar el iframe. Se elimina al reabrir el modal.
- Backup: /tmp/bk_fhmodal.tgz (sesión). Script: /tmp/fhpatch.py (idempotente: salta si ya hay `fh-modal-foot`).
- Móvil/tablet (táctil y ancho < 1100 px): `openFhModal` ya no abre el iframe; navega a página completa de FareHarbor en la misma pestaña, añadiendo `back=<url actual>`. Verificado en producción (16 oct): el botón Atrás del navegador vuelve a la home con la misma zona y scroll; la ✕ ("Close") de FareHarbor NO regresa al sitio en página completa. Es el mismo criterio que usa el Lightframe oficial de FareHarbor (`!(touch && width<1100)`). Los parámetros de referido no cambian; la conversión `trackBookNow` y el evento `book_now_click` (con `booking_mode:'fullpage'`) se disparan antes de navegar (150 ms de margen). Script: /tmp/fhmob.py.
- Precarga por hover (escritorio, solo `pointerType==='mouse'`): si el cursor se queda 200 ms sobre un enlace de FareHarbor, `_fhLoad(url)` carga la reserva en el iframe del modal (aún oculto). Al hacer clic se reutiliza ese mismo iframe (no recarga). Máximo 6 precargas por página; pasar el cursor rápido no precarga; con el modal abierto no se precarga. Medido en producción: precargado → calendario ~1 s tras el clic; sin precarga → ~4 s (con caché de FareHarbor). Ganancia real ≈ el tiempo que el cursor estuvo encima antes del clic.
- Móvil: la espera antes de navegar a FareHarbor bajó de 150 ms a 40 ms. La conversión de Google Ads sale por `fetch` con `keepalive` ~20 ms después de `trackBookNow`, así que sobrevive a la navegación.
- Estado del modal en `window._fhSt = {url, iframe, loaded, open}`; `_fhTeardown` pone `open=false`. Script: /tmp/fhfast.py. Backup previo: /tmp/bk_fhfast.tgz.

## Navegación y confianza (16 oct 2026)
1. **Prueba social inventada eliminada** (143 páginas): toasts "X from Y just booked…" / "acaba de reservar" (121 páginas de zona + home EN/ES + XTREME Punta Cana), franja "🔥 N people booked … in the last 24h" (aleatoria), contador "N booked today" de la home (aleatorio, `animateCounter()` queda como no-op), "N people viewing operators right now" (aleatorio), y "N booked this week / N viewing now" de 32 fichas (aleatorios). Regla: **no mostrar actividad de clientes que no venga de datos reales** (FTC / políticas de Google Ads). El "⭐ 4.7 avg rating" se mantiene: es la media real (4,71 global; Miami 4,70). Backup: /tmp/bk_nofake.tgz (sesión).
2. **Key West cerrado**: las 17 fichas movidas apuntan a Florida Keys (breadcrumb visible + BreadcrumbList, "← All Florida Keys Operators", "More in Florida Keys"). Se quitaron sus tarjetas de "Similar Experiences in Miami" en 40 fichas de Miami y de biscayne-bay-wildlife-encounter; top-5 de miami-snorkeling-tours (EN/ES, lista visible + FAQPage) recalculado solo con Miami. Regenerados `tools-gen-localities.py` y `tools-gen-pagination.py` (Miami 411 → 9 páginas; Keys 467 → 10 páginas; Broward 303); bloque "All N operators" de la página 1 actualizado; "📍 Miami 450+" → "400+" en tarjetas de zonas relacionadas.
   - **Al regenerar**: el modal se copia de `sea-ray-46-miami.html`, así que su pie dice "More in Miami". Tras cada regeneración hay que restaurar el enlace "More in {zona}" de cada página (script usado: /tmp/footfix.py con snapshot /tmp/foot_snap.json).
   - Bug corregido en `tools-gen-localities.py`: los chips de categoría podían enlazar a una ficha de operador cualquiera (p. ej. "Jet Ski" → un day trip a Key West). Ahora solo landings de categoría (`OPSLUGS` excluidos), la más corta primero; si no hay, la página de zona.
3. **Home, fase 1 de carga**: además de `operators-top.json` se pide `/data/{zona}.json` de la zona inicial (por defecto Miami, 24 KB gzip, con `<link rel="preload">`), así la lista inicial sale completa (411) en vez de 58 hasta que llega el dataset completo. Alias `keys` → `keywest`; subzonas sin archivo propio (destin, tampa…) siguen con top.
4. **Filtros en la URL** (home EN/ES): `_syncFilterUrl()` envuelve `renderCards` y escribe `?zone=` (si no es Miami), `?cat=` y `?q=` con `history.replaceState`, conservando otros parámetros (utm…). Al volver atrás o compartir el enlace se restauran con el lector de parámetros existente.
5. **Textos iniciales**: "Showing 411 operators"; hero y CTA móvil "10,700+" (dato real: 10.710) y solo se sustituyen por el número exacto cuando llega el dataset completo (antes saltaba 652 → 1.432 → 10.710). CTA móvil ES traducido.

## Textos veraces (16 oct 2026, tarde)
- **129 fichas de Miami** (tour, segway, villa, walking_tour, culinary, airboat…) tenían una plantilla inventada: "Discover Miami on this … South Beach, Wynwood, Little Havana, Bayside", etiquetas (Wynwood/South Beach), "Highlights" (Miami landmarks, Wynwood Art District…), "What's Included" (Bilingual guide, entrance fees) y "Max Guests" (10 en 127 de 129 = valor por defecto). Ahora: descripción solo con datos reales (nombre, tipo, dirección del anuncio, rating y nº de reseñas) y remite al calendario para precio/inclusiones; etiquetas reales (tipo, ciudad, ⭐, reserva instantánea); se quitaron Highlights, What's Included y Max Guests. Para `cat: tour` se usa "experience" (la categoría agrupa fiestas, shows, etc.). Lista: /tmp/disc.txt; backup /tmp/bk_desc.tgz (sesión).
- **Home EN/ES**: "11,000+" → "10,700+" (dato real 10.710) en meta, og/twitter, JSON-LD, hero, hechos y FAQ; "Compare 652 …" del ItemList → "Compare 10,700+ …".
- **XTREME Punta Cana**: "⚡ Limited Special Offer / Oferta especial Limited" sin oferta real → "💵 Pay at pickup · No online payment / Pagas al recoger · Sin pago online" (dato que ya figura en la página); mensaje prellenado de WhatsApp sin "vi la oferta especial".
- **Pendiente de datos**: `price` = 50 en 4.358 de 10.710 operadores (118 de estas 129 fichas) y `pax` = 10 por defecto: parecen valores de relleno. Mientras no haya precios reales, "From $50" puede no ser cierto.

## Precios por defecto ocultos (17 oct 2026)
- Diagnóstico: casi todos los `price` eran valores por defecto por categoría (tour 50 en el 90 %, fishing 150 en el 92 %, boat 95/150/100/65, bikerental 35/50/45, kayak 55 en el 100 %, etc.). Regla usada: un valor es "por defecto" en su categoría si aparece ≥ 40 veces, o ≥ 10 veces y ≥ 20 % de la categoría; además cualquier `50`. Resultado: 10.383 de 10.710 operadores pasan a `price: 0` (= desconocido); quedan 327 precios que no coinciden con esos patrones (pueden ser reales, sin garantía).
- Datos: `price` → 0 en operators.json, operators-slim.json, operators-top.json, data/*.json y data/cat/*.json. Lista de ids y valores originales: tools-data/price-defaults-2026-10-17.json (permite revertir).
- JS (265 páginas): todos los renderizadores muestran "See prices" / "Ver precios" cuando `price` es 0 (antes algunos caían a `$100` o `$50+` por defecto); ordenar por precio deja los desconocidos al final; comparador ignora desconocidos para "mejor precio"; "Contact for pricing" → "See prices".
- HTML horneado (~11.000 páginas): tarjetas "From $X"/"$X+" atribuidas a un operador desconocido → "See prices"; fichas: dato "From", "Per person" → "Live price in calendar", meta descriptions sin "from $X", frases "Booking starts from $X." → "Prices are shown live in the booking calendar.", "is bookable starting from $X." → "is bookable online."; JSON-LD: se quitó `offers` (Offer con precio por defecto) de 10.386 fichas y `AggregateOffer` de 232 landings (Product sigue válido con aggregateRating); landings sin "from $X" en título/meta/descripciones; stats "From $X" con valor por defecto eliminados. Home: "Starting From $4" → "4.7★ Avg Rating".
- **Al regenerar** con los generadores: `python3 tools-gen-localities.py && python3 tools-gen-pagination.py && python3 tools-fix-modal-foot.py` (el último es nuevo y deja el "More in {zona}" correcto sin necesidad de snapshot).
- Valor de conversión: el seguimiento (`data-fh-price`, `trackBookNow`) usa `price||100` en las tarjetas JS, así que las reservas de operadores sin precio se registran con valor 100 en Google Ads (antes 50/95/150 según la categoría por defecto). Las fichas horneadas conservan su valor anterior en `data-fh-price`.
- Para recuperar precios reales hace falta el export/API de FareHarbor; al cargarlos, sustituir el 0 por el precio real y volver a generar.

## Contenido de plantilla y "free cancellation" (17 oct 2026)
- **Secciones inventadas eliminadas** (script: `tools-data/strip_template_sections.py`): "Highlights" en 8.397 fichas (357 variantes genéricas por categoría), "What's Included" en 6.781 fichas (solo se conservan 5 listas que aparecen en ≤2 páginas y parecen específicas: Canelo Tours Punta Cana, jet car Tampa) y el dato "Max Guests: 8" en 4.498 fichas (valor por defecto).
- **"Free cancellation" sustituido** (script: `tools-data/fix_cancellation_claims.py`, ~57.000 frases en ~11.200 páginas): cada operador de FareHarbor tiene su propia política y no tenemos el dato. Textos nuevos: "Clear Policies — Cancellation terms shown before you pay", "🔄 Cancellation policy shown at checkout · Instant confirmation", dato "Cancellation terms at checkout", FAQ "Cancellation terms vary by operator…"; en meta descriptions y JSON-LD simplemente se quitó la promesa. Se conservan textos que ya eran honestos ("Free cancellation policies are operator-specific but visible…", 797) y las políticas concretas escritas a mano en fichas como island-boat-adventures. Quedan ~320 menciones sueltas de cola larga.
- Generador: `tools-gen-localities.py` ya no escribe "Most operators offer free cancellation 24–48h"; `tools-navbuild/faq_en.json` actualizado.
- Backup previo de todo el HTML: bk_allhtml_pre_sections.tgz en la carpeta de trabajo de la sesión (no en el repo).

## SEO de plantilla (17 oct 2026, tarde)
- Títulos: 0 de más de 65 caracteres visibles (la cifra de 195 de la auditoría contaba entidades HTML como `&amp;`).
- Meta descriptions: 76 recortadas a ≤160 (por frase, o por palabra + "…"; script `tools-data/trim_meta_descriptions.py`) y 23 que terminaban truncadas en "..." ("top-rated by v...") cerradas en la última frase completa. Hoy: 0 de más de 165.
- Bug corregido en el paso de landings de precios (`tools-data/bakedprice.py`): `from $N.` al final de frase no se detectaba; 630 frases más quitadas en 222 landings (p. ej. "Book West Florida snorkeling tours from $65.").
- Imágenes: 87 referencias a `www.filepicker.io/api/file/…` (dominio antiguo de Filestack) → `cdn.filestackcontent.com/…` en HTML y en los JSON de datos (comprobado que el CDN sirve las mismas imágenes y los mismos parámetros `/convert?…`).
- Nota: tools-data/bakedprice.py, ownres.py y jsprice.py son copias de los scripts usados; leen /tmp/bkd/operators.json (datos originales) que no persiste — para reutilizarlos, extraer antes los precios originales de tools-data/price-defaults-2026-10-17.json.

## Precios reales desde FareHarbor (GitHub Actions) — 17 oct 2026
- Vercel Sandbox no está permitido en esta cuenta (403) y el entorno local no llega a fareharbor.com, así que la extracción corre en **GitHub Actions** (repo público acostajean0000-svg/miami-jetski).
- Endpoint: `https://fareharbor.com/api/embed/{empresa}/price-preview/per-item/v2/?asn=fhdn&item_pks=…&include_breakdown=yes` (el mismo que usa el calendario; no está en las rutas prohibidas de robots.txt, que sí excluye /embeds/book/ y /api/v1/). Lotes de 40 items por empresa → ~2.022 peticiones para 1.992 empresas / 10.694 items, 1 cada ~1,5–2,5 s (≈1–1,5 h). Reanudable.
- Precio "desde": el menor tipo de cliente que no sea niño/infante/senior/tasa/propina/extra (si solo hay de esos, el mayor; nunca una tasa de $1–2). Es el precio de la próxima fecha disponible, sin impuestos ni tasas de reserva.
- Archivos: `tools-data/fh_build_items.py` (lista de items desde operators.json), `tools-data/fh_price_sync.py` (extracción). Workflow: `.github/workflows/fh-price-sync.yml`, autocontenido (lleva los dos scripts dentro; solo necesita operators.json del repo). Se crea desde la web de GitHub (Add file → Create new file; no se sube con la sincronización para no arriesgar el push por permisos de workflows). Salida: artefacto "fh-prices" (prices.json / prices.csv) y rama `fh-prices`; no toca main.
- Para aplicar: copiar prices.json a tools-data/ y aplicar a datos + páginas (pendiente de escribir `fh_apply_prices.py` con los resultados reales).

## Precios reales cargados (17 oct 2026, noche)
- Ejecución #1 del workflow "FareHarbor price sync": 2 h, 7.576 items con precio (USD 7.021, MXN 508, EUR 24, AUD 15, CAD 8). Archivo: `tools-data/fh-prices-2026-10-17.json` (+ .csv).
- Regla aplicada: precio solo si viene de FareHarbor, en USD y ≥ $8 (descarta "Basket $1", "Virtual Tip Jar", etc.). Las monedas no USD quedan como "See prices" (pendiente: mostrar MX$ si se quiere). Los 327 precios que habíamos conservado se sustituyen por los de FareHarbor; solo 51 coincidían ±10 %.
- Resultado: **6.948 de 10.710 operadores con precio real**; 3.762 con "See prices".
- Aplicación (en este orden):
  1. `python3 tools-data/fh_apply_data.py tools-data/fh-prices-AAAA-MM-DD.json` (todos los JSON de datos; entiende enlaces largos y cortos `empresa/id`).
  2. `python3 tools-gen-localities.py && python3 tools-gen-pagination.py && python3 tools-fix-modal-foot.py`
  3. `python3 tools-data/fh_apply_html.py run` (fichas: dato "From", recuadro de reserva, barra móvil y Offer en JSON-LD; tarjetas con atribución estricta — mismo operador antes y después del precio, o dentro de su enlace).
  4. `python3 tools-data/validate_site.py 240`
- Verificación: 6.948/6.948 fichas con precio lo muestran; 0 fichas sin precio muestran uno; 30.618 tarjetas relacionadas, 10.848 tarjetas de listado y 5.534 recuadros de reserva comprobados contra los datos sin errores.
- Para refrescar: Actions → FareHarbor price sync → Run workflow (≈2 h), descargar el artefacto y repetir los pasos 1–4 (mensual recomendado).
- Pendiente de decisión: la tarjeta destacada de Miami Style Rentals en la home dice "From $100"; FareHarbor da $160 para "1 Hour Rent" (item 326919).

## Auditoría de navegación (17 oct 2026)
- Enlaces internos: 0 rotos en 129.908 enlaces de 11.440 páginas (script `tools-data/check_links.py`, emula redirects → archivos → rewrites de vercel.json). slug-map maestro (10.710) y por zona (14.274): todos con página. Sitemap: 11.499 URLs, 0 rotas, 0 que redirigen.
- En vivo (escritorio y móvil emulado): menú Destinos abre/cierra, pestañas de zona/categoría filtran bien y escriben la URL, búsqueda con sugerencias, mapa (Esri) con marcadores, modal de reserva abre/cierra y el botón Atrás lo cierra, 404 con enlace a Home, menú hamburguesa (15 enlaces), sin desborde horizontal; sin errores JS propios en consola.
- Corregido:
  - Botón "Book Now" del menú superior de las 10.636 fichas llevaba a la home (`/#fh-avail`); ahora baja al calendario de la propia ficha (`#fh-avail`).
  - Estado vacío en la home (EN/ES): si los filtros no dan resultados (p. ej. buscar "kayak" con la categoría Boats), se ofrecen botones "See N in all categories / in all destinations / Clear search".
  - Cifras de operadores infladas en títulos, meta, h1 y texto principal de 50 páginas de zona (p. ej. Miami "449+" → "410+"): ahora redondeadas hacia abajo a partir de data/{zona}.json.
  - "43 destinations" → "37 destinations" en la home (coincide con "All 37 destinations" del menú; 43 incluía zonas con < 40 operadores).
  - Home ES: título SEO ("Florida WaterSports" → "Alquiler de Jet Ski, Barcos y Tours en Florida | Reserva Online"), contador "Mostrando N operadores", orden, filtros, "Destacado", "Ver detalles", "Preguntas frecuentes", CTA final y pie traducidos.
  - Se quitó la barra duplicada "⭐ 4.7 · Instant booking" bajo el hero (repetía la franja de confianza) para acortar el scroll en móvil.
- **Reseñas de plantilla eliminadas** (script `tools-data/remove_fake_reviews.py`): bloque "What Recent Customers Say" de 9.750 fichas (174 textos y 13 autores repetidos con "verified booking"), sección "What Our Customers Say" de la home EN/ES y sus 4 enlaces "Reviews/Opiniones" del menú. No hay Review en JSON-LD. Se conservan, pendientes de confirmar con cada cliente, las reseñas de XTREME Punta Cana (EN/ES, "4.8/5 en Google y TripAdvisor") y Miami Bloom Bar.

## SEO "jet ski rentals Miami" (18 oct 2026)
- Hub EN `/miami-jet-ski-rentals` (script `tools-data/seo_jetski_miami.py`, idempotente) y ES `/es/miami-jet-ski-rentals` (`tools-data/seo_jetski_miami_es.py`):
  - Título "Jet Ski Rentals Miami (2026): Compare 19 Operators & Prices" / "Alquiler de Jet Ski en Miami (2026): 19 operadores y precios"; meta con precio real desde $120; H1 "Jet Ski Rentals in Miami".
  - Conteos reales (19, antes "20"/"21"); tabla HTML comparativa (empresa, producto, zona, precio "desde" de FareHarbor con fecha, rating, botón Book) — visible sin JavaScript.
  - Guía nueva: dónde montar (Biscayne Bay/Bayside, Miami Beach–Haulover–Sunny Isles, Key Biscayne), normas de Florida (18 para alquilar, 14 para conducir, Boating Safety ID/certificado temporal para nacidos desde 1-ene-1988, chaleco no inflable + cordón, nada de noche, zonas de manatíes) con enlace a myfwc.com, y consejos.
  - FAQ reescrita con datos reales (precio $120–$165, mediana $142.50) y FAQPage idéntica; Product+AggregateRating agregado (no válido para listas) sustituido por ItemList de los 19 operadores.
  - Palabras visibles: 724 → 1.546 (EN).
- Canibalización interna: fichas con nombres genéricos ("Jet Ski Rentals", "Jetski Rentals", "Jet Ski Rental") ahora llevan la empresa en título/og y H1 ("Jet Ski Rentals by Flow VIP · Miami Beach"), así no compiten con el hub por la consulta exacta.
- Enlazado: `/miami-activities` (EN) no enlazaba al hub; añadido bloque "Browse Miami by category". Anclas "Compare all 21…" → 19.
- Zonas (todas): cifras de héroe/pie infladas corregidas, "From $5/hr" → mínimo real de FareHarbor, "🔥 Weekends sell out fast" → "📅 Weekends are the busiest…", "operadores in" → "operadores en".
- Barra fija "Free cancellation · Instant confirmation" (129 páginas EN, 98 ES) → "Live prices · Instant confirmation" / "Precios en vivo · Confirmación inmediata".
- Sitemap: lastmod 2026-10-18 para el hub y miami-activities (EN/ES).
- Pendiente fuera de este sitio: slingshotmia.com/jet-ski-rentals-miami compite por la misma consulta (dueño común).

## Socios destacados: Bruschi y Altamar (27 oct 2026)
- Los barcos de **Bruschi Boat Rental** (`bruschiboatrental`) y **Altamar** (`altamartrade`) van primero: 17 en Miami (16 barcos + 1 yate) y 3 en Fort Lauderdale.
- Cómo: `tools-data/pin_partners.py` los pone al principio de todos los JSON de datos (ordenados por rating × reseñas) y les pone la etiqueta `badge: "⭐ Featured"` (visible en las tarjetas de la home); la home (EN/ES) los fija primero en orden por defecto con categoría Todas/Barcos/Yates/Atardecer (no en búsquedas ni en otras categorías); las 229 landings (p. ej. /miami-boat-rentals) los ordenan primero; los generadores de paginación y localidades les suman +1000 al score.
- Para añadir o quitar socios: editar `PARTNERS` en pin_partners.py, la regex `bruschiboatrental|altamartrade` en index.html, es/index.html, las landings y los dos generadores, y volver a ejecutar.
- Si se ejecuta `fh_apply_data.py` (precios), volver a ejecutar `pin_partners.py` después (no altera el orden, pero restaura la etiqueta si se pierde).

## Auditoría de enlaces de afiliado (27 oct 2026)
- 62.521 enlaces a FareHarbor en 11.329 páginas: todos con `asn-ref=miamistylerentals` y `ref=miamistylerentals`, sin parámetros duplicados. Única excepción intencional: /partners (`ref=jhondoyle`). 2 operadores sin FareHarbor por diseño (Bloom Bar y XTREME, WhatsApp).
- `asn` por moneda: los exports oficiales de FareHarbor usan `asn=fhdn` (USD), `fhdn-mxn` (349 empresas/678 items), `fhdn-eur` y `fhdn-aud`. **Bug corregido**: los JSON ligeros (slim, top, data/*) guardaban esos operadores como enlace corto `empresa/id`, y al expandirse salían con `asn=fhdn`. Ahora guardan el enlace oficial completo (1.537 entradas); regeneradas paginación y localidades (529 enlaces horneados en 27 páginas tenían el asn equivocado; hoy 0).
- Regla para el futuro: **no acortar enlaces cuyo asn no sea `fhdn`** (los expansores `_OP_LINK_C` / zone-*.js siempre ponen `asn=fhdn`).
- En vivo: FareHarbor redirige a `/calendar/` conservando `asn`, `asn-ref` y `ref`; el modal y la apertura a pantalla completa en móvil conservan los parámetros (este último añade `back=`).
- Conversión: 2.794 items no devolvieron precio en la extracción; en una muestra de 8, los 8 existen pero 5 no tienen fechas disponibles (`next_available_date: null`). Pendiente: detectar items sin disponibilidad y bajarlos en el orden.

## Slingshots de Miami de vuelta en el marketplace (27 oct 2026)
- Decisión del dueño: revertir la retirada de septiembre. Restaurados desde git (HEAD de junio) los 6 operadores `sl47`–`sl52` (5 Miami, 1 Fort Lauderdale) en operators.json, operators-slim.json, data/miami.json, data/miami-slingshot.json y data/broward.json, con precio "desde" real de FareHarbor (27-oct): Miami Style Rentals $100 (1 h) y $150 (6 plazas), vjetsmiami $300 (24 h), miamiteamparty $99, sfjetskirentals $80, slingshotandjetskirentals $90. Los 6 tienen fechas disponibles.
- Aparecen en la home (pestaña Slingshot, 5 en Miami), en /miami-activities (chip Slingshot) y en el mapa. **No** se restauraron sus fichas ni la landing /miami-slingshot-rentals: siguen los 301 a slingshotmia.com, así que las tarjetas enlazan directo a la reserva de FareHarbor (con tu referido).
- Chips de categoría de las 83 páginas de zona regenerados desde los datos (tenían conteos de septiembre, p. ej. "All (450)").
- Conteos: Miami 411 → 416, Fort Lauderdale 303 → 304 (home y páginas de zona).
- Verificación en producción (27 oct): datos desplegados bien (slim 10.716, data/miami.json 416 con 5 slingshots). En el navegador de prueba la home mostró "Slingshot (0)" en la primera carga por caché del JSON (max-age 1 h + stale-while-revalidate) y 5 al recargar: los visitantes que repiten pueden ver datos viejos una vez tras cada despliegue.
- Corregido: en las páginas de zona, un operador sin ficha propia generaba un enlace inventado a partir del nombre (`/polaris-slingshot-rental-miami-miami`), que caía en los 301 a slingshotmia.com. Ahora enlaza a su reserva de FareHarbor. Cambiado en el HTML inline de 38 páginas y en `js/zone-en` (nuevo nombre `zone-en.5fe4cf64.js`) y `js/zone-es` (`zone-es.5eff34b9.js`), referencias actualizadas en 87 páginas. En esos JS también se aplicó el arreglo de precios (`$'+(o.price||'50')+'+` → "See prices").

## Limpieza final de la home y disponibilidad (27 oct 2026)
- Home EN/ES: "Destinations 43" → 37; "Verified Reviews 500K+" → "Customer Reviews 1.7M+" (suma real de reseñas de FareHarbor: 1.763.540); og/twitter sin "Prices from $4"; franja superior 4.8★ → 4.7★ (media real); fuera los 3 iconos de redes sin enlace (`href="#"`).
- Quitada la etiqueta "· 10Pax" de las tarjetas de barcos y el filtro "Group Size": el dato `pax` es de relleno (10 en 8.456 operadores, 6 en 1.292).
- Disponibilidad: nuevo script `tools-data/fh_availability.py` y workflow "FareHarbor availability check" (`fh-availability.yml`, se crea desde la web de GitHub). Para los items sin precio en la última extracción pide precio con `allow_unlisted_items=yes` y, si no, la próxima fecha disponible item por item. Al recibir `availability.json`: guardarlo como `tools-data/fh-availability-AAAA-MM-DD.json` y ejecutar `fh_apply_availability.py` → `pin_partners.py` → generadores + `tools-fix-modal-foot.py` → `fh_apply_html.py run`.
- Ya preparado: home (EN/ES), las 229 landings y los generadores mandan al final los items con `noAvail: 1`; las páginas de zona siguen el orden de los datos.
- 27 oct: la sincronización desde Cowork borró `fh-price-sync.yml` de GitHub (la carpeta local no lo tenía). Ahora los dos workflows (`fh-price-sync.yml`, `fh-availability.yml`) viven también en `.github/workflows/` de la carpeta local para que la sincronización los conserve. Si se edita un workflow en GitHub, copiar el cambio aquí.
- **Aplicado el 27 oct** (`tools-data/fh-availability-2026-10-27.json`): de 2.797 items sin precio, 2.367 no tienen ninguna fecha disponible (78 de ellos dan error 400 en FareHarbor) y 430 sí tienen fechas (82 con precio; 76 nuevos en USD ≥ $8 cargados). Resultado: 2.370 operadores marcados `noAvail: 1` y al final de todas las listas (home, zonas, landings, páginas generadas); 7.024 con precio real. Ningún producto de Bruschi/Altamar está sin fechas. `fh_apply_data.py` ahora también usa los precios de los archivos fh-availability-*.json para no borrarlos en la próxima carga de precios.
- Repetir mensualmente: price sync → availability check → fh_apply_data → fh_apply_availability → pin_partners → generadores + fix-modal-foot → fh_apply_html → validate_site.

## Auditoría funcional (10 nov 2026)
- Datos: 10.716 operadores, 0 ids duplicados, JSON ligeros coherentes con operators.json (precio, noAvail, referido, asn por moneda). 0 enlaces internos rotos (129.952). Los 6 slingshots de Miami no tienen ficha (a propósito).
- En vivo: home (filtros, URL, búsqueda vacía, orden por precio, "Show more", modal), Cancún con `fhdn-mxn`, fichas, landings, ES, paginación, 404: correcto.
- **Error propio corregido**: en /miami-jet-ski-rentals (EN/ES) la FAQ visible no se había reemplazado (regex esperaba un espacio y había salto de línea): seguía la antigua con "$99 for 30 minutes" mientras el JSON-LD llevaba la nueva. Scripts `seo_jetski_miami*.py` corregidos; ahora 7 visibles = 7 en JSON-LD.
- FAQPage vs texto visible en todo el sitio: 20 páginas de zona tenían preguntas en JSON-LD que no se ven (quitadas del JSON-LD) y 16 páginas tenían un FAQPage sin ninguna pregunta visible (bloque eliminado). Regla: el FAQPage solo puede contener preguntas visibles en la página.

## Tema claro (vista previa, 29 nov 2026)
- El dueño quiere los colores de jetskirentalmiamibeach.com: arena #F7F3EC, tinta #0B1B2B / #3C4B5B, coral #D63A16 (botones), mar #0A6B74 (acentos), blanco en tarjetas; tipografías Bricolage Grotesque (títulos) + Figtree (texto); mapa Esri claro.
- `tools-data/light_theme.py origen.html destino.html [--noindex]` convierte una página. Generada **/home-preview** (`home-preview.html`, noindex) a partir de index.html; la home real NO se ha tocado. Pendiente de aprobación antes de aplicar a home EN/ES y al resto del sitio (zonas, landings, fichas y blog usan otras plantillas: revisar cada una).

## Tema claro aplicado a todo el sitio (29 nov 2026)
- Paleta de jetskirentalmiamibeach.com en 11.425 páginas: arena #F7F3EC, tinta #0B1B2B/#3C4B5B, coral #D63A16 (botones de reserva), mar #0A6B74 (acentos), tarjetas blancas; Bricolage Grotesque + Figtree; mapa Esri claro; manifest.json actualizado.
- Script `tools-data/light_theme.py` (idempotente; marca `light-theme-v1`). **Tras regenerar páginas** (tools-gen-*.py) ejecutar `python3 tools-data/light_theme.py all` al final, porque los generadores siguen escribiendo el CSS oscuro.
- `operator.css` (caché inmutable de 1 año) → nuevo `operator.v2.css` (con su regla de cabecera en vercel.json); las 10.622 fichas apuntan al nuevo. JS de zona renombrados: `zone-en.4e4262ad.js`, `zone-es.d349f297.js`.
- No convertidas a propósito (marca propia): partners, miami-bloom-bar-flowers, xtreme-car-rental-punta-cana (EN/ES).
- Para revertir: bk_pre_light_theme.tgz en la carpeta de trabajo de la sesión (HTML, operator.css, js, vercel.json, manifest.json).
- No se pudo comprobar visualmente antes de desplegar (sin navegador local): revisar en vivo contraste de tarjetas, mapa, ventanas del mapa y modal.

## Tema claro v2: revisión en vivo y reparación (29 nov 2026)
- Revisión en vivo de la v1 (ya desplegada). Defectos encontrados: nombre invisible en las ventanas del mapa (blanco sobre blanco, home y 229 landings), menú "Destinations" con texto oscuro sobre fondo oscuro, banner destacado / newsletter / barra de comparar / compartir con fondo marino sin convertir, cabecera oscura en las landings, pies de página oscuros, etiquetas de categoría con texto tinta sobre color, 31 páginas de plantilla "-fl" (ya eran claras) con la barra negra y texto oscuro, logo de la home encima de la franja de confianza, selector de idioma en una fila propia, sin menú ni hamburguesa entre 901 y 1100 px, botón "Near Me" verde y a todo el ancho, corazón y "+" tapando las etiquetas de la foto.
- `tools-data/light_theme.py` v2 (marca `light-theme-v2`): tras la conversión ejecuta `repair()`: (1) cualquier fondo azul marino que el mapa de colores no conocía pasa a claro (los velos negros sobre fotos y los tintes suaves se dejan); (2) cada `color:` se compara con el fondo de su propio bloque, o del antepasado si el selector lo dice (`.a .b`, `.a:hover`): texto claro sobre claro → tinta, texto oscuro sobre color oscuro → blanco; (3) títulos con degradado recortado al texto. Las páginas que ya eran claras en origen (`light_origin()`) no se invierten: solo tipografías, tinta en vez de negro y botones coral. Las páginas con marca v1 se reparan sin reconvertir.
- Overrides nuevos: botones "Near me" con el color mar; `.bc-book` coral. Solo en la home (EN/ES, bloque `/* lt-home */`): barra `position:sticky` (ya no tapa la franja de confianza), idioma dentro de la barra, hamburguesa visible hasta 1100 px, franja de confianza oculta por debajo de 1100 px, corazón y comparar abajo a la izquierda de la foto.
- `tools-data/contrast_audit.js` (jsdom + css-tree, sin navegador): `node tools-data/contrast_audit.js . pagina.html [ancho] [--run] [--all]` lista textos con contraste < 3. Coincide con la medición hecha en el navegador real. Resultado tras la v2: 817 páginas no-ficha + 60 fichas a 1280 y 390 px → 0 fallos salvo 6 botones blancos sobre azul/naranja de marca y el botón de WhatsApp (intencionados). No cubre :hover ni texto directamente sobre fotos.
- Hoja compartida de las fichas: `operator.v3.css` (nombre nuevo por la caché inmutable; regla añadida en vercel.json; 10.622 fichas actualizadas). `operator.v2.css` se queda para HTML en caché. Los JS de zona no cambian.
- Validado: JS inline y JSON-LD de las 11.425 páginas, 129.952 enlaces internos, orden de socios en la home. Copia previa: `bk_pre_theme_v2.tgz` (carpeta de trabajo de la sesión).
- Flujo tras regenerar páginas: generadores → `tools-fix-modal-foot.py` → `fh_apply_html.py run` → `light_theme.py all` → `contrast_audit.js` en una página de cada tipo → `validate_site.py`.
- Pendiente (no hecho, falta decisión): 142 títulos de landings con "From $N" antiguo (p. ej. "Miami Boat Rentals & Charters From $5"; el mínimo real en datos es $20-28); frases sin verificar de la franja de confianza ("Licensed & Verified", "7-day Support").

## Carga de operadores más rápida en móvil (4 dic 2026)
- Problema: la home esperaba `operators-top.json` (89 KB gz) además de `data/miami.json` (27 KB gz) para pintar, mientras un `prefetch` bajaba a la vez `operators-slim.json` (650 KB gz), que además se procesaba (3,3 MB) nada más pintar.
- Home EN/ES: se pinta en cuanto llega el JSON de la zona inicial; `operators-top.json` se fusiona después sin repintar; quitado el `prefetch`; en móvil (<900 px), ahorro de datos o 2g/3g el dataset completo espera 4 s tras el primer pintado, o se pide al momento si el usuario cambia de zona o entra al buscador (`window._needFull`). En escritorio no cambia.
- Copias previas: `index.pre-mobilefast.html`, `es-index.pre-mobilefast.html` (carpeta de trabajo de la sesión).

## Tarjetas pre-pintadas en el HTML (23 dic 2026)
- Medido en vivo: el servidor responde en ~80 ms; el retraso era que ninguna tarjeta existía hasta que el navegador bajaba el HTML, ejecutaba el JS y recibía el JSON (y solo entonces pedía las fotos).
- `tools-data/prerender_cards.js` (jsdom): ejecuta el JS de cada página y guarda las 12 primeras tarjetas dentro del contenedor (`#cardsGrid` home, `#grid` zonas, `#cards` landings) en un bloque `<!--pre-->…<!--/pre-->`. Aplicado a 358 páginas (home EN/ES, zonas, landings). Con filtros en la URL (`?cat=`, `?zone=`, `?q=`…) un script mínimo vacía el bloque para no mostrar tarjetas que no corresponden.
- Home EN/ES: no se muestra "Loading operators…" si ya hay tarjetas, y el primer pintado del JS no repinta si las 12 son las mismas (sin parpadeo). Zonas y landings: su JS sustituye el bloque al llegar los datos (sin cambios de JS).
- Sin tarjetas al ejecutar (no tocadas): es/everglades-airboat-tours, es/miami-exotic-cars, es/snorkel-tours, es/sunset-cruises, es/yacht-charters.
- **Repetir tras cambiar datos o regenerar páginas** (último paso, después de light_theme.py): `node tools-data/prerender_cards.js . --list lista.txt`. Copia previa: `bk_pre_prerender.tgz`.

## Seis mejoras de velocidad (23 dic 2026)
- **Mapa (home EN):** quitado el `prefetch` de Leaflet. El mapa ya era diferido (en móvil no se carga hasta "View Map"); lo único que se bajaba de más era ese prefetch (~51 KB gz).
- **Fotos (home EN):** `thumbUrl` usa la misma transformación que la home ES (`resize=width:480/quality=value:75/auto_image`), ya cacheada en Filestack. Antes calidad 90.
- **Carga diferida de fotos (home EN):** prioridad solo a las 4 primeras tarjetas; el resto `loading="lazy"` (la ES ya lo hacía).
- **Enlaces "View details" (home EN):** se carga `/slug-map/miami.js` (5,6 KB gz) al abrir; el global `/slug-map.js` (133 KB gz) solo junto con el catálogo completo (`window._loadSlugFull`) o si la URL trae `zone`/`q`/`cat`. `prerender_cards.js` ahora inyecta el mapa global al pre-pintar, así las tarjetas del HTML ya llevan el enlace.
- **Tipografías:** las 32 páginas que usaban Google Fonts cargan ahora `/fonts/*.woff2` (Figtree y Bricolage Grotesque variables, licencia OFL, de @fontsource) con `@font-face` en línea (`<style id="local-fonts">`); cabecera inmutable en vercel.json. El resto del sitio nunca cargó esas fuentes (usa las del sistema).
- **Fichas (10.636):** el calendario de FareHarbor pasa de `src` a `data-fh-src` y un script (`/*fh-defer*/`) lo carga al verse, al primer scroll/toque, con `#fh-avail`, o a los 2,5 s de terminar la carga. Si se regeneran fichas hay que repetirlo. Enlaces de referido y `asn` por moneda intactos.
- Copias: `index.pre-speed6.html`, `bk_pre_fonts.tgz`, `bk_pre_fhdefer.tgz`.

## Ajustes tras PageSpeed (23 dic 2026)
- PageSpeed móvil de la home antes de estos ajustes: Rendimiento 92, FCP 1,2 s, LCP 1,2 s, TBT 360 ms, CLS 0, SI 1,9 s.
- `sw.js` (v1.0.9): el service worker pre-descargaba en la primera visita `/`, `/slug-map.js` (134 KB) y el `operator.css` antiguo; ahora solo `manifest.json` y `offline.html`. Quitada la recarga forzada de la página al actualizarse el service worker (home EN).
- Home EN/ES en móvil o conexión lenta: el catálogo completo (y el índice global de enlaces) ya no entra por temporizador a los 4 s; entra 0,6 s después del primer gesto (scroll, toque, tecla) o al cambiar de zona / buscar. Escritorio igual que antes.
- Contraste AA: `.section-tag` y cifras con degradado más oscuros (también en `HOME` de light_theme.py). `#qvPhoto` con ancho/alto y sin `src=""`.
- No tocado: 25 KB de imágenes, tamaño del DOM, cachés de 7 KB. Copias: `sw.pre-psi.js`, `index.pre-psi.html`, `es-index.pre-psi.html`.

## Color orientado a reserva (23 dic 2026)
- Home EN/ES: botón coral en el hero (`.hero-cta` → `#operators`; en ES además el botón del buscador pasa a coral); "View Map" flotante en blanco con borde (mar solo cuando el mapa está activo). En `HOME` de light_theme.py.
- 229 landings: etiqueta "From $X" de la foto y `.price-pill` en blanco/tinta en vez de verde (`LANDING`, bloque `/* lt-landing */`).
- 10.609 fichas: cabecera en una línea en móvil ≤480 px (se oculta "Home"; el logo ya enlaza a la home) (`FICHA`, bloque `/* lt-ficha */`). `_ovr()` añade estos bloques al convertir páginas nuevas.
- Pendiente de decisión: "👥 up to N" (dato de relleno `pax`) en tarjetas de landings.
- 23 dic: quitado "👥 up to N" (dato de relleno `pax`) de las tarjetas y ventanas del mapa de 229 landings (plantilla JS y tarjetas pre-pintadas). Se dejan 19 fichas artesanales con "Capacity" propia. Copia: bk_pre_pax.tgz.
- 23 dic (PageSpeed 2ª pasada, home móvil: 88; TBT 0 ms, SI 1,3 s, pero CLS 0,243 por el cambio de fuente al llegar las tipografías propias): en las 32 páginas con `local-fonts` se añade `preload` de las dos fuentes y `font-display:optional` (sin salto de texto; si la fuente no llega a tiempo en la primera visita se usa la del sistema).

## Socios de Halkidiki, Grecia (27 dic 2026)
- Dos fichas nuevas (socio con acuerdo, reserva por WhatsApp +359 88 504 4683, sin FareHarbor): `/rent-a-boat-vourvourou-halkidiki` y `/rent-a-boat-nikiti-halkidiki`. Generadas con `tools-data/gen_greece_partners.py` (idempotente) a partir de los datos publicados en rentaboatvourvourou.com y rentaboatnikiti.com: 4 barcos desde €70/€85/€170/€220 medio día, sin licencia hasta 30 hp, temporada 1 may–15 oct, depósito €100/€300, combustible aparte.
- Datos: ids `gr1`, `gr2`, zona `halkidiki`, cat `boat`, `price: 0` (precios en euros → "See prices") en operators.json y operators-slim.json; slug-map.js; sitemaps/static.xml. Sin valoraciones ni reseñas (no hay datos reales). Imagen: la ilustración og del socio (no tienen fotos en esas páginas).
- El mensaje de WhatsApp lleva "(via MiamiJetskiBoatRentals.com)" para que el socio identifique el origen.
- No hay página de zona ni pestaña "Halkidiki" en la home; aparecen en "All destinations" y en el buscador. Si se regeneran datos desde FareHarbor, volver a ejecutar el script. Copia: bk_pre_greece.tgz.

## Lote de mejoras generales (27 dic 2026)
- **Precios en títulos de landings:** 142 títulos tenían "From $N" antiguo. 125 recalculados con el mínimo real (>= $8, con fechas) del JSON de cada landing, 7 ya correctos, 5 sin dato fiable (frase quitada), 5 fichas donde el precio es parte del nombre del producto (se quedan). Se actualizan a la vez meta, og, JSON-LD, etiqueta y barra fija. Copia: bk_pre_fromtitles.tgz.
- **Marca única:** "FloridaWaterSports" → "Miami Jetski & Boat Rentals" en 652 páginas (logo de 644, 130 títulos como "| MiamiJetskiBoatRentals", og:site_name, Brand en JSON-LD, pies) y en los dos generadores. En móvil el logo se acorta a "MiamiJetski" (`.lg-x`, en OVR). Copia: bk_pre_brand.tgz.
- **Frases sin respaldo:** quitado "Florida's #1…", "Licensed & Verified Operators" → "Operators listed via FareHarbor", "7-day Support" → "Book direct with the operator", "4,800+ verified operators" → "10,700+ operators", título de About.
- **Bloom Bar:** los 9 botones que abrían un correo abren WhatsApp (+1 645 216 5021) con el mismo texto; quitados los bloques "Why Book Through Us" y "What to Bring". Siguen los testimonios (pendiente saber si son reales).
- **Precios en moneda local:** `tools-data/apply_local_prices.py` añade `pl` ("MX$1,290", "€1,717.20", "A$190", "CA$155.82") a 558 productos sin precio en USD; home, landings, páginas de zona y JS de zona lo muestran en lugar de "See prices"; 386 fichas propias muestran "From MX$…". `price` sigue en 0 (orden y filtro en dólares). Las tarjetas "Similar…" y las listas paginadas estáticas siguen con "See prices". JS de zona nuevos: `zone-en.6fd6b431.js`, `zone-es.0a128145.js`. Ejecutar tras cada sincronización de precios. Copia: bk_pre_localprices.tgz.
- **Home ES:** carga el índice de enlaces como la EN y "Ver detalles" lleva a la ficha (antes llevaba a la reserva de FareHarbor).
- **5 landings ES rotas** (snorkel-tours, sunset-cruises, yacht-charters, everglades-airboat-tours, miami-exotic-cars): mostraban "No se pudo cargar la lista" por una variable `eager` sin definir. Corregido.
- **Automatización:** `fh-price-sync.yml` el día 1 y `fh-availability.yml` el día 3 de cada mes (07:00 UTC). Solo generan los archivos; aplicarlos al sitio sigue siendo manual (fh_apply_data → fh_apply_availability → apply_local_prices → pin_partners → generadores → fh_apply_html → light_theme → prerender_cards).
- **Tipografía única:** `local-fonts` (Figtree + Bricolage, precarga, `font-display:optional`) en las 11.395 páginas que no lo tenían; `LOCAL_FONTS` en light_theme.py.
- Tarjetas pre-pintadas regeneradas en 363 páginas. Validado: JS/JSON-LD de 11.418 páginas, 154.229 enlaces internos, contraste en 8 plantillas.

## Español: cancelación gratis y textos mezclados (28 dic 2026)
- "Cancelación Gratis*" → "Cancelación según operador" en la franja de 81 páginas ES; quedaban además 41 páginas (EN/ES) con promesas de cancelación gratis en fichas artesanales, metas, FAQ y blog: sustituidas por textos neutros. No se tocan las dos páginas de XTREME (política propia del operador). Copia: bk_pre_cancel2.tgz.
- Las 5 landings ES arregladas el día 27 (snorkel-tours, sunset-cruises, yacht-charters, everglades-airboat-tours, miami-exotic-cars) tenían párrafos, títulos y listas en inglés: traducidos. En yacht-charters se quitaron los rangos de precio sin verificar ($1,200 / $3,500-$8,500). Copia: bk_pre_es5.tgz.

## Raccoon Island Jet Ski Adventure (28 dic 2026)
- Revisadas las actividades de jetskirentalmiamibeach.com: el jet ski (FareHarbor 326919 = js225) y el producto 544138 (to1413, "Jet Boat Party Tours" $450 en datos; en ese sitio se enlaza como Jet Car $300 — pendiente de aclarar) ya estaban. Faltaba el producto nuevo **783229 "Raccoon Island Jet Ski Adventure"** (confirmado por el dueño con captura de FareHarbor).
- `tools-data/add_raccoon_island.py` (idempotente): ficha `/raccoon-island-jet-ski-adventure-miami` (clonada de js225, sin valoraciones), operador `js274` (jetski, miami, $180) en operators.json, operators-slim.json, data/miami.json, data/miami-jetski.json, slug-map(.js y /miami.js), sitemap zone-miami. Foto: la de su propio sitio. Coordenadas aproximadas de la isla (la dirección de salida se muestra al reservar).
- Hub de jet ski (EN/ES) regenerado con seo_jetski_miami(.es).py: 20 operadores. Los dos scripts aceptan ahora el bloque `<!--pre-->` dentro de `#cards`.
- 229 landings: la tarjeta mostraba "⭐ 4.6 (100+)" inventado cuando el operador no tenía valoración; ahora solo se muestra si existe. Tarjetas pre-pintadas regeneradas. Pendiente lo mismo ("4.7" / "100+" por defecto) en los comparadores y ventanas del mapa de la home y las páginas de zona.
- Copia: bk_pre_raccoon.tgz.
