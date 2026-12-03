# Calculadora del IRPF y las propuestas del 29N

Página autocontenida que estima el IRPF de un asalariado con las normas de 2026 y con las propuestas fiscales de los programas del 29N que se pueden cuantificar (PP, Vox y Frente Amplio; PSOE y Podemos no cambian el IRPF de los salarios).

- `irpf.js`: el modelo (cotización, reducción por rendimientos del trabajo, mínimos, escala, deducción para salarios bajos y escenarios de cada partido).
- `prueba.js`: casos comprobados a mano y contraste con la cifra del Ministerio de Economía para la propuesta de Vox. Ejecuta `node prueba.js`.
- `plantilla.html` + `construir.py`: generan `index.html`.

Supuestos y límites: ver la propia página. Es una estimación para comparar propuestas, no un borrador de la declaración.
