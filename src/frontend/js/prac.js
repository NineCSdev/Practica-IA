const origenes = document.getElementById("origen");
const destinos = document.getElementById("destino");
const botonBuscar = document.getElementById("buscar");
const resultado = document.getElementById("resultado");
const listaEstaciones = document.getElementById("listaestaciones");
async function cargarEstaciones() {
  const resp = await fetch("/api/estaciones")
  const estaciones = await resp.json();

  for(const nombre of estaciones){
    const opcionest = new Option("",nombre);
    opcionest.value = nombre;
    listaEstaciones.appendChild(opcionest);
  }
}

botonBuscar.addEventListener("click", async () => {
  const origen = origenes.value;
  const destino = destinos.value;

  if (!origen || !destino) {
    resultado.textContent = "Elige origen y destino";
    return;
  }
  if (origen === destino) {
    resultado.textContent = "El origen y el destino tienen que ser distintos"; // TODO: Igual no permitir que los dos sean iguales en vez de mostrar esto
    return;
  }

  const params = new URLSearchParams({ origen, destino });
  const resp = await fetch(`/api/ruta?${params}`);

  if (!resp.ok) {
    resultado.textContent = "Ruta no encontrada";
    return;
  }

  const datos = await resp.json();   // { camino: [...], coste: segundos }
  resultado.textContent =
    `${datos.camino.join(" -> ")} (${Math.round(datos.coste/60)} min)`;
});

function reloj() {
  const now = new Date();
  const horamej= now.toLocaleTimeString('es-MX', { timeZone: 'America/Monterrey', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  document.querySelector('.reloj').textContent = horamej;
}

cargarEstaciones();
reloj();
setInterval(reloj, 1000);