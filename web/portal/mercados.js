  // ── Pyxis: Salud de los mercados (vista #mercados). Lee MERC (base de datos mercados/actual) y las ediciones. ──
  const MK_GRUPOS=[
    ["España y Europa",["ibex35","eurostoxx50","bono_es_10a","prima","euribor_12m","tipo_bce","eurodolar","hy_euro"]],
    ["Mundo",["sp500","nasdaq","dowjones","vix","bono_eeuu_10a","tipos_fed","brent"]]];
  const MK_ABRE=new Set();
  function mkPuntos(s){ return String(s&&s.puntos||"").split(";").map(x=>{ const [f,v]=x.split(":"); return f&&v!==undefined&&v!==""?[f,+v]:null; }).filter(p=>p&&isFinite(p[1])); }
  function mkFecha(f){ return +f.slice(6,8)+" "+["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"][+f.slice(4,6)-1]+" "+f.slice(0,4); }
  function mkNum(v,u){ const d=/dólares por euro/i.test(u)?4:/0 a 1/i.test(u)?3:/básicos/i.test(u)?0:/%|puntos porc/i.test(u)?2:/barril|acción/i.test(u)?2:Math.abs(v)>=1000?0:1; return v.toLocaleString("es-ES",{minimumFractionDigits:d,maximumFractionDigits:d}); }
  function mkHace(P,dias){ if(!P.length) return null; const f=P[P.length-1][0], t=Date.UTC(+f.slice(0,4),+f.slice(4,6)-1,+f.slice(6,8))-dias*864e5; let r=null; for(const p of P){ const tp=Date.UTC(+p[0].slice(0,4),+p[0].slice(4,6)-1,+p[0].slice(6,8)); if(tp<=t) r=p; } return r; }
  function mkVar(P,dias,tasa,pb){ const a=mkHace(P,dias), u=P[P.length-1]; if(!a||!u) return ""; const d=tasa?u[1]-a[1]:(u[1]/a[1]-1)*100; const dec=pb?0:tasa?(Math.abs(d)<.1?3:2):1; const s=(d>0?"+":d<0?"−":"")+Math.abs(d).toLocaleString("es-ES",{minimumFractionDigits:dec,maximumFractionDigits:dec}); return pb?s+" pb":tasa?s+" p.":s+" %"; }
  function mkPrima(){
    const es=mkPuntos(MERC&&MERC.series&&MERC.series.bono_es_10a), de=new Map(mkPuntos(MERC&&MERC.series&&MERC.series.bono_de_10a).map(p=>[p[0].slice(0,6),p[1]]));
    const P=es.map(([f,v])=>de.has(f.slice(0,6))?[f,Math.round((v-de.get(f.slice(0,6)))*100)]:null).filter(Boolean);
    return P.length?{titulo:"Prima de riesgo de España",unidad:"Puntos básicos",frecuencia:"Medias mensuales",fuente:"Cálculo propio con datos del BCE",P,
      metodo:"Diferencia entre la rentabilidad del bono español a 10 años y la del alemán, en puntos básicos (100 puntos básicos = 1 punto porcentual). Cálculo propio con las medias mensuales del BCE.",
      lectura:"Mide cuánto más pagan los inversores por prestar a España que a Alemania. Si sube, financiarse le cuesta más al Estado y, con el tiempo, a empresas y familias."}:null;
  }
  function mkSpark(P,w,h){ if(P.length<2) return ""; const vs=P.map(p=>p[1]), lo=Math.min(...vs), hi=Math.max(...vs), r=hi-lo||1;
    return '<svg class="mkspk" viewBox="0 0 '+w+' '+h+'" aria-hidden="true" preserveAspectRatio="none"><path d="'+P.map((p,i)=>(i?"L":"M")+(i/(P.length-1)*w).toFixed(1)+","+(h-2-(p[1]-lo)/r*(h-4)).toFixed(1)).join(" ")+'" fill="none" stroke="var(--accent)" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>'; }
  function mkRango(P){ const vs=P.map(p=>p[1]), lo=Math.min(...vs), hi=Math.max(...vs), u=vs[vs.length-1], pos=hi>lo?(u-lo)/(hi-lo):.5;
    const pct=vs.filter(v=>v<=u).length/vs.length;
    return {lo,hi,pos,pct}; }
  function mkCard(id){
    const s=id==="prima"?mkPrima():(MERC&&MERC.series&&MERC.series[id]); if(!s) return "";
    const P=s.P||mkPuntos(s); if(!P.length) return "";
    const u=P[P.length-1], tasa=/%|puntos porc|básicos|0 a 1/i.test(s.unidad||""), R=mkRango(P);
    const ab=MK_ABRE.has(id);
    return '<article class="mkc'+(ab?' abierta':'')+'"><button type="button" class="mkh" data-mk="'+id+'" aria-expanded="'+ab+'"><span class="mkt">'+esc(s.titulo)+'</span>'
      +'<span class="mkv">'+mkNum(u[1],s.unidad||"")+'<small> '+esc(String(s.unidad||"").replace(/^Rentabilidad, /,""))+'</small></span>'
      +'<span class="mkf">'+mkFecha(u[0])+' · '+esc(s.frecuencia||"")+'</span>'
      +'<span class="mkd"><span>1 mes <b>'+mkVar(P,30,tasa,id==="prima")+'</b></span><span>1 año <b>'+mkVar(P,365,tasa,id==="prima")+'</b></span></span>'
      +mkSpark(P,200,34)
      +'<span class="mkr" title="Posición del último dato entre el mínimo y el máximo de los dos últimos años"><i style="left:'+(R.pos*100).toFixed(1)+'%"></i></span><span class="mkrl"><span>mín. '+mkNum(R.lo,s.unidad||"")+'</span><span>máx. '+mkNum(R.hi,s.unidad||"")+'</span></span></button>'
      +(ab?'<div class="mkx">'+(id==="prima"?'':chartHTML(id))+'<p class="mkm"><b>Qué es.</b> '+esc(s.metodo||s.pie||"")+'</p>'+(s.lectura?'<p class="mkm"><b>Cómo leerlo.</b> '+esc(s.lectura)+'</p>':'')+'<p class="thin">Fuente: '+esc(s.fuente||"")+'.</p></div>':'')
      +'</article>';
  }
  function mkTermo(id,nombre){
    const s=MERC&&MERC.series&&MERC.series[id]; const P=s?mkPuntos(s):[];
    if(!P.length) return '<div class="mkterm vacio"><h3>'+esc(nombre)+'</h3><p class="thin">El dato llegará con la próxima actualización de los mercados.</p></div>';
    const u=P[P.length-1], R=mkRango(P), nivel=R.pct<1/3?"bajo":R.pct<2/3?"intermedio":"alto";
    return '<div class="mkterm"><h3>'+esc(nombre)+'</h3><div class="mkg"><span class="mkgv">'+mkNum(u[1],"0 a 1")+'</span><span class="mkgl">'+mkFecha(u[0])+'</span></div>'
      +'<div class="mkbar"><i style="left:'+(Math.min(1,u[1])*100).toFixed(1)+'%"></i></div><div class="mkrl"><span>0 · calma</span><span>1 · crisis</span></div>'
      +'<p>Nivel <b>'+nivel+'</b> respecto a los dos últimos años (más alto que el '+Math.round(R.pct*100)+' % de los días). En un mes: '+mkVar(P,30,true).replace(/ p\.$/," puntos")+'.</p>'+mkSpark(P,300,40)+'</div>';
  }
  function mkNoticias(){
    const lim=Date.now()-10*864e5, out=[];
    rows.filter(r=>r.contenido).sort((a,b)=>a.fecha!==b.fecha?(a.fecha<b.fecha?1:-1):(ORDER[a.edicion]??9)-(ORDER[b.edicion]??9)).forEach(r=>{
      const d=parseDate(r.fecha); if(+d<lim) return;
      arr(r.contenido.secciones).filter(s=>s.id==="mercados"||s.id==="economia").forEach(s=>arr(s.noticias).forEach(n=>{ if(out.length<12&&!out.some(o=>o.t===n.titular)) out.push({t:n.titular,id:r.id,f:d,s:s.id}); }));
    });
    if(!out.length) return '<p class="thin">Todavía no hay noticias de mercados en las ediciones de los últimos diez días.</p>';
    return '<ul class="mknews">'+out.map(o=>'<li><span class="cf">'+o.f.getDate()+' '+MESES[o.f.getMonth()].slice(0,3)+'</span><a href="#'+esc(o.id)+'">'+esc(o.t)+'</a> <span class="tag">'+(o.s==="mercados"?"Mercados":"Economía")+'</span></li>').join("")+'</ul>';
  }
  function vistaMercados(){
    const box=$("#edicion");
    let h=cabecera(["herramientas","Herramientas"],"Pyxis · Herramientas · Mercados","Salud de los mercados","Cómo están las bolsas, los tipos de interés y la deuda en España, Europa y el mundo frente a los dos últimos años, qué mide cada indicador y qué cuentan las noticias.");
    h+='<p class="mkaviso"><b>Información, no consejo.</b> Pyxis no es un asesor financiero y no recomienda comprar, vender ni mantener ningún activo. Antes de invertir, consulta las guías de la <a href="https://www.cnmv.es/portal/inversor/Multimedia" target="_blank" rel="noopener">CNMV</a> y de <a href="https://www.finanzasparatodos.es/" target="_blank" rel="noopener">Finanzas para Todos</a> (Banco de España y CNMV). Las rentabilidades pasadas no garantizan las futuras.</p>';
    if(!MERC||!MERC.series){ box.innerHTML=h+'<div class="state"><h2>Cargando los datos de mercado…</h2></div>'; return; }
    h+='<h2 class="mkh2">Termómetro de estrés financiero</h2><div class="mkterms">'+mkTermo("ciss_es","España")+mkTermo("ciss_ez","Zona euro")+'</div>'
      +'<details class="gexp"><summary>Cómo se calcula y cómo leerlo</summary><p><b>Qué es.</b> El indicador compuesto de estrés sistémico (CISS) del Banco Central Europeo junta, cada día, quince medidas de tensión de los bancos, el mercado monetario, la bolsa, la deuda y las divisas, y da más peso a los momentos en que varios mercados se tensan a la vez. Va de 0 (calma) a 1 (crisis).</p><p><b>Cómo leerlo.</b> «Bajo», «intermedio» y «alto» comparan el dato con los dos últimos años (cálculo propio), no con umbrales oficiales. La CNMV publica su propio indicador para los mercados españoles, con umbrales en 0,27 (paso de estrés bajo a intermedio) y 0,49 (a elevado); en su nota de julio de 2026 lo situaba en nivel bajo: <a href="https://internet.cnmv.es/DocPortal/Publicaciones/NotaEstabilidad/Nota_de_estabilidad_jul_2026_ES.pdf" target="_blank" rel="noopener">nota de estabilidad financiera</a>.</p><p><b>Aviso.</b> Describe el momento; no anticipa caídas ni subidas.</p></details>';
    MK_GRUPOS.forEach(([g,ids])=>{ h+='<h2 class="mkh2">'+esc(g)+'</h2><div class="mkgrid">'+ids.map(mkCard).join("")+'</div>'; });
    h+='<p class="thin">Toca una ficha para ver su gráfica y cómo se lee. La barra muestra dónde está el último dato entre el mínimo y el máximo de los dos últimos años. Datos del BCE, el Banco de España y la Reserva Federal de San Luis (FRED); actualizados el '+esc(String(MERC.generado||"").slice(0,10).split("-").reverse().join("/"))+'.</p>';
    h+='<h2 class="mkh2">En las noticias</h2>'+mkNoticias();
    h+='<h2 class="mkh2">Para entender antes de decidir</h2><ul class="lst mkedu">'
      +'<li><b>Riesgo y rentabilidad van juntos.</b> Lo que puede subir más también puede bajar más. Antes de cualquier producto, mira su nivel de riesgo (del 1 al 7 en el documento de datos fundamentales) y sus costes.</li>'
      +'<li><b>El horizonte importa.</b> El dinero que vas a necesitar pronto no debería depender de la bolsa: en el corto plazo puede caer mucho.</li>'
      +'<li><b>La inflación también es un riesgo.</b> El dinero parado pierde poder de compra: <a href="#salario">mira cuánto en «Tu salario y la inflación»</a>.</li>'
      +'<li><b>Comprueba quién te vende.</b> Solo pueden prestar servicios de inversión las entidades registradas en la CNMV; consulta su <a href="https://www.cnmv.es" target="_blank" rel="noopener">web</a> (registros de entidades) y sus advertencias sobre «chiringuitos financieros».</li></ul>';
    box.innerHTML=h; activarGraficas(box);
    box.querySelectorAll("[data-mk]").forEach(b=>b.addEventListener("click",()=>{ const k=b.dataset.mk; if(MK_ABRE.has(k)) MK_ABRE.delete(k); else MK_ABRE.add(k); const y=scrollY; shownId=null; route(); scrollTo(0,y); }));
  }
