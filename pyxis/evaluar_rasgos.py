# Pyxis — brújula de actualidad
# Copyright (C) 2026 Ulf3xxx y colaboradores de Pyxis
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Compara los rasgos detectados con una muestra etiquetada a mano.

Uso:
    python -m pyxis.evaluar_rasgos <clave.json> <etiquetas.json>

clave.json: lista con id, titulo y «pred» (salida de pyxis.rasgos). etiquetas.json: {id: {atribucion,
etiqueta, emotivo, enganche}} con las respuestas humanas (sí/no). Da, por rasgo, precisión (de los
que marca el detector, cuántos son correctos) y exhaustividad (de los que marca la persona, cuántos
encuentra el detector), con los casos en que no coinciden.
"""
from __future__ import annotations

import json
import sys

RASGOS = {"atribucion": "atribucion", "etiqueta": "etiquetas", "emotivo": "emotivo", "enganche": "enganche"}


def evaluar(clave: list[dict], etiquetas: dict) -> dict:
    res = {}
    for humano, campo in RASGOS.items():
        vp = fp = fn = vn = 0
        fallos = []
        for c in clave:
            h = etiquetas.get(c["id"])
            if not h or humano not in h:
                continue
            p, e = bool(c["pred"].get(campo)), bool(h[humano])
            vp += p and e
            fp += p and not e
            fn += e and not p
            vn += not p and not e
            if p != e:
                fallos.append({"titulo": c["titulo"], "detector": c["pred"].get(campo), "persona": e})
        n = vp + fp + fn + vn
        res[humano] = {"n": n, "precision": round(vp / (vp + fp), 2) if vp + fp else None,
                       "exhaustividad": round(vp / (vp + fn), 2) if vp + fn else None,
                       "acuerdo": round((vp + vn) / n, 2) if n else None, "fallos": fallos}
    return res


def main() -> None:
    clave = json.load(open(sys.argv[1], encoding="utf-8"))
    etiquetas = json.load(open(sys.argv[2], encoding="utf-8"))
    for k, v in evaluar(clave, etiquetas).items():
        print(f"{k:11s} n={v['n']:3d}  precisión={v['precision']}  exhaustividad={v['exhaustividad']}  acuerdo={v['acuerdo']}")


if __name__ == "__main__":
    main()
