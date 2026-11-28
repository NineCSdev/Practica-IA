const origenes = document.getElementById("origen");
const destinos = document.getElementById("destino");
const botonBuscar = document.getElementById("buscar");
const resultado = document.getElementById("resultado");
const listaEstaciones = document.getElementById("listaestaciones");/* cambiado 'estaciones' a 'listaestaciones' para el desplegable*/
const capaBuses = document.getElementById("capa-buses");
const capaLineas = document.getElementById("capa-lineas");
const capaRuta = document.getElementById("capa-ruta");
const capaEstaciones = document.getElementById("capa-estaciones");
const capaEtiquetas = document.getElementById("capa-etiquetas");
const nombres = [];
const posiciones = {};
const circulos = {};

async function cargarEstaciones() {
  const resp = await fetch("/api/estaciones")
  const estaciones = await resp.json();

  for(const nombre of estaciones){
    if(!nombre.endsWith("_P")) continue;
    const limpio = nombre.slice(0,-2);
    nombres.push(limpio);
    const opcionest = new Option("",limpio);
    opcionest.value = limpio;
    listaEstaciones.appendChild(opcionest);
  }
}

function crear(tipo, atributos){
  const elemento = document.createElementNS("http://www.w3.org/2000/svg", tipo);
  for(const clave in atributos){
    elemento.setAttribute(clave, atributos[clave]);
  }
  return elemento;
}

async function cargarMapa() {
  const resp = await fetch("/api/mapa");
  const datos = await resp.json();

  const nodos = datos.estaciones.concat(datos.buses, datos.intermedios);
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

  const dibujadas = new Set();
  for(const a of datos.aristasB){
    const clave = [a.desde, a.hasta].sort().join("|");
    if(dibujadas.has(clave)) continue;
    dibujadas.add(clave);
    const p1 = posiciones[a.desde];
    const p2 = posiciones[a.hasta];
    capaBuses.appendChild(crear("line", { class: "tramo bus", x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y }));
  }

  const lineasEstacion = {};
  for(const id in datos.lineas){
    const puntos = datos.lineas[id].paradas.map(p => posiciones[p].x + "," + posiciones[p].y).join(" ");
    capaLineas.appendChild(crear("polyline", { class: "tramo " + id.toLowerCase(), points: puntos }));
    for(const parada of datos.lineas[id].paradas){
      const base = parada.replace(/ L\d$/, "");
      if(!lineasEstacion[base]) lineasEstacion[base] = [];
      lineasEstacion[base].push(id.toLowerCase());
    }
  }

  for(const p of datos.intermedios){
    const nombre = p.nombre.slice(0,-2);
    const lineas = lineasEstacion[nombre] || [];
    const circulo = crear("circle", { class: lineas.length === 1 ? "estacion " + lineas[0] : "estacion", cx: posiciones[p.nombre].x, cy: posiciones[p.nombre].y, r: 7 });
    const titulo = crear("title", {});
    titulo.textContent = nombre;
    circulo.appendChild(titulo);
    circulo.addEventListener("click", () => elegirEstacion(nombre));
    capaEstaciones.appendChild(circulo);
    circulos[nombre] = circulo;
  }
}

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

function marcar(){
  capaEtiquetas.replaceChildren();
  for(const nombre in circulos){
    const circulo = circulos[nombre];
    circulo.classList.toggle("sel-origen", nombre === origenes.value);
    circulo.classList.toggle("sel-destino", nombre === destinos.value);
    if(circulo.classList.contains("sel-origen") || circulo.classList.contains("sel-destino") || circulo.classList.contains("en-ruta")){
      const texto = crear("text", { class: "etiqueta", x: Number(circulo.getAttribute("cx")) + 12, y: Number(circulo.getAttribute("cy")) - 10 });
      texto.textContent = nombre;
      capaEtiquetas.appendChild(texto);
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

function dibujarRuta(camino){
  limpiarRuta();

  for(let i = 0; i < camino.length - 1; i++){
    const a = posiciones[camino[i]];
    const b = posiciones[camino[i + 1]];
    if(a.x === b.x && a.y === b.y) continue;
    const bus = camino[i].endsWith("_B") && camino[i + 1].endsWith("_B");
    capaRuta.appendChild(crear("line", { class: bus ? "tramo-ruta bus" : "tramo-ruta", x1: a.x, y1: a.y, x2: b.x, y2: b.y }));
  }

  for(const nodo of camino){
    const circulo = circulos[nodo.replace(/_[BP]$/, "").replace(/ L\d$/, "")];
    if(circulo) circulo.classList.add("en-ruta");
  }
  marcar();
}

function limpiarCamino(camino){
  const pasos = [];
  for(const nodo of camino){
    if(nodo.endsWith("_P")) continue;
    let nombre = nodo.replace(/ L\d$/, "");
    if(nodo.endsWith("_B")) nombre = nombre.slice(0,-2) + " (Bus)";
    if(pasos[pasos.length - 1] !== nombre) pasos.push(nombre);
  }
  return pasos.join(" -> ");
}

botonBuscar.addEventListener("click", async () => {
  if (!origenes.value || !destinos.value) {
    resultado.textContent = "Elige origen y destino";
    return;
  }

  const origen = buscarNombre(origenes.value);
  const destino = buscarNombre(destinos.value);

  if (!origen || !destino) {
    resultado.textContent = "Estación no encontrada, elígela de la lista";
    return;
  }
  if (origen === destino) {
    resultado.textContent = "El origen y el destino tienen que ser distintos"; // TODO: Igual no permitir que los dos sean iguales en vez de mostrar esto
    return;
  }

  origenes.value = origen;
  destinos.value = destino;
  marcar();

  const params = new URLSearchParams({ origen: origen + "_P", destino: destino + "_P" });
  const resp = await fetch(`/api/ruta?${params}`);

  if (!resp.ok) {
    limpiarRuta();
    resultado.textContent = "Ruta no encontrada";
    return;
  }

  const datos = await resp.json();   // { camino: [...], coste: segundos }
  dibujarRuta(datos.camino);
  resultado.textContent =
    `${limpiarCamino(datos.camino)} (${Math.round(datos.coste/60)} min)`;
});

origenes.addEventListener("input", marcar);
destinos.addEventListener("input", marcar);

function reloj() {
  const now = new Date();
  const horamej= now.toLocaleTimeString('es-MX', { timeZone: 'America/Monterrey', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  document.querySelector('.reloj').textContent = horamej;
}

cargarEstaciones();
cargarMapa();
reloj();
setInterval(reloj, 1000);
