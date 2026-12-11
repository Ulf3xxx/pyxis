"""Fotos con licencia libre y mapas de situación para las noticias de arquitectura y urbanismo.

Lee una lista de lugares (medios/pedidos.json en el repositorio de datos) y, para cada uno que no
tenga ya su ficha, escribe medios/<clave>.json y, si hay foto libre, medios/<clave>.jpg:

1. Sitúa el lugar: coordenadas que da quien redacta la noticia; si no las hay, Wikidata y, después,
   Nominatim (OpenStreetMap). Se respeta robots.txt en todos los casos.
2. Foto: la imagen principal del lugar en Wikidata (P18), una búsqueda por nombre en Wikimedia
   Commons o, como último recurso, una foto de Commons tomada a menos de 150 m. Solo se aceptan
   dominio público, CC0, CC BY y CC BY-SA; nunca licencias «no comercial» o «sin obras derivadas».
   Se guarda reducida (1200 px) y sin metadatos, con autor, licencia y enlace al original.
3. Mapa: datos de OpenStreetMap (Overpass) en dos escalas, el entorno (unos 450 m alrededor) y el
   barrio (unos 1,6 km), proyectados a metros y simplificados, más un mapa de localización del país
   (Natural Earth, dominio público). La página los dibuja en SVG con los colores del tema.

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

from pyxis.recolector import Robots
from pyxis.sonda_rss import AGENTE, descargar

LICENCIAS_OK = re.compile(r"^(cc0|public domain|pd\b|pd-|cc[ -]by(-sa)?[ -]?\d)", re.I)
LICENCIAS_NO = re.compile(r"\b(nc|nd|fair use|non-free)\b", re.I)
COMMONS = "https://commons.wikimedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
OVERPASS = "https://overpass-api.de/api/interpreter"
NATURAL_EARTH = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
                 "ne_50m_admin_0_countries.geojson")
ROB = Robots()
_ultimo: dict[str, float] = {}


def pedir(url: str, limite: int = 25_000_000, pausa: float = 1.1) -> tuple[bytes | None, str]:
    """GET respetando robots.txt y una pausa mínima por servidor."""
    permitido, _ = ROB.permite(url)
    if not permitido:
        return None, "robots.txt no lo permite"
    host = urllib.parse.urlparse(url).netloc
    espera = _ultimo.get(host, 0) + pausa - time.time()
    if espera > 0:
        time.sleep(espera)
    codigo, _, cuerpo, error = descargar(url, limite)
    _ultimo[host] = time.time()
    if error or not cuerpo or (codigo and codigo >= 400):
        return None, error or f"HTTP {codigo}"
    return cuerpo, ""


def api(base: str, **p) -> dict | None:
    p.setdefault("format", "json")
    cuerpo, _ = pedir(base + "?" + urllib.parse.urlencode(p))
    try:
        return json.loads(cuerpo) if cuerpo else None
    except ValueError:
        return None


# ── Situar el lugar ──────────────────────────────────────────────────────────

def wikidata_entidad(qid: str) -> dict | None:
    d = api(WIKIDATA, action="wbgetentities", ids=qid, props="claims|labels|sitelinks", languages="es|en")
    return (d or {}).get("entities", {}).get(qid)


def wikidata_buscar(nombre: str) -> str | None:
    d = api(WIKIDATA, action="wbsearchentities", search=nombre, language="es", uselang="es", limit=1, type="item")
    r = (d or {}).get("search") or []
    return r[0]["id"] if r else None


def reclamo(ent: dict, prop: str):
    for c in (ent or {}).get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if v is not None:
            return v
    return None


def situar(p: dict) -> tuple[dict | None, dict | None]:
    """Devuelve (lugar, entidad de Wikidata)."""
    ent = None
    qid = p.get("wikidata") or (wikidata_buscar(p["nombre"]) if p.get("buscar_wikidata") else None)
    if qid:
        ent = wikidata_entidad(qid)
    if p.get("lat") is not None and p.get("lon") is not None:
        return {"lat": float(p["lat"]), "lon": float(p["lon"]), "origen": "redacción", "precision": p.get("precision", "aproximada")}, ent
    v = reclamo(ent, "P625") if ent else None
    if v:
        return {"lat": v["latitude"], "lon": v["longitude"], "origen": "Wikidata", "precision": "exacta"}, ent
    q = ", ".join(x for x in (p["nombre"], p.get("municipio"), p.get("pais")) if x)
    r = api(NOMINATIM, q=q, limit=1, format="jsonv2", extratags=1)
    if r:
        x = r[0]
        if not ent and (x.get("extratags") or {}).get("wikidata"):
            ent = wikidata_entidad(x["extratags"]["wikidata"])
        return {"lat": float(x["lat"]), "lon": float(x["lon"]), "origen": "OpenStreetMap (Nominatim)",
                "precision": "exacta" if x.get("category") in ("building", "amenity", "tourism", "historic") else "aproximada",
                "osm": f"{x.get('osm_type')}/{x.get('osm_id')}"}, ent
    if p.get("municipio"):
        r = api(NOMINATIM, q=", ".join(x for x in (p["municipio"], p.get("pais")) if x), limit=1, format="jsonv2")
        if r:
            return {"lat": float(r[0]["lat"]), "lon": float(r[0]["lon"]), "origen": "OpenStreetMap (Nominatim)", "precision": "municipio"}, ent
    return None, ent


# ── Foto libre ───────────────────────────────────────────────────────────────

def limpio(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def info_archivos(titulos: list[str]) -> list[dict]:
    if not titulos:
        return []
    d = api(COMMONS, action="query", titles="|".join(titulos[:20]), prop="imageinfo",
            iiprop="url|size|extmetadata|mime", iiurlwidth=1600)
    out = []
    for pg in ((d or {}).get("query", {}).get("pages", {}) or {}).values():
        ii = (pg.get("imageinfo") or [{}])[0]
        if not ii or ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        m = ii.get("extmetadata", {})
        lic = limpio(m.get("LicenseShortName", {}).get("value", ""))
        if not LICENCIAS_OK.search(lic) or LICENCIAS_NO.search(lic):
            continue
        if ii.get("width", 0) < 800:
            continue
        lat, lon = m.get("GPSLatitude", {}).get("value"), m.get("GPSLongitude", {}).get("value")
        out.append({"titulo": pg["title"], "miniatura": ii.get("thumburl") or ii.get("url"),
                    "pagina": ii.get("descriptionurl"), "ancho": ii.get("width"), "alto": ii.get("height"),
                    "autor": limpio(m.get("Artist", {}).get("value", "")) or "Autor desconocido",
                    "licencia": lic, "licencia_url": m.get("LicenseUrl", {}).get("value", ""),
                    "descripcion": limpio(m.get("ImageDescription", {}).get("value", ""))[:300],
                    "fecha": limpio(m.get("DateTimeOriginal", {}).get("value", ""))[:40],
                    "lat": float(lat) if lat else None, "lon": float(lon) if lon else None})
    return out


def distancia(a1, o1, a2, o2) -> float:
    return math.hypot((o2 - o1) * math.cos(math.radians(a1)) * 111320, (a2 - a1) * 110540)


def buscar_foto(p: dict, lugar: dict | None, ent: dict | None) -> dict | None:
    if p.get("sin_foto"):
        return None
    if p.get("commons"):
        r = info_archivos(["File:" + p["commons"].removeprefix("File:")])
        if r:
            return {**r[0], "como": "elegida por la redacción", "es_del_lugar": True}
    p18 = reclamo(ent, "P18") if ent else None
    if p18:
        r = info_archivos(["File:" + p18])
        if r:
            return {**r[0], "como": "imagen principal del lugar en Wikidata", "es_del_lugar": True}
    consulta = p.get("consulta_commons") or p["nombre"]
    d = api(COMMONS, action="query", list="search", srsearch=consulta + " filetype:bitmap", srnamespace=6, srlimit=10)
    titulos = [x["title"] for x in (d or {}).get("query", {}).get("search", [])]
    candidatas = info_archivos(titulos)
    if lugar and lugar.get("precision") != "municipio":
        candidatas = [c for c in candidatas if c["lat"] is None or distancia(lugar["lat"], lugar["lon"], c["lat"], c["lon"]) < 600]
    if candidatas:
        return {**candidatas[0], "como": "búsqueda por nombre en Wikimedia Commons", "es_del_lugar": True}
    if lugar and lugar.get("precision") != "municipio" and not p.get("solo_del_lugar"):
        d = api(COMMONS, action="query", list="geosearch", gscoord=f"{lugar['lat']}|{lugar['lon']}",
                gsradius=150, gsnamespace=6, gslimit=15)
        geo = sorted((d or {}).get("query", {}).get("geosearch", []), key=lambda x: x.get("dist", 1e9))
        r = info_archivos([x["title"] for x in geo])
        if r:
            orden = {x["title"]: x.get("dist", 0) for x in geo}
            r.sort(key=lambda c: orden.get(c["titulo"], 1e9))
            return {**r[0], "como": f"foto de Commons tomada a unos {round(orden.get(r[0]['titulo'], 0))} m",
                    "es_del_lugar": False}
    return None


def guardar_foto(f: dict, destino: Path) -> dict | None:
    cuerpo, error = pedir(f["miniatura"], 40_000_000)
    if not cuerpo:
        return None
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(cuerpo)).convert("RGB")
        im.thumbnail((1200, 1200))
        im.save(destino, "JPEG", quality=80, optimize=True, progressive=True)
        ancho, alto = im.size
    except Exception:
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


def overpass(lat: float, lon: float, radio: float, detalle: bool) -> list:
    dlat, dlon = radio / 110540, radio / (math.cos(math.radians(lat)) * 111320)
    bb = f"{lat - dlat},{lon - dlon},{lat + dlat},{lon + dlon}"
    vias = "" if detalle else '["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"]'
    q = (f'[out:json][timeout:90];('
         f'way["highway"]{vias}({bb});'
         f'way["railway"~"^(rail|subway|light_rail|tram)$"]({bb});'
         f'way["natural"~"^(water|wood|beach)$"]({bb});relation["natural"="water"]({bb});'
         f'way["waterway"~"^(river|canal)$"]({bb});way["water"]({bb});'
         f'way["leisure"~"^(park|garden|pitch|playground|nature_reserve)$"]({bb});'
         f'way["landuse"~"^(grass|forest|meadow|recreation_ground|cemetery|village_green)$"]({bb});'
         + (f'way["building"]({bb});' if detalle else "") + ');out geom qt;')
    cuerpo, _ = pedir(OVERPASS + "?" + urllib.parse.urlencode({"data": q}), 60_000_000, pausa=5)
    try:
        return json.loads(cuerpo).get("elements", []) if cuerpo else []
    except ValueError:
        return []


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


def dentro(x, y, anillo) -> bool:
    c = False
    for i in range(len(anillo)):
        x1, y1 = anillo[i - 1]
        x2, y2 = anillo[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-9) + x1:
            c = not c
    return c


def mapa(lat: float, lon: float, radio: float, detalle: bool) -> dict:
    pr = proyector(lat, lon)
    tol = 1.2 if detalle else 5.0
    elems = overpass(lat, lon, radio * 1.15, detalle)
    feats, destacado = [], None
    for e in elems:
        t = e.get("tags", {})
        c = capa(t)
        if not c:
            continue
        anillos = []
        if e["type"] == "way" and e.get("geometry"):
            anillos = [[pr(g["lat"], g["lon"]) for g in e["geometry"]]]
        elif e["type"] == "relation":
            anillos = [[pr(g["lat"], g["lon"]) for g in m.get("geometry", [])] for m in e.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        for a in anillos:
            if len(a) < 2:
                continue
            a = dp(a, tol)
            if all(abs(x) > radio * 1.2 or abs(y) > radio * 1.2 for x, y in a):
                continue
            f = {"c": c, "p": [v for xy in a for v in (round(xy[0]), round(xy[1]))]}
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
            if c == "edificio" and destacado is None and len(a) > 3 and dentro(0, 0, a):
                f["d"] = 1
                destacado = f
            feats.append(f)
    orden = {"verde": 0, "bosque": 0, "playa": 0, "agua": 1, "rio": 2, "edificio": 3, "tren": 4, "via": 5}
    feats.sort(key=lambda f: (orden.get(f["c"], 9), -f.get("k", 0)))
    return {"radio": radio, "elementos": feats, "destacado": bool(destacado)}


_paises = None


def localizador(lat: float, lon: float) -> dict | None:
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
    # Ventana: el país (si es mediano) o un recuadro de 12° alrededor del punto
    if propio:
        xs = [x for r in anillos(propio["geometry"]) for x, _ in r]
        ys = [y for r in anillos(propio["geometry"]) for _, y in r]
        w, s, e, n = min(xs), min(ys), max(xs), max(ys)
        if e - w > 30 or n - s > 20 or not (w <= lon <= e and s <= lat <= n):
            w, s, e, n = lon - 8, lat - 6, lon + 8, lat + 6
    else:
        w, s, e, n = lon - 8, lat - 6, lon + 8, lat + 6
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
            out.append({"p": [round(v, 3) for xy in a for v in xy], "propio": f is propio or None})
    return {"caja": [round(w * k, 3), round(s, 3), round(e * k, 3), round(n, 3)], "punto": [round(lon * k, 4), round(lat, 4)],
            "pais": (propio or {}).get("properties", {}).get("NAME_ES") or (propio or {}).get("properties", {}).get("NAME"),
            "paises": [x for x in out]}


# ── Programa ─────────────────────────────────────────────────────────────────

def ficha(p: dict, salida: Path) -> dict:
    lugar, ent = situar(p)
    f = {"clave": p["clave"], "nombre": p["nombre"], "municipio": p.get("municipio"), "pais": p.get("pais"),
         "galeria": p.get("galeria"), "galeria_medio": p.get("galeria_medio"), "estado": p.get("estado"),
         "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "lugar": lugar}
    foto = buscar_foto(p, lugar, ent)
    if foto:
        g = guardar_foto(foto, salida / f"{p['clave']}.jpg")
        if g:
            f["foto"] = {**g, **{k: foto[k] for k in ("titulo", "pagina", "autor", "licencia", "licencia_url", "descripcion", "fecha", "como", "es_del_lugar")}}
    if lugar:
        exacto = lugar.get("precision") != "municipio"
        f["mapas"] = {}
        if exacto:
            f["mapas"]["entorno"] = mapa(lugar["lat"], lugar["lon"], 420, True)
        f["mapas"]["barrio"] = mapa(lugar["lat"], lugar["lon"], 1800, False)
        f["mapas"]["situacion"] = localizador(lugar["lat"], lugar["lon"])
        f["atribucion_mapa"] = "© colaboradores de OpenStreetMap (ODbL) · Natural Earth"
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
    for p in pedidos:
        if not re.fullmatch(r"[a-z0-9-]{3,80}", p.get("clave", "")):
            print("clave no válida:", p.get("clave"))
            continue
        destino = salida / f"{p['clave']}.json"
        if destino.exists() and not a.forzar and not p.get("rehacer"):
            continue
        try:
            f = ficha(p, salida)
        except Exception as e:  # una ficha fallida no para las demás
            print(p["clave"], "ERROR", e)
            continue
        destino.write_text(json.dumps(f, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        indice[p["clave"]] = {"nombre": p["nombre"], "foto": bool(f.get("foto")), "mapa": bool(f.get("mapas")),
                              "generado": f["generado"], "bytes": destino.stat().st_size}
        print(p["clave"], "foto" if f.get("foto") else "sin foto", "mapa" if f.get("mapas") else "sin mapa",
              (f.get("lugar") or {}).get("origen"), destino.stat().st_size)
    indice_p.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
