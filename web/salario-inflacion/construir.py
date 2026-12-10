"""Genera «Tu salario y la inflación» en dos versiones (como el contador de la deuda).

- index.html: página independiente (pagina.html + estilos + cuerpo + datos + modelo IRPF + app).
- componente.css / componente.html / componente.js: para el portal. El portal ya incluye el modelo IRPF
  de la calculadora, así que componente.js no lo repite. La vista llama a `montarSalario(raiz, SAL_DATOS)`.

Uso: python3 construir.py
"""
import json
from pathlib import Path

AQUI = Path(__file__).parent
leer = lambda p: (AQUI / p).read_text(encoding="utf-8")
css, cuerpo, app = leer("estilos.css"), leer("cuerpo.html"), leer("app.js")
irpf = leer("../calculadora-irpf/irpf.js")
datos = json.dumps(json.loads(leer("datos.json")), ensure_ascii=False, separators=(",", ":"))

pagina = (leer("pagina.html").replace("/*ESTILOS*/", css).replace("<!--CUERPO-->", cuerpo.rstrip())
          .replace("/*DATOS*/", datos).replace("/*IRPF*/", irpf).replace("/*APP*/", app))
(AQUI / "index.html").write_text(pagina, encoding="utf-8")
(AQUI / "componente.css").write_text(css, encoding="utf-8")
(AQUI / "componente.html").write_text(cuerpo, encoding="utf-8")
(AQUI / "componente.js").write_text("const SAL_DATOS=" + datos + ";\n" + app, encoding="utf-8")
print("index.html y componente.{css,html,js} generados")
