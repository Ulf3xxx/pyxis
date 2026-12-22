# Pyxis — brújula de actualidad
# Copyright (C) 2026 Ulf3xxx y colaboradores de Pyxis
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Cobertura de los medios: qué medios del panel cuentan cada historia y cómo la titulan.

Para cada uno de los últimos días agrupa por historia los titulares del panel (pyxis.historias)
y, en las historias que cubren al menos 5 medios de al menos dos grupos, guarda:
- la cobertura por grupo (la barra de espectro de las ediciones) y si es un punto ciego;
- el titular de cada medio, con su enlace y los rasgos validados a mano (pyxis.rasgos):
  lenguaje emotivo con voz propia y enganche (fórmulas de clic y cita gancho), cada uno con la
  palabra o el patrón que lo activa;
- los medios del panel que publicaron ese día pero cuyo titular sobre la historia no aparece.

No da notas ni clasifica medios: muestra rasgos comprobables, historia a historia. La atribución
y las etiquetas no se muestran mientras no estén validadas (informes/rasgos en los datos).

Uso: python -m pyxis.cobertura <ruta a pyxis-datos> [--dias 7]
Escribe cobertura/indice.json y cobertura/<AAAA-MM-DD>.json en los datos.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

from pyxis.historias import agrupar, cobertura, punto_ciego
from pyxis.puente import es_ruido
from pyxis.rasgos import rasgos

MADRID = ZoneInfo("Europe/Madrid")
MIN_MEDIOS = 5
VIVO = re.compile(r"(?i)en directo|última hora|ultima hora|\||minuto a minuto")
VALIDACION = {
    "fecha": "2026-12-22",
    "muestra": 96,
    "emotivo": {"precision": 0.95, "exhaustividad": 0.42},
    "enganche": {"precision": 1.0, "exhaustividad": 0.15},
    "nota": ("Cifras de la validación a mano con el léxico original (96 titulares, a ciegas). "
             "Tras ampliar el léxico y añadir la cita gancho, la misma muestra da 0,93/0,58 y 0,88/0,54, "
             "pero se usó para ajustar: falta confirmarlo con una muestra nueva."),
}


def _slug(t: str, n: int = 6) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return "-".join([w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 2][:n]) or "historia"


def _hora(e: dict) -> str | None:
    f = e.get("fecha") or e.get("recogido")
    if not f:
        return None
    try:
        return dt.datetime.fromisoformat(f.replace("Z", "+00:00")).astimezone(MADRID).strftime("%H:%M")
    except ValueError:
        return None


def leer_dia(datos: Path, dia: dt.date) -> list[dict]:
    f = datos / "recoleccion" / f"{dia:%Y}" / f"{dia:%m}" / f"{dia:%Y-%m-%d}.jsonl"
    if not f.exists():
        return []
    out = []
    for linea in f.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            e = json.loads(linea)
            if e.get("lista") == "panel" and not e.get("seccion") and not es_ruido(e):
                out.append(e)
    return out


def dia_cobertura(datos: Path, dia: dt.date, grupos: dict[str, str]) -> dict:
    entradas = [e for e in leer_dia(datos, dia) if e.get("medio") in grupos]
    activos = sorted({e["medio"] for e in entradas})
    historias = []
    usados = set()
    for h in agrupar(entradas):
        c = cobertura(h["medios"], grupos)
        if c["medios"] < MIN_MEDIOS or sum(1 for g in ("izq", "centro", "dcha") if not c["por_grupo"][g].startswith("0/")) < 2:
            continue
        # un titular por medio: el primero que publicó sobre la historia
        por_medio = {}
        for e in sorted(h["entradas"], key=lambda e: e.get("fecha") or e.get("recogido") or ""):
            por_medio.setdefault(e["medio"], e)
        titulares = []
        for medio, e in por_medio.items():
            r = rasgos(e.get("titulo", ""))
            titulares.append({"medio": medio, "grupo": grupos[medio], "titulo": e.get("titulo"), "url": e.get("url"),
                              "hora": _hora(e), "emotivo": r["emotivo"], "emotivo_en_cita": r["emotivo_en_cita"],
                              "enganche": r["enganche_formula"], "cita_gancho": r["cita_gancho"]})
        titulares.sort(key=lambda t: ({"izq": 0, "centro": 1, "dcha": 2}[t["grupo"]], t["hora"] or ""))
        titular = h["titular"]
        if VIVO.search(titular):  # una crónica «en directo» no sirve de titular de la historia
            claves = set(h.get("claves", []))
            normal = [t["titulo"] for t in titulares if t["titulo"] and not VIVO.search(t["titulo"])]
            if normal:
                titular = max(normal, key=lambda x: (sum(1 for w in claves if w in _slug(x, 99).split("-")), -len(x)))
        base = f"{dia.isoformat()}-{_slug(titular)}"
        hid, k = base, 2
        while hid in usados:
            hid, k = f"{base}-{k}", k + 1
        usados.add(hid)
        ausentes = {g: [m for m in activos if grupos[m] == g and m not in por_medio] for g in ("izq", "centro", "dcha")}
        historias.append({
            "id": hid, "titular": titular, "claves": h.get("claves", [])[:6],
            "espectro": {"izq": c["izq"], "centro": c["centro"], "dcha": c["dcha"], "medios": c["medios"],
                         "por_grupo": c["por_grupo"], "cobertura": sorted(por_medio)},
            "punto_ciego": punto_ciego(c),
            "rasgos": {"emotivo": sum(1 for t in titulares if t["emotivo"]),
                       "enganche": sum(1 for t in titulares if t["enganche"] or t["cita_gancho"])},
            "titulares": titulares, "ausentes": ausentes,
        })
    historias.sort(key=lambda h: -h["espectro"]["medios"])
    return {"fecha": dia.isoformat(), "medios_activos": len(activos), "titulares": len(entradas), "historias": historias}


def main(argv=None) -> None:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("datos", type=Path)
    a.add_argument("--dias", type=int, default=7)
    a.add_argument("--hoy", help="AAAA-MM-DD (por defecto, hoy en Madrid)")
    a = a.parse_args(argv)
    grupos = {m["nombre"]: m["grupo"] for m in json.loads((a.datos / "config" / "panel.json").read_text(encoding="utf-8"))["medios"]}
    hoy = dt.date.fromisoformat(a.hoy) if a.hoy else dt.datetime.now(MADRID).date()
    out = a.datos / "cobertura"
    out.mkdir(exist_ok=True)
    tam = Counter(grupos.values())
    dias = []
    for i in range(a.dias):
        d = hoy - dt.timedelta(days=i)
        r = dia_cobertura(a.datos, d, grupos)
        if not r["historias"]:
            continue
        (out / f"{d.isoformat()}.json").write_text(json.dumps(r, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        dias.append({"fecha": r["fecha"], "historias": len(r["historias"]), "medios_activos": r["medios_activos"],
                     "puntos_ciegos": sum(1 for h in r["historias"] if h["punto_ciego"]),
                     "destacadas": [{"id": h["id"], "titular": h["titular"], "espectro": h["espectro"] | {"cobertura": None},
                                     "punto_ciego": h["punto_ciego"]} for h in r["historias"][:3]]})
        print(f"{d}: {len(r['historias'])} historias, {r['medios_activos']} medios activos")
    indice = {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
              "panel": {"izq": tam["izq"], "centro": tam["centro"], "dcha": tam["dcha"]},
              "minimo_medios": MIN_MEDIOS, "validacion": VALIDACION, "dias": dias}
    (out / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
