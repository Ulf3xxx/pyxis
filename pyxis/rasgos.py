# Pyxis — brújula de actualidad
# Copyright (C) 2026 Ulf3xxx y colaboradores de Pyxis
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Rasgos observables de un titular, cada uno con su motivo.

No da una nota de sesgo ni un veredicto. Señala rasgos que cualquiera puede comprobar en el
propio titular, y dice qué palabra o patrón los ha activado:

- atribucion: el titular atribuye lo que cuenta a alguien (comillas, «Nombre:», verbos como
  dice, denuncia, según…) en lugar de presentarlo como hecho.
- Las etiquetas y el lenguaje emotivo se separan en dos: con la voz del propio medio, y dentro
  de comillas (lo dice otro y el medio lo cita; también las comillas simples de distanciamiento).
- etiquetas: etiquetas ideológicas o despectivas sobre personas o grupos (ultraderecha,
  sanchismo, golpista, okupa…). Que un medio use una etiqueta no significa que esté mal
  usada: es un rasgo para comparar medios sobre la misma historia.
- emotivo: palabras valorativas o de intensidad (escándalo, brutal, arremete, zasca…).
- enganche: fórmulas para atraer clics (exclamaciones, mayúsculas, «esto es lo que…») y, como
  subtipo aparte, la «cita gancho» (el titular empieza o termina con una cita llamativa).
- pregunta: el titular es una pregunta.
- actores: personas o partidos que aparecen, en orden; el primero suele ser el protagonista.

Los léxicos son abiertos y revisables. Antes de mostrar estos rasgos al público hay que
comprobarlos contra una muestra etiquetada a mano (ver docs/hoja-de-ruta.md).
"""
from __future__ import annotations

import re
import unicodedata

def _n(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _patrones(pares: dict[str, str]) -> list[tuple[re.Pattern, str]]:
    """Clave: expresión regular sobre texto normalizado (minúsculas, sin tildes). Valor: motivo."""
    return [(re.compile(r"(?<![a-z])" + k), v) for k, v in pares.items()]


ETIQUETAS = _patrones({
    r"ultraderech": "ultraderecha", r"extrema derecha": "extrema derecha", r"fachosfera": "fachosfera",
    r"fach(a|as|ita)s?(?![a-z])": "facha", r"(neo)?fascis": "fascista", r"(neo)?franquis": "franquista",
    r"trumpis": "trumpista", r"negacionis": "negacionista", r"ultracatolic": "ultracatólico",
    r"ultraconservador": "ultraconservador", r"reaccionari": "reaccionario", r"lawfare": "lawfare",
    r"ultraizquierd": "ultraizquierda", r"extrema izquierda": "extrema izquierda",
    r"sanchis": "sanchismo/sanchista", r"sanchez y su banda": "Sánchez y su banda", r"socialcomunis": "socialcomunista",
    r"(?<!partido )comunis(ta|tas|mo)": "comunista", r"bolivarian": "bolivariano", r"chavis": "chavista",
    r"(filo|pro)etarra": "filoetarra/proetarra", r"bildutarra": "bildutarra", r"golpis": "golpista",
    r"separatis": "separatista", r"progres?(?![a-z])": "progre", r"wok(e|ismo)": "woke",
    r"okupa": "okupa", r"chiringuit": "chiringuito", r"mamandurri": "mamandurria", r"menas?(?![a-z])": "menas",
    r"(inmigrantes?|migrantes?|inmigracion) ilegal": "«ilegal» en lugar de «irregular»",
    r"regimen (sanchista|de sanchez)": "régimen sanchista", r"felon": "felón", r"traidor": "traidor",
})

EMOTIVO = _patrones({
    r"escandal": "escándalo", r"bochorn": "bochornoso", r"vergonzos": "vergonzoso", r"verguenza": "vergüenza",
    r"brutal": "brutal", r"demoledor": "demoledor", r"humill": "humillación", r"ridicul": "ridículo",
    r"estrepitos": "estrepitoso", r"caos(?![a-z])": "caos", r"desastr": "desastre", r"infierno": "infierno",
    r"pesadilla": "pesadilla", r"catastrof": "catastrófico", r"delirant": "delirante", r"indign": "indignación",
    r"arremet": "arremete", r"estalla(n)? contra": "estalla contra", r"zasca": "zasca", r"revient": "revienta", r"fulmin": "fulmina",
    r"aplast": "aplasta", r"destroz": "destroza", r"machac": "machaca", r"sablazo": "sablazo", r"hachazo": "hachazo",
    r"atraco": "atraco", r"saqueo": "saqueo", r"expolio": "expolio", r"chapuza": "chapuza", r"esperpent": "esperpento",
    r"increible": "increíble", r"insolit": "insólito", r"surrealist": "surrealista", r"lamentabl": "lamentable",
    r"carga contra": "carga contra", r"se ceba": "se ceba", r"despilfarr": "despilfarro",
    # ampliado el 22-12-2026 tras la validación a mano (vocabulario valorativo general, no literal)
    r"golpea": "golpea", r"tumba(n)? (a|al|la|el|los|las)(?![a-z])": "tumba", r"arrebat": "arrebata", r"asalt": "asalto",
    r"batacazo": "batacazo", r"varapalo": "varapalo", r"debacle": "debacle", r"descalabro": "descalabro",
    r"hecatombe": "hecatombe", r"bofetad": "bofetada", r"rapapolvo": "rapapolvo", r"enchuf": "enchufe",
    r"victimismo": "victimismo", r"in extremis": "in extremis", r"a la desesperada": "a la desesperada",
    r"ahonda": "ahonda", r"agonic": "agónico", r"dramatic": "dramático", r"tragedi": "tragedia", r"horror": "horror",
    r"desata": "desata", r"coladero": "coladero",
})

ENGANCHE = _patrones({
    r"no te (lo )?(imaginas|vas a creer|creeras)": "no te lo vas a creer", r"lo que nadie": "lo que nadie",
    r"te contamos": "te contamos", r"esto es lo que": "esto es lo que", r"la razon por la que": "la razón por la que",
    r"lo que (debes|tienes que|hay que) saber": "lo que debes saber", r"la verdad sobre": "la verdad sobre",
    r"atencion(?![a-z]) ?:": "¡atención!", r"(asi|esto) es como": "así es como", r"el (motivo|truco) (de|por)": "el motivo/truco",
})

ATRIBUCION = re.compile(
    r"(?<![a-z])(dice|dicen|afirma|asegura|denuncia|acusa|critica|advierte|sostiene|defiende|reconoce|niega|pide|"
    r"exige|avisa|alerta|insiste|reprocha|lamenta|celebra|anuncia|propone|responde|replica|admite|apunta|senala|"
    r"considera|cree|opina|segun|recuerda|amenaza|promete|garantiza|cuestiona|tilda|califica|carga contra|"
    r"arremete|acusan|piden|exigen|denuncian|advierten|aseguran|afirman|alertan|reclama|reclaman|confirma|desmiente)"
    r"(?![a-z])")
COMILLAS = re.compile(r"[«“\"][^«»“”\"]{3,}[»”\"]")
ENTRECOMILLADO = re.compile(r"«[^»]*»|[“”\"][^“”\"]*[“”\"]|‘[^’]*’|(?<![A-Za-zÁÉÍÓÚáéíóúñÑ])'[^']{2,}'(?![A-Za-zÁÉÍÓÚáéíóúñÑ])")
HABLANTE = re.compile(r"^[A-ZÁÉÍÓÚÑ][\wáéíóúñ.\- ]{1,40}:\s")
PARTICULAS = {"de", "del", "la", "las", "los", "el", "y", "i", "da", "do", "van", "von", "al"}
# Cita gancho: el titular empieza con una cita seguida de dos puntos, o termina con «…: "cita"».
CITA_GANCHO = re.compile(r"^\s*[«“\"'‘][^«»“”\"]{3,}[»”\"'’]\s*:|:\s*[«“\"‘][^«»“”\"]{3,}[»”\"’]\s*\.?\s*$")

ACTORES = [  # (patrón normalizado, nombre, partido)
    (r"pedro sanchez|sanchez", "Pedro Sánchez", "PSOE"), (r"feijoo", "Alberto Núñez Feijóo", "PP"),
    (r"abascal", "Santiago Abascal", "Vox"), (r"colau", "Ada Colau", "Frente Amplio"),
    (r"irene montero", "Irene Montero", "Podemos"), (r"belarra", "Ione Belarra", "Podemos"),
    (r"yolanda diaz", "Yolanda Díaz", "Sumar"), (r"ayuso", "Isabel Díaz Ayuso", "PP"), (r"tellado", "Miguel Tellado", "PP"),
    (r"armengol", "Francina Armengol", "PSOE"), (r"bolanos", "Félix Bolaños", "PSOE"), (r"marlaska", "Fernando Grande-Marlaska", "PSOE"),
    (r"zapatero", "José Luis Rodríguez Zapatero", "PSOE"), (r"abalos", "José Luis Ábalos", "PSOE"), (r"illa(?![a-z])", "Salvador Illa", "PSOE"),
    (r"puigdemont", "Carles Puigdemont", "Junts"), (r"junqueras", "Oriol Junqueras", "ERC"), (r"rufian", "Gabriel Rufián", "ERC"),
    (r"otegi", "Arnaldo Otegi", "EH Bildu"), (r"mazon", "Carlos Mazón", "PP"), (r"moreno bonilla|juanma moreno", "Juanma Moreno", "PP"),
    (r"psoe|socialistas", "PSOE", "PSOE"), (r"(?<![a-z])pp(?![a-z])|populares", "PP", "PP"), (r"(?<![a-z])vox(?![a-z])", "Vox", "Vox"),
    (r"frente amplio", "Frente Amplio", "Frente Amplio"), (r"podemos(?![a-z])", "Podemos", "Podemos"), (r"(?<![a-z])sumar(?![a-z])", "Sumar", "Sumar"),
    (r"(?<![a-z])erc(?![a-z])", "ERC", "ERC"), (r"junts", "Junts", "Junts"), (r"bildu", "EH Bildu", "EH Bildu"),
    (r"(?<![a-z])pnv(?![a-z])", "PNV", "PNV"), (r"(?<![a-z])bng(?![a-z])", "BNG", "BNG"),
]
ACTORES_RE = [(re.compile(r"(?<![a-z])(" + p + r")"), n, part) for p, n, part in ACTORES]
ANTETITULO = re.compile(r"^[^\w¿¡«“\"]*(?:[A-ZÁÉÍÓÚÑ ]{3,30}|[Dd]irecto|[ÚU]ltima hora)\s*\|+\s*(?:\|\s*)?")
ANTETITULOS = {"ultima hora", "directo", "en directo", "video", "opinion", "exclusiva", "analisis", "editorial",
               "entrevista", "elecciones generales", "en imagenes", "fotos", "cronica", "tribuna", "carta", "encuesta"}
SIGLAS_OK = re.compile(r"^[A-ZÁÉÍÓÚÑ0-9]{2,5}$")  # siglas: no cuentan como «mayúsculas gritadas»


def _coincidencias(texto_n: str, patrones) -> list[str]:
    vistos = []
    for rx, motivo in patrones:
        if rx.search(texto_n) and motivo not in vistos:
            vistos.append(motivo)
    return vistos


def _parece_nombre(x: str) -> bool:
    """«Nombre:» solo si lo de antes de los dos puntos parece el nombre de quien habla: palabras en
    mayúscula inicial (salvo partículas), sin mayúsculas pegadas en medio («IncreíbleAgónico») y
    que no sea un antetítulo ni esté entero en mayúsculas."""
    if x.isupper() or _n(x) in ANTETITULOS:
        return False
    ws = x.split()
    if not 1 <= len(ws) <= 5:
        return False
    for w in ws:
        if w.lower() in PARTICULAS:
            continue
        if not w[0].isupper() or re.search(r"[a-záéíóúñ][A-ZÁÉÍÓÚÑ]", w) or any(c.isdigit() for c in w):
            return False
    return True


def rasgos(titulo: str) -> dict:
    """Rasgos de un titular. Cada lista contiene los motivos (palabras o patrones) que los activan."""
    t = ANTETITULO.sub("", (titulo or "").strip())  # «🔴 ÚLTIMA HORA |», «DIRECTO |»: etiqueta de sección, no del titular
    tn = _n(t)
    propio = _n(ENTRECOMILLADO.sub(" ", t))  # lo que dice el medio con su voz, sin lo entrecomillado
    enganche = _coincidencias(tn, ENGANCHE)
    if "!" in t:
        enganche.append("exclamación")
    gritadas = [w for w in re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{3,}", t) if w.isupper()]
    if len(gritadas) >= 2 and any(not SIGLAS_OK.match(w) for w in gritadas):
        enganche.append("MAYÚSCULAS")
    cita_gancho = bool(CITA_GANCHO.search(t))
    atrib = []
    if COMILLAS.search(t):
        atrib.append("comillas")
    h = HABLANTE.match(t)
    if h and _parece_nombre(h.group(0).strip(": ")):
        atrib.append("«Nombre:»")
    for m in ATRIBUCION.finditer(tn):
        if m.group(1) == "amenaza" and re.search(r"(?<![a-z])(la|una|de|esta|esa|nueva)\s+$", tn[:m.start()]):
            continue  # «la amenaza de…»: nombre, no verbo de declaración
        atrib.append(m.group(1))
        break
    encontrados = []
    for rx, nombre, partido in ACTORES_RE:
        mm = rx.search(tn)
        if mm:
            encontrados.append((mm.start(), nombre, partido))
    actores, vistos = [], set()
    for _, nombre, partido in sorted(encontrados):
        if nombre not in vistos:
            vistos.add(nombre)
            actores.append({"nombre": nombre, "partido": partido})
    return {
        "atribucion": atrib,
        "etiquetas": _coincidencias(propio, ETIQUETAS),
        "emotivo": _coincidencias(propio, EMOTIVO),
        "etiquetas_en_cita": [m for m in _coincidencias(tn, ETIQUETAS) if m not in _coincidencias(propio, ETIQUETAS)],
        "emotivo_en_cita": [m for m in _coincidencias(tn, EMOTIVO) if m not in _coincidencias(propio, EMOTIVO)],
        "enganche": enganche + (["cita gancho"] if cita_gancho else []),
        "enganche_formula": enganche,
        "cita_gancho": cita_gancho,
        "pregunta": t.startswith("¿") or t.endswith("?"),
        "actores": actores,
    }
