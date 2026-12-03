// Modelo del IRPF 2026 de un asalariado y de las propuestas de los programas del 29N.
// Lo usan la página (index.html, que lo incrusta) y las pruebas (prueba.mjs).
const IRPF = (() => {
  const TRAMOS = [[12450, 9.5], [20200, 12], [35200, 15], [60000, 18.5], [300000, 22.5], [Infinity, 24.5]]; // escala estatal 2026
  const BASE_MAX = 5101.20 * 12;   // base máxima de cotización 2026, anual
  const COTIZ = 0.065;             // trabajador: 4,70 contingencias comunes + 1,55 desempleo + 0,10 FP + 0,15 MEI
  const SMI = 17094;               // SMI 2026 en cómputo anual
  const MIN_PERSONAL = 5550;
  const MIN_DESC = [2400, 2700, 4000, 4500]; // 1.º, 2.º, 3.º y 4.º o más hijos

  function escala(base, f = 1) {   // f multiplica los límites de los tramos (deflactación)
    let cuota = 0, desde = 0;
    for (const [hasta, tipo] of TRAMOS) {
      const h = hasta * f;
      if (base > desde) cuota += (Math.min(base, h) - desde) * tipo / 100;
      if (base <= h) break;
      desde = h;
    }
    return cuota;
  }
  function minimo(hijos) {
    let m = MIN_PERSONAL;
    for (let i = 0; i < hijos; i++) m += MIN_DESC[Math.min(i, 3)];
    return m;
  }
  function reduccionTrabajo(rn) { // art. 20 LIRPF, vigente desde 2024
    let r = 0;
    if (rn <= 14852) r = 7302;
    else if (rn <= 17673.52) r = 7302 - 1.75 * (rn - 14852);
    else if (rn < 19747.5) r = 2364.34 - 1.14 * (rn - 17673.52);
    return Math.max(0, Math.min(r, rn));
  }
  function deduccionSMI(bruto) {  // deducción por rendimientos del trabajo 2026
    if (bruto <= SMI) return 590.89;
    if (bruto < 20048.45) return Math.max(0, 590.89 - 0.2 * (bruto - SMI));
    return 0;
  }
  function bases(bruto) {
    const ss = COTIZ * Math.min(bruto, BASE_MAX);
    const rn = Math.max(0, bruto - ss - 2000);
    const red = reduccionTrabajo(rn);
    return { ss, rn, red, bl: rn - red };
  }
  // Cuota de una de las dos mitades (estatal o autonómica) con la escala general
  const mitad = (bl, min, f = 1) => Math.max(0, escala(bl, f) - escala(Math.min(bl, min), f));
  const neta = (cuota, bruto) => Math.max(0, cuota - Math.min(cuota, deduccionSMI(bruto)));

  // Cada escenario devuelve el IRPF anual (cuota líquida) de un salario bruto anual.
  const ESCENARIOS = {
    actual(bruto, o) {
      const b = bases(bruto), m = minimo(o.hijos);
      return neta(2 * mitad(b.bl, m), bruto);
    },
    pp(bruto, o) { // deflactación de la tarifa (o.deflacta, en tanto por uno) y reducción para jóvenes (o.joven)
      const b = bases(bruto), m = minimo(o.hijos), f = 1 + (o.deflacta || 0);
      return neta(2 * mitad(b.bl, m, f), bruto) * (1 - (o.joven || 0));
    },
    vox(bruto, o) { // propuesta descrita por su portavoz económico (octubre de 2026): todo el IRPF
      const b = bases(bruto), h = o.hijos;
      const t1 = Math.max(0, 15 - 4 * h), t2 = Math.max(0, 25 - 4 * h); // 4 puntos menos por hijo
      return neta((t1 * Math.max(0, Math.min(b.bl, 70000) - 22000) + t2 * Math.max(0, b.bl - 70000)) / 100, bruto);
    },
    fa(bruto, o) { // tipo marginal máximo del 52 % desde 300.000 € (el resto de cambios no está cuantificado)
      const b = bases(bruto), m = minimo(o.hijos);
      return neta(2 * mitad(b.bl, m) + 0.05 * Math.max(0, b.bl - 300000), bruto);
    },
  };
  function calcular(bruto, o) {
    const b = bases(bruto), res = {};
    for (const [k, f] of Object.entries(ESCENARIOS)) {
      const irpf = f(bruto, o);
      res[k] = { irpf, tipo: bruto > 0 ? irpf / bruto : 0, neto: bruto - b.ss - irpf };
    }
    return { cotizacion: b.ss, base: b.bl, res };
  }
  return { calcular, bases, escala, minimo, deduccionSMI, SMI, BASE_MAX };
})();
if (typeof module !== "undefined") module.exports = IRPF;
