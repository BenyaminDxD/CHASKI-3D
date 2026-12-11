# ============================================================
# RUTAS — Busqueda del camino mas rapido con Dijkstra
# Universidad Nacional del Altiplano — Programacion Orientada a Objetos
# ============================================================
#
# MODELO: la region Puno se representa como un GRAFO PONDERADO.
#   - Nodos: pueblos y cruces de la red vial (red_vial_nodos.csv),
#     los lugares turisticos y, en cada consulta, la ubicacion del usuario.
#   - Aristas: carreteras (red_vial_aristas.csv), rutas en lancha por
#     el lago Titicaca y caminos de acceso a cada lugar.
#   - Peso de cada arista: TIEMPO de viaje en minutos
#       km   = distancia Haversine (linea recta) x factor de sinuosidad
#       min  = km / velocidad promedio del tipo de via x 60
#
# ALGORITMO: Dijkstra (Edsger W. Dijkstra, 1959) con cola de prioridad (heapq).
#   Expande siempre el nodo con menor g(n) = tiempo acumulado desde el origen.
#   Como todos los pesos (minutos) son positivos, cuando un nodo sale de la
#   cola su tiempo ya es el minimo posible; al sacar el destino, la ruta que
#   devuelve Dijkstra es la mas rapida posible.
# ============================================================

import csv
import heapq
import math
from dataclasses import dataclass, field
from functools import lru_cache
from urllib.parse import quote

# Velocidad promedio (km/h) y factor de sinuosidad de cada tipo de via
VELOCIDAD_KMH = {"urbana": 20, "asfaltada": 60, "afirmada": 30, "acceso": 25, "lancha": 15}
SINUOSIDAD = {"urbana": 1.3, "asfaltada": 1.25, "afirmada": 1.35, "acceso": 1.4, "lancha": 1.1}
RADIO_TIERRA_KM = 6371.0


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Distancia en linea recta (km) entre dos puntos GPS sobre la Tierra."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * RADIO_TIERRA_KM * math.asin(math.sqrt(a))


def formato_tiempo(minutos: float) -> str:
    """95.4 -> '1 h 35 min'."""
    m = int(round(minutos))
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


# ─────────────────────────────────────────────────────────────
# ESTRUCTURAS DEL GRAFO
# ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Nodo:
    clave: str
    nombre: str
    lat: float
    lon: float
    tipo: str = "pueblo"                           # pueblo / puerto / lugar / origen


@dataclass(frozen=True)
class Arista:
    destino: str                                   # clave del nodo vecino
    km: float
    minutos: float                                 # PESO que usa Dijkstra
    tipo: str                                      # asfaltada / afirmada / lancha / acceso / urbana


class Grafo:
    """Grafo no dirigido con lista de adyacencia: {clave: [Arista, ...]}."""

    def __init__(self):
        self._nodos = {}
        self._adyacencia = {}

    def agregar_nodo(self, nodo: Nodo):
        self._nodos[nodo.clave] = nodo
        self._adyacencia.setdefault(nodo.clave, [])

    def conectar(self, a: str, b: str, tipo: str):
        """Agrega la arista a <-> b calculando km y minutos segun el tipo de via."""
        na, nb = self._nodos[a], self._nodos[b]
        km = haversine_km(na.lat, na.lon, nb.lat, nb.lon) * SINUOSIDAD[tipo]
        minutos = km / VELOCIDAD_KMH[tipo] * 60
        self._adyacencia[a].append(Arista(b, km, minutos, tipo))
        self._adyacencia[b].append(Arista(a, km, minutos, tipo))

    def nodo(self, clave: str) -> Nodo:
        return self._nodos[clave]

    def vecinos(self, clave: str) -> list:
        return self._adyacencia.get(clave, [])

    def nodos(self, tipo: str = None) -> list:
        return [n for n in self._nodos.values() if tipo is None or n.tipo == tipo]

    def __contains__(self, clave):
        return clave in self._nodos

    @property
    def total_aristas(self) -> int:
        return sum(len(v) for v in self._adyacencia.values()) // 2

    def mas_cercanos(self, lat, lon, tipos, k=1) -> list:
        """Los k nodos de los tipos indicados mas cercanos a un punto."""
        candidatos = [n for n in self._nodos.values() if n.tipo in tipos]
        candidatos.sort(key=lambda n: haversine_km(lat, lon, n.lat, n.lon))
        return candidatos[:k]


class GrafoConOrigen(Grafo):
    """Vista del grafo base que agrega un nodo 'origen' temporal (la ubicacion
    del usuario) SIN modificar el grafo compartido entre consultas.
    Ejemplo de HERENCIA: sobrescribe nodo() y vecinos()."""

    def __init__(self, base: Grafo, origen: Nodo, aristas_origen: list, extras=()):
        super().__init__()
        self._base = base
        self._temporales = {}                                    # clave -> nodo temporal
        self._salientes = {}                                     # nodo temporal -> sus aristas
        self._entrantes = {}                                     # vecino -> nodo temporal (no dirigido)
        # extras: otros nodos temporales, ej. un punto que marco el usuario como destino
        for nodo, aristas in [(origen, aristas_origen), *extras]:
            self._temporales[nodo.clave] = nodo
            self._salientes[nodo.clave] = list(aristas)
        for clave, aristas in list(self._salientes.items()):
            for a in aristas:
                inversa = Arista(clave, a.km, a.minutos, a.tipo)
                if a.destino in self._salientes:                 # temporal -> temporal
                    self._salientes[a.destino].append(inversa)
                else:
                    self._entrantes.setdefault(a.destino, []).append(inversa)

    def nodo(self, clave):
        return self._temporales.get(clave) or self._base.nodo(clave)

    def vecinos(self, clave):
        if clave in self._salientes:
            return self._salientes[clave]
        return self._base.vecinos(clave) + self._entrantes.get(clave, [])


# ─────────────────────────────────────────────────────────────
# ALGORITMO DE BUSQUEDA: DIJKSTRA
# ─────────────────────────────────────────────────────────────

@dataclass
class ResultadoRuta:
    camino: list = field(default_factory=list)     # [Nodo, ...] del inicio al fin
    tramos: list = field(default_factory=list)     # [(Nodo, Nodo, Arista), ...]
    minutos: float = 0.0
    km: float = 0.0

    @property
    def encontrado(self) -> bool:
        return bool(self.camino)


class Dijkstra:
    """Camino mas rapido con Dijkstra: saca de la cola de prioridad el nodo
    con menor tiempo acumulado g(n) y relaja sus aristas, sin estimaciones:
    explora en todas las direcciones hasta llegar al destino."""

    def buscar(self, grafo, inicio: str, fin: str) -> ResultadoRuta:
        g = {inicio: 0.0}                          # mejor tiempo conocido a cada nodo
        previo = {inicio: (None, None)}            # nodo -> (nodo anterior, arista usada)
        cola = [(0.0, 0, inicio)]                 # (tiempo acumulado, desempate, nodo)
        cerrados, contador = set(), 1

        while cola:
            _, _, actual = heapq.heappop(cola)
            if actual in cerrados:                 # entrada vieja de la cola
                continue
            cerrados.add(actual)
            if actual == fin:                      # llegamos: el camino es optimo
                break
            for arista in grafo.vecinos(actual):
                nuevo = g[actual] + arista.minutos # relajacion de la arista
                if nuevo < g.get(arista.destino, math.inf):
                    g[arista.destino] = nuevo
                    previo[arista.destino] = (actual, arista)
                    heapq.heappush(cola, (nuevo, contador, arista.destino))
                    contador += 1

        resultado = ResultadoRuta()
        if fin in previo:                          # reconstruye el camino hacia atras
            claves, tramos, nodo = [], [], fin
            while nodo is not None:
                claves.append(nodo)
                anterior, arista = previo[nodo]
                if anterior is not None:
                    tramos.append((grafo.nodo(anterior), grafo.nodo(nodo), arista))
                nodo = anterior
            resultado.camino = [grafo.nodo(c) for c in reversed(claves)]
            resultado.tramos = list(reversed(tramos))
            resultado.minutos = g[fin]
            resultado.km = sum(a.km for _, _, a in resultado.tramos)
        return resultado


# ─────────────────────────────────────────────────────────────
# PLANIFICADOR: arma el grafo de Puno y responde consultas
# ─────────────────────────────────────────────────────────────

def es_isla(nombre: str, subtipo: str = "") -> bool:
    """Los lugares en islas solo se alcanzan en lancha (Esteves tiene puente)."""
    n = nombre.lower()
    if "esteves" in n:
        return False
    return subtipo == "Islas" or any(p in n for p in ("isla", "uros", "archipi"))


class PlanificadorRutas:
    """Construye el grafo una sola vez y calcula rutas con Dijkstra."""

    CONEXIONES_ORIGEN = 3                          # pueblos a los que se conecta el usuario
    RADIO_REGION_KM = 60                           # mas lejos que esto del pueblo mas cercano = fuera de Puno
    PARTIDA_POR_DEFECTO = (-15.8402, -70.0280)     # Plaza de Armas de Puno
    PUERTOS_POR_ISLA = 2                           # puertos desde los que sale lancha a cada isla

    def __init__(self, ruta_nodos: str, ruta_aristas: str, lugares):
        self.grafo = Grafo()
        with open(ruta_nodos, encoding="utf-8-sig", newline="") as f:
            for fila in csv.DictReader(f):
                tipo = "puerto" if fila["puerto"].strip().lower() == "si" else "pueblo"
                self.grafo.agregar_nodo(Nodo(fila["clave"], fila["nombre"],
                                             float(fila["lat"]), float(fila["lon"]), tipo))
        with open(ruta_aristas, encoding="utf-8-sig", newline="") as f:
            for fila in csv.DictReader(f):
                self.grafo.conectar(fila["origen"], fila["destino"], fila["tipo"])

        self.agregar_lugares(lugares)

    def agregar_lugares(self, lugares, prefijo: str = ""):
        """Cada lugar es una HOJA del grafo: se une a su pueblo mas cercano por
        un camino de acceso, o a los puertos mas cercanos en lancha si es isla.
        `prefijo` separa claves de otras tablas (ej. 'g_' para gastronomia)."""
        for lugar in lugares:
            if lugar.lat is None or lugar.lon is None:
                continue
            clave = "lugar:" + prefijo + lugar.clave
            if clave in self.grafo:                # ya estaba (clave repetida)
                continue
            self.grafo.agregar_nodo(Nodo(clave, lugar.nombre, lugar.lat, lugar.lon, "lugar"))
            if es_isla(lugar.nombre, getattr(lugar, "subtipo", "")):
                for puerto in self.grafo.mas_cercanos(lugar.lat, lugar.lon, {"puerto"},
                                                      self.PUERTOS_POR_ISLA):
                    self.grafo.conectar(clave, puerto.clave, "lancha")
            else:
                pueblo = self.grafo.mas_cercanos(lugar.lat, lugar.lon, {"pueblo", "puerto"})[0]
                self.grafo.conectar(clave, pueblo.clave, "acceso")

    def _grafo_con_origen(self, lat, lon, destino, extras=()):
        origen = Nodo("origen", "Tu ubicacion", lat, lon, "origen")
        temporales = {n.clave: n for n, _ in extras}
        aristas = []
        for p in self.grafo.mas_cercanos(lat, lon, {"pueblo", "puerto"}, self.CONEXIONES_ORIGEN):
            km = haversine_km(lat, lon, p.lat, p.lon) * SINUOSIDAD["acceso"]
            aristas.append(Arista(p.clave, km, km / VELOCIDAD_KMH["acceso"] * 60, "acceso"))
        d = temporales.get(destino) or self.grafo.nodo(destino)   # destino muy cerca: ir directo
        km = haversine_km(lat, lon, d.lat, d.lon) * SINUOSIDAD["acceso"]
        if km < 3 and not any(a.destino == destino for a in aristas):
            aristas.append(Arista(destino, km, km / VELOCIDAD_KMH["acceso"] * 60, "acceso"))
        return GrafoConOrigen(self.grafo, origen, aristas, extras)

    def calcular_a_punto(self, lat: float, lon: float, dlat: float, dlon: float,
                         nombre: str = "Tu lugar") -> dict:
        """Ruta mas rapida (Dijkstra) hasta un punto cualquiera, por ejemplo un
        lugar que el usuario marco en el mapa: el punto se agrega al grafo SOLO
        para esta consulta, unido a sus pueblos mas cercanos por caminos de acceso."""
        destino = Nodo("destino", nombre, dlat, dlon, "lugar")
        aristas = []
        for p in self.grafo.mas_cercanos(dlat, dlon, {"pueblo", "puerto"}, 2):
            km = haversine_km(dlat, dlon, p.lat, p.lon) * SINUOSIDAD["acceso"]
            aristas.append(Arista(p.clave, km, km / VELOCIDAD_KMH["acceso"] * 60, "acceso"))
        return self.calcular(lat, lon, None, extras=[(destino, aristas)], destino="destino")

    def calcular(self, lat: float, lon: float, clave_lugar: str, extras=(), destino=None) -> dict:
        """Ruta mas rapida (Dijkstra) desde (lat, lon) hasta el lugar."""
        destino = destino or "lugar:" + clave_lugar
        if not extras and destino not in self.grafo:
            return {"ok": False, "error": "Este lugar no tiene coordenadas para calcular la ruta."}
        cercano = self.grafo.mas_cercanos(lat, lon, {"pueblo", "puerto"})[0]
        fuera = haversine_km(lat, lon, cercano.lat, cercano.lon) > self.RADIO_REGION_KM
        if fuera:                                  # fuera de la region: se parte de Puno
            lat, lon = self.PARTIDA_POR_DEFECTO
        grafo = self._grafo_con_origen(lat, lon, destino, extras)
        ruta = Dijkstra().buscar(grafo, "origen", destino)
        if not ruta.encontrado:
            return {"ok": False, "error": "No se encontro un camino hacia este lugar."}
        return {
            "ok": True,
            "principal": ruta,
            "pasos": self._pasos(ruta),
            "url_maps": self._url_maps(ruta),
            "fuera_de_region": fuera,              # se calculo desde la Plaza de Armas de Puno
        }

    @staticmethod
    def _pasos(res: ResultadoRuta) -> list:
        """Une los tramos consecutivos del mismo tipo de via para listarlos."""
        etiquetas = {"asfaltada": "Carretera asfaltada", "afirmada": "Carretera afirmada",
                     "lancha": "Lancha por el lago", "acceso": "Camino de acceso",
                     "urbana": "Calles de la ciudad"}
        iconos = {"asfaltada": "directions_car", "afirmada": "terrain", "lancha": "directions_boat",
                  "acceso": "hiking", "urbana": "location_city"}
        pasos = []
        for a, b, arista in res.tramos:
            if pasos and pasos[-1]["tipo"] == arista.tipo:
                p = pasos[-1]
                p["hasta"], p["km"], p["min"] = b.nombre, p["km"] + arista.km, p["min"] + arista.minutos
            else:
                pasos.append({"tipo": arista.tipo, "via": etiquetas[arista.tipo], "icono": iconos[arista.tipo],
                              "desde": a.nombre, "hasta": b.nombre, "km": arista.km, "min": arista.minutos})
        for p in pasos:
            p["km_txt"], p["tiempo_txt"] = f"{p['km']:.1f} km", formato_tiempo(p["min"])
        return pasos

    @staticmethod
    def _url_maps(res: ResultadoRuta) -> str:
        """Google Maps con los pueblos de la ruta como paradas. Si hay lancha,
        el auto llega hasta el puerto de embarque."""
        nodos = []
        for a, b, arista in res.tramos:
            if arista.tipo == "lancha":            # Maps no traza lanchas: termina en el puerto
                if not nodos or nodos[-1] != a:
                    nodos.append(a)
                break
            nodos.append(b)
        origen, destino = res.camino[0], nodos[-1]
        paradas = [n for n in nodos[:-1] if n.tipo in ("pueblo", "puerto")][-8:]   # Maps admite pocas
        url = (f"https://www.google.com/maps/dir/?api=1&origin={origen.lat},{origen.lon}"
               f"&destination={destino.lat},{destino.lon}&travelmode=driving")
        if paradas:
            url += "&waypoints=" + quote("|".join(f"{n.lat},{n.lon}" for n in paradas))
        return url

    @lru_cache(maxsize=None)
    def desde_puno(self, clave_lugar: str):
        """(km, minutos) de la ruta mas rapida desde la Plaza de Armas de Puno;
        None si el lugar no esta en el grafo. Se calcula una vez por lugar."""
        destino = "lugar:" + clave_lugar
        if destino not in self.grafo:
            return None
        res = Dijkstra().buscar(self._grafo_con_origen(*self.PARTIDA_POR_DEFECTO, destino),
                                 "origen", destino)
        return (res.km, res.minutos) if res.encontrado else None

    def resumen(self) -> dict:
        return {"nodos": len(self.grafo.nodos()), "aristas": self.grafo.total_aristas,
                "pueblos": len(self.grafo.nodos("pueblo")) + len(self.grafo.nodos("puerto")),
                "lugares": len(self.grafo.nodos("lugar"))}
