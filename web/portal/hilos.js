  // ── Pyxis: Hilos. Una misma historia a lo largo de los días (archivos hilos/*.json, que genera
  // pyxis/hilos.py a partir de las ediciones copiadas).
  let HIL_IDX=null; const HIL={};
  function hilCargar(){
    if(HIL_IDX!==null) return;
    HIL_IDX={hilos:[],noticias:{}};
    fetch("hilos/indice.json",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(j=>{ if(!j) return; HIL_IDX=j;
      if(shownId&&(shownId==="hilos"||/^\d{4}-\d{2}-\d{2}/.test(shownId)||shownId.startsWith("exp-"))){ shownId=null; route(); } }).catch(()=>{});
  }
  function hilInfo(id){ return (HIL_IDX&&HIL_IDX.hilos||[]).find(h=>h.id===id); }
  function hiloChip(edId,titular){
    const id=HIL_IDX&&HIL_IDX.noticias&&HIL_IDX.noticias[edId+"|"+titular]; const h=id&&hilInfo(id);
    return h?'<a class="hilochip" href="#hilo-'+esc(h.id)+'">Hilo · '+h.dias+' días · '+h.entradas+' entradas →</a>':'';
  }
  function hilRango(h){ const a=parseDate(h.desde), b=parseDate(h.hasta);
    return a.getMonth()===b.getMonth()?a.getDate()+'–'+b.getDate()+' '+MES3[b.getMonth()]:a.getDate()+' '+MES3[a.getMonth()]+' – '+b.getDate()+' '+MES3[b.getMonth()]; }
  let HIL_SEC="", HIL_TODOS=false;
  function vistaHilos(){
    hilCargar();
    let h=cabecera(["archivo","Pyxis"],"Pyxis · Hilos","Hilos","Cada hilo sigue una misma historia a lo largo de los días: qué se supo primero, qué cambió y cuándo, tal como lo contó la Hemeroteca en cada edición.");
    const todos=(HIL_IDX&&HIL_IDX.hilos)||[];
    if(!todos.length){ $("#edicion").innerHTML=h+'<p class="thin">'+(HIL_IDX&&HIL_IDX.generado?'Aún no hay hilos.':'Cargando hilos…')+'</p>'; return; }
    const secs=[...new Set(todos.map(x=>x.seccion))].sort((a,b)=>Object.keys(SECNAME).indexOf(a)-Object.keys(SECNAME).indexOf(b));
    const lista=todos.filter(x=>(HIL_TODOS||x.activo)&&(!HIL_SEC||x.seccion===HIL_SEC));
    h+='<div class="hilfil" role="group" aria-label="Filtrar hilos"><button type="button" data-hsec="" aria-pressed="'+(!HIL_SEC)+'">Todas</button>'
      +secs.map(s=>'<button type="button" data-hsec="'+esc(s)+'" aria-pressed="'+(HIL_SEC===s)+'">'+esc(SECNAME[s]||s)+'</button>').join("")
      +'<label class="hiltodos"><input type="checkbox" data-htodos'+(HIL_TODOS?' checked':'')+'> Incluir los cerrados</label></div>';
    h+='<p class="thin">'+lista.length+' '+(lista.length===1?'hilo':'hilos')+(HIL_TODOS?'':' activos (con noticias en los dos últimos días)')+'.</p>';
    h+=lista.length?'<div class="hgrid">'+lista.map(x=>'<a class="hcard hilcard'+(x.activo?'':' prox')+'" href="#hilo-'+esc(x.id)+'"><span class="htag">'+(x.activo?'Activo':'Cerrado')+' · '+esc(SECNAME[x.seccion]||x.seccion_nombre||x.seccion)+'</span><h2>'+esc(x.titulo)+'</h2>'
      +(x.primero&&x.primero!==x.titulo?'<p><b>Empezó:</b> '+esc(x.primero)+'</p>':'')
      +'<span class="hilmeta">'+esc(hilRango(x))+' · '+x.dias+' días · '+x.entradas+' entradas'+(x.detective?' · expediente':'')+'</span><span class="hgo">Seguir el hilo →</span></a>').join("")+'</div>'
      :'<p class="thin">No hay hilos con este filtro.</p>';
    h+='<p class="secnote hilnota">'+esc(HIL_IDX.metodo||"")+' Un hilo se forma cuando noticias de al menos dos días distintos se parecen lo bastante en sus palabras; puede unir dos historias vecinas o partir una larga. Los partes diarios de bolsa no forman hilos: están en Salud de los mercados.</p>';
    const box=$("#edicion"); box.innerHTML=h;
    box.querySelectorAll("[data-hsec]").forEach(b=>b.addEventListener("click",()=>{ HIL_SEC=b.dataset.hsec; vistaHilos(); }));
    const t=box.querySelector("[data-htodos]"); if(t) t.addEventListener("change",()=>{ HIL_TODOS=t.checked; vistaHilos(); });
  }
  const HIL_ESTADO={nueva:"Nueva",actualizada:"Actualizada",sin_cambios:""};
  const HIL_ED={manana:"mañana",mediodia:"mediodía",noche:"noche"};
  function vistaHilo(id){
    hilCargar();
    const box=$("#edicion");
    if(!HIL[id]){ box.innerHTML='<a class="back" href="#hilos">← Hilos</a><div class="state"><h2>Cargando el hilo…</h2></div>';
      fetch("hilos/"+encodeURIComponent(id)+".json",{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject(r.status)).then(j=>{ HIL[id]=j; if(shownId==="hilo-"+id){ shownId=null; route(); } })
        .catch(()=>{ box.innerHTML='<a class="back" href="#hilos">← Hilos</a><div class="state"><h2>No se encuentra este hilo</h2><p>Los hilos se recalculan cada noche y alguno puede cambiar de nombre. Búscalo en la lista.</p></div>'; }); return; }
    const H=HIL[id], C=H.cronologia||[];
    let h='<a class="back" href="#hilos">← Hilos</a><header class="mast"><div class="kicker">Pyxis · Hilo · '+esc(SECNAME[H.seccion]||H.seccion_nombre||H.seccion)+(H.activo?' · activo':'')+'</div><h1>'+esc(H.titulo)+'</h1>'
      +'<div class="ev-meta">'+esc(hilRango(H))+' · '+H.dias+' días · '+H.entradas+' entradas en la Hemeroteca'+(C.length>4?' · <a href="#hilo-'+esc(id)+'" data-go="hil-ult">Ir a lo último ↓</a>':'')+'</div></header>';
    if(arr(H.detective).length) h+='<div class="hilrel"><b>Para entender el contexto</b>'+H.detective.map(d=>'<a href="#exp-'+esc(d.id)+'">Expediente: '+esc(d.titulo)+' →</a>').join("")+'</div>';
    h+='<ol class="crono hilcrono">';
    let dAnt="";
    C.forEach((e,i)=>{ const f=parseDate(e.fecha), ed=String(e.edicion||"").slice(11), nuevoDia=e.fecha!==dAnt; dAnt=e.fecha;
      const est=HIL_ESTADO[e.estado]||"", ult=i===C.length-1;
      h+='<li class="'+(nuevoDia?'nd':'')+(ult?' ult':'')+'"'+(ult?' id="hil-ult"':'')+'><span class="cf">'+(nuevoDia?DIAS[f.getDay()]+' '+f.getDate()+' '+MES3[f.getMonth()]:'')+(HIL_ED[ed]?' · '+HIL_ED[ed]:'')+'</span>'
        +(est?'<span class="hilest '+esc(e.estado)+'">'+est+'</span>':'')+'<b>'+esc(e.titular)+'</b>'
        +String(e.texto||"").split(/\n+/).filter(Boolean).slice(0,2).map(p=>'<p>'+esc(p)+'</p>').join("")
        +'<p class="hilpie">'+(rows.some(r=>r.id===e.edicion&&r.contenido)?'<a class="hiled" href="#'+esc(e.edicion)+'">En la edición →</a>':'')
        +arr(e.fuentes).map(s=>'<a href="'+esc(safeUrl(s.url,false))+'" target="_blank" rel="noopener">'+esc(s.nombre||"Fuente")+' ↗</a>').join("")+'</p></li>'; });
    h+='</ol>';
    h+='<footer class="efoot"><h2>Cómo se arma un hilo</h2><p>Pyxis compara las palabras de cada noticia (titular y comienzo del texto) con las de los días anteriores y une las que se parecen lo bastante. Una noticia repetida sin cambios en varias ediciones del mismo día cuenta una sola vez. Es un cálculo automático, sin interpretación: los textos son los de la Hemeroteca en cada momento, con lo que se sabía entonces.</p></footer>';
    box.innerHTML=h;
    box.querySelectorAll("[data-go]").forEach(a=>a.addEventListener("click",ev=>{ ev.preventDefault(); const el=document.getElementById(a.dataset.go); if(el) el.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth",block:"center"}); }));
  }