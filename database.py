# ============================================================
# DATABASE — Capa de persistencia del proyecto Chaski
# Universidad Nacional del Altiplano — Programacion Orientada a Objetos
# ============================================================


from datetime import datetime                      # para las columnas de fecha

import pandas as pd                                # solo se usa para leer el CSV de lugares
from flask_sqlalchemy import SQLAlchemy            # ORM que mapea clases a tablas SQLite
from sqlalchemy import text                        # para la mini-migracion de columnas nuevas
from werkzeug.security import (generate_password_hash,   # encripta la contrasena (hash seguro)
                               check_password_hash)      # verifica una contrasena contra su hash

# Instancia global del ORM; se conecta a la app con db.init_app(app)
db = SQLAlchemy()


# ─────────────────────────────────────────────────────────────
# MODELOS DE TABLAS (cada clase = una tabla en chaski.db)
# ─────────────────────────────────────────────────────────────

class Usuario(db.Model):
    """Tabla de turistas registrados en /registro (ahora con login propio)."""

    __tablename__ = "usuario"                                          # nombre explicito de la tabla
    id = db.Column(db.Integer, primary_key=True)                       # identificador unico autoincremental
    nombre = db.Column(db.String(120), nullable=False)                 # nombre completo del turista
    edad = db.Column(db.Integer, nullable=False)                       # edad validada entre 1 y 110
    nacionalidad = db.Column(db.String(60), nullable=True)             # nacionalidad (opcional)
    primera_visita = db.Column(db.Boolean, default=False)              # True si es su primera vez en Puno
    creado = db.Column(db.DateTime, default=datetime.utcnow)           # fecha y hora de registro

    # ── CREDENCIALES DEL LOGIN PROPIO ──
    # correo: OPCIONAL. Si se da, es UNICO y sirve para el login. Si se deja
    # vacio (NULL), el usuario inicia sesion con su nombre.
    correo = db.Column(db.String(120), unique=True, nullable=True)     # correo unico (usuario del login)
    # contrasena_hash: SIEMPRE guarda el hash de werkzeug, NUNCA texto plano.
    contrasena_hash = db.Column(db.String(255), nullable=True)         # contrasena encriptada

    # ── Encapsulamiento POO: la contrasena solo se toca via estos metodos ──
    def establecer_contrasena(self, contrasena: str):
        """Encripta la contrasena y guarda SOLO el hash (nunca el texto plano)."""
        self.contrasena_hash = generate_password_hash(contrasena)      # hash seguro de werkzeug

    def verificar_contrasena(self, contrasena: str) -> bool:
        """Compara una contrasena ingresada contra el hash guardado."""
        if not self.contrasena_hash:                                   # usuario antiguo sin contrasena...
            return False                                               # ...nunca puede iniciar sesion
        return check_password_hash(self.contrasena_hash, contrasena)  # True si coincide


def _agregar_columnas(tabla: str, columnas: dict) -> set:
    """Mini-migracion para un chaski.db antiguo: agrega con ALTER TABLE las
    columnas que falten (nombre -> tipo SQL) sin borrar datos.
    Retorna el set de columnas agregadas. Si la tabla no existe no hace
    nada (create_all la crea completa)."""
    existentes = {f[1] for f in db.session.execute(text(f"PRAGMA table_info({tabla})")).fetchall()}
    if not existentes:
        return set()
    agregadas = set()
    for nombre, tipo_sql in columnas.items():
        if nombre not in existentes:
            db.session.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {nombre} {tipo_sql}"))  # NULL en filas viejas
            agregadas.add(nombre)
    db.session.commit()
    return agregadas


def migrar_columnas_usuario():
    """Agrega correo y contrasena_hash a BDs creadas antes del login."""
    if "correo" in _agregar_columnas("usuario", {"correo": "VARCHAR(120)",
                                                 "contrasena_hash": "VARCHAR(255)"}):
        # Indice UNICO aparte (SQLite no permite UNIQUE en ADD COLUMN);
        # los NULL de los usuarios antiguos NO chocan entre si.
        db.session.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_usuario_correo ON usuario (correo)"))
        db.session.commit()


def migrar_columnas_marcador():
    """Agrega puntuacion y foto a BDs creadas antes de esas opciones."""
    _agregar_columnas("marcador_usuario", {"puntuacion": "INTEGER", "foto": "VARCHAR(80)"})
    db.session.commit()


class Lugar(db.Model):
    """
    Tabla unica del catalogo turistico: una fila por cada lugar de
    lugares_turisticos_puno.csv. Los 14 lugares que recomienda el sistema
    experto son filas normales con 'clave_motor' (ej. 'sillustani').
    """

    __tablename__ = "lugar"                                            # nombre explicito de la tabla
    id = db.Column(db.Integer, primary_key=True)                       # identificador unico autoincremental
    clave = db.Column(db.String(120), unique=True, nullable=False)     # slug unico, ej. 'sillustani'
    nombre = db.Column(db.String(200), nullable=False)                 # nombre visible, ej. 'Sillustani'
    zona = db.Column(db.String(120), default="")                       # zona o provincia del lugar
    descripcion = db.Column(db.Text, default="")                       # descripcion breve del lugar
    precio = db.Column(db.String(120), default="")                     # precio referencial como texto
    categorias = db.Column(db.String(300), default="")                 # categorias separadas por comas
    satisfaccion = db.Column(db.Float, default=4.0)                    # promedio de feedback (parte en 4.0)
    visitas = db.Column(db.Integer, default=0)                         # cuantas veces fue recomendado

    nota = db.Column(db.String(300), default="")                       # columna 'Notas' del CSV
    lat = db.Column(db.Float, nullable=True)                           # latitud GPS
    lon = db.Column(db.Float, nullable=True)                           # longitud GPS

    # ── Solo los 14 lugares del sistema experto (vacias en el resto) ──
    clave_motor = db.Column(db.String(40), default="")                 # ej. 'sillustani'
    duracion = db.Column(db.String(120), nullable=True)                # duracion de la visita
    dificultad = db.Column(db.String(60), nullable=True)               # dificultad: Baja / Media / Alta
    transporte = db.Column(db.String(120), nullable=True)              # como llegar al lugar
    tip = db.Column(db.String(300), nullable=True)                     # consejo practico (columna 'Consejo')

    # ── Columnas del catalogo CSV (ubicacion, precio y clasificacion MINCETUR) ──
    provincia = db.Column(db.String(80), default="")                   # provincia, ej. 'Lampa'
    distrito = db.Column(db.String(80), default="")                    # distrito, ej. 'Pucará'
    categoria_precio = db.Column(db.String(20), default="")            # Bajo / Mediano / Alto (por terciles)
    costo_estimado = db.Column(db.Float, nullable=True)                # entrada en soles (publicada o imputada)
    categoria_mincetur = db.Column(db.String(120), default="")         # ej. '1. SITIOS NATURALES'
    subtipo_mincetur = db.Column(db.String(120), default="")           # ej. 'Cementerios'


# Columnas que se agregaron a la tabla lugar con el catalogo CSV
# (nombre -> tipo SQL), usadas por la mini-migracion de BDs antiguas.
COLUMNAS_NUEVAS_LUGAR = {
    "provincia": "VARCHAR(80)", "distrito": "VARCHAR(80)", "costo_estimado": "FLOAT",
    "categoria_precio": "VARCHAR(20)", "categoria_mincetur": "VARCHAR(120)",
    "subtipo_mincetur": "VARCHAR(120)", "clave_motor": "VARCHAR(40)",
}


def migrar_columnas_lugar():
    """Agrega las columnas del catalogo CSV a BDs creadas antes del CSV."""
    _agregar_columnas("lugar", COLUMNAS_NUEVAS_LUGAR)


class LugarGastronomia(db.Model):
    """
    Tabla aparte para gastronomia y ocio: sus campos (rating, resenas,
    direccion) son distintos a los del catalogo turistico, por eso es
    mas limpio separarla de la tabla Lugar.
    """

    __tablename__ = "lugar_gastronomia"                                # nombre explicito de la tabla
    id = db.Column(db.Integer, primary_key=True)                       # identificador unico autoincremental
    nombre = db.Column(db.String(200), nullable=False)                 # nombre del local
    categoria = db.Column(db.String(60), nullable=False)               # Restaurantes, Bares, Parques, etc.
    rating = db.Column(db.Float, default=0.0)                          # calificacion de Google Maps
    resenas = db.Column(db.Integer, default=0)                         # numero de resenas en Google Maps
    direccion = db.Column(db.String(200), default="")                  # direccion fisica en Puno
    precio = db.Column(db.String(120), default="")                     # rango de consumo, ej. 'Medio (S/30-60)'
    tip = db.Column(db.String(300), default="")                        # recomendacion o dato util
    lat = db.Column(db.Float, nullable=True)                           # latitud GPS del local
    lon = db.Column(db.Float, nullable=True)                           # longitud GPS del local


class Recomendacion(db.Model):
    """Historial: cada fila es una recomendacion #1 entregada en /resultado."""

    __tablename__ = "recomendacion"                                     # nombre explicito de la tabla
    id = db.Column(db.Integer, primary_key=True)                        # identificador unico autoincremental
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"),     # FK: a que usuario se le recomendo
                           nullable=False)
    lugar_clave = db.Column(db.String(120), nullable=False)             # clave del lugar recomendado
    hechos = db.Column(db.Text, default="[]")                           # hechos del motor guardados como JSON
    util = db.Column(db.Boolean, nullable=True)                         # feedback: True/False, None = sin votar
    fecha = db.Column(db.DateTime, default=datetime.utcnow)             # cuando se genero la recomendacion


class Favorito(db.Model):
    """Lugares que el usuario guardo en 'mi viaje'."""

    __tablename__ = "favorito"                                          # nombre explicito de la tabla
    id = db.Column(db.Integer, primary_key=True)                        # identificador unico autoincremental
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"),     # FK: dueno del favorito
                           nullable=False)
    lugar_clave = db.Column(db.String(120), nullable=False)             # clave del lugar guardado
    fecha = db.Column(db.DateTime, default=datetime.utcnow)             # cuando se guardo
    # Restriccion: un usuario no puede guardar el mismo lugar dos veces
    __table_args__ = (db.UniqueConstraint("usuario_id", "lugar_clave",
                                          name="uq_usuario_lugar"),)


class MarcadorUsuario(db.Model):
    """Lugares de interes que cada usuario agrega en el mapa 3D CHASKI GO
    (su hotel, un mirador que descubrio, la casa de un amigo...).
    Solo los ve su dueno."""

    __tablename__ = "marcador_usuario"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False, index=True)
    nombre = db.Column(db.String(80), nullable=False)                   # nombre que le puso el usuario
    nota = db.Column(db.String(300), default="")                        # nota opcional
    tipo = db.Column(db.String(20), default="favorito")                 # icono elegido (ver TIPOS_MARCADOR)
    puntuacion = db.Column(db.Integer, nullable=True)                   # 1 a 5 estrellas (opcional)
    foto = db.Column(db.String(80), nullable=True)                      # archivo en subidas/ (opcional)
    lat = db.Column(db.Float, nullable=False)
    lon = db.Column(db.Float, nullable=False)
    creado = db.Column(db.DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────
# DATOS SEMILLA — Gastronomia y ocio
# Cada tupla: (nombre, categoria, rating, resenas, direccion, precio, tip, lat, lon)
# ─────────────────────────────────────────────────────────────

DATOS_GASTRONOMIA = [
    ("Mojsa Restaurant", "Restaurantes", 4.4, 1642, "Jr. Lima 635, Puno", "Medio (S/30-60)",
     "Cocina punena gourmet. Recomendado: alpaca a la parrilla y trucha curada.", -15.8404, -70.0276),
    ("Sushi Ten Bento", "Restaurantes", 4.8, 309, "Ancash 239, Puno", "Medio-alto (S/40-70)",
     "Unico restaurante japones autentico de la ciudad.", -15.8420, -70.0284),
    ("PIZZCO Pizzas & Drinks", "Restaurantes", 4.8, 424, "Jr. Puno 513, Puno", "Medio (S/25-45)",
     "Pizzas artesanales, buen ambiente, abierto hasta las 11:30pm.", -15.8411, -70.0283),
    ("Cafe Bar de la Casa del Corregidor", "Restaurantes", 4.3, 1058, "Jr. Deustua 576, Puno", "Medio (S/20-40)",
     "Patio colonial muy bonito, ideal para desayuno o brunch.", -15.8404, -70.0288),
    ("The Secret Beer Bar Pilsencita", "Bares", 4.9, 163, "Centro de Puno (cerca de Jr. Lima)", "Medio (S/15-30)",
     "Bar escondido tipo 'speakeasy' con cervezas artesanales peruanas.", -15.8402, -70.0271),
    ("Positive Rock 'n Reggae", "Bares", 4.3, 276, "Jr. Lima 378, Puno", "Medio (S/15-35)",
     "Musica en vivo, buenos cocteles (Coca Sour), ambiente relajado.", -15.8388, -70.0281),
    ("Discoteca Bryndis", "Vida Nocturna", 4.5, 2, "Jr. Libertad 235, Puno", "Medio",
     "Discoteca local bien calificada (pocas resenas todavia).", -15.8390, -70.0272),
    ("Bonnelato", "Heladerias", 4.8, 38, "Av. Circunvalacion Sur 603, Puno", "Medio (S/5-10)",
     "Helados artesanales de sabores andinos unicos.", -15.8446, -70.0277),
    ("Julpi Gelato", "Heladerias", 4.0, 21, "Moquegua 334, Puno", "Bajo (S/3-8)",
     "Gelato italiano, sabores locales como chicha morada.", -15.8400, -70.0263),
    ("Plaza Mayor de Puno", "Parques", 4.4, 10529, "Centro historico de Puno", "Gratuito",
     "Plaza principal junto a la Catedral. Ideal para caminar al atardecer.", -15.8406, -70.0280),
    ("Pino Park", "Parques", 4.3, 5317, "Jr. Lima, Puno", "Gratuito",
     "Parque rodeado de restaurantes y tiendas.", -15.8378, -70.0281),
    ("Parque de la Cultura", "Parques", 4.0, 715, "Jr. Cahuide 204, Puno", "Gratuito",
     "Cerca del mercado central, buen lugar para ver la vida local.", -15.8387, -70.0242),

    # ── Ampliacion (coordenadas obtenidas de los enlaces de Google Maps proporcionados; rating/resenas usan un valor referencial 4.0/0
    #  porque Google Maps no expone esos datos via enlace compartido — ──
    ("Pollería Parador Chicken", "Pollerias", 4.0, 0, "Jr. Lima, Puno (cdra. 3, cerca de Parque Pino)",
     "Bajo-medio (S/15-25)", "Pollo a la brasa, buena opcion para grupos.", -15.8372365, -70.0265899),
    ("Pollería El Rancho", "Pollerias", 4.0, 0, "Jr. Lima, Puno (cdra. 3)",
     "Bajo-medio (S/15-25)", "Pollo a la brasa, cerca del Parador Chicken.", -15.8373863, -70.0270805),
    ("Helados Chep's", "Heladerias", 4.0, 0, "Jr. Lima, Puno (frente al Parque Pino)",
     "Bajo (S/3-8)", "Heladeria clasica de la calle Lima, ideal para el paseo por el centro.", -15.8382183, -70.0281396),
    ("Ekekos Restobar Pizzeria", "Restaurantes", 4.0, 0, "Jr. Lima 365, Puno",
     "Medio (S/20-40)", "Pizzas a lena y platos de pasta, abierto hasta tarde, ambiente internacional.", -15.8382183, -70.0281396),
    ("Moha", "Bares", 4.0, 0, "Jr. Lima, Puno (zona de bares del centro)",
     "Medio (S/20-40)", "Lounge bar de la calle Lima.", -15.8382183, -70.0281396),
    ("Pacha", "Vida Nocturna", 4.0, 0, "Jr. Lima, Puno (zona de bares del centro)",
     "Medio (S/20-40)", "Discoteca/lounge de la calle Lima.", -15.8382183, -70.0281396),
    ("Tulipans Restaurant & Pizzeria", "Restaurantes", 4.0, 0, "Jr. Lima, Puno",
     "Medio (S/20-40)", "Restaurante y pizzeria en la calle Lima.", -15.8382183, -70.0281396),
    ("Domino", "Vida Nocturna", 4.0, 0, "Puno (centro)",
     "Medio (S/20-40)", "Local de vida nocturna del centro de Puno.", -15.8391972, -70.0282227),
    ("The Simp Zone", "Bares", 4.0, 0, "Puno (centro)",
     "Medio (S/20-40)", "Bar del centro de Puno.", -15.8383057, -70.0287629),
]

# Orden fijo de las pestanas de gastronomia
ORDEN_CATEGORIAS_GASTRO = ["Restaurantes", "Bares", "Vida Nocturna", "Heladerias", "Pollerias", "Parques"]

# Encabezado del CSV -> nombre corto usado en el codigo.
# Si el CSV cambia de encabezados, solo se toca este diccionario.
COLUMNAS_CSV = {
    "Provincia": "provincia",
    "Distrito": "distrito",
    "Lugar turístico": "nombre",
    "Descripción breve": "descripcion",
    "Precio de entrada (referencial)": "precio",
    "Arqueología e historia preinca": "arqueologia",
    "Naturaleza y Lago Titicaca": "naturaleza",
    "Cultura y tradiciones andinas": "cultura",
    "Misticismo y espiritualidad": "misticismo",
    "Aventura y senderismo": "aventura",
    "Fotografía y paisajes": "fotografia",
    "Historia colonial": "historia",
    "Arquitectura colonial e iglesias": "colonial",
    "Turismo vivencial y comunidades": "vivencial",
    "Categoría MINCETUR": "categoria_mincetur",
    "Tipo": "tipo_mincetur",                       # solo para imputar precios (precios.py)
    "Subtipo": "subtipo_mincetur",
    "Latitud": "lat",
    "Longitud": "lon",
    "Notas": "notas",
    "Clave del motor": "clave_motor",              # solo los 14 lugares del sistema experto
    "Duración de la visita": "duracion",
    "Dificultad": "dificultad",
    "Transporte": "transporte",
    "Consejo": "consejo",
}


def _leer_csv(ruta_csv):
    """Lee el CSV de lugares turisticos y devuelve un DataFrame con
    nombres de columna cortos (ver COLUMNAS_CSV)."""
    df = pd.read_csv(ruta_csv, encoding="utf-8-sig", dtype=str,        # todo como texto; utf-8-sig quita el BOM
                     keep_default_na=False)                            # celdas vacias = "" (no NaN)
    faltan = [c for c in COLUMNAS_CSV if c not in df.columns]          # valida los encabezados
    if faltan:
        raise ValueError(f"Al CSV {ruta_csv} le faltan las columnas: {faltan}")
    df = df[list(COLUMNAS_CSV)].rename(columns=COLUMNAS_CSV)           # solo las columnas usadas, renombradas
    df = df.apply(lambda col: col.str.strip())                         # limpia espacios en todo
    return df[df["nombre"] != ""].reset_index(drop=True)               # descarta filas sin nombre


def analizar_precios(df_o_ruta):
    """Crea el AnalizadorPrecios (precios.py) a partir del CSV: convierte el
    precio en texto a soles, imputa los faltantes con la mediana de su grupo
    MINCETUR y calcula los terciles que definen Bajo / Mediano / Alto."""
    from precios import AnalizadorPrecios                              # import local: modulo sin Flask
    df = _leer_csv(df_o_ruta) if isinstance(df_o_ruta, str) else df_o_ruta
    return AnalizadorPrecios(dict(precio=f["precio"], subtipo=f["subtipo_mincetur"],
                                  tipo=f["tipo_mincetur"], categoria=f["categoria_mincetur"])
                             for _, f in df.iterrows())


def _a_float(texto):
    """Convierte '-15.84' a float; devuelve None si esta vacio o no es numero."""
    try:
        return float(texto)
    except (TypeError, ValueError):
        return None


def recalcular_satisfaccion(lugar):
    """Satisfaccion real del lugar a partir de los votos del historial.
    Cada pulgar arriba vale 5.0 y cada pulgar abajo 2.0; se suma un voto base
    de 4.0 (el valor inicial) para que el primer voto no lleve el promedio
    a un extremo."""
    votos = Recomendacion.query.filter(Recomendacion.lugar_clave == lugar.clave,
                                       Recomendacion.util.isnot(None)).all()
    puntajes = [5.0 if v.util else 2.0 for v in votos]
    lugar.satisfaccion = round((4.0 + sum(puntajes)) / (1 + len(puntajes)), 2)


def _fusionar_clave_antigua(clave_vieja, lugar):
    """Migracion: antes los 14 principales eran filas aparte con claves como
    'sillustani'. Pasa sus favoritos, historial y visitas a la fila del
    catalogo (ej. 'chullpas_de_sillustani') para no perder datos."""
    vieja = Lugar.query.filter_by(clave=clave_vieja).first()
    if vieja is None or vieja is lugar:
        return
    for rec in Recomendacion.query.filter_by(lugar_clave=clave_vieja):
        rec.lugar_clave = lugar.clave
    for fav in Favorito.query.filter_by(lugar_clave=clave_vieja):
        repetido = Favorito.query.filter_by(usuario_id=fav.usuario_id, lugar_clave=lugar.clave).first()
        if repetido:                                                   # ya lo tenia guardado con la clave nueva
            db.session.delete(fav)
        else:
            fav.lugar_clave = lugar.clave
    lugar.visitas = (lugar.visitas or 0) + (vieja.visitas or 0)
    db.session.delete(vieja)
    db.session.flush()
    recalcular_satisfaccion(lugar)


def _zona_visible(provincia, distrito):
    """Texto corto de ubicacion para las tarjetas: 'Distrito, Provincia'."""
    if not distrito or distrito == provincia:                          # capital de provincia...
        return provincia                                               # ...basta la provincia
    return f"{distrito}, {provincia}"


def sincronizar_catalogo(ruta_csv):
    """
    Sincroniza la tabla Lugar con el CSV:
    - actualiza los que ya existen (por clave) SIN perder su satisfaccion
      ni sus visitas, asi se conserva el feedback real de los usuarios;
    - agrega los lugares nuevos del CSV;
    - elimina los lugares de catalogo que ya no estan en el CSV.
    Se llama en cada arranque: si el CSV no cambio, no altera nada.
    """
    from modelos import clave_desde_nombre, COLUMNAS_CATEGORIA         # evita importacion circular

    df = _leer_csv(ruta_csv)                                           # lee el CSV una vez
    analisis = analizar_precios(df)                                    # costo y categoria de precio
    costos = analisis.costos                                           # un costo por fila, en orden
    existentes = {l.clave: l for l in Lugar.query.all()}
    fusiones = []                                                      # (clave antigua, lugar) a migrar

    claves_csv = set()                                                 # claves vistas en el CSV
    for i, fila in df.iterrows():                                      # recorre cada fila del CSV
        base = clave_desde_nombre(fila["nombre"])                      # slug a partir del nombre
        clave, n = base, 2
        while clave in claves_csv:                                     # nombre repetido en el CSV
            clave, n = f"{base}_{n}", n + 1                            # sufijo determinista: _2, _3...
        claves_csv.add(clave)

        datos = dict(
            nombre=fila["nombre"],
            zona=_zona_visible(fila["provincia"], fila["distrito"]),
            provincia=fila["provincia"],
            distrito=fila["distrito"],
            descripcion=fila["descripcion"],
            precio=fila["precio"],
            costo_estimado=costos[i],
            categoria_precio=analisis.categoria(costos[i]),
            nota=fila["notas"],
            categorias=",".join(c for c in COLUMNAS_CATEGORIA          # categorias marcadas con 'X'
                                if fila[c].upper() == "X"),
            categoria_mincetur=fila["categoria_mincetur"],
            subtipo_mincetur=fila["subtipo_mincetur"],
            clave_motor=fila["clave_motor"],
            duracion=fila["duracion"],
            dificultad=fila["dificultad"],
            transporte=fila["transporte"],
            tip=fila["consejo"],
            lat=_a_float(fila["lat"]),
            lon=_a_float(fila["lon"]),
        )
        lugar = existentes.get(clave)
        if lugar is None:                                              # lugar nuevo
            lugar = Lugar(clave=clave, satisfaccion=4.0, visitas=0, **datos)
            db.session.add(lugar)
        else:                                                          # actualiza conservando feedback
            for k, v in datos.items():
                setattr(lugar, k, v)
        if fila["clave_motor"] and fila["clave_motor"] != clave:
            fusiones.append((fila["clave_motor"], lugar))

    db.session.flush()
    for clave_vieja, lugar in fusiones:                                # BDs con los principales aparte
        _fusionar_clave_antigua(clave_vieja, lugar)
        claves_csv.add(clave_vieja)                                    # ya se borro: no repetir abajo

    for clave, lugar in existentes.items():                            # lugares que ya no estan en el CSV
        if clave not in claves_csv:
            db.session.delete(lugar)

    db.session.commit()                                                # guarda los cambios


def seed_db(ruta_csv):
    """
    Carga los datos al arrancar:
    - la gastronomia (DATOS_GASTRONOMIA), solo si la BD esta vacia;
    - los lugares del CSV, que se sincronizan en cada arranque.
    Retorna True si se hizo la siembra inicial.
    """
    sembrado = False
    if LugarGastronomia.query.first() is None:                         # gastronomia aun no sembrada
        for (nombre, categoria, rating, resenas,                       # desempaqueta cada tupla
             direccion, precio, tip, lat, lon) in DATOS_GASTRONOMIA:
            db.session.add(LugarGastronomia(nombre=nombre, categoria=categoria,
                                            rating=rating, resenas=resenas,
                                            direccion=direccion, precio=precio,
                                            tip=tip, lat=lat, lon=lon))
        sembrado = True

    db.session.commit()                                                # guarda la gastronomia
    sincronizar_catalogo(ruta_csv)                                     # catalogo siempre al dia con el CSV
    return sembrado
