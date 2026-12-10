"""Genera el contador de la deuda en dos versiones a partir de las mismas piezas.

- index.html: página independiente para compartir (pagina.html + estilos + cuerpo + datos + app).
- componente.css / componente.html / componente.js: para la puerta de entrada de Pyxis. El CSS ya va con
  ámbito `.pyx-deuda` y el código busca sus elementos dentro de la raíz, así que no hace falta renombrar nada.
  La vista llama a `montarDeuda(raiz, DEUDA_DATOS)`.

Uso: python3 construir.py
"""
import json
from pathlib import Path

AQUI = Path(__file__).parent
leer = lambda n: (AQUI / n).read_text(encoding="utf-8")
css, cuerpo, app = leer("estilos.css"), leer("cuerpo.html"), leer("app.js")
datos = json.dumps(json.loads(leer("datos.json")), ensure_ascii=False, separators=(",", ":"))

pagina = (leer("pagina.html").replace("/*ESTILOS*/", css).replace("<!--CUERPO-->", cuerpo.rstrip())
          .replace("/*DATOS*/", datos).replace("/*APP*/", app))
(AQUI / "index.html").write_text(pagina, encoding="utf-8")
(AQUI / "componente.css").write_text(css, encoding="utf-8")
(AQUI / "componente.html").write_text(cuerpo, encoding="utf-8")
(AQUI / "componente.js").write_text("const DEUDA_DATOS=" + datos + ";\n" + app, encoding="utf-8")
print("index.html y componente.{css,html,js} generados")
