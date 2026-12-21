# Portal de Pyxis (la Hemeroteca)

La Hemeroteca es la única puerta de entrada de Pyxis: menú «Hoy · Archivo · Especiales · Herramientas · Datos y método».
La página viva es un artefacto de Claude (necesita sesión porque lee la base de datos de ediciones).

- `vistas.js`: vistas del menú (Herramientas, Especiales, Datos y método) y de las herramientas integradas (calculadora del IRPF, explorador de indicadores).
- `hilos.js` y `hilos.css`: vista de Hilos (`#hilos`, `#hilo-<id>`) y distintivo «Hilo» en las noticias; lee `hilos/*.json`, que genera `pyxis/hilos.py`.
- `route.js`: enrutado por `#nombre` (`#hoy` lleva a la última edición).
- `nuevo.css`: estilos del menú, las fichas de herramientas y el explorador.
- `test.html`: banco de pruebas con datos de relleno.

Cada herramienta vive una vez en `web/<herramienta>` y su `construir.py` genera la página suelta (`index.html`, para compartir sin sesión) y el componente que se incrusta aquí (`componente.css/html/js`).

`pagina-viva.html` es una copia de la página publicada tal como está (incluidos los cambios hechos desde la propia página). Es la referencia: las piezas de arriba sirven para probar y reconstruir partes.
