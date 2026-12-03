"""Publica como datos abiertos (CSV) las series que genera pyxis.indicadores.

Uso:
    python -m pyxis.datos_abiertos <series.json> <carpeta de salida> [--titulo "..."]

Escribe un CSV por serie (periodo, españa, ue27 y, si existen, sus versiones descontada la
inflación), un indice.csv con la descripción de cada serie y un LEEME.md.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

COLUMNAS_INDICE = ("id", "titulo", "unidad", "frecuencia", "fuente", "metodo", "lectura", "aviso", "real_base", "archivo")


def periodo(fecha: str, frecuencia: str = "") -> str:
    """Convierte la fecha AAAAMMDD de los puntos en el periodo original (2025, 2025-S1, 2025-03)."""
    a, m = fecha[:4], fecha[4:6]
    f = frecuencia.lower()
    if "anual" in f:
        return a
    if "semestral" in f:
        return f"{a}-S{1 if int(m) <= 6 else 2}"
    if "trimestral" in f:
        return f"{a}-Q{(int(m) - 1) // 3 + 1}"
    if "mensual" in f:
        return f"{a}-{m}"
    return f"{a}-{m}-{fecha[6:8]}"


def leer_puntos(texto: str) -> dict[str, float]:
    res = {}
    for par in filter(None, (texto or "").split(";")):
        f, _, v = par.partition(":")
        try:
            res[f] = float(v)
        except ValueError:
            continue
    return res


def exportar(datos: dict, salida: Path, titulo: str = "Series de datos") -> int:
    salida.mkdir(parents=True, exist_ok=True)
    filas_indice = []
    for sid, s in sorted(datos.get("series", {}).items()):
        cols = {"espana": leer_puntos(s.get("puntos", "")), "ue27": leer_puntos(s.get("comparar", "")),
                "espana_real": leer_puntos(s.get("real", "")), "ue27_real": leer_puntos(s.get("comparar_real", ""))}
        cols = {k: v for k, v in cols.items() if v}
        fechas = sorted(set().union(*cols.values()))
        archivo = f"{sid}.csv"
        with open(salida / archivo, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["periodo", *cols])
            for f in fechas:
                w.writerow([periodo(f, s.get("frecuencia", "")), *(("%g" % c[f]) if f in c else "" for c in cols.values())])
        filas_indice.append({**{k: s.get(k, "") for k in COLUMNAS_INDICE}, "id": sid, "archivo": archivo})
    with open(salida / "indice.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS_INDICE)
        w.writeheader()
        w.writerows(filas_indice)
    lineas = [f"# {titulo}", "",
              "Datos abiertos generados con `python -m pyxis.datos_abiertos`. Un archivo CSV por serie, en UTF-8 y con punto decimal.", "",
              "- `periodo`: año (2025), semestre (2025-S1), trimestre (2025-Q1) o mes (2025-03).",
              "- `espana` y `ue27`: valores tal como los publica la fuente.",
              "- `espana_real` y `ue27_real` (solo en algunas series): descontada la inflación media anual (IPCA) de cada territorio, "
              "en euros o precios del año indicado en `real_base`. Es un cálculo propio, no un dato oficial.", "",
              "`indice.csv` describe cada serie: unidad, frecuencia, fuente, cómo se calcula, cómo leerla y avisos.", "",
              "Reutilización: los datos de origen son de Eurostat, que permite reutilizarlos citando la fuente. Cita también a la fuente original de cada serie (columna `fuente`).", "",
              "| Serie | Unidad | Fuente |", "|---|---|---|"]
    lineas += [f"| [{f['titulo']}]({f['archivo']}) | {f['unidad']} | {f['fuente']} |" for f in filas_indice]
    (salida / "LEEME.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return len(filas_indice)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("series")
    ap.add_argument("salida")
    ap.add_argument("--titulo", default="Series de datos")
    a = ap.parse_args()
    n = exportar(json.loads(Path(a.series).read_text(encoding="utf-8")), Path(a.salida), a.titulo)
    print(f"{n} series exportadas a {a.salida}")


if __name__ == "__main__":
    main()
