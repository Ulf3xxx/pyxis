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

function montarIRPF(){
  const $=s=>document.querySelector(s);
  const eur=v=>Math.round(v).toLocaleString("es-ES")+" €";
  const pct=v=>(v*100).toLocaleString("es-ES",{minimumFractionDigits:1,maximumFractionDigits:1})+" %";
  const ESC=[
    {k:"actual",n:"Hoy (IRPF 2026)",c:"--s-actual",d:"Normas vigentes en 2026.",
     t:"El impuesto de hoy: escala general del 19 % al 47 %, mínimo personal de 5.550 €, reducción por rendimientos del trabajo y deducción para que quien cobra el SMI no pague. También es el resultado para el PSOE y Podemos, que no cambian el IRPF de los salarios.",
     f:[["Agencia Tributaria","https://sede.agenciatributaria.gob.es/Sede/ayuda/manuales-videos-folletos/manuales-practicos/irpf-2024/c03-rendimientos-trabajo/rendimiento-neto-trabajo-integrar-base-imponible/fase-3-determinacion-rendimiento-neto-reducido.html"],["Ministerio de Hacienda","https://www.hacienda.gob.es/es-ES/Prensa/Noticias/Paginas/2026/20260217-NP-CM-SMI-DEDUCCION-2026.aspx"],["Demócrata: propuestas fiscales del PSOE, FA y Podemos","https://www.democrata.es/elecciones-generales-espana/partidos-subir-impuestos-elecciones-29n/"]]},
    {k:"pp",n:"PP",c:"--s-pp",d:"Deflactación que elijas y rebaja para jóvenes.",
     t:"Aplica las dos medidas cuantificables de su programa: subir los límites de los tramos en el porcentaje que elijas (deflactar la tarifa) y, si tienes entre 18 y 35 años, rebajar la cuota un 100 %, 75 %, 50 % y 25 % en tus cuatro primeros años de trabajo. Su promesa de que el SMI no pague IRPF ya se cumple hoy con la deducción de 2026.",
     f:[["Merca2: propuestas económicas del PP","https://www.merca2.es/2026/11/19/propuestas-economicas-pp-2510463/"],["Demócrata: compromisos para jóvenes","https://www.democrata.es/actualidad/feijoo-jovenes-nueve-rebajas-fiscales-vivienda-empleo-familia/"]]},
    {k:"vox",n:"Vox",c:"--s-vox",d:"Propuesta de octubre de 2026.",
     t:"Sustituye la escala por dos tipos: nada hasta 22.000 € de base, 15 % hasta 70.000 € y 25 % por encima, con cuatro puntos menos por cada hijo. Mantiene la cotización y la reducción por rendimientos del trabajo. Su portavoz cifra el coste en 46.000 millones al año; el Ministerio de Economía, en 85.000 millones.",
     f:[["elDiario.es: la propuesta de Figaredo","https://www.eldiario.es/1_cf4690"],["Rankia: el programa de Vox no fija tipos","https://www.rankia.com/blog/opiniones/7554202-programa-vox-2026-analisis-economico-sentido-comun"],["Congreso: proposición de ley de 2024","https://www.congreso.es/public_oficiales/L15/CONG/BOCG/B/BOCG-15-B-98-1.PDF"]]},
    {k:"fa",n:"Frente Amplio",c:"--s-fa",d:"Tipo máximo del 52 % (un mínimo).",
     t:"Aplica la única cifra concreta de su reforma del IRPF: un tipo marginal máximo del 52 % desde 300.000 €, frente al 47 % de hoy. Sus tramos nuevos desde 120.000 € y la ampliación de la reducción para rentas bajas no tienen cuantía, así que no se aplican.",
     f:[["Demócrata: la reforma fiscal del Frente Amplio","https://www.democrata.es/elecciones-generales-espana/reforma-fiscal-frente-amplio-programa-electoral-29n/"]]},
  ];
  const st={bruto:30000,hijos:0,joven:0,deflacta:0};
  const col=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const opts=()=>({hijos:st.hijos,joven:st.joven,deflacta:st.deflacta});

  function tarjetas(){
    const r=IRPF.calcular(st.bruto,opts()), base=r.res.actual;
    $("#irpf-res").innerHTML=ESC.map(e=>{ const x=r.res[e.k], d=x.irpf-base.irpf;
      return '<article class="card" style="--c:var('+e.c+')"><h3>'+e.n+'</h3><div class="sub">'+e.d+'</div>'
        +'<div class="big">'+eur(x.irpf)+'<span style="font:400 13px var(--mono);color:var(--muted)"> al año</span></div>'
        +'<div class="row"><span>Tipo efectivo</span><b>'+pct(x.tipo)+'</b></div>'
        +'<div class="row"><span>Neto al mes</span><b>'+eur(x.neto/12)+'</b></div>'
        +(e.k==="actual"?'<div class="dif" style="color:var(--muted)">Cotización: '+eur(r.cotizacion)+' al año</div>'
          :'<div class="dif">'+(Math.abs(d)<1?'Igual que hoy':(d<0?'Pagarías '+eur(-d)+' menos al año':'Pagarías '+eur(d)+' más al año'))+'</div>')+'</article>'; }).join("");
  }

  const X0=12000, X1=150000; let W=760,H=380,L=48,R=96,T=20,B=330;
  function serie(){ const pts=[]; for(let b=X0;b<=X1;b+=500){ const r=IRPF.calcular(b,opts()).res; pts.push([b,r]); } return pts; }
  function grafica(){
    W=Math.max(320,Math.round($("#irpf-chart").clientWidth||760)); const m=W<560; H=m?300:380; R=m?82:96; B=H-48; L=m?40:48;
    const pts=serie(); let ymax=0; pts.forEach(([,r])=>ESC.forEach(e=>{ ymax=Math.max(ymax,r[e.k].tipo); }));
    ymax=Math.ceil(ymax*100/5)*5/100||.05;
    const X=b=>L+(b-X0)/(X1-X0)*(W-L-R), Y=v=>B-v/ymax*(B-T);
    let o='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Tipo efectivo del IRPF según el salario bruto, en cada escenario. Los mismos datos están en la tabla." font-family="IBM Plex Mono, ui-monospace, monospace">';
    for(let v=0;v<=ymax+1e-9;v+=.05){ const y=Y(v).toFixed(1); o+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y+'" y2="'+y+'" stroke="var(--grid)"/><text x="'+(L-8)+'" y="'+(+y+4)+'" font-size="12" fill="var(--muted)" text-anchor="end">'+Math.round(v*100)+' %</text>'; }
    for(let b=20000;b<=X1;b+=(W<560?40000:20000)){ const x=X(b).toFixed(1); o+='<text x="'+x+'" y="'+(B+22)+'" font-size="12" fill="var(--muted)" text-anchor="middle">'+(b/1000)+' mil</text>'; }
    o+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+B+'" y2="'+B+'" stroke="var(--muted)"/>';
    o+='<text x="'+((L+W-R)/2)+'" y="'+(H-8)+'" font-size="12" fill="var(--muted)" text-anchor="middle">Salario bruto anual (€)</text>';
    const ends=[];
    ESC.slice().reverse().forEach(e=>{ const d=pts.map(([b,r],i)=>(i?"L":"M")+X(b).toFixed(1)+","+Y(r[e.k].tipo).toFixed(1)).join(" ");
      o+='<path d="'+d+'" fill="none" stroke="var('+e.c+')" stroke-width="2" stroke-linejoin="round"'+(e.k==="actual"?' stroke-dasharray="6 4"':'')+'/>'; ends.push([e,Y(pts[pts.length-1][1][e.k].tipo)]); });
    ends.sort((a,b)=>a[1]-b[1]); for(let i=1;i<ends.length;i++) if(ends[i][1]-ends[i-1][1]<15) ends[i][1]=ends[i-1][1]+15;
    ends.forEach(([e,y])=>{ o+='<text x="'+(W-R+8)+'" y="'+(y+4).toFixed(1)+'" font-size="12.5" fill="var(--ink)">'+(e.k==='fa'?'F. Amplio':e.n.replace(" (IRPF 2026)",""))+'</text>'; });
    if(st.bruto>=X0&&st.bruto<=X1){ const x=X(st.bruto).toFixed(1); o+='<line x1="'+x+'" x2="'+x+'" y1="'+T+'" y2="'+B+'" stroke="var(--muted)" stroke-width="1.5"/><text x="'+x+'" y="'+(T+2)+'" dy="-4" font-size="11.5" fill="var(--muted)" text-anchor="middle">tu salario</text>'; }
    o+='<line class="cx" y1="'+T+'" y2="'+B+'" stroke="var(--ink)" stroke-opacity=".35" visibility="hidden"/><rect class="hit" x="'+L+'" y="'+T+'" width="'+(W-L-R)+'" height="'+(B-T)+'" fill="transparent"/></svg><div class="tip" hidden></div>';
    const box=$("#irpf-chart"); box.innerHTML=o;
    const svg=box.querySelector("svg"), tip=box.querySelector(".tip"), cx=svg.querySelector(".cx");
    function mv(ev){ const r=svg.getBoundingClientRect(), xv=(ev.clientX-r.left)/r.width*W; const b=Math.min(X1,Math.max(X0,Math.round(((xv-L)/(W-L-R)*(X1-X0)+X0)/500)*500));
      const p=pts[Math.round((b-X0)/500)]; if(!p) return; const px=X(b);
      cx.setAttribute("x1",px); cx.setAttribute("x2",px); cx.setAttribute("visibility","visible");
      tip.innerHTML='<b>'+eur(b)+' brutos</b><br>'+ESC.map(e=>'<i style="background:var('+e.c+')"></i>'+(e.k==='fa'?'F. Amplio':e.n.replace(" (IRPF 2026)",""))+' '+pct(p[1][e.k].tipo)+' · '+eur(p[1][e.k].irpf)).join("<br>");
      tip.hidden=false; const bw=box.clientWidth, x=px/W*r.width; const tw=tip.offsetWidth/2+4; tip.style.left=Math.min(Math.max(x,tw),bw-tw)+"px"; tip.style.top=(T/H*r.height+6)+"px"; }
    const hit=svg.querySelector(".hit"); hit.addEventListener("pointermove",mv); hit.addEventListener("pointerdown",mv); hit.addEventListener("pointerleave",()=>{ tip.hidden=true; cx.setAttribute("visibility","hidden"); });
    $("#irpf-legend").innerHTML=ESC.map(e=>'<span><i style="background:var('+e.c+')'+(e.k==="actual"?';background:repeating-linear-gradient(90deg,var('+e.c+') 0 6px,transparent 6px 10px)':'')+'"></i>'+e.n+'</span>').join("");
    const filas=[15000,20000,25000,30000,40000,50000,60000,80000,100000,150000,300000,500000];
    $("#irpf-tabla").innerHTML='<table><thead><tr><th>Salario bruto</th>'+ESC.map(e=>'<th>'+e.n.replace(" (IRPF 2026)","")+'</th>').join("")+'</tr></thead><tbody>'+filas.map(b=>{ const r=IRPF.calcular(b,opts()).res; return '<tr><td>'+eur(b)+'</td>'+ESC.map(e=>'<td>'+eur(r[e.k].irpf)+'<br><span style="font:400 12px var(--mono);color:var(--muted)">'+pct(r[e.k].tipo)+'</span></td>').join("")+'</tr>'; }).join("")+'</tbody></table>';
  }
  $("#irpf-esc").innerHTML=ESC.map(e=>'<article style="--c:var('+e.c+')"><h3>'+e.n+'</h3><p>'+e.t+'</p><div class="src">'+e.f.map(([n,u])=>'<a href="'+u+'" target="_blank" rel="noopener">'+n+'</a>').join("")+'</div></article>').join("");

  let raf=0; function todo(){ cancelAnimationFrame(raf); raf=requestAnimationFrame(()=>{ tarjetas(); grafica(); }); }
  const bi=$("#irpf-bruto"), br=$("#irpf-brutoR");
  bi.addEventListener("input",()=>{ const v=Math.max(0,Math.min(2e6,+bi.value||0)); st.bruto=v; br.value=Math.min(150000,Math.max(12000,v)); todo(); });
  br.addEventListener("input",()=>{ st.bruto=+br.value; bi.value=br.value; todo(); });
  document.querySelectorAll("#irpf-hijos button").forEach(b=>b.addEventListener("click",()=>{ st.hijos=+b.dataset.v; document.querySelectorAll("#irpf-hijos button").forEach(x=>x.setAttribute("aria-pressed",String(x===b))); todo(); }));
  $("#irpf-joven").addEventListener("change",e=>{ st.joven=+e.target.value; todo(); });
  $("#irpf-defl").addEventListener("input",e=>{ st.deflacta=+e.target.value/100; $("#irpf-deflv").textContent=e.target.value+" %"; todo(); });
  window.__irpfTodo=todo;
  if(!window.__irpfOyentes){ window.__irpfOyentes=1; let rw=0;
    const otra=()=>{ const c=document.getElementById("irpf-chart"); if(c&&window.__irpfTodo) window.__irpfTodo(); };
    matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change",otra);
    addEventListener("resize",()=>{ const c=document.getElementById("irpf-chart"); if(c&&c.clientWidth!==rw){ rw=c.clientWidth; otra(); } }); }
  todo();
}
