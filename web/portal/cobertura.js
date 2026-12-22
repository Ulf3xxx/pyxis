  // ── Pyxis: Cobertura de los medios. Qué medios del panel cuentan cada historia y cómo la titulan
  // (archivos cobertura/*.json, que genera pyxis/cobertura.py). Rasgos comprobables, nunca notas.
  let COB_IDX=null, COB_DIA="", COB_CIEGOS=false; const COB={};
  const COB_GRUPO={izq:"Izquierda",centro:"Centro",dcha:"Derecha"};
  function cobCargar(){
    if(COB_IDX!==null) return;
    COB_IDX={dias:[]};
    fetch("cobertura/indice.json",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(j=>{ if(j){ COB_IDX=j; if(shownId==="cobertura"||String(shownId).startsWith("cob-")){ shownId=null; route(); } } }).catch(()=>{});
  }
  function cobDia(f,cb){
    if(COB[f]) return cb(COB[f]);
    fetch("cobertura/"+encodeURIComponent(f)+".json",{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject(r.status)).then(j=>{ COB[f]=j; cb(j); }).catch(()=>{ COB[f]={historias:[]}; cb(null); });
  }
  function cobFecha(s){ const d=parseDate(s); return DIAS[d.getDay()]+' '+d.getDate()+' '+MES3[d.getMonth()]; }
  function cobCiego(pc){ return pc==="izq"?'<span class="blind L">Sobre todo izquierda</span>':pc==="dcha"?'<span class="blind R">Sobre todo derecha</span>':''; }
  function vistaCobertura(){
    cobCargar();
    let h=cabecera(["herramientas","Herramientas"],"Pyxis · Herramientas","Cobertura de los medios","Qué medios del panel cuentan cada historia y cómo la titulan, uno al lado de otro. Muestra rasgos que cualquiera puede comprobar en el propio titular; no puntúa a los medios.");
    const D=(COB_IDX&&COB_IDX.dias)||[];
    if(!D.length){ $("#edicion").innerHTML=h+'<p class="thin">'+(COB_IDX&&COB_IDX.generado?'Aún no hay historias.':'Cargando…')+'</p>'; return; }
    if(!COB_DIA||!D.some(d=>d.fecha===COB_DIA)) COB_DIA=D[0].fecha;
    h+='<div class="hilfil" role="group" aria-label="Día">'+D.map(d=>'<button type="button" data-cdia="'+esc(d.fecha)+'" aria-pressed="'+(d.fecha===COB_DIA)+'">'+esc(cobFecha(d.fecha))+'</button>').join("")
      +'<label class="hiltodos"><input type="checkbox" data-cciegos'+(COB_CIEGOS?' checked':'')+'> Solo puntos ciegos</label></div>';
    h+='<div id="cob-lista"><p class="thin">Cargando el día…</p></div>';
    h+=cobMetodo();
    const box=$("#edicion"); box.innerHTML=h;
    box.querySelectorAll("[data-cdia]").forEach(b=>b.addEventListener("click",()=>{ COB_DIA=b.dataset.cdia; vistaCobertura(); }));
    const c=box.querySelector("[data-cciegos]"); if(c) c.addEventListener("change",()=>{ COB_CIEGOS=c.checked; vistaCobertura(); });
    cobDia(COB_DIA,J=>{ const L=$("#cob-lista"); if(!L) return;
      if(!J){ L.innerHTML='<p class="thin">No se ha podido cargar este día.</p>'; return; }
      const hs=J.historias.filter(x=>!COB_CIEGOS||x.punto_ciego);
      L.innerHTML='<p class="thin">'+hs.length+(hs.length===1?' historia':' historias')+' contadas por al menos '+(COB_IDX.minimo_medios||5)+' medios de dos grupos · '+J.medios_activos+' medios del panel publicaron ese día.</p>'
        +(hs.length?'<div class="cobl">'+hs.map(x=>'<a class="cobi" href="#cob-'+esc(x.id)+'"><b>'+esc(x.titular)+'</b>'+specHTML(x.espectro,true)
          +'<span class="cobtags">'+cobCiego(x.punto_ciego)+(x.rasgos.emotivo?'<span class="cobr">'+x.rasgos.emotivo+' con lenguaje emotivo</span>':'')+(x.rasgos.enganche?'<span class="cobr">'+x.rasgos.enganche+' con enganche</span>':'')+'</span></a>').join("")+'</div>'
          :'<p class="thin">No hay historias con este filtro.</p>'); });
  }
  function cobMetodo(){
    const V=(COB_IDX&&COB_IDX.validacion)||{};
    const pc=x=>x!=null?Math.round(x*100)+' %':'—';
    return '<footer class="efoot"><h2>Cómo se hace</h2>'
      +'<p>Cada día se agrupan por historia los titulares de los medios del panel. Entra una historia si la cuentan al menos '+((COB_IDX&&COB_IDX.minimo_medios)||5)+' medios de al menos dos grupos. La barra mide qué parte de los medios de cada grupo la publica (quién la cuenta, no cómo). De cada medio se muestra el primer titular que publicó sobre ella.</p>'
      +'<p><b>Rasgos que se señalan.</b> Lenguaje emotivo con la voz del propio medio (lo entrecomillado no cuenta) y enganche: fórmulas para atraer clics (exclamaciones, mayúsculas, «esto es lo que…») o una cita llamativa al principio o al final del titular. Cada marca dice qué palabra o patrón la activa.</p>'
      +(V.muestra?'<p><b>Validación a mano</b> ('+V.muestra+' titulares a ciegas, '+esc(detFecha(V.fecha))+'): cuando el programa marca lenguaje emotivo acierta el '+pc((V.emotivo||{}).precision)+' de las veces, pero solo encuentra el '+pc((V.emotivo||{}).exhaustividad)+' de los que señala una persona; en enganche, '+pc((V.enganche||{}).precision)+' y '+pc((V.enganche||{}).exhaustividad)+'. Es decir: lo que marca es fiable, pero se le escapa bastante. '+esc(V.nota||"")+'</p>':'')
      +'<p>La atribución (si el titular dice quién afirma lo que cuenta) y las etiquetas ideológicas no se muestran todavía: no superaron la validación. «No aparece» significa que el titular de ese medio sobre la historia no está entre los recogidos, no que el medio la haya callado: puede tenerla con otro enfoque o fuera de su portada.</p></footer>';
  }
  function vistaCobHistoria(id){
    cobCargar();
    const box=$("#edicion"), f=id.slice(0,10);
    if(!COB[f]){ box.innerHTML='<a class="back" href="#cobertura">← Cobertura de los medios</a><div class="state"><h2>Cargando…</h2></div>';
      cobDia(f,()=>{ if(shownId==="cob-"+id){ shownId=null; route(); } }); return; }
    (J=>{
      const H=J&&J.historias.find(x=>x.id===id);
      if(!H){ box.innerHTML='<a class="back" href="#cobertura">← Cobertura de los medios</a><div class="state"><h2>No se encuentra esta historia</h2><p>Solo se guardan los últimos siete días.</p></div>'; return; }
      document.title=H.titular+" · Cobertura · Pyxis";
      let h='<a class="back" href="#cobertura">← Cobertura de los medios</a><header class="mast cobmast"><div class="kicker">Pyxis · Cobertura de los medios · '+esc(cobFecha(f))+'</div><h1>'+esc(H.titular)+'</h1>'
        +'<div class="ev-meta">Titular de uno de los medios, elegido por ser el más representativo de la historia · '+H.espectro.medios+' medios</div></header>';
      h+='<div class="cobesp">'+specHTML(H.espectro,true)+'<p class="thin">Medios de cada grupo que la cuentan: izquierda '+esc(H.espectro.por_grupo.izq)+', centro '+esc(H.espectro.por_grupo.centro)+', derecha '+esc(H.espectro.por_grupo.dcha)+'.</p>'+cobCiego(H.punto_ciego)+'</div>';
      h+='<div class="cobcols">'+["izq","centro","dcha"].map(g=>{ const T=H.titulares.filter(t=>t.grupo===g), A=arr(H.ausentes&&H.ausentes[g]);
        return '<section class="cobcol"><h2 class="cobg '+g+'">'+COB_GRUPO[g]+' <span>'+T.length+'</span></h2>'
          +(T.length?'<ul>'+T.map(t=>'<li><span class="cobm">'+esc(t.medio)+(t.hora?' · '+esc(t.hora):'')+'</span><a href="'+esc(safeUrl(t.url,false))+'" target="_blank" rel="noopener">'+esc(t.titulo)+'</a>'
            +((t.emotivo.length||t.enganche.length||t.cita_gancho)?'<span class="cobtags">'+(t.emotivo.length?'<span class="cobr" title="Lenguaje emotivo con la voz del medio">Emotivo: '+esc(t.emotivo.join(", "))+'</span>':'')
              +(t.enganche.length?'<span class="cobr" title="Fórmula para atraer clics">Enganche: '+esc(t.enganche.join(", "))+'</span>':'')+(t.cita_gancho?'<span class="cobr" title="El titular empieza o termina con una cita llamativa">Cita gancho</span>':'')+'</span>':'')+'</li>').join("")+'</ul>'
            :'<p class="thin">Ningún titular de este grupo.</p>')
          +(A.length?'<p class="cobaus"><b>No aparece en:</b> '+A.map(esc).join(", ")+'</p>':'')+'</section>'; }).join("")+'</div>';
      h+=cobMetodo();
      box.innerHTML=h; })(COB[f]);
  }
