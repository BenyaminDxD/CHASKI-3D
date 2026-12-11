# ============================================================
# MODELOS — Clases POO del proyecto Chaski
# Universidad Nacional del Altiplano — Programacion Orientada a Objetos
# ============================================================

import re                                          # expresiones regulares (slug)
import unicodedata                                 # normalizacion de tildes (slug)
from abc import ABC, abstractmethod                # clases abstractas de Python

from precios import NOMBRE_NIVEL, etiqueta_costo   # nombres de nivel y texto 'S/ 15 aprox.'


class LugarBase(ABC):
    """Clase base abstracta para cualquier lugar recomendable por la app.
    Reune lo que TODOS los lugares tienen en comun (clave, nombre, GPS,
    categorias) para que las subclases no lo repitan."""

    def __init__(self, clave: str, nombre: str, descripcion: str, lat: float, lon: float,
                 tip: str = "", categorias=None):
        self._clave = clave                        # slug unico, ej. 'sillustani' (tambien nombre de la foto)
        self._nombre = nombre                      # nombre visible del lugar
        self._descripcion = descripcion            # descripcion breve
        self._lat = lat                            # latitud GPS
        self._lon = lon                            # longitud GPS
        self._tip = tip                            # consejo o nota util
        self._categorias = set(categorias or [])   # categorias de interes (arqueologia, naturaleza...)

    # ── Getters de solo lectura (encapsulamiento) ──
    @property
    def clave(self) -> str:
        return self._clave

    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @property
    def lat(self) -> float:
        return self._lat

    @property
    def lon(self) -> float:
        return self._lon

    @property
    def categorias(self) -> set:
        return set(self._categorias)               # copia defensiva

    # ── Metodos abstractos: cada subclase los implementa a su manera (POLIMORFISMO) ──
    @abstractmethod
    def ficha(self) -> dict:
        """Retorna {etiqueta: valor} con los datos a mostrar en pantalla."""

    @abstractmethod
    def precio_estimado(self) -> str:
        """Retorna el precio o costo referencial del lugar."""

    def categoria_mapa(self) -> str:
        """Tipo de marcador del mapa 3D CHASKI GO (ver CATEGORIAS_MAPA).
        Cada subclase lo decide a su manera (POLIMORFISMO)."""
        return "cultura"

    def url_google_maps(self) -> str:
        """Link de Google Maps hacia el lugar (Maps usa el GPS real como origen)."""
        return (f"https://www.google.com/maps/dir/?api=1&destination="
                f"{self._lat},{self._lon}&travelmode=driving")


class LugarGastronomico(LugarBase):
    """Restaurante, bar, discoteca, heladeria o parque (datos de Google Maps)."""

    def __init__(self, nombre: str, categoria: str, rating: float, resenas: int,
                 direccion: str, precio: str, tip: str, lat: float, lon: float):
        super().__init__(clave_desde_nombre(nombre), nombre, "", lat, lon, tip)
        self._categoria = categoria                # Restaurantes, Bares, etc.
        self._rating = rating                      # calificacion de Google Maps
        self._resenas = resenas                    # numero de resenas
        self._direccion = direccion                # direccion fisica en Puno
        self._precio = precio                      # rango de consumo, ej. 'Medio (S/30-60)'

    @property
    def rating(self) -> float:
        return self._rating

    @property
    def categoria(self) -> str:
        return self._categoria

    @property
    def resenas(self) -> int:
        return self._resenas

    @property
    def direccion(self) -> str:
        return self._direccion

    @property
    def tip(self) -> str:
        return self._tip

    def categoria_mapa(self) -> str:
        return CATEGORIA_MAPA_GASTRONOMIA.get(self._categoria, "restaurante")

    def ficha(self) -> dict:
        llenas = round(self._rating)               # estrellas llenas segun el rating
        estrellas = "★" * llenas + "☆" * (5 - llenas)
        return {
            "Calificacion": f"{estrellas}  {self._rating:.1f}  ({self._resenas:,} resenas)",
            "Direccion": self._direccion,
            "Precio": self._precio,
            "Tip": self._tip,
        }

    def precio_estimado(self) -> str:
        return self._precio                        # su precio es el rango de consumo


# Iconos que el usuario puede elegir para sus marcadores (clave -> (texto, icono Material))
TIPOS_MARCADOR = {
    "favorito": ("Favorito", "star"),
    "corazon": ("Me encanta", "favorite"),
    "hospedaje": ("Hospedaje", "hotel"),
    "casa": ("Casa", "home"),
    "comida": ("Comida", "restaurant"),
    "cafe": ("Cafe", "local_cafe"),
    "bar": ("Bar", "local_bar"),
    "mercado": ("Mercado", "storefront"),
    "compras": ("Compras", "shopping_bag"),
    "mirador": ("Vista bonita", "photo_camera"),
    "montana": ("Montana", "landscape"),
    "naturaleza": ("Naturaleza", "park"),
    "lago": ("Lago / bote", "sailing"),
    "playa": ("Playa", "beach_access"),
    "caminata": ("Caminata", "hiking"),
    "iglesia": ("Iglesia", "church"),
    "museo": ("Museo", "museum"),
    "fiesta": ("Fiesta", "celebration"),
    "musica": ("Musica", "music_note"),
    "encuentro": ("Punto de encuentro", "groups"),
    "transporte": ("Transporte", "directions_bus"),
    "estacionamiento": ("Estacionamiento", "local_parking"),
    "salud": ("Salud", "local_hospital"),
    "dinero": ("Cajero / banco", "atm"),
    "wifi": ("Wifi", "wifi"),
    "aviso": ("Precaucion", "warning"),
    "otro": ("Otro", "push_pin"),
}


class LugarUsuario(LugarBase):
    """Lugar de interes que el propio usuario marco en el mapa 3D.
    Otra subclase de LugarBase: el mapa la dibuja con los mismos metodos
    (ficha, categoria_mapa, url_google_maps) sin preguntar su tipo."""

    def __init__(self, ident: int, nombre: str, nota: str, tipo: str, lat: float, lon: float,
                 creado=None, puntuacion: int = None, foto: str = None):
        super().__init__(f"u_{ident}", nombre, nota, lat, lon)
        self._ident = ident
        self._tipo = tipo if tipo in TIPOS_MARCADOR else "otro"
        self._creado = creado
        self._puntuacion = puntuacion if puntuacion in (1, 2, 3, 4, 5) else None
        self._foto = foto or None

    @property
    def puntuacion(self):
        return self._puntuacion

    @property
    def foto(self):
        return self._foto

    @property
    def ident(self) -> int:
        return self._ident

    @property
    def tipo(self) -> str:
        return self._tipo

    @property
    def simbolo(self) -> str:
        return TIPOS_MARCADOR[self._tipo][1]

    def categoria_mapa(self) -> str:
        return "mio"

    def ficha(self) -> dict:
        datos = {"Tipo": TIPOS_MARCADOR[self._tipo][0]}
        if self._puntuacion:
            datos["Puntuacion"] = "★" * self._puntuacion + "☆" * (5 - self._puntuacion) + f"  {self._puntuacion}/5"
        if self._descripcion:
            datos["Nota"] = self._descripcion
        if self._creado:
            datos["Agregado"] = self._creado.strftime("%d/%m/%Y")
        return datos

    def precio_estimado(self) -> str:
        return ""


def lugar_usuario_desde_fila(fila_db) -> LugarUsuario:
    """Construye un LugarUsuario desde una fila de la tabla MarcadorUsuario."""
    return LugarUsuario(fila_db.id, fila_db.nombre, fila_db.nota or "", fila_db.tipo,
                        fila_db.lat, fila_db.lon, fila_db.creado,
                        getattr(fila_db, "puntuacion", None), getattr(fila_db, "foto", None))


class LugarCatalogo(LugarBase):
    """
    Lugar del catalogo regional (las filas de lugares_turisticos_puno.csv).
    Trae provincia, distrito, costo y nivel de precio, subtipo MINCETUR y GPS.
    """

    # Categorias MINCETUR que NO son un sitio fisico (danzas, platos, fiestas):
    # se muestran aparte en "Cultura viva" y no tienen ruta.
    CATEGORIAS_NO_VISITABLES = ("3.", "5.")        # 3. FOLCLORE, 5. ACONTECIMIENTOS PROGRAMADOS

    def __init__(self, clave: str, nombre: str, zona: str, descripcion: str,
                 precio: str, nota: str, categorias: set, provincia: str = "",
                 distrito: str = "", categoria_precio: str = "", lat: float = None,
                 lon: float = None, categoria_mincetur: str = "", subtipo: str = "",
                 costo_estimado: float = None):
        super().__init__(clave, nombre, descripcion, lat, lon, nota, categorias)
        self._zona = zona                          # texto corto 'Distrito, Provincia'
        self._provincia = provincia or zona        # provincia (filtro de /explorar)
        self._distrito = distrito
        self._precio = precio                      # precio referencial como texto
        self._categoria_precio = categoria_precio  # Bajo / Mediano / Alto
        self._categoria_mincetur = categoria_mincetur
        self._subtipo = subtipo                    # ej. 'Islas' (lo usa rutas.py)
        self._costo = costo_estimado               # entrada en soles (publicada o imputada)

    @property
    def zona(self) -> str:
        return self._zona

    @property
    def provincia(self) -> str:
        return self._provincia

    @property
    def distrito(self) -> str:
        return self._distrito

    @property
    def subtipo(self) -> str:
        return self._subtipo

    @property
    def categoria_precio(self) -> str:
        return self._categoria_precio              # Bajo / Mediano / Alto

    @property
    def etiqueta_precio(self) -> str:
        return etiqueta_costo(self._costo)         # 'Gratis' o 'S/ 15 aprox.'

    @property
    def nivel_precio(self) -> str:
        return NOMBRE_NIVEL.get(self._categoria_precio, "")  # Accesible / Intermedio / Premium

    @property
    def es_visitable(self) -> bool:
        """False para danzas, platos, costumbres y fiestas (no son un sitio)."""
        return not self._categoria_mincetur.startswith(self.CATEGORIAS_NO_VISITABLES)

    def categoria_mapa(self) -> str:
        if not self.es_visitable:                  # fiestas, ferias y artesania
            return "cultura"
        return inferir_categoria_mapa(self._nombre, self._categorias, self._subtipo)

    def ficha(self) -> dict:
        ficha = {"Provincia": self._provincia}
        if self._distrito and self._distrito != self._provincia:
            ficha["Distrito"] = self._distrito
        if self._subtipo:
            ficha["Tipo de lugar"] = self._subtipo
        ficha["Precio"] = self._precio
        if self._costo is not None:
            ficha["Entrada estimada"] = f"{self.etiqueta_precio} · {self.nivel_precio}"
        if self._tip:
            ficha["Nota"] = self._tip
        return ficha

    def precio_estimado(self) -> str:
        return self._precio                        # su precio es el del catalogo


class LugarPrincipal(LugarCatalogo):
    """
    Uno de los 14 lugares que recomienda el sistema experto. Es una fila
    MAS del catalogo (no un dato aparte): hereda todo de LugarCatalogo y
    agrega la clave que usan las reglas y los datos practicos de la visita.
    """

    def __init__(self, clave_motor: str, duracion: str = "", dificultad: str = "",
                 transporte: str = "", consejo: str = "", **datos_catalogo):
        super().__init__(**datos_catalogo)
        self._clave_motor = clave_motor            # ej. 'sillustani' -> regla 'recomendar_sillustani'
        self._duracion = duracion
        self._dificultad = dificultad
        self._transporte = transporte
        self._consejo = consejo

    @property
    def clave_motor(self) -> str:
        return self._clave_motor

    @property
    def duracion(self) -> str:
        return self._duracion

    @property
    def dificultad(self) -> str:
        return self._dificultad

    # ── Polimorfismo: la ficha del catalogo + los datos de la visita ──
    def ficha(self) -> dict:
        ficha = super().ficha()
        ficha.update({k: v for k, v in (("Duracion", self._duracion),
                                         ("Dificultad", self._dificultad),
                                         ("Transporte", self._transporte),
                                         ("Consejo", self._consejo)) if v})
        return ficha


# ─────────────────────────────────────────────────────────────
# UTILIDADES
# ─────────────────────────────────────────────────────────────

def clave_desde_nombre(nombre: str) -> str:
    """Genera la clave/slug de un lugar: minusculas, sin tildes, con _."""
    s = str(nombre).lower().strip()                # minusculas y sin espacios extremos
    s = "".join(ch for ch in unicodedata.normalize("NFD", s)
                if unicodedata.category(ch) != "Mn")  # elimina tildes y diacriticos
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")   # reemplaza simbolos por guion bajo
    return s                                       # retorna el slug final


# ─────────────────────────────────────────────────────────────
# CATEGORIAS DEL MAPA 3D CHASKI GO (icono y color de cada marcador)
# ─────────────────────────────────────────────────────────────

# clave -> etiqueta visible (el orden es el de los filtros del mapa)
CATEGORIAS_MAPA = {
    "arqueologia": "Sitios arqueologicos",
    "historia": "Lugares historicos",
    "museo": "Museos",
    "plaza": "Plazas y parques",
    "mirador": "Miradores",
    "naturaleza": "Naturaleza",
    "lago": "Lago e islas",
    "restaurante": "Restaurantes y cafes",
    "cantina": "Cantinas y bares",
    "cultura": "Cultura viva y otros",
    "mio": "Mis lugares",
}

# Pestanas de gastronomia (tabla LugarGastronomia) -> categoria del mapa
CATEGORIA_MAPA_GASTRONOMIA = {
    "Restaurantes": "restaurante",
    "Heladerias": "restaurante",
    "Pollerias": "restaurante",
    "Bares": "cantina",
    "Vida Nocturna": "cantina",
    "Parques": "plaza",
}

# Subtipo MINCETUR del CSV -> categoria del mapa (lo mas confiable)
_SUBTIPO_MAPA = {
    "Museos": "museo", "Salas de Exhibición": "museo", "Galerías Expositiva": "museo",
    "Plazas": "plaza", "Parques": "plaza",
    "Miradores naturales": "mirador", "Miradores": "mirador",
    "Islas": "lago", "Playas": "lago", "Penínsulas": "lago", "Lagos": "lago",
    "Embarcaderos": "lago", "Puertos": "lago",
    "Templo": "historia", "Iglesias": "historia", "Capilla": "historia", "Basílica": "historia",
    "Convento": "historia", "Casona": "historia", "Casonas": "historia",
    "Casa de Valor Arquitectónico": "historia", "Sitios de Batalla": "historia",
    "Molino": "historia", "Puentes": "historia", "Biblioteca": "historia",
    "Zonas arqueológicas": "arqueologia", "Cementerios": "arqueologia", "Templos": "arqueologia",
    "Fortalezas": "arqueologia", "Recintos ceremoniales": "arqueologia",
    "Pintura Rupestre": "arqueologia", "Petroglifos (Grabados en piedra)": "arqueologia",
    "Ciudadelas": "arqueologia", "Santuarios": "arqueologia", "Andenes": "arqueologia",
}

# Palabras clave (sin tildes) por si el subtipo no basta
_PALABRAS_LAGO = ("isla", "uros", "playa", "titicaca", "lago", "llachon", "capachica")
_PALABRAS_ARQUEO = ("chullpa", "fortaleza", "monolito", "rupestre", "arqueolog", "andenes", "portal", "petroglifo")
_PALABRAS_NATURALEZA = ("termal", "catarata", "cascada", "bosque", "canon", "nevado", "laguna",
                        "reserva", "parque nacional", "avistamiento", "cerro", "apu", "manantial")


def inferir_categoria_mapa(nombre: str, categorias, subtipo: str = "") -> str:
    """Deduce el tipo de marcador: primero por el subtipo MINCETUR,
    luego por palabras del nombre y por los intereses marcados en el CSV."""
    if subtipo in _SUBTIPO_MAPA:
        return _SUBTIPO_MAPA[subtipo]
    n = clave_desde_nombre(nombre).replace("_", " ")
    cats = set(categorias or [])
    if "mirador" in n:
        return "mirador"
    if "museo" in n:
        return "museo"
    if any(p in n for p in _PALABRAS_LAGO):
        return "lago"
    if "arqueologia" in cats or any(p in n for p in _PALABRAS_ARQUEO):
        return "arqueologia"
    if "naturaleza" in cats or any(p in n for p in _PALABRAS_NATURALEZA):
        return "naturaleza"
    if cats & {"colonial", "historia"}:
        return "historia"
    return "cultura"                               # comunidades, agricultura, pueblos


# Categorias de interes del proyecto (mismo orden que las columnas del CSV)
COLUMNAS_CATEGORIA = ["arqueologia", "naturaleza", "cultura", "misticismo",
                      "aventura", "fotografia", "historia", "colonial", "vivencial"]


# ─────────────────────────────────────────────────────────────
# FUNCIONES DE FABRICA — construyen objetos POO desde filas de la BD
# (patron Factory simple: la BD guarda datos planos, aqui se
#  convierten en objetos con comportamiento)
# ─────────────────────────────────────────────────────────────

def _categorias_de(fila_db) -> set:
    """Convierte el texto 'a,b,c' de la BD en un set de categorias."""
    texto = fila_db.categorias or ""               # texto de categorias (puede estar vacio)
    return {c.strip() for c in texto.split(",") if c.strip()}  # separa por comas y limpia


def lugar_desde_fila(fila_db) -> LugarCatalogo:
    """Construye el objeto POO de una fila de la tabla Lugar: LugarPrincipal
    si la fila tiene clave del motor, si no LugarCatalogo."""
    datos = dict(
        clave=fila_db.clave,
        nombre=fila_db.nombre,
        zona=fila_db.zona or "",
        descripcion=fila_db.descripcion or "",
        precio=fila_db.precio or "",
        nota=fila_db.nota or "",
        categorias=_categorias_de(fila_db),
        provincia=fila_db.provincia or "",
        distrito=fila_db.distrito or "",
        categoria_precio=fila_db.categoria_precio or "",
        lat=fila_db.lat,
        lon=fila_db.lon,
        categoria_mincetur=fila_db.categoria_mincetur or "",
        subtipo=fila_db.subtipo_mincetur or "",
        costo_estimado=fila_db.costo_estimado,
    )
    if not fila_db.clave_motor:
        return LugarCatalogo(**datos)
    return LugarPrincipal(clave_motor=fila_db.clave_motor, duracion=fila_db.duracion or "",
                          dificultad=fila_db.dificultad or "", transporte=fila_db.transporte or "",
                          consejo=fila_db.tip or "", **datos)


def lugar_gastronomico_desde_fila(fila_db) -> LugarGastronomico:
    """Construye un LugarGastronomico desde una fila de la tabla LugarGastronomia."""
    return LugarGastronomico(
        nombre=fila_db.nombre,                     # nombre del local
        categoria=fila_db.categoria,               # tipo de local
        rating=fila_db.rating or 0.0,              # calificacion de Google Maps
        resenas=fila_db.resenas or 0,              # numero de resenas
        direccion=fila_db.direccion or "",         # direccion fisica
        precio=fila_db.precio or "",               # rango de consumo
        tip=fila_db.tip or "",                     # recomendacion util
        lat=fila_db.lat or 0.0,                    # latitud GPS
        lon=fila_db.lon or 0.0,                    # longitud GPS
    )
