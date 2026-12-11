# Detective · formato de un expediente

Un expediente responde a una duda concreta. Se guarda en `pyxis-datos/detective/<id>.json` y se publica en el portal como `detective/<id>.json`; `detective/indice.json` lista todos (`{"expedientes":[{id,titulo,pregunta,abierto,actualizado,estado}]}`, el más reciente primero).

```json
{
 "id": "slug-en-minusculas",
 "titulo": "Titular propio del expediente",
 "pregunta": "La pregunta tal como la hizo el lector",
 "abierto": "AAAA-MM-DD", "actualizado": "AAAA-MM-DD", "estado": "abierto | cerrado",
 "seguir": ["palabras clave para enlazar noticias de la Hemeroteca (se exige que coincidan dos)"],
 "relacion": [["vista-del-portal", "texto del enlace"]],
 "resumen": [{"t": "5 frases: lo esencial", "f": [1, 2]}],
 "secciones": [
  {"id": "quien", "titulo": "…",
   "mapa": "clave de un mapa de medios/ (opcional)",
   "parrafos": [{"tipo": "hecho | analisis | disputado", "t": "texto", "f": [3]}],
   "cronologia": [["fecha", "hito"]],
   "tabla": {"titulo": "…", "cab": ["…"], "filas": [["…"]], "f": [4]},
   "lista": ["preguntas abiertas"],
   "posturas": [["quién", "qué dice o cómo lo cuenta", [5]]]}
 ],
 "fuentes": [null, ["Medio: título", "https://…"]],
 "metodo": "Cómo se hizo, con fecha"
}
```

Reglas:
- Cada frase con datos lleva sus fuentes (`f`, índices de `fuentes`; la posición 0 es `null`). Ninguna fuente inventada; URL que se haya visto en la búsqueda.
- `hecho`: lo que informan fuentes coincidentes. `analisis`: la interpretación de un experto o medio, atribuida. `disputado`: las partes lo cuentan de forma distinta; se dan las dos versiones.
- Misma vara para todos los actores; en conflictos, fuentes de los distintos lados. Sin adjetivos con carga ni veredictos propios.
- Paráfrasis, nunca párrafos copiados; como mucho una cita breve (menos de 15 palabras) por fuente.
- Nunca saltar muros de pago; nunca OKDiario.
- Datos de personas privadas: no. De figuras públicas, solo lo relevante para su papel público (lo personal, si ellas lo han hecho público y explica su trayectoria).
- Mapas: un mapa de región se pide en `pyxis-datos/medios/pedidos.json` con `region` (`caja` [oeste, sur, este, norte], `clases` por código ADM0_A3 de Natural Earth: israel, palestina, iran, frente, golfo… y `leyenda`, `puntos` [[nombre, lat, lon]]); las clases nuevas necesitan su color en `web/medios/mapa.css`.
