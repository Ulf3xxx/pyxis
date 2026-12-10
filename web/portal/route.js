  function ultimaEdicion(){ return rows.filter(x=>x.contenido).sort((a,b)=>a.fecha!==b.fecha?(a.fecha<b.fecha?1:-1):(ORDER[a.edicion]??9)-(ORDER[b.edicion]??9))[0]; }
  function route(){
    const id=decodeURIComponent((location.hash||"").slice(1));
    const arch=$("#archivo"), ev=$("#edicion");
    if(id==="hoy"){ const u=ultimaEdicion(); if(u){ location.replace("#"+u.id); return; } }
    if(VISTAS[id]){ arch.hidden=true; ev.hidden=false; if(shownId!==id) keepOrTop(id,VISTAS[id][0]); shownId=id; document.title=VISTAS[id][2]+" · Pyxis"; marcaNav(VISTAS[id][1]); return; }
    if(id==="29n"){ arch.hidden=true; ev.hidden=false; if(shownId!=="29n") keepOrTop("29n",renderEspecial); shownId="29n"; document.title="Especial 29N · Pyxis"; marcaNav("especiales"); return; }
    const r=rows.find(x=>x.id===id&&x.contenido);
    if(r){ arch.hidden=true; ev.hidden=false; if(shownId!==id) keepOrTop(id,()=>renderEdicion(r)); shownId=id; document.title=(r.titulo||"Edición")+" · Pyxis"; const u=ultimaEdicion(); marcaNav(u&&u.id===r.id?"hoy":"archivo"); }
    else { if(curView){ curView=null; window.scrollTo(0,0); } shownId=null; arch.hidden=false; ev.hidden=true; document.title="Hemeroteca · Pyxis"; marcaNav("archivo"); }
  }
