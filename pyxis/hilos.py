# Pyxis — brújula de actualidad
# Copyright (C) 2026 Ulf3xxx y colaboradores de Pyxis
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Hilos: sigue una misma historia a lo largo de los días de la Hemeroteca.

Entrada: las ediciones copiadas en el repositorio de datos (ediciones/<id>.json).

1. Entradas. Cada noticia de cada edición es una aparición. Dentro de un día las ediciones se
   actualizan unas a otras, así que una noticia que se repite «sin cambios» no cuenta otra vez:
   solo cuentan su primera aparición y las ediciones en que se marcó «actualizada» o cambió su
   texto.
2. Enlace. Cada entrada se convierte en un vector TF-IDF (titular + comienzo del texto, sin tildes
   ni palabras vacías; los nombres propios pesan el doble). Se recorren por orden de fecha y cada
   una se une al hilo más parecido, comparando con sus últimas entradas (las historias cambian de
   vocabulario), si el parecido supera un umbral y el hilo tuvo actividad en los últimos días.
3. Hilos. Se publican los que abarcan al menos dos días distintos y tres entradas.

Es un método de parecido de palabras, sin interpretación: puede unir dos historias vecinas o
partir una larga. Cada hilo muestra sus entradas tal como salieron en la Hemeroteca, con su
fecha, para que se vea qué cambió y cuándo.

Uso: python -m pyxis.hilos <ruta a pyxis-datos> [--salida <carpeta>] [--detective <carpeta>]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from pyxis.historias import VACIAS

UMBRAL = 0.30        # parecido mínimo con el hilo
VENTANA = 4          # se compara con las últimas N entradas del hilo
INACTIVO = 8          # días sin entradas tras los que un hilo ya no recoge nuevas
MIN_DIAS = 2
MIN_ENTRADAS = 3
ORDEN_ED = {"manana": 0, "mediodia": 1, "noche": 2}
# Partes de bolsa del día: se repiten a diario y no son una historia (los sigue «Salud de los mercados»).
RUTINA = re.compile(r"^(el |la |las |los )?(ibex( 35)?|wall street|bolsas? europeas?|bolsa española|nasdaq|"
                    r"s&p 500|euro stoxx( 50)?|futuros|balance semanal|cierre de (la )?bolsa)\b", re.I)


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def tokens(titular: str, texto: str) -> list[str]:
    """Palabras normalizadas; las que van en mayúscula a mitad de frase (nombres propios) cuentan doble."""
    out = []
    for parte, peso in ((titular, 2), (texto[:400], 1)):
        palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ-]+", parte)
        for i, p in enumerate(palabras):
            w = _plano(p.lower())
            if len(w) <= 2 or w in VACIAS or w.isdigit():
                continue
            w = w[:7]
            propio = p[0].isupper() and i > 0
            out += [w] * (peso * (2 if propio else 1))
    return out


def vector(toks: list[str], idf: dict[str, float]) -> dict[str, float]:
    c = Counter(toks)
    v = {w: (1 + math.log(n)) * idf.get(w, 1.0) for w, n in c.items()}
    norma = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {w: x / norma for w, x in v.items()}


def coseno(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(w, 0.0) for w, x in a.items())


def suma(vs: list[dict]) -> dict:
    s: dict[str, float] = defaultdict(float)
    for v in vs:
        for w, x in v.items():
            s[w] += x
    n = math.sqrt(sum(x * x for x in s.values())) or 1.0
    return {w: x / n for w, x in s.items()}


# ── 1. Entradas ──────────────────────────────────────────────────────────────

def entradas(carpeta: Path) -> list[dict]:
    eds = []
    for f in carpeta.glob("*.json"):
        if f.name == "indice.json" or "prueba" in f.stem:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if not (d.get("contenido") or {}).get("secciones"):
            continue
        eds.append((d.get("fecha", f.stem[:10]), ORDEN_ED.get(d.get("edicion"), 9), f.stem, d))
    eds.sort(key=lambda x: (x[0], x[1]))
    out, visto = [], {}
    for fecha, _, ed_id, d in eds:
        for s in d["contenido"]["secciones"]:
            for n in s.get("noticias", []):
                tit = (n.get("titular") or "").strip()
                if not tit or RUTINA.search(tit):
                    continue
                texto = (n.get("texto") or "").strip()
                clave = _plano(tit.lower())
                previo = visto.get(clave)
                # repetida sin cambios dentro de la misma historia: no es una entrada nueva
                if previo and n.get("estado") != "actualizada" and previo["texto"] == texto:
                    previo["ediciones"].append(ed_id)
                    continue
                if previo and previo["fecha"] == fecha:  # mismo titular el mismo día: una sola entrada
                    previo["ediciones"].append(ed_id)
                    previo["texto"] = texto
                    continue
                e = {"fecha": fecha, "edicion": ed_id, "ediciones": [ed_id], "seccion": s.get("id"),
                     "seccion_nombre": s.get("nombre"), "titular": tit, "texto": texto,
                     "estado": n.get("estado") or ("actualizada" if previo else "nueva"),
                     "fuentes": [{"nombre": x.get("nombre"), "url": x.get("url")} for x in n.get("fuentes", [])
                                 if isinstance(x, dict) and x.get("url")][:4],
                     "espectro": n.get("espectro")}
                visto[clave] = e
                out.append(e)
    return out


# ── 2. Enlace ────────────────────────────────────────────────────────────────

def dia(f: str) -> dt.date:
    return dt.date.fromisoformat(f[:10])


def enlazar(es: list[dict], umbral: float = UMBRAL) -> list[dict]:
    toks = [tokens(e["titular"], e["texto"]) for e in es]
    df = Counter(w for t in toks for w in set(t))
    n = len(es)
    idf = {w: math.log((1 + n) / (1 + c)) + 1 for w, c in df.items()}
    vs = [vector(t, idf) for t in toks]
    hilos: list[dict] = []
    titulares: dict[str, int] = {}
    for i, e in enumerate(es):
        clave = _plano(e["titular"].lower())
        if clave in titulares:  # misma noticia actualizada: mismo hilo
            h = hilos[titulares[clave]]
        else:
            h, mejor = None, umbral
            hoy = dia(e["fecha"])
            for k, c in enumerate(hilos):
                if (hoy - c["ultimo"]).days > INACTIVO:
                    continue
                p = coseno(vs[i], suma([vs[j] for j in c["miembros"][-VENTANA:]]))
                if p > mejor:
                    h, mejor = c, p
            if h is None:
                h = {"miembros": [], "ultimo": dia(e["fecha"])}
                hilos.append(h)
        h["miembros"].append(i)
        h["ultimo"] = max(h["ultimo"], dia(e["fecha"]))
        titulares[clave] = hilos.index(h) if clave not in titulares else titulares[clave]
    return [{"entradas": [es[j] for j in h["miembros"]], "vector": suma([vs[j] for j in h["miembros"]])} for h in hilos]


# ── 3. Hilos ─────────────────────────────────────────────────────────────────

def slug(t: str, n: int = 5) -> str:
    ws = [w for w in re.findall(r"[a-z0-9]+", _plano(t.lower())) if w not in VACIAS and len(w) > 2]
    return "-".join(ws[:n]) or "hilo"


def palabras_clave(v: dict, n: int = 8) -> list[str]:
    return [w for w, _ in sorted(v.items(), key=lambda x: -x[1])[:n]]


def construir(datos: Path, hoy: dt.date | None = None) -> tuple[list[dict], dict]:
    es = entradas(datos / "ediciones")
    hoy = hoy or (dia(es[-1]["fecha"]) if es else dt.date.today())
    hilos, mapa = [], {}
    usados = set()
    for h in enlazar(es):
        ents = h["entradas"]
        dias = sorted({e["fecha"] for e in ents})
        if len(dias) < MIN_DIAS or len(ents) < MIN_ENTRADAS:
            continue
        secs = Counter(e["seccion"] for e in ents)
        base = f"{ents[0]['fecha']}-{slug(ents[0]['titular'])}"
        hid, k = base, 2
        while hid in usados:
            hid, k = f"{base}-{k}", k + 1
        usados.add(hid)
        ultimo = ents[-1]
        hilo = {"id": hid, "titulo": ultimo["titular"], "primero": ents[0]["titular"],
                "seccion": secs.most_common(1)[0][0],
                "seccion_nombre": next(e["seccion_nombre"] for e in ents if e["seccion"] == secs.most_common(1)[0][0]),
                "desde": dias[0], "hasta": dias[-1], "dias": len(dias), "entradas": len(ents),
                "activo": (hoy - dia(dias[-1])).days <= 2,
                "palabras": palabras_clave(h["vector"]),
                "cronologia": [{k: e[k] for k in ("fecha", "edicion", "seccion", "titular", "texto", "estado", "fuentes", "espectro")
                                if e.get(k) is not None} for e in ents]}
        hilos.append(hilo)
        for e in ents:
            for ed in e["ediciones"]:
                mapa[f"{ed}|{e['titular']}"] = hid
    hilos.sort(key=lambda h: (not h["activo"], h["hasta"], h["entradas"]), reverse=False)
    hilos.sort(key=lambda h: (h["activo"], h["hasta"], h["entradas"]), reverse=True)
    return hilos, mapa


def relacionar_detective(hilos: list[dict], carpeta: Path | None) -> None:
    """Enlaza cada expediente de Detective con los hilos que comparten sus palabras de «seguir»."""
    if not carpeta or not carpeta.exists():
        return
    # Basta con que los titulares del hilo nombren el asunto principal del expediente (su primera palabra de
    # «seguir») o al menos tres de sus palabras: los textos, más largos, darían demasiados falsos enlaces.
    for f in carpeta.glob("*.json"):
        if f.name == "indice.json":
            continue
        try:
            x = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        seguir = [_plano(s.lower()) for s in x.get("seguir", []) if isinstance(s, str) and s.strip()]
        if not seguir:
            continue
        for h in hilos:
            texto = " " + _plano(" | ".join(e["titular"] for e in h["cronologia"]).lower()) + " "
            dentro = [s for s in seguir if re.search(r"\b" + re.escape(s) + r"\b", texto)]
            if seguir[0] in dentro or len(dentro) >= 3:
                h.setdefault("detective", []).append({"id": x.get("id", f.stem), "titulo": x.get("titulo", "")})


def main(argv=None) -> None:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("datos", type=Path)
    a.add_argument("--salida", type=Path)
    a.add_argument("--detective", type=Path)
    a = a.parse_args(argv)
    salida = a.salida or a.datos / "hilos"
    salida.mkdir(parents=True, exist_ok=True)
    hilos, mapa = construir(a.datos)
    relacionar_detective(hilos, a.detective or a.datos / "detective")
    for f in salida.glob("*.json"):
        f.unlink()
    for h in hilos:
        (salida / f"{h['id']}.json").write_text(json.dumps(h, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    indice = {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
              "metodo": "Parecido de palabras entre noticias de días distintos (TF-IDF); sin interpretación.",
              "hilos": [{k: h[k] for k in ("id", "titulo", "primero", "seccion", "seccion_nombre", "desde", "hasta",
                                           "dias", "entradas", "activo", "palabras")} | ({"detective": h["detective"]} if h.get("detective") else {})
                        for h in hilos],
              "noticias": mapa}
    (salida / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(hilos)} hilos · {sum(h['activo'] for h in hilos)} activos · {len(mapa)} noticias enlazadas")


if __name__ == "__main__":
    main()
