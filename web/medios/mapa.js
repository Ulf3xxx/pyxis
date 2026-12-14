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
  // Nombres de calles a lo largo de su trazado: se unen los tramos con el mismo nombre y el texto
  // sigue la parte más recta del tramo más largo que cabe dentro del plano.
  function cadenas(els,kmax){
    const por=new Map();
    els.forEach(e=>{ if(e.c!=="via"||!e.n||e.tunel||e.k>kmax) return; (por.get(e.n)||por.set(e.n,[]).get(e.n)).push({P:pares(e.p),k:e.k}); });
    const igual=(a,b)=>Math.abs(a[0]-b[0])<1.5&&Math.abs(a[1]-b[1])<1.5, out=[];
    por.forEach((tramos,n)=>{ const libres=tramos.slice(), k=Math.min(...tramos.map(t=>t.k));
      while(libres.length){ let c=libres.shift().P.slice(), unido=true;
        while(unido){ unido=false;
          for(let i=0;i<libres.length;i++){ const t=libres[i].P;
            if(igual(c[c.length-1],t[0])) c=c.concat(t.slice(1));
            else if(igual(c[c.length-1],t[t.length-1])) c=c.concat(t.slice(0,-1).reverse());
            else if(igual(c[0],t[t.length-1])) c=t.slice(0,-1).concat(c);
            else if(igual(c[0],t[0])) c=t.slice(1).reverse().concat(c);
            else continue;
            libres.splice(i,1); unido=true; break; } }
        out.push({n,k,P:c}); } });
    return out;
  }
  function tramo(P,s0,s1){ // trozo de la polilínea entre las distancias s0 y s1
    const r=[]; let s=0;
    for(let i=1;i<P.length;i++){ const [x1,y1]=P[i-1],[x2,y2]=P[i], L=Math.hypot(x2-x1,y2-y1);
      if(L===0) continue;
      const pt=t=>[x1+(x2-x1)*t,y1+(y2-y1)*t];
      if(s+L>=s0&&s<=s1){ if(!r.length) r.push(pt(Math.max(0,(s0-s)/L))); if(s+L<=s1) r.push([x2,y2]); else { r.push(pt((s1-s)/L)); break; } }
      s+=L; }
    return r;
  }
  function giro(T){ let g=0; for(let i=2;i<T.length;i++){ const a1=Math.atan2(T[i-1][1]-T[i-2][1],T[i-1][0]-T[i-2][0]), a2=Math.atan2(T[i][1]-T[i-1][1],T[i][0]-T[i-1][0]); let d=Math.abs(a2-a1); if(d>Math.PI) d=2*Math.PI-d; g=Math.max(g,d); } return g*180/Math.PI; }
  function etiquetas(els,R,fs,op){
    op=op||{}; const max=op.max||16, kmax=op.kmax||9, puestas=op.puestas||[], id=op.id||"pmt";
    const lista=cadenas(els,kmax).map(c=>{ let L=0; for(let i=1;i<c.P.length;i++) L+=Math.hypot(c.P[i][0]-c.P[i-1][0],c.P[i][1]-c.P[i-1][1]); return {...c,L}; })
      .sort((a,b)=>a.k-b.k||b.L-a.L);
    const hechos=new Set(), defs=[], out=[];
    for(const c of lista){ if(out.length>=max) break; if(hechos.has(c.n)) continue;
      const need=c.n.length*fs*.62+fs; if(c.L<need) continue;
      for(const fr of [.5,.35,.65,.2,.8]){
        const m=c.L*fr; if(m-need/2<0||m+need/2>c.L) continue;
        let T=tramo(c.P,m-need/2,m+need/2); if(T.length<2) continue;
        if(T.some(([x,y])=>Math.abs(x)>R*.94||Math.abs(y)>R*.94)) continue;
        if(giro(T)>35) continue;
        const cx=(T[0][0]+T[T.length-1][0])/2, cy=(T[0][1]+T[T.length-1][1])/2, r=need/2;
        if(Math.hypot(cx,cy)<fs*3+r*.3) continue; // no tapar el punto
        if(puestas.some(p=>Math.hypot(p[0]-cx,p[1]-cy)<p[2]+r*.8)) continue;
        if(T[T.length-1][0]<T[0][0]) T=T.slice().reverse(); // que se lea de izquierda a derecha
        const i=defs.length; puestas.push([cx,cy,r]); hechos.add(c.n);
        defs.push('<path id="'+id+i+'" d="'+linea(T.map(q=>[+q[0].toFixed(1),+q[1].toFixed(1)]))+'"/>');
        out.push('<text class="pm-calle" font-size="'+fs.toFixed(1)+'" dy="'+(fs*.35).toFixed(1)+'"><textPath href="#'+id+i+'" startOffset="50%">'+esc(c.n)+'</textPath></text>');
        break; } }
    return out.length?'<defs>'+defs.join("")+'</defs>'+out.join(""):"";
  }
  // Nombres de parques y láminas de agua grandes (mapa de barrio), en cursiva y sin girar
  function zonas(els,R,fs,puestas){
    const cand=[];
    els.forEach(e=>{ if(!e.n||!["verde","bosque","agua"].includes(e.c)) return; const P=pares(e.p); if(P.length<4) return;
      if(Math.hypot(P[0][0]-P[P.length-1][0],P[0][1]-P[P.length-1][1])>2) return;
      let A=0,cx=0,cy=0; for(let i=0;i<P.length;i++){ const [x1,y1]=P[i],[x2,y2]=P[(i+1)%P.length], c=x1*y2-x2*y1; A+=c; cx+=(x1+x2)*c; cy+=(y1+y2)*c; }
      if(Math.abs(A)<1e-6) return; cx/=3*A; cy/=3*A; A=Math.abs(A)/2;
      if(A<(R*.09)**2||Math.abs(cx)>R*.85||Math.abs(cy)>R*.85) return;
      cand.push({n:e.n,cx,cy,A,c:e.c}); });
    const vistos=new Set(), out=[];
    cand.sort((a,b)=>b.A-a.A).forEach(z=>{ if(out.length>=5||vistos.has(z.n)) return; const r=z.n.length*fs*.28;
      if(Math.hypot(z.cx,z.cy)<fs*3||puestas.some(p=>Math.hypot(p[0]-z.cx,p[1]-z.cy)<p[2]+r)) return;
      vistos.add(z.n); puestas.push([z.cx,z.cy,r]);
      out.push('<text class="pm-zona pm-zona-'+z.c+'" x="'+z.cx.toFixed(1)+'" y="'+z.cy.toFixed(1)+'" font-size="'+(fs*.92).toFixed(1)+'" dy="'+(fs*.3).toFixed(1)+'">'+esc(z.n)+'</text>'); });
    return out.join("");
  }
  function local(f,cual){
    const M=f.mapas&&f.mapas[cual]; if(!M) return "";
    const R=M.radio, px=720, fs=R*2/px*11.5, els=M.elementos||[];
    let o='<svg class="pm-svg" viewBox="'+(-R)+' '+(-R)+' '+2*R+' '+2*R+'" role="img" aria-label="'+esc((cual==="entorno"?"Plano del entorno de ":"Plano del barrio de ")+f.nombre)+'"><defs><clipPath id="pmc-'+esc(f.clave)+cual+'"><rect x="'+(-R)+'" y="'+(-R)+'" width="'+2*R+'" height="'+2*R+'"/></clipPath></defs><rect class="pm-fondo" x="'+(-R)+'" y="'+(-R)+'" width="'+2*R+'" height="'+2*R+'"/><g clip-path="url(#pmc-'+esc(f.clave)+cual+')">';
    // Un área debe ser un anillo cerrado; los trozos sueltos de orilla de fichas antiguas no se rellenan.
    const cerrado=p=>{ const n=p.length; return n>=6&&Math.abs(p[0]-p[n-2])<2&&Math.abs(p[1]-p[n-1])<2; };
    const area=c=>els.filter(e=>e.c===c&&cerrado(e.p)).map(e=>'<path class="pm-'+c+'" fill-rule="evenodd" d="'+linea(pares(e.p),true)+(e.h||[]).map(h=>linea(pares(h),true)).join("")+'">'+(e.n?'<title>'+esc(e.n)+'</title>':'')+'</path>').join("");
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
    const idp="pmt-"+String(f.clave).replace(/[^a-z0-9-]/gi,"")+"-"+cual+"-";
    if(cual==="entorno") o+=etiquetas(els,R,fs,{id:idp});
    else{ o+='<circle class="pm-radio" cx="0" cy="0" r="'+(f.mapas.entorno?f.mapas.entorno.radio:300)+'"/>';
      const puestas=[]; o+=etiquetas(els,R,fs,{max:10,kmax:5,puestas,id:idp})+zonas(els,R,fs,puestas); }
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
      // Sin copia: enlace al archivo en Wikimedia Commons, con autor y licencia
      h+='<a class="pm-fotoenl" href="'+esc(F.pagina)+'" target="_blank" rel="noopener"><span class="pm-fi" aria-hidden="true">◳</span><span><b>'+(F.es_del_lugar?(f.estado==="proyecto"?'Ver una foto del lugar hoy':'Ver una foto del lugar'):'Ver una foto del entorno')+' en Wikimedia Commons ↗</b>'
        +'<small>'+(F.descripcion?esc(F.descripcion)+' · ':'')+'Autor: '+esc(F.autor)+' · '+esc(F.licencia)+'</small></span></a>'; }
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
