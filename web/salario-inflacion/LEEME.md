# Tu salario y la inflación

Eliges oficio (o escribes tu bruto o tu neto) y el año con el que comparar. Muestra el neto con el IRPF de 2026, la inflación acumulada, si has ganado o perdido poder de compra, el efecto en la compra, los suministros, los ahorros y una hipoteca variable, y a cuántos m² de vivienda equivale tu sueldo.

- `datos.json`: todas las cifras con fecha y fuente. Actualizar: IPCA (Eurostat/INE, mensual), grupos del IPC (INE, mensual), euríbor (Banco de España, mensual), vivienda (Ministerio de Vivienda, trimestral), salarios por ocupación (INE, anual).
- `app.js`: `montarSalario(raiz, datos)`; usa el modelo de `../calculadora-irpf/irpf.js`.
- `construir.py`: genera `index.html` (suelta, incluye el modelo IRPF) y `componente.*` (para el portal, que ya tiene el modelo).

Pendiente: equivalencias de coche y de crianza de hijos (no hay todavía una fuente oficial clara; candidata: Encuesta de Presupuestos Familiares del INE), salarios por ocupación más detallados (la encuesta cuatrienal) y el valor tasado de los municipios de Madrid y Barcelona tomado directamente del Ministerio.
