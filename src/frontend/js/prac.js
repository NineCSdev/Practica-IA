const origenes = document.getElementById("origen");
const destinos = document.getElementById("destino");
const botonBuscar = document.getElementById("buscar");
const resultado = document.getElementById("resultado");
const listaEstaciones = document.getElementById("listaestaciones");/* cambiado 'estaciones' a 'listaestaciones' para el desplegable*/
const capaBuses = document.getElementById("capa-buses");
const capaBordeBuses = document.getElementById("capa-borde-buses");
const capaLineas = document.getElementById("capa-lineas");
const capaRuta = document.getElementById("capa-ruta");
const capaEstaciones = document.getElementById("capa-estaciones");
const capaEtiquetas = document.getElementById("capa-etiquetas");
const check_accesibilidad = document.getElementById("accesible")
//todo esto es para hacer referencias
const nombres = [];
const posiciones = {};
const circulos = {};
const etiquetas = {};/*los nombres visibles */
const ajustes = {
  "Edison": { dx: 6, dy: -10, giro: 40 },
  "Central": { dx: 6, dy: -10, giro: 40 },
  "Cuauhtémoc": { dx: 6, dy: -10, giro: 40 },
  "Del Golfo": { dx: 6, dy: -10, giro: 40 },
  "Félix U. Gómez": { dx: 2, dy: 18, giro: -40 },
  "Parque Fundidora": { dx: 2, dy: 18, giro: -40 },
  "Y Griega": { dx: 2, dy: 18, giro: -40 },
  "Eloy Cavazos": { dx: 2, dy: 18, giro: -40 },
  "Lerdo de Tejeda": { dx: 2, dy: 18, giro: -40 },
  "Exposición": { dx: 2, dy: 18, giro: -40 },
  "Alameda": { dx: -12, dy: 4, anchor: "end" },
  "Fundadores": { dx: -12, dy: 4, anchor: "end" },
  "Colonia Obrera": { dx: -12, dy: 4, anchor: "end" },
  "Santa Lucía": { dx: 12, dy: 16 },
  "Colonia Moderna": { dx: 12, dy: 18 },
  "Padre Mier": { dx: -12, dy: 18, anchor: "end" },
  "General I. Zaragoza": { dx: -6, dy: 26, anchor: "start" }
};//esto son giros para q los nombres de las estaciones se vean bien
const botonLimpiar = document.getElementById("limpiar");

async function cargarEstaciones() {
  const resp = await fetch("/api/estaciones")
  const estaciones = await resp.json();

  for(const nombre of estaciones){
    nombres.push(nombre);
    listaEstaciones.appendChild(new Option(nombre));
  }
}//esta función pide las estaciones al backend y las mete en el selector de or y dest

function crear(tipo, atributos){
  const elemento = document.createElementNS("http://www.w3.org/2000/svg", tipo);
  for(const clave in atributos){
    elemento.setAttribute(clave, atributos[clave]);
  }
  return elemento;
}

//esto va a crear elementos del mapa, las líneas, las estaciones etc
async function cargarMapa() {
  const resp = await fetch("/api/mapa");
  const datos = await resp.json(); // { estaciones: [{nombre, lat, lon, lineas}], lineas: {L1: [nombres]}, buses: [[a, b]] }

  const nodos = datos.estaciones;
  const lats = nodos.map(n => n.lat);
  const lons = nodos.map(n => n.lon);
  const latMin = Math.min(...lats);
  const latMax = Math.max(...lats);
  const lonMin = Math.min(...lons);
  const lonMax = Math.max(...lons);

  const factor = Math.cos(((latMin + latMax) / 2) * Math.PI / 180);
  const escala = Math.min(600 / ((lonMax - lonMin) * factor), 600 / (latMax - latMin));

  for(const n of nodos){
    posiciones[n.nombre] = {
      x: 50 + (n.lon - lonMin) * factor * escala,
      y: 50 + (latMax - n.lat) * escala
    };
  }
  //tramos de bus
  for(const [desde, hasta] of datos.buses){
    const p1 = posiciones[desde];
    const p2 = posiciones[hasta];
    capaBordeBuses.appendChild(crear("line", { class: "borde bus", x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y }))
    capaBuses.appendChild(crear("line", { class: "tramo bus", x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y }));
  }
  //líneas de metro
  for(const id in datos.lineas){
    const puntos = datos.lineas[id].map(p => posiciones[p].x + "," + posiciones[p].y).join(" ");
    capaLineas.appendChild(crear("polyline", { class: "tramo " + id.toLowerCase(), points: puntos }));
  }
  //estaciones
  for(const estacion of datos.estaciones){
    const nombre = estacion.nombre;
    const clase = estacion.lineas.length === 1 ? "estacion " + estacion.lineas[0].toLowerCase() : "estacion";
    const circulo = crear("circle", { class: clase, cx: posiciones[nombre].x, cy: posiciones[nombre].y, r: 7 });
    const titulo = crear("title", {});
    titulo.textContent = nombre;
    circulo.appendChild(titulo);
    circulo.addEventListener("click", () => elegirEstacion(nombre));
    capaEstaciones.appendChild(circulo);
    circulos[nombre] = circulo;

    const a = { dx: 12, dy: -12, anchor: "start", ...ajustes[nombre] };
    const x = posiciones[nombre].x + a.dx;
    const y = posiciones[nombre].y + a.dy;
    const atributosTexto = { class: "etiqueta", x: x, y: y, "text-anchor": a.anchor };
    if(a.giro) atributosTexto.transform = `rotate(${-a.giro} ${x} ${y})`;
    const texto = crear("text", atributosTexto);
    texto.textContent = nombre;
    /*texto.addEventListener("click", () => elegirEstacion(nombre));/*Para que se pueda clickar el nombre también*/
    for(const elemento of [circulo, texto]){
      elemento.addEventListener("mouseenter", () => { circulo.classList.add("hover"); texto.classList.add("hover"); });
      elemento.addEventListener("mouseleave", () => { circulo.classList.remove("hover"); texto.classList.remove("hover"); });
    }
    capaEtiquetas.appendChild(texto);
    etiquetas[nombre] = texto;
    
  }
}
//esto es para que se pueda elegir desde el mapa las estaciones
function elegirEstacion(nombre){
  if(!origenes.value){
    origenes.value = nombre;
  } else if(!destinos.value){
    if(nombre === origenes.value) return;
    destinos.value = nombre;
  } else {
    origenes.value = nombre;
    destinos.value = "";
    limpiarRuta();
  }
  marcar();
}

function marcar(){/*Ya no los escribe si se seleccionan, ahora los resalta, porque ya estaban escritos*/
  for(const nombre in circulos){
    const circulo = circulos[nombre];
    circulo.classList.toggle("sel-origen", nombre === origenes.value);
    circulo.classList.toggle("sel-destino", nombre === destinos.value);
    for(const clase of ["sel-origen", "sel-destino", "en-ruta"]){
      etiquetas[nombre].classList.toggle(clase, circulo.classList.contains(clase));
    }
    if(circulo.classList.contains("sel-destino") || circulo.classList.contains("sel-origen") ){//para que no se superpongan las no seleccionadas
      capaEtiquetas.appendChild(etiquetas[nombre]);
    }
  }
}

function buscarNombre(texto){
  const normal = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  return nombres.find(n => normal(n) === normal(texto));
}

function limpiarRuta(){
  capaRuta.replaceChildren();
  for(const nombre in circulos){
    circulos[nombre].classList.remove("en-ruta");
  }
  marcar();
}
//pinta laa ruta en el mapa
function dibujarRuta(ruta){
  limpiarRuta();

  for(const t of ruta.tramos){
    const a = posiciones[t.desde];
    const b = posiciones[t.hasta];
    capaRuta.appendChild(crear("line", { class: t.tipo === "bus" ? "tramo-ruta bus" : "tramo-ruta", x1: a.x, y1: a.y, x2: b.x, y2: b.y }));
  }

  for(const nombre of ruta.camino){
    if(circulos[nombre]) circulos[nombre].classList.add("en-ruta");
  }
  marcar();
}
//en la parte de la derecha se pone la ruta q resulta en texto
function limpiarCamino(ruta){
  const nombres = {bus:"Bus",pie:"Calle"};
  const lineas = [];
  let inicio;
  let contadorParadas = 0;

  for(let i = 0;i<ruta.tramos.length;i++){
    const tramo = ruta.tramos[i];
    const grupo = tramo.linea ?? tramo.tipo;

    if(contadorParadas === 0) inicio = tramo.desde;
    contadorParadas++;

    const siguiente = ruta.tramos[i+1];
    if(!siguiente || (siguiente.linea ?? siguiente.tipo) !== grupo){
      const medio = nombres[grupo] ?? grupo;
      const palabra = contadorParadas === 1 ? ``: `(${contadorParadas} paradas)`;
      lineas.push(`${medio}: ${inicio} -> ${tramo.hasta} ${palabra}`);
      if(siguiente) lineas.push(`Transbordo en ${tramo.hasta}`);
      contadorParadas = 0;
    }
  }
  return lineas.join("\n");
}
//se busca la ruta y comprueba estaciones
botonBuscar.addEventListener("click", async () => {
  if (!origenes.value || !destinos.value) {
    resultado.textContent = "Elige origen y destino";
    return;
  }

  const origen = buscarNombre(origenes.value);
  const destino = buscarNombre(destinos.value);
  const accesibilidad = check_accesibilidad.checked;

  if (!origen || !destino) {
    resultado.textContent = "Estación no encontrada, elígela de la lista";
    return;
  }
  if (origen === destino) {
    resultado.textContent = "El origen y el destino tienen que ser distintos";
    return;
  }

  origenes.value = origen;
  destinos.value = destino;
  marcar();

  const params = new URLSearchParams({ origen, destino, accesibilidad });
  const resp = await fetch(`/api/ruta?${params}`);

  if (!resp.ok) {
    limpiarRuta();
    resultado.textContent = "Ruta no encontrada";
    return;
  }

  const datos = await resp.json();   // { camino: [nombres], tramos: [{desde, hasta, tipo, linea}], coste: segundos }
  dibujarRuta(datos);
  resultado.textContent =`${limpiarCamino(datos)}\nTotal: ${Math.round(datos.coste/60)} min`;
});

botonLimpiar.addEventListener("click", () => {/*Para limpiar el selector */
  origenes.value = "";
  destinos.value = "";
  check_accesibilidad.checked = false;
  resultado.textContent = "";
  limpiarRuta();
});

origenes.addEventListener("input", marcar);
destinos.addEventListener("input", marcar);

//reloj de la hora de monnterrey
function reloj() {
  const now = new Date();
  const horamej= now.toLocaleTimeString('es-MX', { timeZone: 'America/Monterrey', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  document.querySelector('.reloj').textContent = horamej;
}
//carga todo en la página
cargarEstaciones();
cargarMapa();
reloj();
setInterval(reloj, 1000);
