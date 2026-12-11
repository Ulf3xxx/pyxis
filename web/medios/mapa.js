// Pyxis · mapas de situación y fotos libres de las noticias de arquitectura y urbanismo.
// Dibuja en SVG los datos que prepara pyxis/medios.py (OpenStreetMap y Natural Earth) con los colores
// del tema. Pensado para reutilizarse en la herramienta de geopolítica: pyxMapa(ficha, escala) no
// depende del resto de la página.
const PYX_MAPA=(()=>{
  const esc=s=>String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  // Anchos de las vías en metros según su categoría (1 autovía … 8 senda)
  const ANCHO={1:16,2:13,3:11,4:9.5,5:7.5,6:5.5,7:4,8:1.8};
  const pares=p=>{ const r=[]; for(let i=0;i<p.length;i+=2) r.push([p[i],-p[i+1]]); return r; };
  const linea=(pts,cerrar)=>"M"+pts.map(q=>q[0]+" "+q[1]).join("L")+(cerrar?"Z":"");
  function escalaGrafica(R,px){ // barra de escala con un número redondo
    const m=R*2/px*120, base=Math.pow(10,Math.floor(Math.log10(m))), n=[1,2,5,10].map(k=>k*base).filter(v=>v<=m).pop()||base;
    return n; }
  function etiquetas(els,R,fs){
    const por=new Map();
    els.forEach(e=>{ if(e.c!=="via"||!e.n||e.tunel) return; const P=pares(e.p);
      for(let i=1;i<P.length;i++){ const [x1,y1]=P[i-1],[x2,y2]=P[i], L=Math.hypot(x2-x1,y2-y1), mx=(x1+x2)/2, my=(y1+y2)/2;
        if(Math.abs(mx)>R*.92||Math.abs(my)>R*.92) continue;
        const prev=por.get(e.n); if(!prev||L>prev.L) por.set(e.n,{L,mx,my,a:Math.atan2(y2-y1,x2-x1)*180/Math.PI,k:e.k}); } });
    const lista=[...por.entries()].filter(([n,v])=>v.L>n.length*fs*.55).sort((a,b)=>a[1].k-b[1].k||b[1].L-a[1].L);
    const puestas=[], out=[];
    for(const [n,v] of lista){ if(out.length>=16) break;
      const r=n.length*fs*.3; if(puestas.some(p=>Math.hypot(p[0]-v.mx,p[1]-v.my)<p[2]+r)) continue;
      if(Math.hypot(v.mx,v.my)<fs*3) continue; // no tapar el punto
      let a=v.a; if(a>90) a-=180; if(a<-90) a+=180;
      puestas.push([v.mx,v.my,r]); out.push('<text class="pm-calle" x="'+v.mx.toFixed(1)+'" y="'+v.my.toFixed(1)+'" transform="rotate('+a.toFixed(1)+' '+v.mx.toFixed(1)+' '+v.my.toFixed(1)+')" font-size="'+fs.toFixed(1)+'" dy="'+(fs*.35).toFixed(1)+'">'+esc(n)+'</text>'); }
    return out.join("");
  }
  function local(f,cual){
    const M=f.mapas&&f.mapas[cual]; if(!M) return "";
    const R=M.radio, px=720, fs=R*2/px*11.5, els=M.elementos||[];
    let o='<svg class="pm-svg" viewBox="'+(-R)+' '+(-R)+' '+2*R+' '+2*R+'" role="img" aria-label="'+esc((cual==="entorno"?"Plano del entorno de ":"Plano del barrio de ")+f.nombre)+'"><defs><clipPath id="pmc-'+esc(f.clave)+cual+'"><rect x="'+(-R)+'" y="'+(-R)+'" width="'+2*R+'" height="'+2*R+'"/></clipPath></defs><rect class="pm-fondo" x="'+(-R)+'" y="'+(-R)+'" width="'+2*R+'" height="'+2*R+'"/><g clip-path="url(#pmc-'+esc(f.clave)+cual+')">';
    const area=c=>els.filter(e=>e.c===c).map(e=>'<path class="pm-'+c+'" d="'+linea(pares(e.p),true)+'">'+(e.n?'<title>'+esc(e.n)+'</title>':'')+'</path>').join("");
    o+=area("verde")+area("bosque")+area("playa")+area("agua");
    o+=els.filter(e=>e.c==="rio").map(e=>'<path class="pm-rio" d="'+linea(pares(e.p))+'" stroke-width="'+(cual==="entorno"?14:24)+'"/>').join("");
    o+=els.filter(e=>e.c==="edificio"&&!e.d).map(e=>'<path class="pm-edificio" d="'+linea(pares(e.p),true)+'">'+(e.n?'<title>'+esc(e.n)+'</title>':'')+'</path>').join("");
    const vias=els.filter(e=>e.c==="via").sort((a,b)=>b.k-a.k);
    const w=e=>ANCHO[e.k]*(cual==="entorno"?1:2.2);
    o+=vias.filter(e=>e.k<8&&!e.tunel).map(e=>'<path class="pm-borde" d="'+linea(pares(e.p))+'" stroke-width="'+(w(e)+2*(cual==="entorno"?1.2:3)).toFixed(1)+'"/>').join("");
    o+=vias.map(e=>'<path class="pm-via'+(e.k<=3?' pm-principal':'')+(e.k===8?' pm-senda':'')+(e.tunel?' pm-tunel':'')+'" d="'+linea(pares(e.p))+'" stroke-width="'+w(e).toFixed(1)+'"/>').join("");
    o+=els.filter(e=>e.c==="tren").map(e=>'<path class="pm-tren'+(e.tunel?' pm-tunel':'')+'" d="'+linea(pares(e.p))+'" stroke-width="'+(cual==="entorno"?2.2:4)+'"/>').join("");
    const d=els.find(e=>e.d);
    if(d) o+='<path class="pm-destacado" d="'+linea(pares(d.p),true)+'"/>';
    if(cual==="entorno") o+=etiquetas(els,R,fs);
    else o+='<circle class="pm-radio" cx="0" cy="0" r="'+(f.mapas.entorno?f.mapas.entorno.radio:300)+'"/>';
    // marca del lugar
    const mr=R/px*9;
    o+='<g class="pm-marca"><circle r="'+(mr*2.4).toFixed(1)+'" class="pm-halo"/><circle r="'+mr.toFixed(1)+'"/></g>';
    o+='</g>';
    // escala y norte
    const n=escalaGrafica(R,px), bx=-R+R*.06, by=R-R*.07, h=R/px*5;
    o+='<g class="pm-escala"><rect x="'+(bx-h).toFixed(1)+'" y="'+(by-h*5.2).toFixed(1)+'" width="'+(n+h*2+n*0+R/px*56).toFixed(1)+'" height="'+(h*7).toFixed(1)+'" rx="'+h.toFixed(1)+'"/><path d="M'+bx+' '+(by-h)+'V'+by+'H'+(bx+n)+'V'+(by-h)+'"/><text x="'+(bx+n+R/px*8).toFixed(1)+'" y="'+by.toFixed(1)+'" font-size="'+(fs*.95).toFixed(1)+'">'+(n>=1000?(n/1000)+' km':n+' m')+'</text></g>';
    const nx=R-R*.08, ny=-R+R*.1, a=R/px*14;
    o+='<g class="pm-norte"><path d="M'+nx+' '+(ny-a)+'L'+(nx+a*.55)+' '+(ny+a*.6)+'L'+nx+' '+(ny+a*.25)+'L'+(nx-a*.55)+' '+(ny+a*.6)+'Z"/><text x="'+nx+'" y="'+(ny+a*1.75)+'" font-size="'+(fs*.95).toFixed(1)+'">N</text></g>';
    return o+'</svg>';
  }
  function situacion(f){
    const S=f.mapas&&f.mapas.situacion; if(!S) return "";
    const [w,s,e,n]=S.caja, W=e-w, H=n-s;
    let o='<svg class="pm-svg pm-sit" viewBox="'+w+' '+(-n)+' '+W+' '+H+'" role="img" aria-label="'+esc("Situación de "+f.nombre+(S.pais?" en "+S.pais:""))+'" preserveAspectRatio="xMidYMid meet"><rect class="pm-mar" x="'+w+'" y="'+(-n)+'" width="'+W+'" height="'+H+'"/>';
    o+=S.paises.map(p=>'<path class="'+(p.clase?'pm-c-'+esc(p.clase):p.propio?'pm-propio':'pm-tierra')+'" d="'+linea(pares(p.p),true)+'" stroke-width="'+(Math.max(W,H)/500).toFixed(4)+'">'+(p.n?'<title>'+esc(p.n)+'</title>':'')+'</path>').join("");
    if(S.puntos&&S.puntos.length){ const r=Math.max(W,H)/150, fs=Math.max(W,H)/48;
      o+=S.puntos.map(q=>{ const [x,y]=q.p, d=q.d||(x>w+W*.72?"o":"e");
        const dx=d==="o"?-r*2:d==="e"?r*2:0, dy=d==="n"?-fs*.9:d==="s"?fs*1.2:fs*.35, an=d==="o"?"end":d==="e"?"start":"middle";
        return '<g class="pm-pto"><circle cx="'+x+'" cy="'+(-y)+'" r="'+r.toFixed(4)+'" stroke-width="'+(r*.5).toFixed(4)+'"/><text x="'+(x+dx).toFixed(4)+'" y="'+(-y+dy).toFixed(4)+'" font-size="'+fs.toFixed(4)+'" text-anchor="'+an+'" stroke-width="'+(fs*.3).toFixed(4)+'">'+esc(q.n)+'</text></g>'; }).join("");
      return o+'</svg>'; }
    const [x,y]=S.punto, r=Math.max(W,H)/90;
    o+='<g class="pm-marca"><circle cx="'+x+'" cy="'+(-y)+'" r="'+(r*2.6).toFixed(4)+'" class="pm-halo"/><circle cx="'+x+'" cy="'+(-y)+'" r="'+r.toFixed(4)+'"/></g>';
    const fs=Math.max(W,H)/34, izq=x>w+W*.6;
    o+='<text class="pm-sit-n" x="'+(x+(izq?-r*3.2:r*3.2)).toFixed(4)+'" y="'+(-y+fs*.35).toFixed(4)+'" font-size="'+fs.toFixed(4)+'" text-anchor="'+(izq?'end':'start')+'" stroke-width="'+(fs*.28).toFixed(4)+'">'+esc(f.municipio||f.nombre)+'</text>';
    return o+'</svg>';
  }
  function bloque(f, opciones){
    opciones=opciones||{};
    const lleno=m=>!!(m&&m.elementos&&m.elementos.length>20), tieneE=lleno(f.mapas&&f.mapas.entorno), tieneB=lleno(f.mapas&&f.mapas.barrio), tieneS=!!(f.mapas&&f.mapas.situacion);
    let h='<div class="pm" data-pm="'+esc(f.clave)+'">';
    if(f.foto){ const F=f.foto;
      h+='<figure class="pm-foto"><img src="'+esc((opciones.base||"medios/")+F.archivo)+'" width="'+F.ancho+'" height="'+F.alto+'" loading="lazy" alt="'+esc(F.descripcion||f.nombre)+'">'
        +'<figcaption>'+(F.es_del_lugar?'':'<b>Foto del entorno</b> (no necesariamente del edificio de la noticia). ')+(f.estado==="proyecto"&&F.es_del_lugar?'<b>El lugar hoy.</b> ':'')
        +'Foto: '+esc(F.autor)+' · <a href="'+esc(F.licencia_url||F.pagina)+'" target="_blank" rel="noopener">'+esc(F.licencia)+'</a> · <a href="'+esc(F.pagina)+'" target="_blank" rel="noopener">Wikimedia Commons</a></figcaption></figure>'; }
    if(tieneE||tieneB||tieneS){
      const pest=[tieneE&&["entorno","Entorno"],tieneB&&["barrio",tieneE?"Barrio":"Municipio"],tieneS&&["situacion","Situación"]].filter(Boolean);
      const ini=pest[0][0];
      h+='<div class="pm-mapa"><div class="pm-tabs" role="tablist" aria-label="Escala del mapa">'+pest.map(([k,t])=>'<button type="button" role="tab" data-pmv="'+k+'" aria-selected="'+(k===ini)+'">'+t+'</button>').join("")+'</div>'
        +pest.map(([k])=>'<div class="pm-vista" data-pmvista="'+k+'"'+(k===ini?'':' hidden')+'>'+(k==="situacion"?situacion(f):local(f,k))+'</div>').join("")
        +'<p class="pm-pie">'+esc(f.nombre)+(f.municipio?' · '+esc(f.municipio):'')+(f.lugar&&f.lugar.precision==="municipio"?' · ubicación aproximada (municipio)':'')+' · Mapa: <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© colaboradores de OpenStreetMap</a>, Natural Earth'
        +(f.lugar?' · <a href="https://www.openstreetmap.org/?mlat='+f.lugar.lat+'&mlon='+f.lugar.lon+'#map=17/'+f.lugar.lat+'/'+f.lugar.lon+'" target="_blank" rel="noopener">Abrir en OpenStreetMap</a>':'')+'</p></div>';
    }
    if(f.galeria) h+='<p class="pm-gal"><a href="'+esc(f.galeria)+'" target="_blank" rel="noopener">Ver las imágenes del proyecto'+(f.galeria_medio?' en '+esc(f.galeria_medio):'')+' ↗</a></p>';
    return h+'</div>';
  }
  function activar(raiz){
    raiz.querySelectorAll(".pm").forEach(b=>{ if(b.dataset.on) return; b.dataset.on=1;
      b.querySelectorAll("[data-pmv]").forEach(t=>t.addEventListener("click",()=>{
        b.querySelectorAll("[data-pmv]").forEach(x=>x.setAttribute("aria-selected",String(x===t)));
        b.querySelectorAll("[data-pmvista]").forEach(v=>{ v.hidden=v.dataset.pmvista!==t.dataset.pmv; }); })); });
  }
  function leyenda(f){ const L=f.region&&f.region.leyenda; if(!L) return ""; return '<div class="pm-ley">'+Object.entries(L).map(([k,t])=>'<span><i class="pm-c-'+esc(k)+'"></i>'+esc(t)+'</span>').join("")+'</div>'; }
  return {bloque, activar, local, situacion, leyenda};
})();
