# Pyxis — brújula de actualidad
# Copyright (C) 2026 Ulf3xxx y colaboradores de Pyxis
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Geopolítica: los focos que sigue la Hemeroteca, cada uno con su mapa, sus hilos y su cobertura.

Entrada (repositorio de datos):
- geo/focos.json: alcance de cada foco, su mapa (caja, grupos de países, puntos) y las palabras con
  las que se le asignan hilos y noticias. Es configuración editorial; no contiene hechos.
- hilos/ (pyxis/hilos.py) y ediciones/.

Salida (geo/):
- mundo.json: el mapa del mundo (Natural Earth 1:110m, dominio público) con los focos señalados.
- <foco>.json: el mapa de la región (Natural Earth 1:50m), los hilos del foco, sus noticias de los
  últimos 7 días y la cobertura diaria de los últimos 30 días.
- indice.json: resumen de todos los focos.

Asignación: un hilo pertenece a un foco si al menos la mitad de sus titulares nombran alguna de las
palabras del foco; una noticia, si su titular nombra alguna. Un foco de relación entre dos actores
pide además una palabra de su lista «con». Solo cuentan las secciones de actualidad (no Arquitectura
ni Noticias positivas). Todo lo que se muestra sale de la
Hemeroteca, con su fecha; la cobertura es un recuento propio de noticias distintas por día.

Uso: python -m pyxis.geopolitica <ruta a pyxis-datos>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

from pyxis import medios
from pyxis.hilos import ORDEN_ED, RUTINA

DISPUTAS = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
            "ne_50m_admin_0_breakaway_disputed_areas.geojson")
MUNDO = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
         "ne_110m_admin_0_countries.geojson")
SECCIONES = {"geo", "internacional", "espana", "economia", "tecnologia", "ia", "ambiente"}  # no arquitectura ni positivas
DIAS_NOTICIAS = 7
DIAS_COBERTURA = 30


def plano(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def patron(palabras: list[str]) -> re.Pattern:
    return re.compile(r"(?<![a-z])(" + "|".join(re.escape(plano(p)) for p in palabras) + r")(?![a-z])")


def casa(f: dict):
    """Función que dice si un titular es del foco: alguna de sus «palabras» y, si el foco pide «con»,
    también alguna de esas (para focos de relación entre dos actores)."""
    rx = patron(f["palabras"])
    rc = patron(f["con"]) if f.get("con") else None
    return lambda t: bool(rx.search(plano(t))) and (rc is None or bool(rc.search(plano(t))))


# ── Mapas ────────────────────────────────────────────────────────────────────

_disputas = None


def mapa_region(f: dict) -> dict | None:
    """Mapa de la región. Los territorios en disputa que pide el foco se dibujan encima, con su propio
    texto: la capa de países de Natural Earth asigna algunos (Crimea) a quien los controla."""
    global _disputas
    w, s, e, n = f["caja"]
    clases = {a3: k for k, g in f.get("grupos", {}).items() for a3 in g.get("paises", [])}
    m = medios.localizador((s + n) / 2, (w + e) / 2, f["caja"], clases, f.get("puntos"))
    if m and f.get("disputas"):
        if _disputas is None:
            cuerpo, _ = medios.pedir(DISPUTAS, 20_000_000)
            _disputas = json.loads(cuerpo)["features"] if cuerpo else []
        k = math.cos(math.radians((s + n) / 2))
        tol = max(e - w, n - s) / 400
        for ft in _disputas:
            texto = f["disputas"].get(ft["properties"].get("BRK_NAME"))
            if not texto:
                continue
            g = ft["geometry"]
            for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
                a = medios.dp([(round(x * k, 4), round(y, 4)) for x, y in poly[0]], tol)
                if len(a) >= 3:
                    m["paises"].append({"p": [round(v, 3) for xy in a for v in xy], "clase": "disputa", "n": texto})
    return m


def mapa_mundo(focos: list[dict]) -> dict | None:
    cuerpo, _ = medios.pedir(MUNDO, 20_000_000)
    if not cuerpo:
        return None
    feats = json.loads(cuerpo)["features"]
    k = math.cos(math.radians(25))  # equirectangular con paralelo de referencia a 25°: proporciones razonables
    de_foco = {a3: f["id"] for f in focos for g in f.get("grupos", {}).values() for a3 in g.get("paises", [])}
    paises = []
    for ft in feats:
        p = ft["properties"]
        a3 = p.get("ADM0_A3") or p.get("ISO_A3")
        if a3 == "ATA":
            continue
        g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            r = medios.dp([(round(x * k, 3), round(y, 3)) for x, y in poly[0]], 0.25)
            if len(r) < 3:
                continue
            q = {"p": [round(v, 1) for xy in r for v in xy], "n": p.get("NAME_ES") or p.get("NAME")}
            if a3 in de_foco:
                q["foco"] = de_foco[a3]
            paises.append(q)
    marcas = []
    for f in focos:
        lat, lon = f.get("etiqueta") or [(f["caja"][1] + f["caja"][3]) / 2, (f["caja"][0] + f["caja"][2]) / 2]
        marcas.append({"id": f["id"], "nombre": f["nombre"], "p": [round(lon * k, 2), lat]})
    return {"caja": [round(-180 * k, 2), -58, round(180 * k, 2), 84], "paises": paises, "focos": marcas}


# ── Hemeroteca ───────────────────────────────────────────────────────────────

def noticias(datos: Path) -> list[dict]:
    """Noticias distintas por día (primera aparición del titular en ese día), sin partes de bolsa."""
    eds = []
    for f in (datos / "ediciones").glob("*.json"):
        if f.name == "indice.json" or "prueba" in f.stem:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if (d.get("contenido") or {}).get("secciones"):
            eds.append((d.get("fecha", f.stem[:10]), ORDEN_ED.get(d.get("edicion"), 9), f.stem, d))
    eds.sort(key=lambda x: (x[0], x[1]))
    out, vistos = [], set()
    for fecha, _, ed_id, d in eds:
        for s in d["contenido"]["secciones"]:
            for n in s.get("noticias", []):
                t = (n.get("titular") or "").strip()
                if not t or RUTINA.search(t) or s.get("id") not in SECCIONES or (fecha, plano(t)) in vistos:
                    continue
                vistos.add((fecha, plano(t)))
                out.append({"fecha": fecha, "edicion": ed_id, "seccion": s.get("id"), "titular": t,
                            "estado": n.get("estado"), "texto": (n.get("texto") or "")[:400]})
    return out


def construir(datos: Path) -> tuple[dict, dict[str, dict], dict | None]:
    cfg = json.loads((datos / "geo" / "focos.json").read_text(encoding="utf-8"))
    focos = cfg["focos"]
    hix = json.loads((datos / "hilos" / "indice.json").read_text(encoding="utf-8")) if (datos / "hilos" / "indice.json").exists() else {"hilos": []}
    hilos = {}
    for h in hix.get("hilos", []):
        try:
            hilos[h["id"]] = json.loads((datos / "hilos" / f"{h['id']}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    ns = noticias(datos)
    hoy = dt.date.fromisoformat(max((n["fecha"] for n in ns), default=dt.date.today().isoformat()))
    det_idx = {}
    if (datos / "detective" / "indice.json").exists():
        det_idx = {x["id"]: x for x in json.loads((datos / "detective" / "indice.json").read_text(encoding="utf-8")).get("expedientes", [])}

    salida, resumen = {}, []
    for f in focos:
        es = casa(f)
        # hilos
        mis = []
        for hid, h in hilos.items():
            tits = [e["titular"] for e in h.get("cronologia", [])]
            if tits and sum(1 for t in tits if es(t)) / len(tits) >= 0.5:
                mis.append(h)
        mis.sort(key=lambda h: (h.get("activo", False), h["hasta"], h["entradas"]), reverse=True)
        # noticias
        propias = [n for n in ns if es(n["titular"])]
        desde_n = (hoy - dt.timedelta(days=DIAS_NOTICIAS - 1)).isoformat()
        desde_c = hoy - dt.timedelta(days=DIAS_COBERTURA - 1)
        por_dia = Counter(n["fecha"] for n in propias)
        cobertura = [[(desde_c + dt.timedelta(days=i)).isoformat(), por_dia.get((desde_c + dt.timedelta(days=i)).isoformat(), 0)]
                     for i in range(DIAS_COBERTURA)]
        recientes = [n for n in propias if n["fecha"] >= desde_n][::-1][:20]
        # lo último: las entradas más recientes de los hilos del foco
        ultimo = sorted(((e, h) for h in mis for e in h["cronologia"]), key=lambda x: (x[0]["fecha"], x[0]["edicion"]), reverse=True)
        lo_ultimo, vistos = [], set()
        for e, h in ultimo:
            if h["id"] in vistos:
                continue
            vistos.add(h["id"])
            lo_ultimo.append({"fecha": e["fecha"], "edicion": e["edicion"], "titular": e["titular"], "hilo": h["id"]})
            if len(lo_ultimo) >= 5:
                break
        dets = sorted({d["id"] for h in mis for d in h.get("detective", [])} | set(f.get("detective", [])))
        ficha = {k: f[k] for k in ("id", "nombre", "alcance", "nota_mapa") if f.get(k)}
        ficha.update({
            "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "hasta": hoy.isoformat(),
            "leyenda": {**{k: g["nombre"] for k, g in f.get("grupos", {}).items()},
                        **({"disputa": "Territorio en disputa"} if f.get("disputas") else {})},
            "mapa": mapa_region(f),
            "lo_ultimo": lo_ultimo,
            "hilos": [{k: h[k] for k in ("id", "titulo", "desde", "hasta", "dias", "entradas", "activo")} for h in mis],
            "noticias": recientes,
            "cobertura": cobertura,
            "detective": [{"id": d, "titulo": det_idx.get(d, {}).get("titulo", d)} for d in dets],
        })
        salida[f["id"]] = ficha
        resumen.append({"id": f["id"], "nombre": f["nombre"], "alcance": f["alcance"],
                        "hilos_activos": sum(1 for h in mis if h.get("activo")), "hilos": len(mis),
                        "noticias_7d": len([n for n in propias if n["fecha"] >= desde_n]),
                        "noticias_30d": sum(c for _, c in cobertura),
                        "ultimo": lo_ultimo[0] if lo_ultimo else None})
    indice = {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "hasta": hoy.isoformat(),
              "metodo": "Hilos y noticias de la Hemeroteca asignados por las palabras de cada foco; la cobertura es un recuento propio de noticias distintas por día.",
              "focos": resumen}
    return indice, salida, mapa_mundo(focos)


def main(argv=None) -> None:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("datos", type=Path)
    a = a.parse_args(argv)
    out = a.datos / "geo"
    indice, fichas, mundo = construir(a.datos)
    sep = (",", ":")
    for k, f in fichas.items():
        (out / f"{k}.json").write_text(json.dumps(f, ensure_ascii=False, separators=sep), encoding="utf-8")
    if mundo:
        (out / "mundo.json").write_text(json.dumps(mundo, ensure_ascii=False, separators=sep), encoding="utf-8")
    (out / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, separators=sep), encoding="utf-8")
    for r in indice["focos"]:
        print(f"{r['id']}: {r['hilos_activos']}/{r['hilos']} hilos activos · {r['noticias_7d']} noticias en 7 días · {r['noticias_30d']} en 30")


if __name__ == "__main__":
    main()
