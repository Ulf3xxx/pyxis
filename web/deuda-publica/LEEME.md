# Contador de la deuda pública

Dato oficial de deuda PDE de las administraciones públicas (Banco de España) con su fecha, por habitante y por persona ocupada, ritmo de crecimiento y equivalencias con fuente. La cifra que avanza es un cálculo propio: último dato oficial más el aumento medio de los últimos doce meses.

- `datos.json`: todas las cifras con su fecha y fuente. **Es lo único que hay que tocar al salir un dato nuevo** (avance mensual del Banco de España hacia mediados de cada mes; población del INE cada trimestre; EPA cada trimestre; intereses y salario medio una vez al año).
- `cuerpo.html`, `estilos.css`, `app.js`: la herramienta (CSS con ámbito `.pyx-deuda`; `montarDeuda(raiz, datos)`).
- `pagina.html`: envoltorio de la versión suelta.
- `construir.py`: genera `index.html` (suelta) y `componente.*` (para el portal).
