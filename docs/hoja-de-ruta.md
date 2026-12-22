# Hoja de ruta

Pyxis avanza por dos vías a la vez:

- **Vía A, el laboratorio.** La hemeroteca original, que sigue generando tres ediciones diarias. Sirve para probar ideas con rapidez.
- **Vía B, el programa.** Este repositorio. Recoge lo que funciona en la vía A y lo convierte en software que no depende de ningún proveedor.

El [esquema de datos](esquema.md) es lo que las une.

## Pasos

| # | Paso | Resultado | Estado |
|---|---|---|---|
| 1 | Nombre, licencia y repositorios | Pyxis, AGPL-3.0, un repositorio público de código y uno privado de datos | Hecho |
| 2 | Esquema de datos y validador | Formato documentado y comprobable | Hecho (edición); borradores del resto |
| 3 | Exportar el archivo | Las ediciones y la configuración, guardadas como archivos JSON | Hecho: 21 ediciones, comprobadas byte a byte con la Hemeroteca |
| 4 | Sincronización continua | Cada edición nueva se guarda también como archivo, sin copiar a mano | Hecho: copia diaria a las 21:12 (hora de Madrid) |
| 5 | Visor independiente | Página web estática con buscador que lee los archivos JSON, con hilos básicos | Siguiente |
| 6 | Recolector propio | Lectura de fuentes por RSS y páginas abiertas, con registro de qué fuente es accesible | En marcha: 83 fuentes (RSS, Bluesky, portadas y 22 canales de YouTube por su API), cada tres horas; series de mercado diarias (FRED, BCE, Banco de España y Alpha Vantage) |
| 7 | Motor de ediciones | Redacción con un modelo de lenguaje intercambiable (de pago o local) | Pendiente |
| 8 | Capa de conocimiento | Hechos, hilos y relaciones; agrupación de titulares por historia con barra de espectro y rasgos de sesgo; radar semanal con mapas | Pendiente |
| 9 | Servicio | Instalación sencilla, acceso para un grupo pequeño, documentación | Pendiente |

## Cambios de funcionamiento (18 de noviembre de 2026)

- La edición de la mañana parte de los titulares del recolector antes de buscar.
- Las ediciones de mediodía y noche ya no se redactan desde cero: copian la edición anterior del día y solo añaden novedades o actualizan noticias (campos `base` y `estado`, ver el [esquema](esquema.md)). Dos subagentes en lugar de cuatro.

## Estado a 23 de noviembre de 2026

- Las ediciones usan el recolector desde el 19 de noviembre, a través de una tarea puente que copia las listas a la base de datos de la Hemeroteca. Las fuentes marcadas como no accesibles bajaron de unas 30 a menos de 10 por edición.
- Los vídeos de YouTube van junto a las noticias, con de qué tratan y la postura del canal (desde el 21 de noviembre).
- Gráficas de mercado en las noticias de economía (desde el 22 de noviembre).
- Bolsamanía como fuente principal de Economía (desde el 23 de noviembre).
- Uso de GitHub Actions: unos 25 minutos al día (algo más de un tercio del límite gratuito).

## Orden de trabajo (revisado el 23 de noviembre de 2026)

1. Consolidar: revisar unos días las ediciones con vídeos, gráficas y Bolsamanía; quitar ruido de los feeds (deporte, televisión, ofertas) usando feeds de sección.
2. Equilibrar el panel en el recolector. Hecho el 23 de noviembre: los 27 medios del panel llegan al recolector (El País, Público, Cadena SER, El Periódico y EFE por sus cuentas de Bluesky; RTVE, Vozpópuli, Antena 3 Noticias, laSexta Noticias y El Independiente por sus portadas). Las listas de las ediciones ya no llevan deporte, televisión, ocio ni compras.
3. Agrupar los titulares del recolector por historia. Hecho el 23 de noviembre: `pyxis/historias.py` agrupa los titulares del panel de las últimas 24 horas (TF-IDF y coseno, sin dependencias) y mide qué proporción de cada grupo cubre cada historia; el puente lo pasa a las ediciones en la lista «historias» y la Hemeroteca vuelve a mostrar la barra de espectro y los puntos ciegos. Pendiente: revisar la calidad de la agrupación unos días (a veces une o parte historias) y, sobre esta base, los rasgos de sesgo. En marcha desde el 3 de diciembre: `pyxis/rasgos.py` detecta rasgos observables con su motivo (atribución, etiquetas y lenguaje emotivo con voz propia o en cita, enganche, pregunta, protagonista) y `pyxis/informe_rasgos.py` los resume por medio sobre historias compartidas. Primera pasada (14 nov – 3 dic): pocos titulares con etiquetas o lenguaje emotivo (0–4 % por medio), así que lo útil es comparar historia a historia. Pendiente: validar con 96 titulares etiquetados a mano (`pyxis/evaluar_rasgos.py`) antes de mostrar nada.
3 bis. Secciones temáticas. Hecho el 23 de noviembre: las ediciones pasan a 9 secciones (se añaden Inteligencia artificial, Medio ambiente, Arquitectura y construcción y Noticias positivas; Tecnología pasa a Ciencia y tecnología). El recolector lee unas 220 fuentes (feeds de sección de los medios del panel, especializados, organismos oficiales y 55 canales de YouTube) y el puente prepara una lista por tema. El Salto entra en el panel (izquierda, provisional).
4. Hilos: seguir una historia a lo largo de los días en la Hemeroteca.
5. Radar semanal con mapas.
6. Visor independiente y motor de ediciones intercambiable (pasos 5 y 7).

## Estructura (decidida el 10 de diciembre de 2026)

Todo se llama **Pyxis**. Tiene tres partes y una sola puerta de entrada, la página que hasta ahora era la Hemeroteca, con un menú: Hoy · Archivo · Especiales · Herramientas · Datos y método.

| Parte | Qué es | Prueba para saber dónde va algo |
|---|---|---|
| Hemeroteca | Las noticias: ediciones diarias y especiales, de consulta diaria | Tiene fecha y se lee una vez |
| Herramientas | Calculadoras y exploradores que responden a los datos de quien los usa | No caduca y se vuelve a ella |
| Imprenta (repositorios) | Código, recolector, modelos y datos abiertos | Lo pueden comprobar o reutilizar otros |

Cada herramienta vive una sola vez en `web/<herramienta>` y de ahí salen dos versiones: la integrada en la puerta de entrada y una página independiente para compartir sin iniciar sesión en Claude. Ideas tomadas de N.Geolitics (explicación de cada gráfica, euros constantes, simuladores, datos abiertos) y de deuda-publica-espana.com (cifras grandes por persona y en equivalencias tangibles, ritmo por segundo y por día, método y postura publicados), sin copiar lo que no: medidas propias llamadas «reales», fuentes débiles en las comparaciones y datos sin fecha a la vista.

### Herramientas

1. Calculadora del IRPF con las propuestas del 29N. Hecha; integrada en el menú el 10 de diciembre.
2. Explorador de indicadores España-UE: las series del especial, sueltas, con su explicación, la versión sin inflación y los CSV. Hecho el 10 de diciembre.
3. Contador de la deuda pública (hecho el 10 de diciembre, con actualización mensual automática el día 20): dato oficial (PDE, Banco de España) por habitante y por persona ocupada, ritmo por segundo y por día estimado con los últimos trimestres (método a la vista), equivalencias tangibles con fuentes oficiales y la fecha del último dato junto a la cifra. Si se muestra una medida más amplia, como «cálculo propio» y al lado de la oficial.
4. Tu salario y la inflación (primera versión el 10 de diciembre; faltan las equivalencias de coche y crianza, salarios por ocupación más detallados y la vivienda municipal tomada del Ministerio): elegir un oficio o profesión (clasificación oficial de ocupaciones, salarios de la Encuesta de Estructura Salarial del INE) y las horas semanales para estimar el salario, o escribir el bruto o el neto; mostrar cuánto se ha perdido o ganado en poder de compra y en qué afecta (ahorro, alimentación, hipoteca según el euríbor) y equivalencias tangibles (coche, metros cuadrados de vivienda en Madrid o Barcelona, crianza de dos hijos…), cada una con su fuente.
5. Cobertura de los medios: espectro por historia y, cuando estén validados, los rasgos de los titulares.
6. Salud de los mercados (añadida el 10 de diciembre): a partir de la Hemeroteca y del panel de mercados que ya recogen las ediciones, seguir índices, bolsas, tipos, materias primas y fondos principales, con España y Europa como marco (IBEX 35, Euro Stoxx, prima de riesgo, euríbor, tipos del BCE). Objetivo: dar a un ciudadano la información para decidir sobre ahorro, inversión, compra o hipoteca: cómo está cada mercado frente a su historia, qué riesgo mide cada indicador, qué ha pasado en las noticias y qué conceptos conviene entender. **No da consejos de compra o venta ni recomendaciones personalizadas**: Pyxis no es asesor financiero; cada pantalla lo dice y remite a la CNMV y al Banco de España.
   - Referencias para aprender: indicador de estrés de los mercados financieros españoles de la CNMV (de 0 a 1, seis segmentos, umbrales 0,27 y 0,49) y su nota de estabilidad financiera; CISS del BCE (estrés sistémico diario de la zona euro y por país, metodología pública); Finanzas para Todos (Banco de España y CNMV) y las guías al inversor de la CNMV; Portal del Cliente Bancario; estadísticas de fondos de Inverco; paneles multiactivo tipo Koyfin; mapas de calor y filtros tipo Finviz; simuladores de carteras tipo Portfolio Visualizer o Curvo (este, con datos de fondos europeos); justETF para fondos cotizados europeos.
   - Hecho el 10 de diciembre (primera versión, en el portal, `#mercados`): termómetro de estrés con el CISS del BCE para España y la zona euro, fichas de España y Europa (IBEX 35, bono español, prima de riesgo como cálculo propio, euríbor, tipo del BCE, euro/dólar, diferencial de la deuda de alto rendimiento en euros) y del mundo, cada una con su posición en el rango de dos años, gráfica y explicación; titulares de Mercados y Economía de las últimas ediciones; aviso de que no es asesoramiento y conceptos básicos. Pendiente: Euro Stoxx 50 (la descarga del BCE agotó el tiempo), historia más larga que dos años, indicador de la CNMV en serie, fondos (Inverco) y una versión suelta.
   - Hecho el 22 de diciembre: indicador de estrés de la CNMV (semanal desde 1999, con sus seis segmentos y sus umbrales oficiales) junto al CISS; fondos de inversión españoles (patrimonio, suscripciones netas, rentabilidad en el año y reparto por tipo) con los datos de la CNMV que publica el Banco de España en su Boletín Estadístico (cuadro 9.10), que son públicos y descargables, en lugar de los informes en PDF de Inverco; historia larga (5 y 10 años o la serie entera, con el último dato de cada mes) en las gráficas, a partir de `mercados/historia.json`; las series que fallan se quedan con lo guardado en vez de desaparecer. Pendiente: versión suelta.
   - Lo que hay que evitar: señales de compra o venta, «semáforos» que se lean como recomendación, rentabilidades pasadas sin su riesgo y su coste, y datos sin fecha.

## Secciones añadidas el 11 de diciembre de 2026

- **Fotos y mapas en las noticias de arquitectura y urbanismo.** Cada noticia con un lugar concreto lleva un campo `lugar`. GitHub Actions (`pyxis/medios.py`) busca una foto con licencia libre en Wikimedia Commons (solo se enlaza; Pyxis no guarda imágenes) y dibuja el mapa con datos de OpenStreetMap en tres escalas (entorno, barrio y situación), más mapas de región con países por grupos para la geopolítica. Tarea «fotos y mapas» a las 09:17, 12:17 y 20:17. Primeros resultados (11-12 dic): 6 lugares, mapas sí, fotos no (la redacción aún no indica archivos de Commons) y varios situados solo por municipio.
- **Detective.** Investigaciones sobre una duda concreta, pedidas desde un formulario del menú; cada expediente separa hechos, análisis y asuntos disputados, cita sus fuentes y enlaza con la Hemeroteca. Tarea a las 13:13 y 21:13. Expedientes: Eisenkot (11 dic) y Houellebecq ante la justicia (11 dic, primero pedido por el lector).

## Orden de trabajo (revisado el 12 de diciembre de 2026)

1. Afinar lo recién hecho: que la redacción dé coordenadas y archivo de Commons en cada lugar; etiquetas de calles en el mapa de barrio; revisar unos días los expedientes de Detective. Hecho en buena parte el 14 de diciembre:
   - Causa principal de los mapas vacíos: dos de los tres servidores Overpass permitidos tienen la base de datos rota y el tercero (maps.mail.ru) es lento; además el plazo de descarga era de 25 s. Ahora las consultas van en tres partes con 200 s, los servidores rotos se saltan y las fichas incompletas se reintentan solas (hasta 3 por ejecución, 6 veces y 10 días) sin perder lo bueno. Las teselas vectoriales (OpenFreeMap, VersaTiles) no se pueden usar: su robots.txt lo prohíbe.
   - robots.txt: Pyxis lo leía con urllib.robotparser, que no entiende comodines; ahora usa un lector según RFC 9309 en todo el proyecto.
   - La redacción da el artículo de Wikipedia del lugar (campo «wikipedia»); de él salen coordenadas, imagen principal en Commons y categoría. La foto automática debe ser una fotografía (fuera logotipos, escudos, mapas y gráficos).
   - Mapas: nombres de calles siguiendo su trazado en las dos escalas, nombres de parques y agua en el barrio, ríos y lagos con islas.
   - Detective: revisado el expediente de Houellebecq (un hecho de contexto reclasificado como análisis); la tarea añade la regla de no sugerir relaciones que las fuentes no establecen.
   - Pendiente: vigilar unos días cuántas fichas quedan completas; si maps.mail.ru sigue dando 504 a menudo, buscar otro Overpass que permita lectura automática.
2. Validar los rasgos de los titulares (96 etiquetas a mano) y, con eso, la herramienta Cobertura de los medios. Hecho el 22 de diciembre (detalle en informes/rasgos/validacion-2026-12-22.md de los datos): emotivo, precisión 0,95 y exhaustividad 0,42; enganche, 1,00 y 0,15; etiquetas, 0,50 y 0,31; la atribución no se pudo validar porque el criterio no estaba claro. Decidido: atribución solo si el titular atribuye la afirmación; enganche ampliado con la «cita gancho» como subtipo. Léxico emotivo ampliado y dos falsos positivos de atribución corregidos. Herramienta «Cobertura de los medios» en el portal (`pyxis/cobertura.py`, `#cobertura`, `#cob-<id>`): historias de los últimos 7 días contadas por al menos 5 medios de dos grupos, barra de espectro, titulares de cada medio en tres columnas con lenguaje emotivo y enganche marcados con su motivo, y los medios que publicaron ese día sin titular sobre la historia. Atribución y etiquetas no se muestran. Pendiente: una segunda muestra a ciegas (unos 60 titulares nuevos) para validar la atribución con el criterio fijado y confirmar los ajustes.
3. Hilos. Hecho el 21 de diciembre: `pyxis/hilos.py` une las noticias de días distintos que siguen una misma historia (TF-IDF del titular y el comienzo del texto, comparando con las últimas entradas del hilo; los partes diarios de bolsa quedan fuera). Primer cálculo: 141 hilos (27 activos) y unas 1.300 noticias enlazadas. El flujo «Hilos» de GitHub los recalcula cuando llegan ediciones o cambia un expediente, y la copia diaria sube al portal los que cambian. En el portal: menú «Hilos», vista de cada hilo como cronología, distintivo «Hilo · N días» en cada noticia y enlace en los dos sentidos con Detective. Pendiente: vigilar unas semanas si une historias vecinas o parte alguna larga; los distintivos de las ediciones de mañana y mediodía aparecen por la noche, cuando se recalcula.
   Flecos de mapas (21 de diciembre): la tarea de fotos busca coordenadas cuando la redacción no las da (con fuente, sin inventar) y reutiliza la ficha de un lugar ya pedido con otra clave.
4. Mapas temáticos y herramienta de geopolítica sobre los mapas de región. Primera versión hecha el 21 de diciembre: `pyxis/geopolitica.py` y la herramienta «Geopolítica» del portal (`#geopolitica`, `#geo-<id>`). Cada foco (geo/focos.json en los datos: alcance, mapa, grupos de países, puntos y palabras) muestra su mapa de región, lo último de cada hilo, sus hilos, las noticias de 7 días y la cobertura diaria de 30 días (recuento propio). Los territorios en disputa (Crimea, Golán) se dibujan aparte con un texto neutral, porque la capa de países de Natural Earth los asigna a quien los controla. Primeros focos: Oriente Medio y el Golfo; Rusia, Ucrania y Europa; Estados Unidos y China; Península de Corea. Se recalcula cada noche con los hilos. Pendiente: una tarea semanal que proponga focos nuevos o cierre los que se apagan, y mapas temáticos (rutas, frentes) para los hilos mejor documentados.
5. Salud de los mercados: Euro Stoxx 50, historia larga, indicador de la CNMV y fondos.
6. Pactos e investidura tras el 29N (enero), comparados con los programas.
7. Visor independiente y motor de ediciones intercambiable.

## Líneas de trabajo añadidas

- **Rasgos de sesgo por titular.** Medir rasgos observables de cada titular según el medio (lenguaje cargado, atribución de las declaraciones, actor que aparece como sujeto, qué medios cubren o callan la historia), mostrados como rasgos con su motivo, nunca como veredicto. Instrucciones abiertas y adaptadas al español, comprobadas contra una muestra etiquetada a mano. Depende de agrupar titulares por historia. Referencias en [referencias.md](referencias.md#medir-el-sesgo).
- **Mapas temáticos.** Mapas al estilo de El Orden Mundial para hilos bien documentados: el modelo propone qué dibujar a partir de hechos verificados y el código dibuja el mapa (SVG con datos de Natural Earth). Primero en el visor y el radar semanal. Referencias en [referencias.md](referencias.md#mapas).

## Decisiones tomadas

- **Lenguaje:** Python, sin dependencias mientras sea posible.
- **Almacenamiento:** archivos JSON como formato de intercambio; SQLite cuando haga falta consultar.
- **Visor:** web estática, que se pueda alojar en cualquier sitio.
- **Modelo de lenguaje:** intercambiable. Pyxis no debe depender de un proveedor.
- **Datos fuera del código:** el archivo de noticias no se publica en este repositorio.

## Preguntas abiertas

- Cómo cubrir las fuentes que no ofrecen RSS ni permiten lectura automática, sin saltarse sus condiciones.
- Qué parte del archivo se puede compartir con un grupo y en qué condiciones. Publicar resúmenes de noticias tiene implicaciones legales que conviene consultar con un profesional antes de abrirlo a más gente.
- Cómo medir la calidad de una edición para comparar modelos de lenguaje.

### Aprendido de FreshRSS (21 de diciembre de 2026)

Estudio del código de FreshRSS (AGPL-3.0, como Pyxis). Hecho en el recolector: descarga condicional (ETag y Last-Modified, respuesta 304), respeto a Retry-After por servidor tras un 429/503, frecuencia de lectura según la actividad de cada fuente (el panel, siempre), fuentes aparcadas tras 8 fallos seguidos con reintento semanal, informe `recoleccion/salud.md` y lista de fuentes en OPML (`recoleccion/fuentes.opml`). Pendiente: selectores por fuente para las portadas sin feed, duplicados por titular dentro de una fuente y un panel de salud de las fuentes en «Datos y método». Descartado: descargar artículos completos (Pyxis guarda y publica; FreshRSS es lectura personal), WebSub y publicar feeds propios mientras no haya consulta legal.

### Idea para la versión externa de Pyxis (22 de diciembre de 2026)

Cuando Pyxis se abra en un dominio propio con usuario y contraseña, cada persona podrá elegir las fuentes y las herramientas de su hemeroteca diaria. Lo aprendido de FreshRSS encaja ahí: la lectura del artículo completo podría ofrecerse solo como «modo lectura» en el propio navegador de cada usuario (lo descarga y lo muestra su navegador, para él, al abrirlo), sin que el servidor de Pyxis lo copie, lo guarde ni lo muestre a otros. Condiciones: nunca saltar muros de pago ni identificarse como suscriptor, respetar robots.txt y las condiciones de cada medio, y no reutilizar el texto en las ediciones. La copia privada del artículo 31.2 de la Ley de Propiedad Intelectual exige una persona física que copie para su uso privado, así que no ampara copias hechas por el servidor para sus usuarios; hace falta la consulta legal antes de construirlo, y valorar acuerdos o licencias con los medios.
