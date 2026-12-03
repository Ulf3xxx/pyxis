import csv

from pyxis.datos_abiertos import exportar, periodo


def test_periodo():
    assert periodo("20250701", "Anual") == "2025"
    assert periodo("20251001", "Semestral") == "2025-S2"
    assert periodo("20260315", "Mensual") == "2026-03"


def test_exportar(tmp_path):
    datos = {"series": {"x": {"titulo": "X", "unidad": "€", "frecuencia": "Anual", "fuente": "F",
                              "puntos": "20240701:1;20250701:2", "comparar": "20250701:3", "real": "20240701:1.5;20250701:2"}}}
    assert exportar(datos, tmp_path) == 1
    filas = list(csv.reader(open(tmp_path / "x.csv", encoding="utf-8")))
    assert filas == [["periodo", "espana", "ue27", "espana_real"], ["2024", "1", "", "1.5"], ["2025", "2", "3", "2"]]
    assert (tmp_path / "indice.csv").exists() and (tmp_path / "LEEME.md").exists()
