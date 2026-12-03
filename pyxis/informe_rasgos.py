# Pyxis — brújula de actualidad
# Copyright (C) 2026 Ulf3xxx y colaboradores de Pyxis
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Informe de rasgos de los titulares del panel, por medio, sobre historias compartidas.

Uso:
    python -m pyxis.informe_rasgos <carpeta recoleccion> --desde AAAA-MM-DD --hasta AAAA-MM-DD --salida informe.json

Agrupa por historia los titulares del panel de cada día (pyxis.historias) y, en las historias
que cubren varios medios de al menos dos grupos, calcula los rasgos de cada titular
(pyxis.rasgos). Comparar medios sobre las mismas historias evita confundir lo que cubre cada
uno con cómo lo cuenta. El resultado son proporciones y ejemplos, nunca una nota.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from .historias import agrupar
from .rasgos import rasgos

MIN_MEDIOS = 5      # una historia cuenta si la cubren al menos estos medios
MIN_TITULARES = 30  # un medio aparece en el resumen si tiene al menos estos titulares comparables


def cargar(carpeta: Path, desde: str, hasta: str) -> list[dict]:
    vistos, salida = set(), []
    for f in sorted(carpeta.rglob("*.jsonl")):
        if not (desde <= f.stem <= hasta):
            continue
        for linea in f.open(encoding="utf-8"):
            try:
                d = json.loads(linea)
            except ValueError:
                continue
            if d.get("lista") != "panel" or not d.get("titulo"):
                continue
            clave = (d.get("url") or "").split("?")[0] or d["titulo"]
            if clave in vistos:
                continue
            vistos.add(clave)
            d["_dia"] = f.stem
            salida.append(d)
    return salida


def informe(titulares: list[dict]) -> dict:
    por_dia = defaultdict(list)
    for t in titulares:
        por_dia[t["_dia"]].append(t)
    grupo_de = {t["medio"]: t.get("grupo") for t in titulares}
    filas, historias_usadas = [], 0
    for dia in sorted(por_dia):
        for h in agrupar(por_dia[dia]):
            grupos = {grupo_de.get(m) for m in h["medios"]}
            if len(h["medios"]) < MIN_MEDIOS or len(grupos - {None}) < 2:
                continue
            historias_usadas += 1
            for e in h["entradas"]:
                filas.append({"dia": dia, "historia": h["titular"], "medio": e["medio"], "grupo": e.get("grupo"),
                              "titulo": e["titulo"], "url": e.get("url"), **rasgos(e["titulo"])})
    medios = defaultdict(lambda: {"n": 0, "atribucion": 0, "etiqueta": 0, "emotivo": 0, "enganche": 0, "pregunta": 0,
                                  "cita": 0, "etiquetas": Counter(), "emotivos": Counter(), "protagonista": Counter()})
    for f in filas:
        m = medios[f["medio"]]
        m["n"] += 1
        m["grupo"] = f["grupo"]
        m["atribucion"] += bool(f["atribucion"])
        m["etiqueta"] += bool(f["etiquetas"])
        m["emotivo"] += bool(f["emotivo"])
        m["enganche"] += bool(f["enganche"])
        m["pregunta"] += f["pregunta"]
        m["cita"] += bool(f["etiquetas_en_cita"] or f["emotivo_en_cita"])
        m["etiquetas"].update(f["etiquetas"])
        m["emotivos"].update(f["emotivo"])
        if f["actores"]:
            m["protagonista"][f["actores"][0]["partido"]] += 1
    resumen = []
    for nombre, m in sorted(medios.items(), key=lambda x: (x[1].get("grupo") or "", x[0])):
        if m["n"] < MIN_TITULARES:
            continue
        n = m["n"]
        prot = sum(m["protagonista"].values()) or 1
        resumen.append({
            "medio": nombre, "grupo": m.get("grupo"), "titulares": n,
            "atribucion_pct": round(100 * m["atribucion"] / n, 1),
            "etiqueta_pct": round(100 * m["etiqueta"] / n, 1),
            "emotivo_pct": round(100 * m["emotivo"] / n, 1),
            "enganche_pct": round(100 * m["enganche"] / n, 1),
            "pregunta_pct": round(100 * m["pregunta"] / n, 1),
            "cita_cargada_pct": round(100 * m["cita"] / n, 1),
            "etiquetas": m["etiquetas"].most_common(8),
            "emotivos": m["emotivos"].most_common(8),
            "protagonista_pct": {p: round(100 * c / prot, 1) for p, c in m["protagonista"].most_common(6)},
        })
    ejemplos = [f for f in filas if f["etiquetas"] or f["emotivo"]]
    return {"historias": historias_usadas, "titulares": len(filas), "medios": resumen,
            "ejemplos": [{k: f[k] for k in ("dia", "medio", "grupo", "titulo", "etiquetas", "emotivo", "historia", "url")}
                         for f in ejemplos], "filas": filas}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta")
    ap.add_argument("--desde", required=True)
    ap.add_argument("--hasta", required=True)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    r = informe(cargar(Path(a.carpeta), a.desde, a.hasta))
    r.update(desde=a.desde, hasta=a.hasta)
    Path(a.salida).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{r['historias']} historias, {r['titulares']} titulares, {len(r['medios'])} medios")


if __name__ == "__main__":
    main()
