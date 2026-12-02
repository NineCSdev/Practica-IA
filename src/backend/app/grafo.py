import json
from pathlib import Path

# Nodos del grafo: "<lugar>/calle", "<lugar>/bus" y "<lugar>/<linea>" (andén, p. ej. "cuauhtemoc/L1")
METRO, BUS, CALLE = 0, 1, 2

def partes(nodo: str) -> tuple[str, str]:
    """"cuauhtemoc/L1" -> ("cuauhtemoc", "L1")"""
    lugar, tipo = nodo.split("/")
    return lugar, tipo

def cargar_grafo(accesibilidad) -> tuple[dict,dict]:
    """
    Lee metro.json y genera el grafo. Devuelve (grafo, coords).
    grafo: {nodo: {vecino: peso_seg}}
    coords: {nodo: (tipo,(lat, lon))} con tipo METRO, BUS o CALLE
    Con accesibilidad, en los lugares no accesibles no se puede entrar ni salir del andén.
    El bus y los caminos a pie se pueden usar siempre.
    """
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    lugares = datos["lugares"]
    conexiones = datos["conexiones"]
    grafo = {}
    coords = {}
    andenes = {lugar: [] for lugar in lugares}
    con_bus = set()

    def añadir_nodo(nodo, tipo):
        if nodo not in grafo:
            grafo[nodo] = {}
            lugar = lugares[partes(nodo)[0]]
            coords[nodo] = (tipo, (lugar["lat"], lugar["lon"]))

    def añadir_arista(desde, hasta, peso, t_simetrico=False):
        # TODO: si dos lineas de bus hacen el mismo tramo, nos quedamos con la ultima, esto habria que cambiarlo o aceptarlo como una limitacion
        grafo[desde][hasta] = peso
        if t_simetrico:
            grafo[hasta][desde] = peso

    for lugar in lugares:
        añadir_nodo(f"{lugar}/calle", CALLE)

    # metro y bus
    for id_linea, linea in datos["lineas"].items():
        paradas = linea["paradas"]
        if linea["modo"] == "metro":
            for lugar in paradas:
                añadir_nodo(f"{lugar}/{id_linea}", METRO)
                andenes[lugar].append(f"{lugar}/{id_linea}")
            for i, tiempo in enumerate(linea["tiempos"]):
                añadir_arista(f"{paradas[i]}/{id_linea}", f"{paradas[i+1]}/{id_linea}", tiempo, t_simetrico=True)
        else:
            for lugar in paradas:
                añadir_nodo(f"{lugar}/bus", BUS)
                con_bus.add(lugar)
            # vuelta[i] es el tramo i recorrido al revés; null(None) si ese tramo no existe
            for i in range(len(paradas)-1):
                if linea["ida"][i] is not None:
                    añadir_arista(f"{paradas[i]}/bus", f"{paradas[i+1]}/bus", linea["ida"][i])
                if linea["vuelta"][i] is not None:
                    añadir_arista(f"{paradas[i+1]}/bus", f"{paradas[i]}/bus", linea["vuelta"][i])

    # conexiones dentro de cada lugar
    for lugar, info in lugares.items():
        calle = f"{lugar}/calle"
        bus = f"{lugar}/bus"
        anden_bloqueado = accesibilidad and not info["accesible"]

        if lugar in con_bus:
            añadir_arista(calle, bus, conexiones["calle_bus"])
            añadir_arista(bus, calle, conexiones["calle"])

        # conectar los transbordos, salida a calle y a bus
        for anden in andenes[lugar]:
            for otro in andenes[lugar]:
                if otro != anden:
                    añadir_arista(anden, otro, conexiones["transbordo_metro"], t_simetrico=True)
            if not anden_bloqueado:
                añadir_arista(calle, anden, conexiones["calle_anden"])
                añadir_arista(anden, calle, conexiones["calle"])
                if lugar in con_bus:
                    añadir_arista(bus, anden, conexiones["bus_a_metro"])
                    añadir_arista(anden, bus, conexiones["metro_a_bus"])

    # conexiones por la calle (para evitar que algunas estaciones no sean alcanzables)
    for desde, hasta, tiempo in datos["caminos"]:
        añadir_arista(f"{desde}/calle", f"{hasta}/calle", tiempo, t_simetrico=True)

    return grafo, coords


def cargar_nombres() -> dict:
    """Devuelve {id_lugar: nombre}, nombre siendo el nombre del lugar para el usuario."""
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    return {lugar: info["nombre"] for lugar, info in datos["lugares"].items()}

def cargar_mapa() -> dict:
    """
    Devuelve los datos para dibujar el mapa del frontend:
    {
      "estaciones": [{"nombre", "lat", "lon", "lineas": ["L1", ...]}],  (lineas vacio = solo bus)
      "lineas": {"L1": [nombre, nombre, ...]},                          paradas en orden
      "buses": [[nombre, nombre], ...]                                  tramos de bus sin repetir
    }
    """
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    lugares = datos["lugares"]

    lineas = {}
    lineas_lugar = {lugar: [] for lugar in lugares}
    buses = []
    vistos = set()
    for id_linea, linea in datos["lineas"].items():
        paradas = linea["paradas"]
        if linea["modo"] == "metro":
            lineas[id_linea] = [lugares[parada]["nombre"] for parada in paradas]
            for parada in paradas:
                lineas_lugar[parada].append(id_linea)
        else:
            for i in range(len(paradas)-1):
                if linea["ida"][i] is None and linea["vuelta"][i] is None:
                    continue
                tramo = tuple(sorted((lugares[paradas[i]]["nombre"], lugares[paradas[i+1]]["nombre"])))
                if tramo not in vistos:
                    vistos.add(tramo)
                    buses.append(list(tramo))

    estaciones = []
    for lugar, info in lugares.items():
        estaciones.append({"nombre": info["nombre"], "lat": info["lat"], "lon": info["lon"], "lineas": lineas_lugar[lugar]})

    return {"estaciones": estaciones, "lineas": lineas, "buses": buses}
