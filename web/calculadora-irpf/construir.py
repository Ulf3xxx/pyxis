"""Genera la calculadora en dos versiones a partir de plantilla.html e irpf.js.

- index.html: página independiente para compartir.
- componente.css / componente.html / componente.js: la misma calculadora para integrarla en la puerta de
  entrada de Pyxis. El CSS va con ámbito `.pyx-irpf`, los id llevan el prefijo `irpf-` y el código se
  monta llamando a `montarIRPF()` cuando la vista ya está en la página.

Uso: python3 construir.py
"""
import re
from pathlib import Path

AQUI = Path(__file__).parent
P = (AQUI / "plantilla.html").read_text(encoding="utf-8")
MODELO = (AQUI / "irpf.js").read_text(encoding="utf-8")

css = re.search(r"<style>\n(.*?)</style>", P, re.S).group(1)
cuerpo = re.search(r'</style>\n\n(<div class="wrap">.*?</div>)\n\n<script>', P, re.S).group(1)
ui = re.search(r"/\*IRPF\*/\n(\(function\(\)\{.*\}\)\(\);)\n</script>", P, re.S).group(1)

# 1) Página independiente: tal cual.
(AQUI / "index.html").write_text(P.replace("/*IRPF*/", MODELO), encoding="utf-8")

# 2) Componente.
GLOBALES = ("*{", "body{", "body ", ".wrap{", "a{", ":focus-visible{")
tokens = re.findall(r"--(?:grid|warn|warn-soft|s-actual|s-pp|s-vox|s-fa):[^;]+;", css)
claro, oscuro = tokens[:len(tokens) // 3], tokens[len(tokens) // 3: 2 * len(tokens) // 3]
css_tokens = (":root{" + "".join(claro) + "}\n"
              "@media (prefers-color-scheme:dark){:root:not([data-theme=\"light\"]){" + "".join(oscuro) + "}}\n"
              ":root[data-theme=\"dark\"]{" + "".join(oscuro) + "}\n")


def ambito(bloque: str) -> str:
    salida = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", bloque):
        sel, decl = m.group(1).strip(), m.group(2)
        salida.append(",".join(".pyx-irpf " + s.strip() for s in sel.split(",")) + "{" + decl + "}")
    return "\n".join(salida)


reglas = []
cuerpo_css = re.sub(r"^:root\{.*?\n\}\n@media \(prefers-color-scheme:dark\)\{.*?\}\}\n:root\[data-theme=\"dark\"\]\{.*?\}\n", "", css, flags=re.S)
for linea in re.split(r"\n(?=[^\s])", cuerpo_css):
    linea = linea.strip()
    if not linea or linea.startswith(GLOBALES):
        continue
    if linea.startswith("@media"):
        cab, dentro = re.match(r"(@media[^{]+)\{(.*)\}$", linea, re.S).groups()
        reglas.append(cab + "{" + ambito(dentro) + "}")
    else:
        reglas.append(ambito(linea))
(AQUI / "componente.css").write_text(css_tokens + "\n".join(reglas) + "\n", encoding="utf-8")

IDS = ["bruto", "brutoR", "chart", "defl", "deflv", "esc", "hijos", "hl", "joven", "legend", "res", "tabla"]
html = cuerpo.replace('<div class="wrap">', '<div class="pyx-irpf">', 1)
js = ui
for i in sorted(IDS, key=len, reverse=True):
    html = re.sub(rf'(id|for|aria-labelledby)="{i}"', rf'\1="irpf-{i}"', html)
    js = js.replace(f'"#{i}', f'"#irpf-{i}')
(AQUI / "componente.html").write_text(html + "\n", encoding="utf-8")
js = js.replace("(function(){", "function montarIRPF(){", 1)
viejo = re.search(r"  matchMedia\(.*?\n  let rw=0;.*?\n", js, re.S).group(0)
js = js.replace(viejo, """  window.__irpfTodo=todo;
  if(!window.__irpfOyentes){ window.__irpfOyentes=1; let rw=0;
    const otra=()=>{ const c=document.getElementById("irpf-chart"); if(c&&window.__irpfTodo) window.__irpfTodo(); };
    matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change",otra);
    addEventListener("resize",()=>{ const c=document.getElementById("irpf-chart"); if(c&&c.clientWidth!==rw){ rw=c.clientWidth; otra(); } }); }
""")
js = re.sub(r"\}\)\(\);$", "}", js)
(AQUI / "componente.js").write_text(MODELO + "\n" + js + "\n", encoding="utf-8")
print("index.html y componente.{css,html,js} generados")
