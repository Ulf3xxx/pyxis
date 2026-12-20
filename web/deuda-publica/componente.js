const DEUDA_DATOS={"actualizado":"2026-12-20","deuda":{"valor":1749790,"unidad":"millones de euros","fecha":"2026-10-31","pib_pct":98.9,"publicado":"2026-12-18","nota":"avance mensual, puede revisarse","fuente":["Banco de España, «La deuda de las Administraciones Públicas se situó en octubre de 2026 en el 98,9 % del PIB»","https://www.bde.es/wbe/es/noticias-eventos/actualidad-banco-espana/notas-banco-espana/deuda-aapp-octubre26.html"]},"hace_un_ano":{"valor":1693244,"fecha":"2025-10-31"},"serie":[["2021-12-31",1429404],["2022-12-31",1504105],["2023-12-31",1575377],["2024-12-31",1620578],["2025-05-31",1663362],["2025-06-30",1690911],["2025-07-31",1680337],["2025-08-31",1699473],["2025-09-30",1709354],["2025-10-31",1693244],["2025-11-30",1698294],["2025-12-31",1698355],["2026-01-31",1706835],["2026-02-28",1723373],["2026-03-31",1739641],["2026-04-30",1736007],["2026-05-31",1729545],["2026-06-30",1762936],["2026-07-31",1743991],["2026-08-31",1749623],["2026-09-30",1767198],["2026-10-31",1749790]],"serie_fuente":["Banco de España, Boletín Estadístico, cuadro 11.1 (deuda PDE de las AAPP)","https://www.bde.es/webbe/es/estadisticas/compartido/datos/pdf/a11b.pdf"],"poblacion":{"valor":49935642,"fecha":"2026-10-01","fuente":["INE, Estadística Continua de Población a 1 de octubre de 2026 (provisional)","https://www.ine.es/dyngs/Prensa/ECP3T26.htm"]},"ocupados":{"valor":22852600,"periodo":"tercer trimestre de 2026","fuente":["INE, Encuesta de Población Activa, tercer trimestre de 2026","https://ine.es/dyngs/Prensa/EPA3T26.htm"]},"salario":{"valor":29540.26,"ano":2024,"fuente":["INE, Encuesta Anual de Estructura Salarial 2024","https://ine.es/dyngs/Prensa/es/EAES2024.htm"]},"intereses":{"valor":40314,"ano":2025,"pib_pct":2.39,"deficit":40330,"poblacion":49596499,"fuente":["IGAE, cuentas de las Administraciones Públicas, cuarto trimestre de 2025","https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/Documents/Cap_Trim/IT_4T_2025.pdf"]},"proxima":{"fecha":"2027-01-19","que":"avance de noviembre de 2026"}};
// Contador de la deuda pública. Lo usan la página suelta y la vista integrada en Pyxis.
// montarDeuda(raiz, datos): raiz es el <div class="pyx-deuda">; datos, el contenido de datos.json.
function montarDeuda(raiz, D){
  const q=k=>raiz.querySelector('[data-d="'+k+'"]');
  const MES=["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
  const MESC=["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"];
  const fl=(s)=>{ const [a,m,d]=s.split("-").map(Number); return d+" de "+MES[m-1]+" de "+a; };
  const n0=v=>Math.round(v).toLocaleString("es-ES",{useGrouping:"always"});
  const nd=(v,d)=>v.toLocaleString("es-ES",{minimumFractionDigits:d,maximumFractionDigits:d,useGrouping:"always"});
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const lk=f=>'<a href="'+esc(f[1])+'" target="_blank" rel="noopener">'+esc(f[0])+'</a>';
  const fin=s=>{ const [a,m,d]=s.split("-").map(Number); return Date.UTC(a,m-1,d,23,0,0); }; // final del día, hora de Madrid en invierno

  const dz=D.deuda, V=dz.valor*1e6;                       // euros
  const dias=(fin(dz.fecha)-fin(D.hace_un_ano.fecha))/864e5;
  const porDia=(dz.valor-D.hace_un_ano.valor)*1e6/dias;   // euros al día, media de los últimos 12 meses
  const porSeg=porDia/86400, t0=fin(dz.fecha), abierta=Date.now();
  const hab=V/D.poblacion.valor, ocu=V/D.ocupados.valor;

  q("fecha").textContent=fl(dz.fecha);
  q("oficial").innerHTML=n0(dz.valor)+' <span>millones de €</span>';
  q("oficialsub").innerHTML=nd(dz.valor/1e6,2)+' billones de euros · '+nd(dz.pib_pct,1)+' % del PIB · Banco de España, '+esc(dz.nota)+', publicado el '+fl(dz.publicado)+'. Próximo dato: '+esc(D.proxima.que)+', el '+fl(D.proxima.fecha)+'.';
  q("estimsub").textContent="Último dato oficial más "+n0(porDia/1e6)+" millones de euros por cada día transcurrido desde el "+fl(dz.fecha)+", que es el aumento medio de los últimos doce meses.";

  const cont=q("cont"), desde=q("desde");
  const lento=matchMedia("(prefers-reduced-motion: reduce)").matches;
  let ult=0;
  function tick(t){
    if(!raiz.isConnected) return;
    if(!ult||t-ult>(lento?1000:100)){ ult=t;
      const ahora=Date.now(), e=V+porSeg*Math.max(0,(ahora-t0)/1000);
      cont.textContent=n0(e)+" €";
      desde.textContent="Desde que abriste esta página: +"+n0(porSeg*(ahora-abierta)/1000)+" € (estimación).";
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  if(Date.now()>fin(D.proxima.fecha)+3*864e5){
    q("estimsub").textContent+=" Puede haber un dato oficial más reciente que el de esta página.";
  }

  q("hab").textContent=n0(hab)+" €";
  q("habsub").innerHTML="Entre "+n0(D.poblacion.valor)+" habitantes (INE, "+fl(D.poblacion.fecha)+").";
  q("ocu").textContent=n0(ocu)+" €";
  q("ocusub").innerHTML="Entre "+n0(D.ocupados.valor)+" personas ocupadas (EPA, "+esc(D.ocupados.periodo)+").";
  const sel=q("hogarsel"), hog=q("hogar");
  const pinta=()=>{ hog.textContent=n0(hab*(+sel.value||1))+" €"; };
  sel.addEventListener("change",pinta); pinta();

  const R=[["Al año",porDia*365],["Al mes",porDia*365/12],["Al día",porDia],["A la hora",porDia/24],["Al minuto",porDia/1440],["Al segundo",porSeg]];
  q("ritmo").innerHTML=R.map(([k,v])=>'<div><span>'+k+'</span><b>'+(v>=1e6?nd(v/1e6,v>=1e8?0:1)+' millones €':n0(v)+' €')+'</b></div>').join("");
  q("ritmonota").textContent="Cálculo propio: diferencia entre la deuda de "+MES[+dz.fecha.slice(5,7)-1]+" de "+dz.fecha.slice(0,4)+" y la del mismo mes del año anterior ("+n0(D.hace_un_ano.valor)+" millones), un "+nd((dz.valor/D.hace_un_ano.valor-1)*100,1)+" % más, repartida por igual a lo largo del año. Por habitante son unos "+n0(porDia*365/D.poblacion.valor)+" € más cada año. En el mismo periodo la deuda bajó en porcentaje del PIB, porque la economía creció más deprisa que la deuda.";

  const I=D.intereses, S=D.salario;
  const E=[
    ["La deuda por habitante equivale a <b>"+nd(hab/S.valor,1)+" años</b> del salario medio bruto ("+n0(S.valor)+" € en "+S.ano+"), y la deuda por persona ocupada, a <b>"+nd(ocu/S.valor,1)+" años</b>.",[S.fuente]],
    ["En intereses de la deuda, las administraciones pagaron <b>"+n0(I.valor)+" millones de euros</b> en "+I.ano+" ("+nd(I.pib_pct,2)+" % del PIB): unos <b>"+n0(I.valor*1e6/I.poblacion)+" € por habitante</b>, o "+n0(I.valor/365)+" millones al día.",[I.fuente]],
    ["Ese gasto en intereses fue casi igual que todo el déficit de "+I.ano+" ("+n0(I.deficit)+" millones): sin contar los intereses, ingresos y gastos públicos quedaron prácticamente equilibrados.",[I.fuente]],
    ["El aumento de un solo día ("+n0(porDia/1e6)+" millones de euros) equivale al salario medio bruto de un año de <b>"+n0(porDia/S.valor)+" trabajadores</b>.",[S.fuente]],
  ];
  q("equiv").innerHTML=E.map(([t,f])=>'<li>'+t+' <span class="src">'+f.map(lk).join(" · ")+'</span></li>').join("");

  const F=[dz.fuente,D.serie_fuente,D.poblacion.fuente,D.ocupados.fuente,S.fuente,I.fuente];
  q("fuentes").innerHTML=F.map(f=>'<li>'+lk(f)+'</li>').join("");
  q("act").textContent="Datos revisados el "+fl(D.actualizado)+". La estimación es un cálculo propio de Pyxis y no sustituye al dato oficial.";

  // Gráfica
  const P=D.serie.map(([f,v])=>[fin(f),v/1000,f]);       // miles de millones
  const box=q("chart");
  function grafica(){
    const W=Math.max(300,Math.round(box.clientWidth||700)), m=W<560, H=m?260:320, L=m?44:52, Rm=m?14:20, T=18, B=H-34;
    const x0=P[0][0], x1=P[P.length-1][0];
    let lo=Math.floor(Math.min(...P.map(p=>p[1]))/100)*100, hi=Math.ceil(Math.max(...P.map(p=>p[1]))/100)*100;
    const X=t=>L+(t-x0)/(x1-x0)*(W-L-Rm), Y=v=>B-(v-lo)/(hi-lo)*(B-T);
    let o='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Deuda pública en miles de millones de euros, de '+n0(P[0][1])+' a finales de 2021 a '+n0(P[P.length-1][1])+' en '+MES[+P[P.length-1][2].slice(5,7)-1]+' de '+P[P.length-1][2].slice(0,4)+'. Los datos están en la tabla." font-family="IBM Plex Mono, ui-monospace, monospace">';
    for(let v=lo;v<=hi;v+=100){ const y=Y(v).toFixed(1); o+='<line x1="'+L+'" x2="'+(W-Rm)+'" y1="'+y+'" y2="'+y+'" stroke="var(--grid)"/><text x="'+(L-8)+'" y="'+(+y+4)+'" font-size="12" fill="var(--muted)" text-anchor="end">'+n0(v)+'</text>'; }
    for(let a=2022;a<=2026;a++){ const x=X(Date.UTC(a,0,1)).toFixed(1); o+='<line x1="'+x+'" x2="'+x+'" y1="'+B+'" y2="'+(B+5)+'" stroke="var(--muted)"/><text x="'+x+'" y="'+(B+20)+'" font-size="12" fill="var(--muted)" text-anchor="middle">'+a+'</text>'; }
    o+='<line x1="'+L+'" x2="'+(W-Rm)+'" y1="'+B+'" y2="'+B+'" stroke="var(--muted)"/>';
    o+='<path d="'+P.map((p,i)=>(i?"L":"M")+X(p[0]).toFixed(1)+","+Y(p[1]).toFixed(1)).join(" ")+'" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round"/>';
    P.forEach((p,i)=>{ o+='<circle cx="'+X(p[0]).toFixed(1)+'" cy="'+Y(p[1]).toFixed(1)+'" r="'+(i===P.length-1?4.5:2.5)+'" fill="var(--accent)" stroke="var(--paper)" stroke-width="'+(i===P.length-1?2:1)+'"/>'; });
    const u=P[P.length-1]; o+='<text x="'+(X(u[0])-8).toFixed(1)+'" y="'+(Y(u[1])-10).toFixed(1)+'" font-size="12.5" fill="var(--ink)" text-anchor="end">'+n0(u[1])+' mm €</text>';
    o+='<line class="cx" y1="'+T+'" y2="'+B+'" stroke="var(--ink)" stroke-opacity=".35" visibility="hidden"/><rect class="hit" x="'+L+'" y="'+T+'" width="'+(W-L-Rm)+'" height="'+(B-T)+'" fill="transparent"/></svg><div class="tip" hidden></div>';
    box.innerHTML=o;
    const svg=box.querySelector("svg"), tip=box.querySelector(".tip"), cx=svg.querySelector(".cx");
    function mv(ev){ const r=svg.getBoundingClientRect(), xv=(ev.clientX-r.left)/r.width*W;
      let b=P[0], bd=1e18; P.forEach(p=>{ const d=Math.abs(X(p[0])-xv); if(d<bd){bd=d;b=p;} });
      const px=X(b[0]); cx.setAttribute("x1",px); cx.setAttribute("x2",px); cx.setAttribute("visibility","visible");
      const [a,mm]=b[2].split("-").map(Number);
      tip.innerHTML='<b>'+(mm===12&&a<2025?"Cierre de "+a:MESC[mm-1]+" "+a)+'</b><br>'+n0(b[1]*1000)+' millones €';
      tip.hidden=false; const tw=tip.offsetWidth/2+4, x=px/W*r.width; tip.style.left=Math.min(Math.max(x,tw),box.clientWidth-tw)+"px"; tip.style.top=(Y(b[1])/H*r.height-12)+"px"; }
    const hit=svg.querySelector(".hit"); hit.addEventListener("pointermove",mv); hit.addEventListener("pointerdown",mv);
    hit.addEventListener("pointerleave",()=>{ tip.hidden=true; cx.setAttribute("visibility","hidden"); });
  }
  q("tabla").innerHTML='<table><thead><tr><th>Fecha</th><th>Millones de €</th><th>Cambio desde el dato anterior</th></tr></thead><tbody>'+D.serie.map(([f,v],i)=>{ const [a,mm]=f.split("-").map(Number); const pr=i?D.serie[i-1][1]:null; return '<tr><td>'+(mm===12&&a<2025?"Cierre de "+a:MES[mm-1]+" de "+a)+'</td><td>'+n0(v)+'</td><td>'+(pr==null?"":(v>=pr?"+":"−")+n0(Math.abs(v-pr)))+'</td></tr>'; }).reverse().join("")+'</tbody></table>';
  grafica();
  let rw=box.clientWidth;
  const ro=new ResizeObserver(()=>{ if(!raiz.isConnected){ ro.disconnect(); return; } if(box.clientWidth!==rw){ rw=box.clientWidth; grafica(); } });
  ro.observe(box);
}
if (typeof module !== "undefined") module.exports = montarDeuda;
