  // ── Pyxis: Detective. Expedientes que investigan una duda concreta (archivos detective/*.json) y
  // preguntas pendientes que deja el lector (base de datos, colección «detective»).
  let DET_IDX=null, DET_PED=null, DET_ESC=false; const DET={}, MED={};
  function detCargar(){
    if(DET_IDX===null){ DET_IDX=[]; fetch("detective/indice.json",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(j=>{ DET_IDX=(j&&j.expedientes)||[]; if(shownId==="detective"){ shownId=null; route(); } }).catch(()=>{}); }
    if(!DET_ESC&&DB){ DET_ESC=true; try{ DB.collection("detective").onSnapshot(s=>{ DET_PED=s.docs.filter(d=>d.exists).map(d=>Object.assign({id:d.id},d.data())); if(shownId==="detective"){ shownId=null; route(); } },()=>{ DET_PED=[]; }); }catch(e){ DET_PED=[]; } }
  }
  function detFecha(s){ if(!s) return ""; const [a,m,d]=String(s).slice(0,10).split("-").map(Number); return d+" de "+MESES[m-1]+" de "+a; }
  function vistaDetective(){
    detCargar();
    let h=cabecera(["archivo","Pyxis"],"Pyxis · Detective","Detective","Investigaciones sobre una duda concreta: quién es alguien, qué hay detrás de una noticia, qué significa un cambio. Cada expediente separa hechos de interpretaciones, cita sus fuentes y enlaza con la Hemeroteca y las herramientas.");
    h+='<form class="detform" autocomplete="off"><label for="det-q">¿Qué quieres investigar?</label><textarea id="det-q" rows="3" maxlength="600" placeholder="Por ejemplo: quién es Eisenkot y qué significa su llegada al poder para Israel y la región"></textarea>'
      +'<div class="detrow"><button type="submit">Abrir expediente</button><span class="thin" data-det-msg>Se investiga en la siguiente ronda (dos al día) y aparece aquí.</span></div></form>';
    const ped=(DET_PED||[]).filter(p=>p.estado!=="hecho").sort((a,b)=>String(b.fecha).localeCompare(String(a.fecha)));
    if(ped.length) h+='<h2 class="mkh2">En investigación</h2><ul class="detped">'+ped.map(p=>'<li><span class="tag">'+esc(p.estado==="en_curso"?"En curso":"Pendiente")+'</span> '+esc(p.pregunta)+' <span class="thin">· '+esc(detFecha(p.fecha))+'</span></li>').join("")+'</ul>';
    h+='<h2 class="mkh2">Expedientes</h2>';
    h+=(DET_IDX&&DET_IDX.length)?'<div class="hgrid">'+DET_IDX.map(x=>'<a class="hcard" href="#exp-'+esc(x.id)+'"><span class="htag">'+esc(x.estado==="cerrado"?"Cerrado":"Abierto")+' · '+esc(detFecha(x.actualizado))+'</span><h2>'+esc(x.titulo)+'</h2><p>'+esc(x.pregunta)+'</p><span class="hgo">Abrir →</span></a>').join("")+'</div>':'<p class="thin">Cargando expedientes…</p>';
    $("#edicion").innerHTML=h;
    const f=$("#edicion .detform");
    f.addEventListener("submit",ev=>{ ev.preventDefault(); const t=$("#det-q").value.trim(), msg=f.querySelector("[data-det-msg]");
      if(t.length<8){ msg.textContent="Escribe la pregunta con un poco más de detalle."; return; }
      if(!DB){ msg.textContent="No se ha podido conectar con la base de datos."; return; }
      const id=new Date().toISOString().slice(0,10)+"-"+t.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"").replace(/[^a-z0-9]+/g,"-").slice(0,48).replace(/^-|-$/g,"");
      msg.textContent="Guardando…";
      DB.doc("detective/"+id).set({pregunta:t,fecha:new Date().toISOString(),estado:"pendiente"}).then(()=>{ $("#det-q").value=""; msg.textContent="Guardada. Aparecerá en «En investigación»."; }).catch(e=>{ msg.textContent="No se ha podido guardar ("+(e&&e.code||"error")+")."; });
    });
  }
  function detRefs(f){ return (f||[]).length?' <span class="refs">'+f.map(n=>'<button type="button" class="ref" data-ref="'+n+'" aria-label="Fuente '+n+'">'+n+'</button>').join("")+'</span>':""; }
  const DET_TIPO={hecho:["Hecho","t-h"],analisis:["Análisis","t-a"],disputado:["Disputado","t-d"]};
  function detHemeroteca(E){
    const t=(E.seguir||[]).map(x=>x.toLowerCase()); if(!t.length) return "";
    const lim=Date.now()-30*864e5, out=[];
    rows.filter(r=>r.contenido).sort((a,b)=>a.fecha!==b.fecha?(a.fecha<b.fecha?1:-1):(ORDER[a.edicion]??9)-(ORDER[b.edicion]??9)).forEach(r=>{
      if(+parseDate(r.fecha)<lim) return;
      arr(r.contenido.secciones).forEach(s=>arr(s.noticias).forEach(n=>{ const txt=(n.titular+" "+(n.texto||"")).toLowerCase(); const k=t.filter(x=>txt.includes(x)).length;
        if(k>=2&&out.length<10&&!out.some(o=>o.t===n.titular)) out.push({t:n.titular,id:r.id,f:parseDate(r.fecha)}); }));
    });
    return out.length?'<ul class="mknews">'+out.map(o=>'<li><span class="cf">'+o.f.getDate()+' '+MESES[o.f.getMonth()].slice(0,3)+'</span><a href="#'+esc(o.id)+'">'+esc(o.t)+'</a></li>').join("")+'</ul>':'<p class="thin">Sin noticias relacionadas en las ediciones de los últimos 30 días.</p>';
  }
  function vistaExpediente(id){
    const box=$("#edicion");
    if(!DET[id]){ box.innerHTML='<a class="back" href="#detective">← Detective</a><div class="state"><h2>Cargando el expediente…</h2></div>';
      fetch("detective/"+encodeURIComponent(id)+".json",{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject(r.status)).then(j=>{ DET[id]=j; if(shownId==="exp-"+id){ shownId=null; route(); } })
        .catch(()=>{ box.innerHTML='<a class="back" href="#detective">← Detective</a><div class="state"><h2>No se encuentra este expediente</h2></div>'; }); return; }
    const E=DET[id];
    let h='<a class="back" href="#detective">← Detective</a><header class="mast"><div class="kicker">Pyxis · Detective · Expediente '+esc(E.estado==="cerrado"?"cerrado":"abierto")+'</div><h1>'+esc(E.titulo)+'</h1>'
      +'<p class="detq"><b>La pregunta</b>'+esc(E.pregunta)+'</p><div class="ev-meta">Abierto el '+esc(detFecha(E.abierto))+(E.actualizado&&E.actualizado!==E.abierto?' · actualizado el '+esc(detFecha(E.actualizado)):'')+' · '+(E.fuentes.length-1)+' fuentes</div></header>';
    h+='<nav class="toc" aria-label="Apartados"><a href="#exp-'+esc(id)+'" data-go="det-res">En 30 segundos</a>'+E.secciones.map(s=>'<a href="#exp-'+esc(id)+'" data-go="det-'+esc(s.id)+'">'+esc(s.titulo)+'</a>').join("")+'<a href="#exp-'+esc(id)+'" data-go="det-rel">En Pyxis</a><a href="#exp-'+esc(id)+'" data-go="det-fuentes">Fuentes</a></nav>';
    h+='<div class="essential" id="det-res"><h2>En 30 segundos</h2><ol>'+E.resumen.map(r=>'<li>'+esc(r.t)+detRefs(r.f)+'</li>').join("")+'</ol></div>';
    E.secciones.forEach(s=>{
      h+='<section class="esec detsec" id="det-'+esc(s.id)+'"><div class="sec-head"><h2>'+esc(s.titulo)+'</h2></div>';
      if(s.mapa) h+='<div class="detmapa" data-detmapa="'+esc(s.mapa)+'"><p class="thin">Cargando el mapa…</p></div>';
      (s.parrafos||[]).forEach(p=>{ const T=DET_TIPO[p.tipo]||DET_TIPO.hecho; h+='<p class="detp"><span class="dtipo '+T[1]+'">'+T[0]+'</span>'+esc(p.t)+detRefs(p.f)+'</p>'; });
      if(s.cronologia) h+='<ol class="crono">'+s.cronologia.map(([f,t])=>'<li><span class="cf">'+esc(f)+'</span><b>'+esc(t)+'</b></li>').join("")+'</ol>';
      if(s.tabla) h+='<div class="tw"><table class="ind"><caption class="thin" style="caption-side:top;text-align:left;padding-bottom:6px">'+esc(s.tabla.titulo)+detRefs(s.tabla.f)+'</caption><thead><tr>'+s.tabla.cab.map(c=>'<th>'+esc(c)+'</th>').join("")+'</tr></thead><tbody>'+s.tabla.filas.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>';
      if(s.lista) h+='<ul class="lst detlista">'+s.lista.map(x=>'<li>'+esc(x)+'</li>').join("")+'</ul>';
      if(s.posturas) h+='<div class="detpos">'+s.posturas.map(([q,d,f])=>'<div><h4>'+esc(q)+'</h4><p>'+esc(d)+detRefs(f)+'</p></div>').join("")+'</div>';
      h+='</section>';
    });
    h+='<section class="esec" id="det-rel"><div class="sec-head"><h2>En Pyxis</h2><span>noticias y herramientas relacionadas</span></div>'+detHemeroteca(E)
      +((E.relacion||[]).length?'<ul class="lst">'+E.relacion.map(([k,t])=>'<li><a href="#'+esc(k)+'">'+esc(t)+'</a></li>').join("")+'</ul>':'')+'</section>';
    h+='<footer class="efoot" id="det-fuentes"><h2>Fuentes</h2><ol class="detf">'+E.fuentes.slice(1).map((f,i)=>'<li id="det-f-'+(i+1)+'"><a href="'+esc(safeUrl(f[1],false))+'" target="_blank" rel="noopener">'+esc(f[0])+'</a></li>').join("")+'</ol><p>'+esc(E.metodo||"")+'</p></footer>';
    box.innerHTML=h;
    box.querySelectorAll("[data-go]").forEach(a=>a.addEventListener("click",ev=>{ ev.preventDefault(); const el=document.getElementById(a.dataset.go); if(el) el.scrollIntoView({behavior:"smooth"}); }));
    box.querySelectorAll(".ref").forEach(b=>b.addEventListener("click",()=>{ const el=document.getElementById("det-f-"+b.dataset.ref); if(el){ el.scrollIntoView({behavior:"smooth",block:"center"}); el.classList.add("det-ok"); setTimeout(()=>el.classList.remove("det-ok"),1800); } }));
    box.querySelectorAll("[data-detmapa]").forEach(d=>{ const k=d.dataset.detmapa;
      const pinta=f=>{ d.innerHTML='<div class="pm-mapa">'+PYX_MAPA.situacion(f)+PYX_MAPA.leyenda(f)+'<p class="pm-pie">'+esc(f.nombre)+' · Mapa: Natural Earth (dominio público). Las fronteras dibujadas no implican posición sobre territorios en disputa.</p></div>'; };
      if(MED[k]) pinta(MED[k]); else fetch("medios/"+encodeURIComponent(k)+".json",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(f=>{ if(f&&f.mapas&&f.mapas.situacion){ MED[k]=f; pinta(f); } else d.remove(); }).catch(()=>d.remove()); });
  }
  // Fotos libres, mapas y enlace a la galería de las noticias con «lugar» (arquitectura y urbanismo)
  function medioHTML(n){ const L=n&&n.lugar; if(!L||!L.clave) return ""; return '<div class="medio" data-medio="'+esc(L.clave)+'"'+(L.galeria?' data-gal="'+esc(safeUrl(L.galeria,false))+'" data-galm="'+esc(L.galeria_medio||"")+'"':'')+'></div>'; }
  function activarMedios(root){
    root.querySelectorAll("[data-medio]").forEach(d=>{ const k=d.dataset.medio;
      const sinFicha=()=>{ if(d.dataset.gal) d.innerHTML='<p class="pm-gal"><a href="'+d.dataset.gal+'" target="_blank" rel="noopener">Ver las imágenes del proyecto'+(d.dataset.galm?' en '+esc(d.dataset.galm):'')+' ↗</a></p>'; };
      const pinta=f=>{ if(!f.galeria&&d.dataset.gal){ f=Object.assign({},f,{galeria:d.dataset.gal,galeria_medio:d.dataset.galm}); } d.innerHTML=PYX_MAPA.bloque(f); PYX_MAPA.activar(d); };
      if(MED[k]) pinta(MED[k]);
      else { sinFicha(); fetch("medios/"+encodeURIComponent(k)+".json",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(f=>{ if(f&&(f.foto||f.mapas)){ MED[k]=f; pinta(f); } }).catch(()=>{}); }
    });
  }
