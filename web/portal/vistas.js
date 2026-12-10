  // ── Pyxis: vistas del menú (Especiales, Herramientas, Datos y método) y herramientas ──
  const IND_GRUPOS=[["Economía",["pib_crec","pib_pc_pps","renta_hogares","productividad"]],["Empleo y salarios",["paro","paro_mensual","paro_juvenil","empleo","temporalidad","salario_minimo","salario_neto"]],["Precios y vivienda",["inflacion_anual","inflacion","vivienda_precio"]],["Cuentas públicas",["deuda","deficit","gasto_publico","presion_fiscal"]],["Sociedad",["arope","gini","poblacion","inmigracion","fecundidad","esperanza_vida"]],["Educación, ciencia y energía",["abandono_escolar","id_gasto","renovables"]]];
  const CSV_URL="https://github.com/Ulf3xxx/pyxis/blob/main/datos/espana-2018-2026/";
  const IRPF_SUELTA="https://claude.ai/artifact/1mgu5CB2TNcpVQmGv1tAm4";
  let EXP_SEL="paro"; try{ const v=localStorage.getItem("pyx-ind"); if(v) EXP_SEL=v; }catch(e){}
  const HERR=[
    {id:"irpf",t:"¿Cuánto IRPF pagarías con cada propuesta según los programas electorales del 29N?",d:"Tu IRPF de 2026 y lo que pagarías con las propuestas fiscales del 29N que se pueden cuantificar.",tag:"Calculadora"},
    {id:"indicadores",t:"Explorador de indicadores",d:"España frente a la UE-27 en 27 indicadores de Eurostat, con cómo se calcula cada uno y los datos en CSV.",tag:"Explorador"},
    {id:"deuda",t:"Contador de la deuda pública",d:"La deuda oficial por habitante y por persona ocupada, a qué ritmo crece y a qué equivale, con la fecha del último dato a la vista.",tag:"Contador"},
    {id:"salario",t:"Tu salario y la inflación",d:"Elige tu oficio o escribe tu sueldo y mira cuánto poder de compra has ganado o perdido, y en qué te afecta.",tag:"W.I.P"},
    {t:"Cobertura de los medios",d:"Qué medios cuentan cada historia y cómo la titulan, con rasgos comprobables.",tag:"W.I.P"}];
  function cabecera(volver,kicker,titulo,lede){ return '<a class="back" href="#'+volver[0]+'">← '+esc(volver[1])+'</a><header class="mast"><div class="kicker">'+esc(kicker)+'</div><h1>'+esc(titulo)+'</h1>'+(lede?'<p class="lede">'+esc(lede)+'</p>':'')+'</header>'; }
  function vistaHerramientas(){
    $("#edicion").innerHTML=cabecera(["archivo","Pyxis"],"Pyxis · Herramientas","Herramientas","Calculadoras y exploradores para entender los datos detrás de las noticias. Cada una explica cómo calcula lo que muestra.")
      +'<div class="hgrid">'+HERR.map(h=>h.id?'<a class="hcard" href="#'+h.id+'"><span class="htag">'+esc(h.tag)+'</span><h2>'+esc(h.t)+'</h2><p>'+esc(h.d)+'</p><span class="hgo">Abrir →</span></a>':'<div class="hcard prox"><span class="htag">'+esc(h.tag)+'</span><h2>'+esc(h.t)+'</h2><p>'+esc(h.d)+'</p></div>').join("")+'</div>';
  }
  function vistaEspeciales(){
    const E=ESP_FILE||ESP;
    $("#edicion").innerHTML=cabecera(["archivo","Pyxis"],"Pyxis · Hemeroteca","Especiales","Coberturas a fondo de un acontecimiento, con datos, contexto y fuentes.")
      +'<div class="hgrid"><a class="hcard" href="#29n"><span class="htag">Cerrado · 3 de diciembre de 2026</span><h2>'+esc(E&&E.titulo||"Elecciones generales del 29N")+'</h2><p>Resultados, radiografía 2018-2026, cronología, partidos, campaña, programas evaluados y escaparate de opciones.</p><span class="hgo">Abrir →</span></a></div>';
  }
  function vistaMetodo(){
    const s=(t,ps)=>'<section class="msec"><h2>'+t+'</h2>'+ps.map(p=>'<p>'+p+'</p>').join("")+'</section>';
    $("#edicion").innerHTML=cabecera(["archivo","Pyxis"],"Pyxis · Datos y método","Datos y método","Cómo se hace Pyxis, de dónde salen los datos y qué no hace.")
      +s("Qué es Pyxis",["Pyxis es un proyecto personal de código abierto para seguir la actualidad con fuentes a la vista. Tiene tres partes: la <b>Hemeroteca</b>, con las ediciones diarias y los especiales; las <b>Herramientas</b>, calculadoras y exploradores que no caducan; y la <b>imprenta</b>, el código y los datos con que se hace todo, publicados para que cualquiera pueda comprobarlos o reutilizarlos."])
      +s("Cómo se hacen las ediciones",["Tres veces al día, a las 09:00, las 12:00 y las 20:00, modelos de IA de Anthropic (Claude) leen los titulares que el recolector de Pyxis reúne de unas 200 fuentes, abren los artículos, comprueban los datos y redactan un resumen por secciones. Cada noticia enlaza a sus fuentes y el pie de cada edición dice qué fuentes se pudieron leer y cuáles no. Es un resumen automático: verifica en el original cualquier dato importante.","Nunca se saltan muros de pago ni se usan copias de artículos de pago, y se respetan las normas de cada web sobre lectura automática."])
      +s("La barra de espectro",["Mide qué proporción de los medios de cada grupo (izquierda, centro y derecha) publica una historia, a partir de los titulares de los 27 medios del panel. Mide quién cubre la historia, no cómo la cuenta. La clasificación de cada medio y su fuente están en el «Panel de medios» del <a href=\"#archivo\">archivo</a>."])
      +s("Neutralidad",["Se aplica la misma vara a todos los partidos y medios. Cuando los especialistas no están de acuerdo se presentan las posturas, no un veredicto. Pyxis no recomienda votar a nadie. Los cálculos propios se marcan como «cálculo propio» y nunca sustituyen al dato oficial."])
      +s("Herramientas y cálculos",["Cada gráfica tiene un desplegable «Cómo se calcula y cómo leerla» con su método, cómo interpretarla y sus avisos. Las versiones «descontada la inflación» usan la inflación media anual (IPCA) de Eurostat. Las calculadoras dicen sus supuestos y lo que no pueden calcular."])
      +s("Código y datos abiertos",["El código está en <a href=\"https://github.com/Ulf3xxx/pyxis\" target=\"_blank\" rel=\"noopener\">github.com/Ulf3xxx/pyxis</a> con licencia AGPL. Las series de los indicadores se pueden descargar en CSV, con su fuente, en <a href=\""+CSV_URL.replace("blob","tree")+"\" target=\"_blank\" rel=\"noopener\">datos/espana-2018-2026</a>."])
      +s("Privacidad",["Pyxis no añade cookies, publicidad ni analítica propias. Las preferencias, como el filtro elegido, se guardan solo en tu navegador. La página funciona dentro de Claude, que tiene su propia política de privacidad."]);
  }
  function vistaIRPF(){
    $("#edicion").innerHTML='<a class="back" href="#herramientas">← Herramientas</a>'+IRPF_HTML+'<p class="thin" style="margin-top:18px">Versión para compartir, sin iniciar sesión: <a href="'+IRPF_SUELTA+'" target="_blank" rel="noopener">calculadora independiente</a>.</p>';
    if(typeof montarIRPF==="function") montarIRPF();
  }
  function vistaIndicadores(){
    const S=ESP_DATOS, box=$("#edicion");
    let h=cabecera(["herramientas","Herramientas"],"Pyxis · Herramientas · Explorador","Explorador de indicadores","España frente a la media de la UE-27 en 27 indicadores de Eurostat. Elige uno para ver su evolución, cómo se calcula y cómo leerlo.");
    if(!S||!S.series){ box.innerHTML=h+'<div class="state"><h2>Cargando los datos…</h2></div>'; return; }
    if(!S.series[EXP_SEL]) EXP_SEL="paro";
    const fila=arr(S.tabla).find(r=>r.id===EXP_SEL);
    h+='<div class="exp"><nav class="expl" aria-label="Indicadores"><select class="expsel" aria-label="Elige un indicador">'+IND_GRUPOS.map(([g,ids])=>'<optgroup label="'+esc(g)+'">'+ids.filter(i=>S.series[i]).map(i=>'<option value="'+i+'"'+(i===EXP_SEL?' selected':'')+'>'+esc(S.series[i].titulo)+'</option>').join("")+'</optgroup>').join("")+'</select>'
      +IND_GRUPOS.map(([g,ids])=>'<div class="expg"><h3>'+esc(g)+'</h3>'+ids.filter(i=>S.series[i]).map(i=>'<button type="button" data-ind="'+i+'" aria-pressed="'+(i===EXP_SEL)+'">'+esc(S.series[i].titulo)+'</button>').join("")+'</div>').join("")+'</nav>'
      +'<div class="expv">'+chartHTML(EXP_SEL,S)+(fila?tablaInd([fila]):'')
      +'<p class="src"><a href="'+CSV_URL+encodeURIComponent(EXP_SEL)+'.csv" target="_blank" rel="noopener">Descargar los datos (CSV)</a><a href="'+CSV_URL.replace("blob","tree")+'" target="_blank" rel="noopener">Todas las series</a></p></div></div>';
    box.innerHTML=h; activarGraficas(box);
    const elegir=v=>{ EXP_SEL=v; try{ localStorage.setItem("pyx-ind",v); }catch(e){} shownId=null; route(); };
    box.querySelectorAll("[data-ind]").forEach(b=>b.addEventListener("click",()=>elegir(b.dataset.ind)));
    const sel=box.querySelector(".expsel"); if(sel) sel.addEventListener("change",()=>elegir(sel.value));
  }
  const VISTAS={herramientas:[vistaHerramientas,"herramientas","Herramientas"],especiales:[vistaEspeciales,"especiales","Especiales"],metodo:[vistaMetodo,"metodo","Datos y método"],irpf:[vistaIRPF,"herramientas","Calculadora del IRPF"],indicadores:[vistaIndicadores,"herramientas","Explorador de indicadores"]};
  function marcaNav(k){ document.querySelectorAll(".topnav [data-tn]").forEach(a=>{ if(a.dataset.tn===k) a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current"); }); }
