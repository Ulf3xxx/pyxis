"""Fotos con licencia libre y mapas de situación para las noticias de arquitectura y urbanismo.

Lee una lista de lugares (medios/pedidos.json en el repositorio de datos) y, para cada uno que no
tenga ya su ficha, escribe medios/<clave>.json. Pyxis no descarga ni guarda imágenes: solo enlaza.

1. Sitúa el lugar: coordenadas del artículo de Wikipedia que indica la redacción (campo «wikipedia»)
   o, si no hay, las que da la redacción; se ajustan al objeto de OpenStreetMap con ese nombre si está
   a menos de 600 m (prefiere edificios y áreas a nodos sueltos). Sin coordenadas, búsqueda por nombre
   en el municipio y, en último caso, el centro del municipio.
2. Foto: el archivo de Wikimedia Commons que indica la redacción, la imagen principal del artículo de
   Wikipedia si está en Commons, o una de la categoría del lugar en Commons. Se lee la licencia en la
   página del archivo: solo dominio público, CC0, CC BY y CC BY-SA, nunca «no comercial» ni «sin obras
   derivadas». Se guardan solo la referencia, autor, licencia y enlace.
3. Mapa: datos de OpenStreetMap (Overpass) en dos escalas, el entorno (unos 420 m alrededor) y el
   barrio (unos 1,8 km), proyectados a metros y simplificados, más un mapa de localización del país
   (Natural Earth, dominio público). La página los dibuja en SVG con los colores del tema.
4. Reintentos: si un servidor de OpenStreetMap falla, la ficha se marca «incompleto» y las siguientes
   ejecuciones la reintentan (hasta 3 por ejecución, 6 veces y 10 días como máximo) sin perder lo que
   ya estaba bien.

Uso: python -m pyxis.medios PEDIDOS.json CARPETA_SALIDA [--forzar]
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import math
import re
import time
import urllib.parse
from pathlib import Path

from pyxis.recolector import Robots  # noqa: E402
from pyxis.sonda_rss import AGENTE, descargar

LICENCIAS_OK = re.compile(r"^(cc0|public domain|dominio p[uú]blico|pd\b|pd-|cc[ -]by(-sa)?[ -]?\d)", re.I)
LICENCIAS_NO = re.compile(r"\b(nc|nd|fair use|non-free)\b", re.I)
# robots.txt (sondas del 11 y 14-12-2026): commons.wikimedia.org/w/, Wikidata, Nominatim, Photon,
# overpass-api.de, la API REST de Wikipedia y las teselas de OpenFreeMap y VersaTiles no permiten lectura
# automática. Sí la permiten las páginas /wiki/ de Wikipedia (traen coordenadas, imagen principal y
# categoría de Commons), las páginas /wiki/File: y /wiki/Category: de Commons, y los Overpass de
# kumi.systems, private.coffee y maps.mail.ru.
COMMONS_WIKI = "https://commons.wikimedia.org/wiki/"
UPLOAD = "https://upload.wikimedia.org/wikipedia/commons/"
OVERPASS = ["https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
ROTOS: set[str] = set()  # servidores que en esta ejecución devolvieron un error de su base de datos
NATURAL_EARTH = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
                 "ne_50m_admin_0_countries.geojson")
ROB = Robots()
_ultimo: dict[str, float] = {}
DIAG: list[str] = []


def pedir(url: str, limite: int = 25_000_000, pausa: float = 1.1, plazo: float = 25) -> tuple[bytes | None, str]:
    """GET respetando robots.txt y una pausa mínima por servidor."""
    permitido, _ = ROB.permite(url)
    if not permitido:
        DIAG.append(f"robots.txt no permite {url[:90]}")
        return None, "robots.txt no lo permite"
    host = urllib.parse.urlparse(url).netloc
    espera = _ultimo.get(host, 0) + pausa - time.time()
    if espera > 0:
        time.sleep(espera)
    codigo, _, cuerpo, error = descargar(url, limite, plazo)
    _ultimo[host] = time.time()
    if error or not cuerpo or (codigo and codigo >= 400):
        DIAG.append(f"{error or 'HTTP ' + str(codigo)} en {url[:90]}")
        return None, error or f"HTTP {codigo}"
    return cuerpo, ""


def overpass_json(q: str) -> list:
    """Consulta Overpass por orden de servidores.

    Un servidor cuya base de datos falla («runtime error») se salta el resto de la ejecución; ante un
    504 o un corte se reintenta una vez tras una pausa. Devuelve None si ningún servidor respondió,
    para distinguir «sin datos» de «no se pudo preguntar».
    """
    for base in OVERPASS:
        host = urllib.parse.urlparse(base).netloc
        if host in ROTOS:
            continue
        for intento in range(2):
            cuerpo, error = pedir(base + "?" + urllib.parse.urlencode({"data": q}), 60_000_000, pausa=3, plazo=200)
            if not cuerpo:
                if error and ("504" in error or "429" in error or "timed out" in error) and intento == 0:
                    time.sleep(20)
                    continue
                break
            try:
                return json.loads(cuerpo).get("elements", [])
            except ValueError:
                t = cuerpo.decode("utf-8", "replace")
                m = re.findall(r"Error</strong>:?(.*?)</p>", t, re.S)
                texto = " | ".join(limpio(x) for x in m) if m else limpio(t)
                DIAG.append(f"Overpass ({host}): {texto[:160]}")
                if "runtime error" in texto and ("open64" in texto or "osm3s" in texto or "Dispatcher" in texto):
                    ROTOS.add(host)
                    break
                time.sleep(10)
    return None


# ── Situar el lugar ──────────────────────────────────────────────────────────

def centro(e: dict) -> tuple[float, float] | None:
    if "lat" in e:
        return e["lat"], e["lon"]
    if e.get("center"):
        return e["center"]["lat"], e["center"]["lon"]
    return None


def _patron(nombre: str) -> str:
    """Parte más distintiva del nombre para buscarla en OpenStreetMap."""
    pal = [w for w in re.split(r"[\s,;:()«»\"']+", nombre) if len(w) > 3 and w.lower() not in
           {"edificio", "torre", "casa", "nueva", "nuevo", "proyecto", "iglesia", "catedral", "museo", "plaza", "calle", "parque", "centro"}]
    pal = pal or [nombre]
    return re.escape(max(pal, key=len))


def wikipedia(ref: str) -> dict | None:
    """Lee la página /wiki/ de un artículo («es:Título» o su URL): coordenadas, imagen principal en Commons,
    categoría de Commons y elemento de Wikidata. Solo la página pública, que robots.txt permite."""
    ref = (ref or "").strip()
    m = re.match(r"https?://([a-z-]{2,12})\.(?:m\.)?wikipedia\.org/wiki/([^?#]+)", ref)
    if m:
        lengua, titulo = m.group(1), urllib.parse.unquote(m.group(2))
    elif re.match(r"^[a-z-]{2,12}:", ref):
        lengua, titulo = ref.split(":", 1)
    else:
        lengua, titulo = "es", ref
    if not titulo:
        return None
    url = f"https://{lengua}.wikipedia.org/wiki/" + urllib.parse.quote(titulo.strip().replace(" ", "_"))
    cuerpo, _ = pedir(url, 8_000_000)
    if not cuerpo:
        return None
    h = cuerpo.decode("utf-8", "replace")
    out = {"url": url, "lengua": lengua, "titulo": titulo.replace("_", " ")}
    m = re.search(r'"wgCoordinates":\{"lat":([-0-9.]+),"lon":([-0-9.]+)', h)
    if m:
        out["lat"], out["lon"] = float(m.group(1)), float(m.group(2))
    m = re.search(r'"wgWikibaseItemId":"(Q\d+)"', h)
    if m:
        out["wikidata"] = m.group(1)
    m = re.search(r'commons\.wikimedia\.org/wiki/Category:([^"#?&]+)', h)
    if m:
        out["commons_categoria"] = urllib.parse.unquote(m.group(1)).replace("_", " ")
    # Imagen principal: la que elige la propia Wikipedia (og:image) y, si no vale, las fotos de la ficha.
    # Solo fotos alojadas en Commons; nada de logotipos, escudos, mapas ni gráficos (PNG/SVG).
    i = h.find('class="infobox')
    ficha_html = h[i:i + 40000] if i >= 0 else ""
    candidatos = []
    m = re.search(r'<meta property="og:image" content="[^"]*upload\.wikimedia\.org/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/"?]+)', h)
    if m:
        candidatos.append(m.group(1))
    candidatos += re.findall(r'upload\.wikimedia\.org/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/"?]+)', ficha_html)
    for c in candidatos:
        c = urllib.parse.unquote(c)
        if es_foto(c):
            out["imagen"] = "File:" + c
            break
    return out


NO_FOTO = re.compile(r"(?<![a-z])(logo|logotipo|escudo|coat[_ ]of[_ ]arms|wappen|blason|emblem|seal|sello|flag|bandera|"
                     r"map|mapa|carte|location|locator|plano|plan|diagram|esquema|icon|signature|firma|qr)(?![a-z])", re.I)


def es_foto(nombre: str) -> bool:
    """¿Parece una fotografía? Fuera logotipos, escudos, mapas, planos y gráficos."""
    n = nombre.removeprefix("File:")
    return bool(re.search(r"\.(jpe?g|webp|tiff?)$", n, re.I)) and not NO_FOTO.search(n)


def _puntuar(e: dict, nombres: list[str], lat: float, lon: float) -> tuple | None:
    c = centro(e)
    if not c:
        return None
    t = e.get("tags", {})
    n = (t.get("name") or "").casefold()
    igual = any(n == x.casefold() for x in nombres if x)
    area = e["type"] in ("way", "relation")
    tipo = any(k in t for k in ("building", "amenity", "tourism", "historic", "leisure", "man_made"))
    d = distancia(lat, lon, *c)
    return (igual, area, tipo, -d), c, d


def situar(p: dict, wiki: dict | None = None) -> dict | None:
    """Coordenadas del artículo de Wikipedia o de la redacción, ajustadas al objeto de OpenStreetMap
    con ese nombre si está cerca (prefiere edificios y áreas a nodos sueltos)."""
    nombres = [p.get("nombre_osm"), p.get("nombre")]
    patron = _patron(p.get("nombre_osm") or p["nombre"])
    if wiki and wiki.get("lat") is not None:
        lat, lon, origen = wiki["lat"], wiki["lon"], "Wikipedia"
    elif p.get("lat") is not None and p.get("lon") is not None:
        lat, lon, origen = float(p["lat"]), float(p["lon"]), "redacción"
    else:
        lat = lon = None
    if lat is not None:
        els = overpass_json(f'[out:json][timeout:60];nwr["name"~"{patron}",i](around:600,{lat},{lon});out center tags 15;') or []
        mejor = None
        for e in els:
            r = _puntuar(e, nombres, lat, lon)
            if r and (mejor is None or r[0] > mejor[0]):
                mejor = (*r, e)
        if mejor:
            _, c, d, e = mejor
            return {"lat": c[0], "lon": c[1], "origen": f"{origen}, ajustado a OpenStreetMap", "precision": "exacta",
                    "osm": f"{e['type']}/{e['id']}", "osm_nombre": e.get("tags", {}).get("name"), "ajuste_m": round(d)}
        return {"lat": lat, "lon": lon, "origen": origen,
                "precision": "exacta" if origen == "Wikipedia" else p.get("precision", "aproximada")}
    if p.get("municipio"):
        mun = p["municipio"].replace('"', "")
        els = overpass_json(f'[out:json][timeout:90];area["name"="{mun}"]["boundary"="administrative"]->.a;'
                            f'nwr["name"~"{patron}",i](area.a);out center tags 5;') or []
        for e in els:
            c = centro(e)
            if c:
                return {"lat": c[0], "lon": c[1], "origen": "OpenStreetMap (por nombre)", "precision": "exacta",
                        "osm": f"{e['type']}/{e['id']}", "osm_nombre": e.get("tags", {}).get("name")}
        els = overpass_json(f'[out:json][timeout:60];rel["name"="{mun}"]["boundary"="administrative"];out center 1;') or []
        for e in els:
            c = centro(e)
            if c:
                return {"lat": c[0], "lon": c[1], "origen": "OpenStreetMap (municipio)", "precision": "municipio"}
    return None


# ── Foto libre ───────────────────────────────────────────────────────────────

def limpio(html_: str) -> str:
    import html as _h
    return _h.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html_ or ""))).strip()


def ficha_commons(nombre: str) -> dict | None:
    """Lee la página del archivo en Commons y saca licencia y autor de sus datos legibles por máquina."""
    nombre = nombre.removeprefix("File:").removeprefix("Archivo:").replace(" ", "_")
    cuerpo, _ = pedir(COMMONS_WIKI + "File:" + urllib.parse.quote(nombre))
    if not cuerpo:
        return None
    h = cuerpo.decode("utf-8", "replace").replace("&#95;", "_")
    def clase(c):
        m = re.search(r'class="[^"]*\b' + c + r'\b[^"]*"[^>]*>(.*?)</(?:span|td|div)>', h, re.S)
        return limpio(m.group(1)) if m else ""
    lic = clase("licensetpl_short")
    url_lic = clase("licensetpl_link")
    autor = clase("licensetpl_attr") or ""
    if not autor:
        m = re.search(r'id="fileinfotpl_aut".*?<td[^>]*>(.*?)</td>', h, re.S)
        autor = limpio(m.group(1)) if m else ""
    if not lic or not LICENCIAS_OK.search(lic) or LICENCIAS_NO.search(lic) or "licensetpl_nonfree" in h:
        i = h.find("licensetpl")
        DIAG.append(f"licencia no admitida o no leída ({lic or 'sin datos'}) en {nombre}; {len(h)} bytes; "
                    + (h[max(0, i - 80):i + 160] if i >= 0 else h[:200]).replace("\n", " "))
        return None
    m = re.search(r'id="fileinfotpl_desc".*?<td[^>]*>(.*?)</td>', h, re.S)
    desc = limpio(m.group(1))[:300] if m else ""
    m = re.search(r'id="fileinfotpl_date".*?<td[^>]*>(.*?)</td>', h, re.S)
    fecha = limpio(m.group(1))[:40] if m else ""
    m = re.search(r'"wgCoordinates":\{"lat":([-0-9.]+),"lon":([-0-9.]+)', h)
    return {"titulo": "File:" + nombre, "pagina": COMMONS_WIKI + "File:" + urllib.parse.quote(nombre),
            "autor": autor[:200] or "ver la página del archivo", "licencia": lic[:60], "licencia_url": url_lic if url_lic.startswith("http") else "",
            "descripcion": desc, "fecha": fecha, "lat": float(m.group(1)) if m else None, "lon": float(m.group(2)) if m else None}


def archivos_categoria(cat: str, n: int = 8) -> list[str]:
    cat = cat.removeprefix("Category:").removeprefix("Categoría:").replace(" ", "_")
    cuerpo, _ = pedir(COMMONS_WIKI + "Category:" + urllib.parse.quote(cat))
    if not cuerpo:
        return []
    h = cuerpo.decode("utf-8", "replace")
    nombres = re.findall(r'href="/wiki/File:([^"#?]+\.(?:jpe?g|png|webp|tiff?))"', h, re.I)
    vistos = []
    for x in nombres:
        x = urllib.parse.unquote(x)
        if x not in vistos:
            vistos.append(x)
    return vistos[:n]


def distancia(a1, o1, a2, o2) -> float:
    return math.hypot((o2 - o1) * math.cos(math.radians(a1)) * 111320, (a2 - a1) * 110540)


def buscar_foto(p: dict, lugar: dict | None, wiki: dict | None = None) -> dict | None:
    if p.get("sin_foto"):
        return None
    candidatas = [(x, "elegida por la redacción en Wikimedia Commons", True) for x in ([p["commons"]] if p.get("commons") else [])]
    if wiki and wiki.get("imagen"):
        candidatas.append((wiki["imagen"], "imagen principal del artículo de Wikipedia, alojada en Wikimedia Commons", True))
    categoria = p.get("commons_categoria") or (wiki or {}).get("commons_categoria")
    if categoria:
        candidatas += [(x, "de la categoría del lugar en Wikimedia Commons", True) for x in archivos_categoria(categoria)]
    vistos = set()
    candidatas = [c for c in candidatas if not (c[0].removeprefix("File:").replace(" ", "_") in vistos or vistos.add(c[0].removeprefix("File:").replace(" ", "_")))]
    for nombre, como, del_lugar in candidatas:
        if not como.startswith("elegida por la redacción") and not es_foto(nombre):
            DIAG.append(f"{nombre}: descartada, no parece una fotografía")
            continue
        f = ficha_commons(nombre)
        if not f:
            continue
        if lugar and lugar.get("precision") != "municipio" and f["lat"] is not None and distancia(lugar["lat"], lugar["lon"], f["lat"], f["lon"]) > 3000:
            DIAG.append(f"{nombre}: tomada a más de 3 km del lugar")
            continue
        return {**f, "como": como, "es_del_lugar": del_lugar}
    return None


def url_miniatura(nombre: str, ancho: int) -> str:
    import hashlib
    nombre = nombre.removeprefix("File:").replace(" ", "_")
    h = hashlib.md5(nombre.encode("utf-8")).hexdigest()
    q = urllib.parse.quote(nombre)
    ext = ".jpg" if nombre.lower().endswith((".tif", ".tiff")) else ""
    return f"{UPLOAD}thumb/{h[0]}/{h[:2]}/{q}/{ancho}px-{q}{ext}"


def guardar_foto(f: dict, destino: Path) -> dict | None:
    cuerpo = None
    for ancho in (1280, 960, 500):
        cuerpo, _ = pedir(url_miniatura(f["titulo"], ancho), 40_000_000)
        if cuerpo:
            break
    if not cuerpo:
        return None
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(cuerpo)).convert("RGB")
        im.thumbnail((1200, 1200))
        im.save(destino, "JPEG", quality=80, optimize=True, progressive=True)
        ancho, alto = im.size
    except Exception as e:
        DIAG.append(f"no se pudo procesar la imagen: {e}")
        return None
    return {"archivo": destino.name, "ancho": ancho, "alto": alto}


# ── Mapas ────────────────────────────────────────────────────────────────────

def proyector(lat0: float, lon0: float):
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110540
    return lambda lat, lon: (round((lon - lon0) * kx, 1), round((lat - lat0) * ky, 1))


def dp(pts: list, tol: float) -> list:
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1e-9
    imax, dmax = 0, -1.0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / n if n > 1e-9 else math.hypot(pts[i][0] - x1, pts[i][1] - y1)
        if d > dmax:
            imax, dmax = i, d
    if dmax <= tol:
        return [pts[0], pts[-1]]
    return dp(pts[:imax + 1], tol)[:-1] + dp(pts[imax:], tol)


VIAS = {"motorway": 1, "trunk": 1, "primary": 2, "secondary": 3, "tertiary": 4, "residential": 5,
        "unclassified": 5, "living_street": 6, "service": 7, "pedestrian": 6, "footway": 8, "path": 8,
        "cycleway": 8, "steps": 8, "motorway_link": 2, "trunk_link": 2, "primary_link": 3, "secondary_link": 4,
        "tertiary_link": 5}


def overpass(lat: float, lon: float, radio: float, detalle: bool) -> tuple[list | None, int]:
    """Datos del mapa en tres consultas pequeñas (vías, agua y verde, edificios) en vez de una grande:
    los servidores públicos cortan las consultas pesadas. Devuelve (datos, partes sin respuesta);
    datos es None si no respondió ninguna."""
    dlat, dlon = radio / 110540, radio / (math.cos(math.radians(lat)) * 111320)
    bb = f"{lat - dlat},{lon - dlon},{lat + dlat},{lon + dlon}"
    vias = "" if detalle else '["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"]'
    partes = [f'way["highway"]{vias}({bb});way["railway"~"^(rail|subway|light_rail|tram)$"]({bb});',
              f'way["natural"~"^(water|wood|beach)$"]({bb});relation["natural"="water"]({bb});'
              f'way["waterway"~"^(river|canal)$"]({bb});way["water"]({bb});'
              f'way["leisure"~"^(park|garden|pitch|playground|nature_reserve)$"]({bb});'
              f'way["landuse"~"^(grass|forest|meadow|recreation_ground|cemetery|village_green)$"]({bb});']
    if detalle:
        partes.append(f'way["building"]({bb});relation["building"]({bb});')
    total, fallidas = [], 0
    for q in partes:
        r = overpass_json(f"[out:json][timeout:180];({q});out geom qt;")
        if r is None:
            fallidas += 1
        else:
            total += r
    return (None if fallidas == len(partes) else total), fallidas


def capa(t: dict) -> str | None:
    if "building" in t:
        return "edificio"
    if t.get("natural") == "water" or "water" in t or t.get("waterway") in ("riverbank",):
        return "agua"
    if t.get("waterway") in ("river", "canal"):
        return "rio"
    if t.get("natural") in ("wood",) or t.get("landuse") in ("forest",):
        return "bosque"
    if t.get("leisure") or t.get("landuse"):
        return "verde"
    if t.get("natural") == "beach":
        return "playa"
    if "railway" in t:
        return "tren"
    if "highway" in t:
        return "via"
    return None


def anillos_de(trozos: list[list]) -> list[list]:
    """Une los tramos de una relación (orillas, contornos partidos) en anillos cerrados.
    Los que no llegan a cerrarse se descartan: rellenarlos pintaría manchas falsas."""
    libres = [t[:] for t in trozos if len(t) >= 2]
    out = []
    while libres:
        a = libres.pop(0)
        while a[0] != a[-1]:
            for i, t in enumerate(libres):
                if t[0] == a[-1]:
                    a += t[1:]
                elif t[-1] == a[-1]:
                    a += t[-2::-1]
                elif t[-1] == a[0]:
                    a = t[:-1] + a
                elif t[0] == a[0]:
                    a = t[:0:-1] + a
                else:
                    continue
                libres.pop(i)
                break
            else:
                break
        if a[0] == a[-1] and len(a) >= 4:
            out.append(a)
    return out


def dentro(x, y, anillo) -> bool:
    c = False
    for i in range(len(anillo)):
        x1, y1 = anillo[i - 1]
        x2, y2 = anillo[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-9) + x1:
            c = not c
    return c


def mapa(lat: float, lon: float, radio: float, detalle: bool, osm: str | None = None) -> dict:
    pr = proyector(lat, lon)
    tol = 1.2 if detalle else 5.0
    elems, fallidas = overpass(lat, lon, radio * 1.15, detalle)
    if elems is None:
        return {"radio": radio, "elementos": [], "destacado": False, "fallo": "servidores de OpenStreetMap sin respuesta"}
    feats, destacado = [], None
    for e in elems:
        t = e.get("tags", {})
        c = capa(t)
        if not c:
            continue
        anillos, huecos = [], []
        if e["type"] == "way" and e.get("geometry"):
            anillos = [[pr(g["lat"], g["lon"]) for g in e["geometry"]]]
        elif e["type"] == "relation":
            miembros = lambda rol: [[(g["lat"], g["lon"]) for g in m.get("geometry", [])] for m in e.get("members", [])
                                    if m.get("type") == "way" and m.get("role") == rol and m.get("geometry")]
            anillos = [[pr(*g) for g in r] for r in anillos_de(miembros("outer"))]
            huecos = [[pr(*g) for g in r] for r in anillos_de(miembros("inner"))]
        for a in anillos:
            if len(a) < 2:
                continue
            a = dp(a, tol)
            if all(abs(x) > radio * 1.2 or abs(y) > radio * 1.2 for x, y in a):
                continue
            f = {"c": c, "p": [v for xy in a for v in (round(xy[0]), round(xy[1]))]}
            hs = [h for h in (dp(h, tol) for h in huecos) if len(h) >= 4 and dentro(h[0][0], h[0][1], a)]
            if hs:
                f["h"] = [[v for xy in h for v in (round(xy[0]), round(xy[1]))] for h in hs]
            if c == "via":
                f["k"] = VIAS.get(t.get("highway"), 7)
                if t.get("tunnel") == "yes":
                    f["tunel"] = 1
                if t.get("bridge") == "yes":
                    f["puente"] = 1
            if c == "tren" and t.get("tunnel") == "yes":
                f["tunel"] = 1
            if t.get("name") and c in ("via", "verde", "agua", "rio") or (c == "edificio" and t.get("name") and detalle):
                f["n"] = t["name"][:60]
            if c == "edificio" and (osm == f"{e['type']}/{e['id']}" or (destacado is None and not osm and len(a) > 3 and dentro(0, 0, a))):
                f["d"] = 1
                destacado = f
            feats.append(f)
    orden = {"verde": 0, "bosque": 0, "playa": 0, "agua": 1, "rio": 2, "edificio": 3, "tren": 4, "via": 5}
    feats.sort(key=lambda f: (orden.get(f["c"], 9), -f.get("k", 0)))
    out = {"radio": radio, "elementos": feats, "destacado": bool(destacado)}
    if fallidas:
        out["fallo"] = f"parcial: {fallidas} consulta(s) sin respuesta"
    return out


_paises = None


def localizador(lat: float, lon: float, caja: list | None = None, clases: dict | None = None, puntos: list | None = None) -> dict | None:
    global _paises
    if _paises is None:
        cuerpo, _ = pedir(NATURAL_EARTH, 80_000_000)
        _paises = json.loads(cuerpo)["features"] if cuerpo else []
    if not _paises:
        return None

    def anillos(g):
        if g["type"] == "Polygon":
            return g["coordinates"]
        return [r for poly in g["coordinates"] for r in poly]
    propio = None
    for f in _paises:
        for poly in (f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiPolygon" else [f["geometry"]["coordinates"]]):
            if dentro(lon, lat, [(x, y) for x, y in poly[0]]):
                propio = f
                break
        if propio:
            break
    # Ventana: la caja pedida, el país (si es mediano) o un recuadro de 12° alrededor del punto
    if caja:
        w, s, e, n = caja
    elif propio:
        xs = [x for r in anillos(propio["geometry"]) for x, _ in r]
        ys = [y for r in anillos(propio["geometry"]) for _, y in r]
        w, s, e, n = min(xs), min(ys), max(xs), max(ys)
        if e - w > 30 or n - s > 20 or not (w <= lon <= e and s <= lat <= n):
            w, s, e, n = lon - 8, lat - 6, lon + 8, lat + 6
    else:
        w, s, e, n = lon - 8, lat - 6, lon + 8, lat + 6
    if not caja:
        mx, my = (e - w) * .25 + .5, (n - s) * .25 + .5
        w, s, e, n = w - mx, s - my, e + mx, n + my
    k = math.cos(math.radians((s + n) / 2))
    tol = max(e - w, n - s) / 400
    out = []
    for f in _paises:
        for r in anillos(f["geometry"]):
            if not any(w <= x <= e and s <= y <= n for x, y in r):
                continue
            a = dp([(round(x * k, 4), round(y, 4)) for x, y in r], tol)
            if len(a) < 3:
                continue
            a3 = f["properties"].get("ADM0_A3") or f["properties"].get("ISO_A3")
            q = {"p": [round(v, 3) for xy in a for v in xy], "propio": (f is propio and not clases) or None, "a3": a3,
                 "n": f["properties"].get("NAME_ES") or f["properties"].get("NAME")}
            if clases and a3 in clases:
                q["clase"] = clases[a3]
            out.append(q)
    return {"caja": [round(w * k, 3), round(s, 3), round(e * k, 3), round(n, 3)], "punto": [round(lon * k, 4), round(lat, 4)],
            "pais": (propio or {}).get("properties", {}).get("NAME_ES") or (propio or {}).get("properties", {}).get("NAME"),
            "paises": [x for x in out],
            "puntos": [{"n": q[0], "p": [round(q[2] * k, 4), round(q[1], 4)], **({"d": q[3]} if len(q) > 3 else {})} for q in (puntos or [])]}


# ── Programa ─────────────────────────────────────────────────────────────────

def incompleto(f: dict) -> list[str]:
    """Qué falta por culpa de un servidor caído (no por falta de datos), para reintentarlo luego."""
    falta = [k for k, m in (f.get("mapas") or {}).items() if isinstance(m, dict) and m.get("fallo")]
    if not f.get("lugar") and not f.get("region") and (f.get("pedido") or {}).get("municipio"):
        falta.append("lugar")
    return falta


def pedido_de(f: dict) -> dict:
    """Reconstruye el pedido de una ficha antigua que no lo guardó."""
    if f.get("pedido"):
        return dict(f["pedido"])
    p = {k: f.get(k) for k in ("clave", "nombre", "municipio", "pais", "galeria", "galeria_medio", "estado") if f.get(k)}
    lugar = f.get("lugar") or {}
    if lugar.get("origen", "").startswith("redacción") and lugar.get("lat") is not None:
        p["lat"], p["lon"] = lugar["lat"], lugar["lon"]
    return p


def reintentos(salida: Path, hechos: set[str], maximo: int = 3, dias: int = 10) -> list[dict]:
    """Fichas recientes con mapas vacíos por fallos de servidor (o anteriores a esta comprobación)."""
    limite = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)).strftime("%Y-%m-%dT%H:%MZ")
    out = []
    for ruta in sorted(salida.glob("*.json"), key=lambda r: r.stat().st_mtime):
        if ruta.name in ("indice.json", "pedidos.json") or ruta.stem in hechos:
            continue
        try:
            f = json.loads(ruta.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if f.get("region") or f.get("generado", "") < limite or f.get("intentos", 0) >= 6:
            continue
        mapas = f.get("mapas") or {}
        viejo_vacio = "incompleto" not in f and (not f.get("lugar") or any(
            not (m or {}).get("elementos") for k, m in mapas.items() if k in ("entorno", "barrio")))
        if f.get("incompleto") or viejo_vacio:
            p = pedido_de(f)
            p["_intentos"] = f.get("intentos", 0) + 1
            out.append(p)
        if len(out) >= maximo:
            break
    return out


def ficha(p: dict, salida: Path) -> dict:
    DIAG.clear()
    wiki = wikipedia(p["wikipedia"]) if p.get("wikipedia") and not p.get("region") else None
    lugar = None if p.get("region") else situar(p, wiki)
    f = {"clave": p["clave"], "nombre": p["nombre"], "municipio": p.get("municipio"), "pais": p.get("pais"),
         "galeria": p.get("galeria"), "galeria_medio": p.get("galeria_medio"), "estado": p.get("estado"),
         "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "lugar": lugar,
         "pedido": p}
    if wiki:
        f["wikipedia"] = {k: wiki[k] for k in ("url", "titulo", "wikidata", "commons_categoria") if wiki.get(k)}
    foto = buscar_foto(p, lugar, wiki)
    if foto:
        # Solo la referencia: Pyxis no descarga ni guarda imágenes; la página enlaza el archivo en Commons.
        f["foto"] = {k: foto[k] for k in ("titulo", "pagina", "autor", "licencia", "licencia_url", "descripcion", "fecha", "como", "es_del_lugar")}
    if p.get("region"):
        r = p["region"]
        f["mapas"] = {"situacion": localizador(p["lat"], p["lon"], r.get("caja"), r.get("clases"), r.get("puntos"))}
        f["atribucion_mapa"] = "Natural Earth (dominio público)"
        f["region"] = {"leyenda": r.get("leyenda", {})}
    elif lugar:
        exacto = lugar.get("precision") != "municipio"
        f["mapas"] = {}
        if exacto:
            f["mapas"]["entorno"] = mapa(lugar["lat"], lugar["lon"], 420, True, lugar.get("osm"))
            if not f["mapas"]["entorno"]["destacado"] and lugar.get("osm"):
                f["mapas"]["entorno"] = mapa(lugar["lat"], lugar["lon"], 420, True)
        f["mapas"]["barrio"] = mapa(lugar["lat"], lugar["lon"], 1800, False)
        f["mapas"]["situacion"] = localizador(lugar["lat"], lugar["lon"])
        f["atribucion_mapa"] = "© colaboradores de OpenStreetMap (ODbL) · Natural Earth"
    f["incompleto"] = incompleto(f)
    if DIAG:
        f["diagnostico"] = DIAG[:12]
    return f


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pedidos")
    ap.add_argument("salida")
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args(argv)
    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    pedidos = json.loads(Path(a.pedidos).read_text(encoding="utf-8")).get("lugares", [])
    indice_p = salida / "indice.json"
    indice = json.loads(indice_p.read_text(encoding="utf-8")) if indice_p.exists() else {}
    inicio = time.time()
    pedidos += reintentos(salida, {p.get("clave", "") for p in pedidos})
    for p in pedidos:
        if not re.fullmatch(r"[a-z0-9-]{3,80}", p.get("clave", "")):
            print("clave no válida:", p.get("clave"))
            continue
        destino = salida / f"{p['clave']}.json"
        intentos = p.pop("_intentos", 0)
        if intentos and time.time() - inicio > 12 * 60:
            print(p["clave"], "reintento aplazado: sin tiempo en esta ejecución")
            continue
        if destino.exists() and not a.forzar and not p.get("rehacer") and not intentos:
            continue
        try:
            f = ficha(p, salida)
        except Exception as e:  # una ficha fallida no para las demás
            print(p["clave"], "ERROR", e)
            continue
        if intentos:
            f["intentos"] = intentos
        if destino.exists():  # un reintento no estropea lo que ya estaba bien
            try:
                viejo = json.loads(destino.read_text(encoding="utf-8"))
            except ValueError:
                viejo = {}
            for k, m in (viejo.get("mapas") or {}).items():
                nuevo = (f.get("mapas") or {}).get(k)
                if (m or {}).get("elementos") and (not nuevo or nuevo.get("fallo")):
                    f.setdefault("mapas", {})[k] = m
            if viejo.get("foto") and not f.get("foto") and not p.get("rehacer") and es_foto(viejo["foto"].get("titulo", "")):
                f["foto"] = viejo["foto"]
            if viejo.get("lugar") and not f.get("lugar"):
                f["lugar"] = viejo["lugar"]
            f["incompleto"] = incompleto(f)
        destino.write_text(json.dumps(f, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        indice[p["clave"]] = {"nombre": p["nombre"], "foto": bool(f.get("foto")), "mapa": bool(f.get("mapas")),
                              "generado": f["generado"], "bytes": destino.stat().st_size}
        print(p["clave"], "foto" if f.get("foto") else "sin foto", "mapa" if f.get("mapas") else "sin mapa",
              (f.get("lugar") or {}).get("origen"), destino.stat().st_size)
    indice_p.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
