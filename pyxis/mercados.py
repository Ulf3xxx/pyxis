# Pyxis — brújula de actualidad
# Copyright (C) 2026 Ulf3xxx y colaboradores de Pyxis
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Descarga series de mercado de fuentes públicas y dibuja sus gráficas.

Fuentes (todas permiten la descarga automática en su robots.txt):
  - «fred»: Reserva Federal de San Luis (fredgraph.csv, sin clave).
  - «bce»: portal de datos del Banco Central Europeo (data-api.ecb.europa.eu).
  - «alphavantage»: cotizaciones diarias de empresas (Alpha Vantage, clave en la variable de
    entorno ALPHAVANTAGE_API_KEY). El plan gratuito da 100 cierres por petición, así que el
    histórico se acumula día a día en el CSV de la serie. Pausa de 13 s entre peticiones
    (límite de 5 por minuto). Sin clave, estas series se saltan.
  - «bde»: ficheros CSV del Banco de España (www.bde.es); "codigo" es «archivo.csv:SERIE»,
    por ejemplo «ti_1_6.csv:DBLEESI100000000IBDI.B» para el IBEX 35 diario. Acepta filas
    diarias («DD MES AAAA») y mensuales («MES AAAA», que se fechan el día 1). Con "escala"
    (por ejemplo 0.000001) se multiplica cada valor: los fondos vienen en miles de euros.
  - «cnmv»: series web de la CNMV (PagSerie.aspx?serie=XD0006, indicador de estrés de los
    mercados financieros españoles, semanal desde 1999); la tabla está en la propia página.

Si una descarga falla, la serie se queda con lo guardado en su CSV (con "desactualizada" en
el resumen) en vez de desaparecer. Las series del BCE y del Banco de España se unen con lo
guardado, así que el histórico solo crece.

Las series con "solo_historia": true no van a hemeroteca.json (la copia que la tarea puente
lleva a la base de datos), solo a historia.json.

historia.json, para el portal (se publica como archivo): por serie, "mensual" con el último
dato de cada mes de toda la historia (desde 1990 como mucho) y, para las de solo_historia,
"puntos" con los cierres semanales de los dos últimos años.

Uso:
    python -m pyxis.mercados CONFIG.json CARPETA_DATOS CARPETA_GRAFICAS [--anios 2]

CONFIG.json: {"series": [{"id": "sp500", "fuente": "fred", "codigo": "SP500",
  "titulo": "S&P 500", "unidad": "Puntos", "pie": "...", "fuente_texto": "..."}]}
Escribe CARPETA_DATOS/<id>.csv (fecha,valor), CARPETA_DATOS/resumen.json y
CARPETA_GRAFICAS/<id>.svg (últimos N años).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import time
import urllib.parse
from pathlib import Path

from pyxis.grafica import grafica_svg
from pyxis.recolector import Robots
from pyxis.sonda_rss import descargar

URLS = {
    "fred": "https://fred.stlouisfed.org/graph/fredgraph.csv?id={codigo}",
    "bce": "https://data-api.ecb.europa.eu/service/data/{codigo}?format=csvdata&startPeriod={desde}",
    "bde": "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/{archivo}",
    "cnmv": "https://www.cnmv.es/portal/Publicaciones/SeriesWeb/PagSerie.aspx?serie={codigo}",
    "alphavantage": "https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={codigo}"
                    "&outputsize=compact&datatype=csv&apikey={clave}",
}


def parsear_alphavantage(texto: str) -> list[tuple[dt.date, float]]:
    """CSV timestamp,open,high,low,close,volume. Si el texto es JSON, es un aviso o un error."""
    if texto.lstrip().startswith("{"):
        return []
    salida = []
    for f in csv.DictReader(io.StringIO(texto)):
        try:
            salida.append((dt.date.fromisoformat(f["timestamp"]), float(f["close"])))
        except (KeyError, ValueError):
            continue
    return sorted(salida)


def acumular(previos: list[tuple[dt.date, float]], nuevos: list[tuple[dt.date, float]]) -> list[tuple[dt.date, float]]:
    """Une el histórico guardado con los datos nuevos; ante la misma fecha manda el nuevo."""
    d = dict(previos)
    d.update(nuevos)
    return sorted(d.items())
MESES_BDE = {m: i + 1 for i, m in enumerate(["ENE", "FEB", "MAR", "ABR", "MAY", "JUN",
                                              "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"])}


def parsear_bde(texto: str, serie: str) -> list[tuple[dt.date, float]]:
    """CSV del Banco de España: primera fila con los códigos de serie; filas «DD MES AAAA»."""
    filas = list(csv.reader(io.StringIO(texto)))
    if not filas or serie not in filas[0]:
        return []
    col = filas[0].index(serie)
    salida = []
    for f in filas[1:]:
        partes = f[0].split() if f else []
        if len(partes) == 2:  # serie mensual «MES AAAA»
            partes = ["1"] + partes
        if len(partes) != 3 or partes[1] not in MESES_BDE or col >= len(f):
            continue
        try:
            fecha = dt.date(int(partes[2]), MESES_BDE[partes[1]], int(partes[0]))
            salida.append((fecha, float(f[col])))
        except ValueError:
            continue  # día sin dato
    return sorted(salida)


def parsear_cnmv(texto: str) -> list[tuple[dt.date, float]]:
    """Tabla de una serie web de la CNMV: celdas «DD/MM/AAAA» seguidas de su valor «0,183»."""
    import html as _html
    import re
    celdas = [_html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
              for c in re.findall(r"<td[^>]*>(.*?)</td>", texto, re.S | re.I)]
    salida = {}
    for i, c in enumerate(celdas[:-1]):
        m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", c)
        if not m:
            continue
        v = celdas[i + 1].replace(".", "").replace(",", ".")
        try:
            salida[dt.date(int(m[3]), int(m[2]), int(m[1]))] = float(v)
        except ValueError:
            continue
    return sorted(salida.items())


def mensual(datos: list[tuple[dt.date, float]], desde: int = 1990) -> str:
    """Último dato de cada mes, en el formato compacto «AAAAMMDD:valor;...»."""
    meses: dict[tuple[int, int], tuple[dt.date, float]] = {}
    for f, v in datos:
        if f.year >= desde:
            meses[(f.year, f.month)] = (f, v)
    return ";".join(f"{f:%Y%m%d}:{v:.6g}" for f, v in sorted(meses.values()))


def parsear(fuente: str, texto: str) -> list[tuple[dt.date, float]]:
    filas = list(csv.reader(io.StringIO(texto)))
    if not filas:
        return []
    cab = filas[0]
    if fuente == "fred":
        i_f, i_v = 0, 1
    else:
        i_f, i_v = cab.index("TIME_PERIOD"), cab.index("OBS_VALUE")
    salida = []
    for f in filas[1:]:
        try:
            fecha = f[i_f]
            if len(fecha) == 7:  # serie mensual AAAA-MM
                fecha += "-01"
            salida.append((dt.date.fromisoformat(fecha), float(f[i_v])))
        except (ValueError, IndexError):
            continue  # días sin dato («.» en FRED)
    return sorted(salida)


def resumen(datos: list[tuple[dt.date, float]], tasa: bool = False) -> dict:
    """Último dato y variaciones: en % para precios e índices; en puntos para tipos y tasas."""
    fu, vu = datos[-1]

    def hace(dias: int) -> float | None:
        objetivo = fu - dt.timedelta(days=dias)
        previos = [v for f, v in datos if f <= objetivo]
        return previos[-1] if previos else None

    def var(ref):
        if ref is None:
            return None
        return round(vu - ref, 3) if tasa else (round((vu / ref - 1) * 100, 2) if ref else None)
    return {"ultimo": vu, "fecha": fu.isoformat(), "variacion_en": "puntos" if tasa else "%",
            "var_anterior": var(datos[-2][1] if len(datos) > 1 else None),
            "var_1m": var(hace(30)), "var_1a": var(hace(365))}


def compacta(datos: list[tuple[dt.date, float]], anios: int = 2) -> str:
    """Cierres semanales (último dato de cada semana) de los últimos años más el último dato,
    en texto compacto «AAAAMMDD:valor;...» para la base de datos de la Hemeroteca."""
    if not datos:
        return ""
    limite = datos[-1][0] - dt.timedelta(days=365 * anios)
    semanas: dict[tuple[int, int], tuple[dt.date, float]] = {}
    for f, v in datos:
        if f >= limite:
            semanas[f.isocalendar()[:2]] = (f, v)
    puntos = sorted(semanas.values())
    if puntos[-1] != datos[-1]:
        puntos.append(datos[-1])
    return ";".join(f"{f:%Y%m%d}:{v:.6g}" for f, v in puntos)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Series de mercado de Pyxis.")
    p.add_argument("config")
    p.add_argument("datos")
    p.add_argument("graficas")
    p.add_argument("--anios", type=int, default=2)
    a = p.parse_args(argv)
    series = json.loads(Path(a.config).read_text(encoding="utf-8"))["series"]
    datos_dir, graf_dir = Path(a.datos), Path(a.graficas)
    datos_dir.mkdir(parents=True, exist_ok=True)
    graf_dir.mkdir(parents=True, exist_ok=True)
    rob = Robots()
    desde = "1999-01-01"  # la primera vez, la serie entera del BCE; después, solo los últimos meses
    estado = {}
    hemeroteca: dict[str, dict] = {}
    historia: dict[str, dict] = {}
    for s in series:
        archivo, _, serie_bde = s["codigo"].partition(":")
        clave = os.environ.get("ALPHAVANTAGE_API_KEY", "")
        if s["fuente"] == "alphavantage" and not clave:
            estado[s["id"]] = {"error": "sin clave ALPHAVANTAGE_API_KEY"}
            continue
        desde_s = desde
        guardado = datos_dir / f"{s['id']}.csv"
        if s["fuente"] == "bce" and guardado.exists():
            from pyxis.grafica import leer_csv
            hechos = leer_csv(guardado)
            if hechos and hechos[0][0] <= dt.date(2000, 1, 31):  # ya tiene la serie larga: solo lo reciente
                desde_s = (hechos[-1][0] - dt.timedelta(days=120)).isoformat()
        url = URLS[s["fuente"]].format(codigo=urllib.parse.quote(s["codigo"]), desde=desde_s,
                                       archivo=archivo, clave=clave)
        permitido, _ = rob.permite(url)
        if not permitido:
            estado[s["id"]] = {"error": "robots.txt no lo permite"}
            continue
        codigo, _, cuerpo, error = descargar(url, 20_000_000, 90 if s["fuente"] in ("bce", "cnmv") else 25)
        if (not cuerpo or error) and s["fuente"] in ("bce", "cnmv", "bde"):
            time.sleep(10)  # un segundo intento: el BCE y la CNMV a veces cortan la conexión
            codigo, _, cuerpo, error = descargar(url, 20_000_000, 120)
        if not cuerpo or error:
            datos = []
        elif s["fuente"] == "alphavantage":
            texto = cuerpo.decode("utf-8", "replace")
            datos = parsear_alphavantage(texto)
            if not datos:
                error = texto[:200].replace(clave, "***") if clave else texto[:200]
            else:
                previo = datos_dir / f"{s['id']}.csv"
                if previo.exists():
                    from pyxis.grafica import leer_csv
                    datos = acumular(leer_csv(previo), datos)
            time.sleep(13)
        elif s["fuente"] == "bde":
            datos = parsear_bde(cuerpo.decode("latin-1", "replace"), serie_bde)
        elif s["fuente"] == "cnmv":
            datos = parsear_cnmv(cuerpo.decode("utf-8", "replace"))
        else:
            datos = parsear(s["fuente"], cuerpo.decode("utf-8", "replace"))
        if datos and s.get("escala"):
            datos = [(f, round(v * s["escala"], 6)) for f, v in datos]
        previo = datos_dir / f"{s['id']}.csv"
        guardados = []
        if previo.exists():
            from pyxis.grafica import leer_csv
            guardados = leer_csv(previo)
        aviso = None
        if not datos:
            fallo = (error or f"sin datos (HTTP {codigo})")
            fallo = fallo.replace(clave, "***") if clave else fallo
            if not guardados:
                estado[s["id"]] = {"error": fallo}
                print(f"{s['id']:<14} ERROR {fallo}")
                continue
            datos, aviso = guardados, fallo  # se queda con lo guardado
            print(f"{s['id']:<14} AVISO {fallo}; se usa lo guardado")
        elif guardados and s["fuente"] in ("bce", "bde", "cnmv"):
            datos = acumular(guardados, datos)
        with open(datos_dir / f"{s['id']}.csv", "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["fecha", "valor"])
            w.writerows((f.isoformat(), v) for f, v in datos)
        limite = datos[-1][0] - dt.timedelta(days=365 * a.anios)
        tramo = [d for d in datos if d[0] >= limite]
        svg = grafica_svg([(s["titulo"], tramo)], s["titulo"], s["unidad"], s.get("pie", ""),
                          s.get("fuente_texto", ""), frecuencia=s.get("frecuencia", "Cierres diarios"))
        (graf_dir / f"{s['id']}.svg").write_text(svg, encoding="utf-8")
        estado[s["id"]] = {"titulo": s["titulo"], "unidad": s["unidad"], **resumen(datos, "%" in s["unidad"])}
        if aviso:
            estado[s["id"]]["desactualizada"] = aviso
        ficha = {"titulo": s["titulo"], "unidad": s["unidad"], "pie": s.get("pie", ""),
                 "fuente": s.get("fuente_texto", ""), "frecuencia": s.get("frecuencia", "Cierres diarios"),
                 **{k: s[k] for k in ("metodo", "lectura", "aviso", "grupo") if s.get(k)}}
        historia[s["id"]] = {"mensual": mensual(datos), "desde": datos[0][0].isoformat(),
                             **({**ficha, "puntos": compacta(datos, a.anios)} if s.get("solo_historia") else {})}
        if s.get("solo_historia"):
            print(f"{s['id']:<14} ok  {estado[s['id']]['fecha']}  {estado[s['id']]['ultimo']}  (solo historia)")
            time.sleep(1)
            continue
        hemeroteca[s["id"]] = {"titulo": s["titulo"], "unidad": s["unidad"], "pie": s.get("pie", ""),
                               "fuente": s.get("fuente_texto", ""), "frecuencia": s.get("frecuencia", "Cierres diarios"),
                               "puntos": compacta(datos, a.anios),
                               **{k: s[k] for k in ("metodo", "lectura", "aviso") if s.get(k)}}
        print(f"{s['id']:<14} ok  {estado[s['id']]['fecha']}  {estado[s['id']]['ultimo']}")
        time.sleep(1)
    (datos_dir / "hemeroteca.json").write_text(json.dumps(
        {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
         "nota": "Cierres semanales de los dos últimos años y último dato. Formato de puntos: AAAAMMDD:valor;...",
         "series": hemeroteca}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (datos_dir / "historia.json").write_text(json.dumps(
        {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
         "nota": "mensual: último dato de cada mes de toda la serie (desde 1990 como mucho). puntos (solo en las series "
                 "que no van a la base de datos): cierres semanales de los dos últimos años. Formato AAAAMMDD:valor;...",
         "series": historia}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (datos_dir / "resumen.json").write_text(json.dumps(
        {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "series": estado},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
