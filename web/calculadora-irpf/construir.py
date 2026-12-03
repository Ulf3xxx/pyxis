"""Une plantilla.html e irpf.js en un index.html autocontenido. Uso: python3 construir.py"""
from pathlib import Path

AQUI = Path(__file__).parent
html = (AQUI / "plantilla.html").read_text(encoding="utf-8").replace("/*IRPF*/", (AQUI / "irpf.js").read_text(encoding="utf-8"))
(AQUI / "index.html").write_text(html, encoding="utf-8")
print("index.html:", len(html), "bytes")
