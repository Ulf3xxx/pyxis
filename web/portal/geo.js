  // ── Pyxis: Geopolítica. Los focos que sigue la Hemeroteca (archivos geo/*.json, que genera
  // pyxis/geopolitica.py): mapa, lo último, hilos, noticias y cobertura de cada foco.
  let GEO_IDX=null, GEO_MUNDO=null; const GEO={};
  function geoCargar(){
    if(GEO_IDX!==null) return;
    GEO_IDX={focos:[]};
    const re=()=>{ if(shownId==="geopolitica"){ shownId=null; route(); } };
    fetch("geo/indice.json",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(j=>{ if(j){ GEO_IDX=j; re(); } }).catch(()=>{});
    fetch("geo/mundo.json",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(j=>{ if(j){ GEO_MUNDO=j; re(); } }).catch(()=>{});
  }
  function geoFecha(s){ const d=parseDate(s); return d.getDate()+' '+MES3[d.getMonth()]; }
  function geoMundo(M){
    const [w,s,e,n]=M.caja, W=e-w, H=n-s, sw=(W/900).toFixed(3), fs=W/52;
    const camino=p=>{ const P=[]; for(let i=0;i<p.p.length;i+=2) P.push(p.p[i]+','+(-p.p[i+1])); return 'M'+P.join('L')+'Z'; };
    let o='<svg class="gm-svg" viewBox="'+w+' '+(-n)+' '+W+' '+H+'" role="img" aria-label="Mapa del mundo con los focos que sigue Pyxis">';
    o+='<rect class="pm-mar" x="'+w+'" y="'+(-n)+'" width="'+W+'" height="'+H+'"/>';
    o+=M.paises.filter(p=>!p.foco).map(p=>'<path class="pm-tierra" stroke-width="'+sw+'" d="'+camino(p)+'"><title>'+esc(p.n||"")+'</title></path>').join("");
    o+=M.focos.map(f=>{ const ps=M.paises.filter(p=>p.foco===f.id);
      return '<a href="#geo-'+esc(f.id)+'" class="gm-f"><title>'+esc(f.nombre)+'</title>'+ps.map(p=>'<path class="gm-foco" stroke-width="'+sw+'" d="'+camino(p)+'"/>').join("")+'</a>'; }).join("");
    o+=M.focos.map(f=>{ const [x,y]=f.p, tw=f.nombre.length*fs*.55;
      return '<a href="#geo-'+esc(f.id)+'" class="gm-et"><rect x="'+(x-tw/2-fs*.5).toFixed(2)+'" y="'+(-y-fs*.85).toFixed(2)+'" width="'+(tw+fs).toFixed(2)+'" height="'+(fs*1.5).toFixed(2)+'" rx="'+(fs*.75).toFixed(2)+'"/>'
        +'<text x="'+x+'" y="'+(-y+fs*.3).toFixed(2)+'" font-size="'+fs.toFixed(2)+'">'+esc(f.nombre)+'</text></a>'; }).join("");
    return o+'</svg>';
  }
  function vistaGeo(){
    geoCargar();
    let h=cabecera(["herramientas","Herramientas"],"Pyxis · Herramientas","Geopolítica","Los conflictos y rivalidades que sigue la Hemeroteca, cada uno con su mapa, lo último que ha pasado, sus hilos y cuánto se ha hablado de él. Todo sale de las ediciones, con su fecha.");
    h+=GEO_MUNDO?'<figure class="gm">'+geoMundo(GEO_MUNDO)+'<figcaption class="pm-pie">Elige un foco en el mapa o en la lista. Mapa: Natural Earth (dominio público). Las fronteras dibujadas no implican posición sobre territorios en disputa.</figcaption></figure>':'';
    const F=(GEO_IDX&&GEO_IDX.focos)||[];
    h+=F.length?'<div class="hgrid">'+F.map(f=>'<a class="hcard geocard" href="#geo-'+esc(f.id)+'"><span class="htag">'+(f.hilos_activos?f.hilos_activos+(f.hilos_activos===1?' hilo activo':' hilos activos'):'Sin hilos activos')+' · '+f.noticias_7d+' noticias en 7 días</span><h2>'+esc(f.nombre)+'</h2><p>'+esc(f.alcance)+'</p>'
      +(f.ultimo?'<p class="geoult"><span class="cf">'+esc(geoFecha(f.ultimo.fecha))+'</span> '+esc(f.ultimo.titular)+'</p>':'')+'<span class="hgo">Abrir →</span></a>').join("")+'</div>'
      :'<p class="thin">'+(GEO_IDX&&GEO_IDX.generado?'Aún no hay focos.':'Cargando focos…')+'</p>';
    if(GEO_IDX&&GEO_IDX.metodo) h+='<p class="secnote">'+esc(GEO_IDX.metodo)+' Un foco nuevo se añade cuando una historia internacional se sostiene varios días en la Hemeroteca.</p>';
    $("#edicion").innerHTML=h;
  }
  function geoBarras(C){
    const max=Math.max(1,...C.map(c=>c[1])), W=600, H=120, bw=W/C.length, top=Math.max(...C.map(c=>c[1]));
    let o='<svg class="geobar" viewBox="0 -18 '+W+' '+(H+40)+'" role="img" aria-label="Noticias distintas por día en los últimos '+C.length+' días">';
    o+='<line x1="0" x2="'+W+'" y1="'+H+'" y2="'+H+'" class="geoeje"/>';
    o+=C.map((c,i)=>{ const v=c[1], bh=v?Math.max(3,v/max*(H-8)):0, x=i*bw+1, wd=Math.max(1,bw-2);
      return '<g class="geob"><rect class="geohit" x="'+(i*bw)+'" y="0" width="'+bw+'" height="'+H+'"/>'+(v?'<path d="M'+x+','+H+'V'+(H-bh+2)+'q0,-2 2,-2h'+(wd-4)+'q2,0 2,2V'+H+'Z"/>':'')+'<title>'+esc(geoFecha(c[0]))+': '+v+(v===1?' noticia':' noticias')+'</title></g>'; }).join("");
    o+='<text x="0" y="'+(H+16)+'" class="geot">'+esc(geoFecha(C[0][0]))+'</text><text x="'+W+'" y="'+(H+16)+'" class="geot" text-anchor="end">'+esc(geoFecha(C[C.length-1][0]))+'</text>';
    o+='<text x="'+W+'" y="-6" class="geot" text-anchor="end">máximo: '+top+' al día</text>';
    return o+'</svg>';
  }
  function vistaFoco(id){
    geoCargar(); hilCargar();
    const box=$("#edicion");
    if(!GEO[id]){ box.innerHTML='<a class="back" href="#geopolitica">← Geopolítica</a><div class="state"><h2>Cargando el foco…</h2></div>';
      fetch("geo/"+encodeURIComponent(id)+".json",{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject(r.status)).then(j=>{ GEO[id]=j; if(shownId==="geo-"+id){ shownId=null; route(); } })
        .catch(()=>{ box.innerHTML='<a class="back" href="#geopolitica">← Geopolítica</a><div class="state"><h2>No se encuentra este foco</h2></div>'; }); return; }
    const F=GEO[id], hay=r=>rows.some(x=>x.id===r&&x.contenido);
    let h='<a class="back" href="#geopolitica">← Geopolítica</a><header class="mast"><div class="kicker">Pyxis · Geopolítica</div><h1>'+esc(F.nombre)+'</h1><p class="lede">'+esc(F.alcance)+'</p>'
      +'<div class="ev-meta">Con lo publicado en la Hemeroteca hasta el '+esc(detFecha(F.hasta))+'</div></header>';
    h+='<nav class="toc" aria-label="Apartados"><a href="#geo-'+esc(id)+'" data-go="geo-ult">Lo último</a><a href="#geo-'+esc(id)+'" data-go="geo-cob">Cobertura</a><a href="#geo-'+esc(id)+'" data-go="geo-hil">Hilos</a><a href="#geo-'+esc(id)+'" data-go="geo-not">Noticias</a></nav>';
    if(F.mapa) h+='<div class="pm-mapa geomapa">'+PYX_MAPA.situacion({nombre:F.nombre,mapas:{situacion:F.mapa}})+PYX_MAPA.leyenda({region:{leyenda:F.leyenda}})+'<p class="pm-pie">'+(F.nota_mapa?esc(F.nota_mapa)+' ':'')+'Mapa: Natural Earth (dominio público). Las fronteras dibujadas no implican posición sobre territorios en disputa.</p></div>';
    if(arr(F.detective).length) h+='<div class="hilrel"><b>Para entender el contexto</b>'+F.detective.map(d=>'<a href="#exp-'+esc(d.id)+'">Expediente: '+esc(d.titulo)+' →</a>').join("")+'</div>';
    h+='<section class="esec" id="geo-ult"><div class="sec-head"><h2>Lo último</h2><span>la entrada más reciente de cada hilo</span></div>';
    h+=arr(F.lo_ultimo).length?'<ol class="crono">'+F.lo_ultimo.map(e=>'<li><span class="cf">'+esc(geoFecha(e.fecha))+'</span><b><a href="#hilo-'+esc(e.hilo)+'">'+esc(e.titular)+'</a></b></li>').join("")+'</ol>':'<p class="thin">Sin hilos en este foco todavía.</p>';
    h+='</section>';
    h+='<section class="esec" id="geo-cob"><div class="sec-head"><h2>Cobertura</h2><span>noticias distintas por día · cálculo propio</span></div>'+geoBarras(F.cobertura)
      +'<p class="thin">Cuenta las noticias de la Hemeroteca cuyo titular trata de este foco, una vez por día aunque se repita en varias ediciones. Mide cuánto se ha contado, no cuánto ha pasado.</p></section>';
    h+='<section class="esec" id="geo-hil"><div class="sec-head"><h2>Hilos</h2><span>'+arr(F.hilos).length+' en total</span></div>';
    h+=arr(F.hilos).length?'<ul class="geolst">'+F.hilos.map(x=>'<li><span class="hilest'+(x.activo?' nueva':'')+'">'+(x.activo?'Activo':'Cerrado')+'</span> <a href="#hilo-'+esc(x.id)+'">'+esc(x.titulo)+'</a> <span class="thin">· '+esc(hilRango(x))+' · '+x.entradas+' entradas</span></li>').join("")+'</ul>':'<p class="thin">Sin hilos todavía.</p>';
    h+='</section>';
    h+='<section class="esec" id="geo-not"><div class="sec-head"><h2>Noticias</h2><span>últimos 7 días</span></div>';
    h+=arr(F.noticias).length?'<ul class="mknews">'+F.noticias.map(n=>'<li><span class="cf">'+esc(geoFecha(n.fecha))+'</span>'+(hay(n.edicion)?'<a href="#'+esc(n.edicion)+'">'+esc(n.titular)+'</a>':esc(n.titular))+'</li>').join("")+'</ul>':'<p class="thin">Sin noticias en los últimos 7 días.</p>';
    h+='</section>';
    h+='<footer class="efoot"><h2>Cómo se hace</h2><p>Cada foco define su alcance, su mapa y las palabras que lo identifican. Un hilo pertenece al foco si al menos la mitad de sus titulares lo nombran; una noticia, si lo nombra su titular. Los focos de relación entre dos actores piden además una palabra del otro. No cuentan las secciones de Arquitectura ni de Noticias positivas. Se recalcula cada noche con los hilos.</p></footer>';
    box.innerHTML=h;
    box.querySelectorAll("[data-go]").forEach(a=>a.addEventListener("click",ev=>{ ev.preventDefault(); const el=document.getElementById(a.dataset.go); if(el) el.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"}); }));
  }
