# ============================================================
# CHASKI — Servidor Flask (version FINAL con base de datos)
# Universidad Nacional del Altiplano — POO
# ============================================================
# Ejecucion: python app.py  ->  http://localhost:5000
# Panel de datos: http://127.0.0.1:5000/admin?clave=chaski2026
#
# CHASKI GO (mapa 3D):
#   - "/" es el mapa 3D de Puno (templates/mapa.html + static/chaskigo/),
#     con relieve de los Andes, edificios en 3D y marcadores por categoria.
#   - /api/mapa entrega lugares, favoritos y las recomendaciones "Para ti"
#     del MISMO sistema experto en un solo JSON.
#   - /api/ruta/<id> calcula la ruta con Dijkstra (rutas.py) para dibujarla
#     en el mapa 3D siguiendo las calles (OSRM).
#   - /api/marcadores: cada usuario agrega, edita y borra SUS lugares de interes.


import os                                          # variables de entorno y rutas
import base64                                      # fotos de los lugares del usuario (data URL)
import uuid                                        # nombres unicos para las fotos subidas
import json                                        # serializar los hechos del historial
import random                                      # rotacion entre lugares con puntaje similar
from collections import Counter                    # conteos del panel /admin
from functools import wraps                        # para el decorador @login_requerido

from flask import (Flask, render_template, request,    # nucleo de Flask
                   redirect, url_for, session, jsonify, send_from_directory, abort)

from database import (db, Usuario, Lugar, LugarGastronomia,   # ORM y tablas
                      Recomendacion, Favorito, seed_db,
                      MarcadorUsuario,             # lugares que cada usuario agrega en el mapa 3D
                      recalcular_satisfaccion,     # promedio de pulgares de un lugar
                      migrar_columnas_usuario,     # agrega columnas de login a BDs antiguas
                      migrar_columnas_lugar,       # agrega columnas del catalogo CSV a BDs antiguas
                      migrar_columnas_marcador,    # agrega puntuacion y foto a los marcadores
                      analizar_precios,            # estadistica de precios del CSV (terciles)
                      ORDEN_CATEGORIAS_GASTRO)
from modelos import (COLUMNAS_CATEGORIA,           # categorias de interes del proyecto
                     CATEGORIAS_MAPA,              # tipos de marcador del mapa 3D CHASKI GO
                     TIPOS_MARCADOR,               # iconos para los lugares del usuario
                     lugar_usuario_desde_fila,     # fabrica: fila BD -> LugarUsuario
                     LugarPrincipal,               # los 14 lugares del sistema experto
                     lugar_desde_fila,             # fabrica: fila BD -> LugarCatalogo / LugarPrincipal
                     lugar_gastronomico_desde_fila)  # fabrica: fila BD -> LugarGastronomico
from sistema_experto import construir_motor, calcular_score_hibrido, intereses_de  # motor de IA
from arbol_decisiones import ArbolDecisiones       # segundo modelo de IA
from precios import NOMBRE_NIVEL, soles            # nombres de nivel y formato en soles
from rutas import PlanificadorRutas, formato_tiempo  # camino mas rapido con Dijkstra
from cultura_viva import va_en_cultura_viva, fecha_de   # que se muestra en Cultura viva y su fecha

BASE = os.path.dirname(os.path.abspath(__file__))  # carpeta donde vive app.py


# ── Etiquetas legibles de los hechos, para el modo explicacion ──
ETIQUETAS_HECHOS = {
    "interes_arqueologia": "te interesa la arqueologia",
    "interes_naturaleza": "te interesa la naturaleza y el lago",
    "interes_cultura": "te interesa la cultura andina",
    "interes_misticismo": "te interesa el misticismo",
    "interes_aventura": "te interesa la aventura",
    "interes_fotografia": "te interesa la fotografia",
    "interes_historia": "te interesa la historia",
    "interes_colonial": "te interesa lo colonial",
    "interes_vivencial": "te interesa el turismo vivencial",
    "tiempo_pocas_horas": "tienes pocas horas",
    "tiempo_medio_dia": "tienes medio dia",
    "tiempo_dia_completo": "tienes el dia completo",
    "presupuesto_bajo": "prefieres gastar poco (modo ahorrador)",
    "presupuesto_medio": "aceptas entradas intermedias (modo equilibrado)",
    "presupuesto_alto": "no tienes limite de gasto",
    "transporte_propio": "tienes transporte propio",
}

# ── Intereses que se muestran como chips en /preferencias ──
INTERESES = {
    "interes_arqueologia": "Arqueologia",
    "interes_naturaleza": "Naturaleza",
    "interes_cultura": "Cultura andina",
    "interes_misticismo": "Misticismo",
    "interes_aventura": "Aventura",
    "interes_fotografia": "Fotografia",
    "interes_historia": "Historia colonial",
    "interes_vivencial": "Turismo vivencial",
    "interes_colonial": "Arquitectura colonial",
}


# ─────────────────────────────────────────────────────────────
# CONFIGURACION DE LA APP Y DE LA BASE DE DATOS
# ─────────────────────────────────────────────────────────────

app = Flask(__name__)                              # crea la aplicacion Flask

# SEGURIDAD: la clave secreta sale de una variable de entorno;
# el valor por defecto SOLO es para desarrollo local.
app.secret_key = os.environ.get("CHASKI_SECRET_KEY", "chaski-dev-no-usar-en-produccion")

# Clave simple del panel /admin (tambien configurable por entorno)
ADMIN_CLAVE = os.environ.get("CHASKI_ADMIN_CLAVE", "chaski2026")

# La BD SQLite se guarda como chaski.db junto a app.py
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE, "chaski.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False   # apaga senales innecesarias del ORM

app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024   # tope de cada pedido (fotos en base64)

db.init_app(app)                                   # conecta el ORM con la aplicacion


def cargar_catalogo_desde_bd():
    """
    FUENTE DE DATOS UNIFICADA: construye los objetos POO leyendo la BD.
    Retorna:
      - principales: dict {clave_motor: LugarPrincipal} (los 14 del sistema experto)
      - catalogo:    list [LugarCatalogo] (todos los lugares del CSV, incluidos los 14)
      - gastronomia: dict {categoria: [LugarGastronomico]}
    """
    catalogo = [lugar_desde_fila(f) for f in Lugar.query.order_by(Lugar.id)]
    principales = {l.clave_motor: l for l in catalogo if isinstance(l, LugarPrincipal)}

    gastronomia = {}                               # dict categoria -> lista de locales
    for local in LugarGastronomia.query.order_by(LugarGastronomia.id).all():  # recorre los locales
        gastronomia.setdefault(local.categoria, []).append(
            lugar_gastronomico_desde_fila(local))  # construye el objeto POO del local

    orden = {c: i for i, c in enumerate(ORDEN_CATEGORIAS_GASTRO)}   # pestanas en orden fijo;
    ordenada = dict(sorted(gastronomia.items(),                      # las no previstas van al final
                           key=lambda par: orden.get(par[0], len(orden))))
    return principales, catalogo, ordenada         # retorna las tres estructuras


def construir_stats():
    """
    Estadisticas REALES desde la BD para el motor y el score hibrido:
    {nombre_lugar: {"satisfaccion": float, "visitantes": int}}.
    Solo de los 14 principales: son los unicos que el motor recomienda.
    """
    stats = {}                                     # dict de estadisticas
    for fila in Lugar.query.filter(Lugar.clave_motor != ""):
        stats[fila.nombre] = {
            "satisfaccion": fila.satisfaccion or 4.0,  # promedio real del feedback
            "visitantes": fila.visitas or 0,           # veces que fue recomendado
        }
    return stats                                   # retorna las estadisticas


# Tabla de lugares turisticos (fuente unica del catalogo regional)
RUTA_CSV = os.path.join(BASE, "lugares_turisticos_puno.csv")

# ── Arranque: crea tablas, siembra/sincroniza y carga el catalogo ──
with app.app_context():                            # contexto de aplicacion para usar la BD
    db.create_all()                                # crea las tablas si no existen
    migrar_columnas_usuario()                      # agrega correo/contrasena_hash a BDs antiguas sin borrar datos
    migrar_columnas_lugar()                        # agrega provincia, distrito, precio... a BDs antiguas
    migrar_columnas_marcador()                     # puntuacion y foto de los lugares del usuario
    if seed_db(RUTA_CSV):                          # principales y gastronomia si la BD esta vacia + sync del CSV
        print(">> Seed inicial ejecutado: catalogo cargado en chaski.db")  # aviso en consola
    PRINCIPALES, CATALOGO, GASTRONOMIA_OCIO = cargar_catalogo_desde_bd()  # objetos POO desde la BD

# Todos los lugares por clave (favoritos, historial y rutas)
TODOS_LUGARES = {l.clave: l for l in CATALOGO}
VISITABLES = [l for l in CATALOGO if l.es_visitable]   # sitios a los que se puede ir
# Cultura viva: fiestas, ceremonias, ferias y artesania (sin platos, bebidas ni danzas)
CULTURA_VIVA = [l for l in CATALOGO if not l.es_visitable and va_en_cultura_viva(l)]
app.jinja_env.globals["fecha_cultura"] = fecha_de       # fecha visible en las tarjetas de cultura

# ── Estadistica de precios (precios.py): umbrales por terciles de las
#    entradas publicadas, usados en /preferencias y en /explorar ──
RESUMEN_PRECIOS = analizar_precios(RUTA_CSV).resumen()
_T1, _T2 = soles(RESUMEN_PRECIOS["t1"]), soles(RESUMEN_PRECIOS["t2"])

# Opciones de presupuesto que ve el usuario (el valor interno no cambia
# porque lo usan las reglas del sistema experto).
OPCIONES_PRESUPUESTO = [
    ("presupuesto_bajo", "Ahorrador", "account_balance_wallet",
     f"Lugares gratis o con entrada de hasta {_T1}"),
    ("presupuesto_medio", "Equilibrado", "balance",
     f"Entradas de hasta {_T2} por lugar"),
    ("presupuesto_alto", "Sin limites", "diamond",
     f"Tambien islas, tours y turismo vivencial de mas de {_T2}"),
]

# Rango en soles de cada nivel de precio (para los filtros y la leyenda)
RANGO_NIVEL = {
    "Bajo": f"gratis o hasta {_T1}",
    "Mediano": f"de {_T1} a {_T2}",
    "Alto": f"mas de {_T2}",
}
app.jinja_env.globals["NOMBRE_NIVEL"] = NOMBRE_NIVEL
app.jinja_env.globals["RANGO_NIVEL"] = RANGO_NIVEL

# Provincias unicas para el filtro de /explorar (Puno primero, luego alfabetico)
PROVINCIAS = sorted({l.provincia for l in CATALOGO if l.provincia},
                    key=lambda p: (p != "Puno", p))

arbol = ArbolDecisiones(PRINCIPALES)               # arbol de decisiones con lugares de la BD

# Grafo de la red vial de Puno (pueblos + carreteras + lanchas) con los
# sitios visitables como nodos; se construye UNA vez y se reutiliza en /ruta.
PLANIFICADOR = PlanificadorRutas(os.path.join(BASE, "red_vial_nodos.csv"),
                                 os.path.join(BASE, "red_vial_aristas.csv"),
                                 VISITABLES)
# Cultura viva y gastronomia tambien son destinos del mapa 3D (prefijo g_ para locales)
PLANIFICADOR.agregar_lugares(CULTURA_VIVA)
PLANIFICADOR.agregar_lugares([lg for locales in GASTRONOMIA_OCIO.values() for lg in locales], prefijo="g_")
app.jinja_env.filters["tiempo"] = formato_tiempo  # {{ minutos | tiempo }} -> '1 h 20 min'
app.jinja_env.globals["viaje_desde_puno"] = PLANIFICADOR.desde_puno  # (km, minutos) desde la Plaza de Armas


# ── Fotos: la carpeta static/imagenes se lee UNA vez al arrancar ──
# (antes se listaba la carpeta en cada pagina y se probaban 4 extensiones
#  con os.path.exists por cada tarjeta)
def _indexar_fotos() -> dict:
    """{clave: 'imagenes/archivo.ext'} con las fotos disponibles."""
    try:
        archivos = os.listdir(os.path.join(BASE, "static", "imagenes"))
    except OSError:                                # carpeta ausente: sin fotos
        return {}
    return {os.path.splitext(f)[0]: f"imagenes/{f}" for f in archivos
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))}


FOTOS = _indexar_fotos()


def fotos_fondo(maximo: int = 10):
    """URLs de fotos al azar para el fondo dinamico."""
    rutas_foto = random.sample(list(FOTOS.values()), min(maximo, len(FOTOS)))
    return [url_for("static", filename=r) for r in rutas_foto]


def imagen_de(clave: str):
    """URL de la foto del lugar (static/imagenes/<clave>.jpg); None si no hay."""
    return url_for("static", filename=FOTOS[clave]) if clave in FOTOS else None


app.jinja_env.globals["imagen_de"] = imagen_de
app.jinja_env.globals["fotos_fondo"] = fotos_fondo     # expone la funcion a las plantillas


# Presupuesto del usuario -> categorias de precio del CSV que puede pagar
PRECIOS_POR_PRESUPUESTO = {
    "presupuesto_bajo": {"Bajo"},
    "presupuesto_medio": {"Bajo", "Mediano"},
    "presupuesto_alto": {"Bajo", "Mediano", "Alto"},
}


def precios_permitidos(hechos) -> set:
    """Une las categorias de precio permitidas por los hechos de presupuesto
    (presupuesto alto tambien trae el hecho medio). Sin presupuesto: todas."""
    permitidos = set()
    for h in hechos:
        permitidos |= PRECIOS_POR_PRESUPUESTO.get(h, set())
    return permitidos or {"Bajo", "Mediano", "Alto"}


def claves_favoritas():
    """Set con las claves de lugares guardados por el usuario actual
    (para pintar el corazon lleno/vacio en las tarjetas)."""
    usuario_id = session.get("usuario_id")         # id del usuario en sesion
    if not usuario_id:                             # si no hay usuario registrado...
        return set()                               # ...no tiene favoritos
    favs = Favorito.query.filter_by(usuario_id=usuario_id).all()  # favoritos del usuario
    return {f.lugar_clave for f in favs}           # solo las claves


app.jinja_env.globals["claves_favoritas"] = claves_favoritas  # disponible en todas las plantillas


def _iniciar_sesion(usuario):
    """Deja al usuario logueado (lo usan /registro y /login)."""
    session.pop("recomendacion_id", None)          # limpia rastros de la sesion anterior
    session.pop("hechos", None)                    # elegira preferencias de nuevo
    session["usuario_id"] = usuario.id             # enlaza la sesion con la BD
    session["destino_bienvenida"] = _elegir_destino_bienvenida()  # bienvenida al azar
    session["usuario"] = {                         # copia ligera para mostrar en pantalla
        "nombre": usuario.nombre,
        "edad": usuario.edad,
        "nacionalidad": usuario.nacionalidad,
        "primera_visita": usuario.primera_visita,
    }


def pide_json() -> bool:
    """True si quien llama es el mapa CHASKI GO (fetch con Accept: application/json)."""
    return request.accept_mimetypes.best_match(["text/html", "application/json"]) == "application/json"


def login_requerido(vista):
    """
    Decorador reutilizable: exige un usuario logueado para entrar a la vista.
    - Si no hay session["usuario_id"], redirige a /login.
    - Si el id de la sesion ya no existe en la BD (sesion vieja o BD
      reiniciada), limpia la sesion y tambien redirige a /login.
    - Si lo llama el mapa 3D (JSON), responde 401 en vez de redirigir.
    """
    @wraps(vista)                                  # conserva nombre y docstring de la vista original
    def envoltura(*args, **kwargs):                # funcion que envuelve a la vista protegida
        usuario_id = session.get("usuario_id")     # id del usuario en la sesion
        if usuario_id and db.session.get(Usuario, usuario_id) is None:  # usuario borrado?
            session.clear()                        # limpia la sesion invalida
            usuario_id = None
        if not usuario_id:                         # si no hay nadie logueado...
            if pide_json():                        # el mapa muestra su propio aviso
                return jsonify(ok=False, error="login", login=url_for("login")), 401
            return redirect(url_for("login"))      # ...lo manda a iniciar sesion
        return vista(*args, **kwargs)              # todo bien: ejecuta la vista original
    return envoltura                               # retorna la vista envuelta


# ─────────────────────────────────────────────────────────────
# RUTAS
# ─────────────────────────────────────────────────────────────

def _elegir_destino_bienvenida():
    """Elige al azar un lugar del catalogo como destino de bienvenida,
    priorizando los que tienen foto para que la tarjeta luzca real."""
    con_foto = [l for l in VISITABLES if l.clave in FOTOS]  # sitios con foto
    lugar = random.choice(con_foto or VISITABLES)  # eleccion al azar
    return {"clave": lugar.clave, "nombre": lugar.nombre, "zona": lugar.zona}


@app.route("/")
def mapa():
    """Pantalla principal = mapa 3D CHASKI GO. Acepta ?lugar=<clave> para abrir
    la ficha de un lugar y ?modo=parati para ver las recomendaciones."""
    return render_template("mapa.html", n_lugares=len(VISITABLES))


@app.route("/inicio")
def bienvenida():
    if "usuario_id" not in session:                # sin sesion iniciada...
        return redirect(url_for("mapa"))           # ...primero el mapa 3D
    if "destino_bienvenida" not in session:        # sesiones antiguas sin destino
        session["destino_bienvenida"] = _elegir_destino_bienvenida()
    return render_template("bienvenida.html", destino=session["destino_bienvenida"])


def _usuarios_por_nombre(nombre):
    """Cuentas SIN correo cuyo nombre coincide (sin distinguir mayusculas).
    Sirve para iniciar sesion con el nombre cuando no se dio correo."""
    nombre = " ".join(nombre.split()).lower()
    return [u for u in Usuario.query.filter(Usuario.correo.is_(None)).all()
            if " ".join((u.nombre or "").split()).lower() == nombre]


@app.route("/registro", methods=["GET", "POST"])
def registro():
    error = None                                   # mensaje de error del formulario
    if request.method == "POST":                   # si el usuario envio el formulario...
        nombre = request.form.get("nombre", "").strip()    # nombre ingresado
        edad = request.form.get("edad", "").strip()        # edad ingresada
        correo = request.form.get("correo", "").strip().lower()   # correo OPCIONAL, en minusculas
        nacionalidad = request.form.get("nacionalidad", "").strip()   # nacionalidad OPCIONAL
        contrasena = request.form.get("contrasena", "")            # contrasena en texto SOLO en memoria
        if not nombre:                             # valida que haya nombre
            error = "Por favor ingresa tu nombre."
        elif not edad.isdigit() or not (1 <= int(edad) <= 110):  # valida la edad
            error = "Ingresa una edad valida."
        elif correo and ("@" not in correo or "." not in correo):  # si escribio correo, que sea valido
            error = "Ese correo no parece valido. Corrigelo o dejalo vacio."
        elif len(contrasena) < 6:                  # exige un minimo de seguridad
            error = "La contrasena debe tener al menos 6 caracteres."
        elif correo and Usuario.query.filter_by(correo=correo).first():  # el correo ya esta registrado?
            error = "Ese correo ya esta registrado. Inicia sesion o usa otro correo."
        elif not correo and _usuarios_por_nombre(nombre):  # sin correo, el nombre es el usuario del login
            error = "Ya hay una cuenta con ese nombre. Agrega un correo o usa un nombre distinto."
        else:
            # ── ENLACE USUARIO-SESION: crea la fila en la tabla Usuario ──
            usuario = Usuario(
                nombre=nombre,                     # nombre del turista
                edad=int(edad),                    # edad validada
                nacionalidad=nacionalidad or None, # None si prefirio no decirlo
                primera_visita=request.form.get("primera") == "si",        # primera vez en Puno?
                correo=correo or None,             # correo unico, o None si no lo dio
            )
            usuario.establecer_contrasena(contrasena)  # guarda SOLO el hash (nunca texto plano)
            db.session.add(usuario)                # agrega la fila a la sesion del ORM
            db.session.commit()                    # guarda en chaski.db (asigna el id)

            _iniciar_sesion(usuario)               # queda LOGUEADO tras registrarse
            return redirect(url_for("bienvenida"))     # bienvenida con destino aleatorio
    return render_template("registro.html", error=error)  # muestra el formulario


@app.route("/login", methods=["GET", "POST"])
def login():
    """Inicio de sesion con correo + contrasena guardados en la BD."""
    error = None                                   # mensaje de error del formulario
    if request.method == "POST":                   # si el usuario envio credenciales...
        identificador = request.form.get("correo", "").strip()     # correo o nombre
        contrasena = request.form.get("contrasena", "")            # contrasena ingresada
        usuario = None
        if "@" in identificador:                   # parece correo: busca por correo
            usuario = Usuario.query.filter_by(correo=identificador.lower()).first()
        else:                                      # si no, por nombre (cuentas sin correo)
            candidatos = _usuarios_por_nombre(identificador)
            if len(candidatos) == 1:               # solo si el nombre es inequivoco
                usuario = candidatos[0]
        if usuario is not None and usuario.verificar_contrasena(contrasena):  # credenciales correctas?
            _iniciar_sesion(usuario)
            return redirect(url_for("bienvenida"))     # bienvenida con destino aleatorio
        # SEGURIDAD: mensaje generico, sin revelar si fallo el correo o la contrasena
        error = "Usuario o contrasena incorrectos."
    return render_template("login.html", error=error)  # muestra el formulario de login


@app.route("/logout")
def logout():
    """Cierra la sesion del usuario y regresa a la bienvenida."""
    session.clear()                                # borra usuario_id, hechos y todo lo demas
    return redirect(url_for("mapa"))               # vuelve al mapa 3D


@app.route("/preferencias", methods=["GET", "POST"])
@login_requerido
def preferencias():
    error = None                                   # mensaje de error del formulario
    if request.method == "POST":                   # si el usuario envio sus preferencias...
        claves_interes = request.form.getlist("intereses")  # chips de interes marcados
        if not claves_interes:                     # valida que haya al menos un interes
            error = "Selecciona al menos un tipo de turismo."
        else:
            hechos = list(claves_interes)          # los intereses son los primeros hechos

            tiempo = request.form.get("tiempo", "tiempo_dia_completo")  # tiempo disponible
            hechos.append(tiempo)                  # agrega el hecho de tiempo
            if tiempo == "tiempo_pocas_horas":     # pocas horas tambien cubre medio dia
                hechos.append("tiempo_medio_dia")

            presupuesto = request.form.get("presupuesto", "presupuesto_medio")  # presupuesto
            hechos.append(presupuesto)             # agrega el hecho de presupuesto
            if presupuesto == "presupuesto_alto":  # presupuesto alto tambien cubre medio
                hechos.append("presupuesto_medio")

            if request.form.get("transporte") == "on":     # si tiene transporte propio...
                hechos.append("transporte_propio")         # ...se agrega el hecho

            session["hechos"] = hechos             # guarda los hechos en la sesion
            return redirect(url_for("resultado"))  # pasa al resultado
    return render_template("preferencias.html", intereses=INTERESES, error=error,
                           opciones_presupuesto=OPCIONES_PRESUPUESTO,
                           resumen_precios=RESUMEN_PRECIOS)


@app.route("/resultado")
@login_requerido
def resultado():
    hechos = session.get("hechos", [])             # hechos elegidos en /preferencias
    if not hechos:                                 # si no hay hechos...
        return redirect(url_for("preferencias"))   # ...regresa a preferencias

    usuario = session.get("usuario", {})           # datos ligeros del usuario para la vista
    usuario_id = session["usuario_id"]             # garantizado por @login_requerido

    stats = construir_stats()                      # lee las estadisticas de la BD UNA sola vez
    motor = construir_motor(stats, PRINCIPALES)    # motor nuevo con estadisticas frescas
    for h in hechos:                               # carga cada hecho del usuario
        motor.agregar_hecho(h)
    conclusiones = motor.inferir()                 # ejecuta el Forward Chaining
    conclusiones = calcular_score_hibrido(         # aplica el filtrado hibrido
        conclusiones, stats, PRINCIPALES, hechos)  # reutiliza las mismas estadisticas

    # ── Rotacion (variedad entre visitas): los lugares cuyo puntaje difiere
    #    en menos de 0.05 se consideran "empatados" y se barajan entre si,
    #    de modo que perfiles iguales no reciban SIEMPRE el mismo orden. ──
    grupos = {}                                    # puntaje redondeado -> lugares
    for c in conclusiones:                         # agrupa por bandas de 0.05
        banda = round(c["score_hibrido"] / 0.05)
        grupos.setdefault(banda, []).append(c)
    conclusiones = []                              # reconstruye la lista final
    for banda in sorted(grupos, reverse=True):     # de mayor a menor puntaje
        random.shuffle(grupos[banda])              # baraja SOLO dentro del empate
        conclusiones.extend(grupos[banda])

    # ── Presupuesto: el lugar #1 y las rutas tambien deben caber en el
    #    presupuesto elegido (igual que las sugerencias del catalogo).
    #    Si NINGUN lugar cabe, se muestra el mejor con un aviso. ──
    precios_ok = precios_permitidos(hechos)        # categorias de precio que caben en el presupuesto
    explicaciones = motor.explicaciones            # reglas que dispararon cada conclusion

    def lugar_de(conclusion):
        return PRINCIPALES.get(conclusion.replace("recomendar_", ""))

    def cabe(conclusion):
        """True si el lugar (o todos los lugares de una ruta) caben en el presupuesto."""
        lugar_c = lugar_de(conclusion)
        if lugar_c is not None:
            return lugar_c.categoria_precio in precios_ok
        return all(cabe(c) for c in explicaciones[conclusion]["condiciones"])  # ruta combinada

    lugares = [c for c in conclusiones if lugar_de(c["conclusion"])]   # recomendaciones de lugares
    rutas = [c for c in conclusiones if not lugar_de(c["conclusion"]) and cabe(c["conclusion"])]
    en_presupuesto = [c for c in lugares if cabe(c["conclusion"])]
    fuera_de_presupuesto = bool(lugares) and not en_presupuesto
    lugares = en_presupuesto or lugares

    # ── Ruleta entre los 3 mejores (mas probabilidad al de mayor puntaje)
    #    para que las recomendaciones varien entre visitas ──
    if len(lugares) > 1:
        candidatos = lugares[:3]                   # los 3 mejores puntajes
        pesos = [max(c["score_hibrido"], 0.01) ** 3
                 for c in candidatos]              # peso proporcional al score^3
        elegido = random.choices(candidatos, weights=pesos, k=1)[0]  # ruleta
        lugares.remove(elegido)                    # lo quita de su posicion...
        lugares.insert(0, elegido)                 # ...y lo pone de primero

    top = lugares[0] if lugares else None          # mejor conclusion
    lugar = lugar_de(top["conclusion"]) if top else None  # objeto POO del lugar #1
    explicacion = []                               # reglas disparadas en lenguaje natural
    feedback_util = None                           # voto actual del usuario (None = sin votar)

    if lugar:
        # ── HISTORIAL: guarda la recomendacion #1 en la BD ──
        hechos_json = json.dumps(sorted(hechos))   # hechos serializados y ordenados
        rec_id = session.get("recomendacion_id")   # ultima recomendacion de esta sesion
        rec = db.session.get(Recomendacion, rec_id) if rec_id else None  # la busca en la BD
        misma = (rec is not None and rec.usuario_id == usuario_id       # es la misma consulta?
                 and rec.hechos == hechos_json and rec.lugar_clave == lugar.clave)
        if not misma:                              # solo crea una fila si la consulta es NUEVA
            rec = Recomendacion(usuario_id=usuario_id, lugar_clave=lugar.clave, hechos=hechos_json)
            db.session.add(rec)                    # agrega la fila del historial
            fila_lugar = Lugar.query.filter_by(clave=lugar.clave).first()  # fila del lugar en la BD
            fila_lugar.visitas = (fila_lugar.visitas or 0) + 1   # suma una visita
            db.session.commit()                    # guarda historial + contador
            session["recomendacion_id"] = rec.id   # recuerda la fila para el feedback
        feedback_util = rec.util                   # voto ya emitido (para pintar los botones)

        # Modo explicacion: reglas disparadas en lenguaje natural
        for item in conclusiones:                  # recorre todas las conclusiones
            exp = explicaciones[item["conclusion"]]
            lugar_i = lugar_de(item["conclusion"])
            explicacion.append({
                "regla": exp["regla_num"],         # numero de regla disparada
                "condiciones": " Y ".join(ETIQUETAS_HECHOS.get(c, c.replace("_", " "))
                                          for c in exp["condiciones"]),  # texto SI...
                "nombre": lugar_i.nombre if lugar_i else item["conclusion"],  # texto ENTONCES...
                "fuera": not cabe(item["conclusion"]),  # descartado por presupuesto
            })

    # Sugerencias del catalogo segun intereses y presupuesto: cuenta cuantas
    # categorias coinciden con los intereses y descarta lo que no cabe.
    intereses_usuario = intereses_de(hechos)       # 'interes_x' -> 'x'
    del_catalogo = []                              # tarjetas de sugerencias
    if intereses_usuario:                          # solo si el usuario marco intereses
        completos, parciales = [], []              # separa por nivel de coincidencia
        for lc in VISITABLES:                      # solo sitios a los que se puede ir
            if lc.categoria_precio not in precios_ok or lc is lugar:
                continue                           # fuera del presupuesto, o es el lugar #1
            coincidencias = len(lc.categorias & intereses_usuario)  # intereses en comun
            if coincidencias == 0:                 # sin relacion con lo marcado
                continue                           # no se sugiere (filtro estricto)
            if coincidencias == len(intereses_usuario):
                completos.append(lc)               # cumple TODOS los intereses marcados
            else:
                parciales.append((coincidencias, lc))  # cumple solo algunos
        random.shuffle(completos)                  # variedad entre visitas (rotacion)
        random.shuffle(parciales)                  # baraja antes de ordenar: rompe empates
        parciales.sort(key=lambda x: x[0], reverse=True)   # mas coincidencias primero
        candidatos = ([(len(intereses_usuario), lc) for lc in completos]
                      + parciales)                 # prioridad: matches completos
        del_catalogo = [{"lugar": lc, "match": int(100 * n / len(intereses_usuario))}
                        for n, lc in candidatos[:12]]      # top 12 (carrusel) con porcentaje real

    return render_template(
        "resultado.html",
        usuario=usuario, top=top, lugar=lugar, del_catalogo=del_catalogo,
        explicacion=explicacion, rutas=rutas,
        fuera_de_presupuesto=fuera_de_presupuesto,
        n_hechos=len(hechos),
        feedback_util=feedback_util,               # estado del voto para los botones
    )


@app.route("/feedback", methods=["POST"])
@login_requerido
def feedback():
    """Recibe el pulgar arriba/abajo de resultado.html y ajusta la
    satisfaccion REAL del lugar (alimenta el score hibrido)."""
    rec_id = session.get("recomendacion_id")       # recomendacion actual de la sesion
    voto = request.form.get("voto")                # 'si' (util) o 'no' (no util)
    rec = db.session.get(Recomendacion, rec_id) if rec_id else None  # fila del historial
    if rec is not None and voto in ("si", "no"):   # valida que exista y el voto sea correcto
        rec.util = (voto == "si")                  # guarda el feedback en el historial
        db.session.flush()                         # para que el voto entre en el promedio
        fila_lugar = Lugar.query.filter_by(clave=rec.lugar_clave).first()  # fila del lugar
        if fila_lugar:                             # si el lugar existe en la BD...
            recalcular_satisfaccion(fila_lugar)    # ...actualiza su satisfaccion real
        db.session.commit()                        # guarda voto + satisfaccion
    return redirect(url_for("resultado"))          # vuelve al resultado (botones pintados)


@app.route("/favorito/<clave>", methods=["POST"])
@login_requerido
def favorito_toggle(clave):
    """Boton 'Guardar en mi viaje': agrega o quita el lugar de favoritos."""
    usuario_id = session["usuario_id"]             # garantizado por @login_requerido
    if clave not in TODOS_LUGARES:                 # la clave debe existir en el catalogo
        if pide_json():
            return jsonify(ok=False, error="clave"), 404
        return redirect(request.referrer or url_for("explorar"))  # ignora claves invalidas
    fav = Favorito.query.filter_by(usuario_id=usuario_id,
                                   lugar_clave=clave).first()  # ya estaba guardado?
    if fav:                                        # si ya existia...
        db.session.delete(fav)                     # ...se quita (toggle)
    else:                                          # si no existia...
        db.session.add(Favorito(usuario_id=usuario_id,  # ...se guarda el favorito
                                lugar_clave=clave))
    db.session.commit()                            # persiste el cambio
    if pide_json():                                # el mapa 3D actualiza el corazon sin recargar
        return jsonify(ok=True, guardado=fav is None)
    return redirect(request.referrer or url_for("favoritos"))  # regresa a la misma pagina


@app.route("/favoritos")
@login_requerido
def favoritos():
    """Pagina 'Mi viaje': lista los lugares guardados por el usuario."""
    usuario_id = session["usuario_id"]             # garantizado por @login_requerido
    favs = (Favorito.query.filter_by(usuario_id=usuario_id)
            .order_by(Favorito.fecha.desc()).all())    # favoritos mas recientes primero
    lugares = []                                   # tarjetas a mostrar
    for f in favs:                                 # recorre cada favorito
        obj = TODOS_LUGARES.get(f.lugar_clave)     # resuelve la clave a su objeto POO
        if obj:                                    # si el lugar existe...
            lugares.append({"lugar": obj, "fecha": f.fecha})  # ...se agrega con su fecha
    return render_template("favoritos.html", lugares=lugares,
                           usuario=session.get("usuario", {}))


@app.route("/explorar")
@login_requerido
def explorar():
    """Catalogo con filtros. Dos secciones: 'lugares' (sitios a los que se
    puede ir) y 'cultura' (fiestas, ceremonias, ferias y artesania con su fecha)."""
    seccion = "cultura" if request.args.get("seccion") == "cultura" else "lugares"
    provincia = request.args.get("provincia", "")  # filtro de provincia elegido
    categoria = request.args.get("categoria", "")  # filtro de categoria elegido
    precio = request.args.get("precio", "")        # filtro de categoria de precio
    lugares = CULTURA_VIVA if seccion == "cultura" else VISITABLES
    if provincia:                                  # aplica filtro de provincia
        lugares = [l for l in lugares if l.provincia == provincia]
    if categoria:                                  # aplica filtro de categoria
        lugares = [l for l in lugares if categoria in l.categorias]
    if precio:                                     # aplica filtro de precio
        lugares = [l for l in lugares if l.categoria_precio == precio]
    return render_template("explorar.html", lugares=lugares, provincias=PROVINCIAS,
                           seccion=seccion, provincia=provincia, categoria=categoria,
                           precio=precio, precios=["Bajo", "Mediano", "Alto"],
                           categorias=COLUMNAS_CATEGORIA,
                           n_visitables=len(VISITABLES), n_cultura=len(CULTURA_VIVA))


def _coordenada(texto, minimo, maximo):
    """Convierte el parametro de la URL a float validando su rango; None si no sirve."""
    try:
        valor = float(texto)
    except (TypeError, ValueError):
        return None
    return valor if minimo <= valor <= maximo else None


@app.route("/ruta/<clave>")
@login_requerido
def ruta(clave):
    """Camino mas rapido desde la ubicacion del usuario hasta el lugar.
    Si la URL no trae lat/lon, la pagina pide el GPS del navegador y se recarga."""
    lugar = TODOS_LUGARES.get(clave)
    if lugar is None or not lugar.es_visitable:    # clave inexistente, o danza/plato/fiesta
        return redirect(url_for("explorar"))
    lat = _coordenada(request.args.get("lat"), -90, 90)
    lon = _coordenada(request.args.get("lon"), -180, 180)
    if lat is None or lon is None:                 # todavia no hay ubicacion
        return render_template("ruta.html", lugar=lugar, clave=clave, pedir_ubicacion=True,
                               partida=PlanificadorRutas.PARTIDA_POR_DEFECTO)

    resultado = PLANIFICADOR.calcular(lat, lon, clave)
    segmentos = []                                 # tramos para dibujar en Leaflet
    if resultado["ok"]:
        segmentos = [{"tipo": arista.tipo, "puntos": [[a.lat, a.lon], [b.lat, b.lon]]}
                     for a, b, arista in resultado["principal"].tramos]
    return render_template("ruta.html", lugar=lugar, clave=clave, pedir_ubicacion=False,
                           r=resultado, segmentos=segmentos,
                           desde_puno=request.args.get("desde") == "puno",
                           red=PLANIFICADOR.resumen())


# ─────────────────────────────────────────────────────────────
# CHASKI GO: API DEL MAPA 3D
# ─────────────────────────────────────────────────────────────

def _fotos_de(clave: str) -> list:
    """Galeria del lugar: static/imagenes/<clave>.jpg y <clave>_2.jpg, <clave>_3.jpg..."""
    fotos = [url_for("static", filename=FOTOS[clave])] if clave in FOTOS else []
    n = 2
    while f"{clave}_{n}" in FOTOS:
        fotos.append(url_for("static", filename=FOTOS[f"{clave}_{n}"]))
        n += 1
    return [{"url": u} for u in fotos]


def _lugar_a_dict(lugar, ident: str, tipo: str) -> dict:
    """Serializa cualquier objeto POO al formato del mapa. POLIMORFISMO:
    ficha(), precio_estimado(), categoria_mapa() y url_google_maps() se
    llaman igual sin preguntar de que clase es el lugar."""
    ficha = [[k, v] for k, v in lugar.ficha().items() if v]
    datos = {
        "id": ident,                               # clave unica del marcador
        "tipo": tipo,                              # principal / catalogo / cultura / gastronomia
        "nombre": lugar.nombre,
        "cat": lugar.categoria_mapa(),             # icono y color del marcador
        "lat": lugar.lat,
        "lon": lugar.lon,
        "precio": lugar.precio_estimado(),
        "maps": lugar.url_google_maps(),
        "fotos": _fotos_de(lugar.clave),
        "wiki": None,
    }
    if tipo == "mio":                              # lugar que marco el propio usuario
        datos.update(zona="Agregado por ti", desc=lugar.descripcion, simbolo=lugar.simbolo,
                     marcador=lugar.ident, tipo_marcador=lugar.tipo, puntuacion=lugar.puntuacion)
        if lugar.foto:                             # foto propia (solo la ve su dueno)
            datos["fotos"] = [{"url": url_for("foto_marcador", nombre=lugar.foto)}]
    elif tipo == "gastronomia":
        datos.update(zona=lugar.direccion, desc=lugar.tip, direccion=lugar.direccion,
                     rating=lugar.rating, resenas=lugar.resenas, subtipo=lugar.categoria)
    else:
        datos.update(zona=lugar.zona, desc=lugar.descripcion, intereses=sorted(lugar.categorias))
        if tipo == "cultura":                      # fiestas y ferias: la fecha va primero
            datos["fecha"] = fecha_de(lugar)
            ficha.insert(0, ["Fecha", fecha_de(lugar)])
    datos["ficha"] = ficha
    return datos


def _para_ti_actual() -> dict:
    """Recomendaciones del sistema experto para los hechos de la sesion
    (los que el usuario eligio en /preferencias), listas para el mapa 3D:
    lugares marcados en dorado con su score y su regla, y las rutas combinadas."""
    hechos = session.get("hechos", [])
    if not hechos or not session.get("usuario_id"):
        return {"activo": False}
    stats = construir_stats()
    motor = construir_motor(stats, PRINCIPALES)
    for h in hechos:
        motor.agregar_hecho(h)
    conclusiones = calcular_score_hibrido(motor.inferir(), stats, PRINCIPALES, hechos)
    explicaciones = motor.explicaciones
    precios_ok = precios_permitidos(hechos)

    def lugar_de(conclusion):
        return PRINCIPALES.get(conclusion.replace("recomendar_", ""))

    lugares = [c for c in conclusiones if lugar_de(c["conclusion"])]
    en_presupuesto = [c for c in lugares if lugar_de(c["conclusion"]).categoria_precio in precios_ok]
    lugares = en_presupuesto or lugares
    marcados = {}                                  # clave del marcador -> por que se recomienda
    for puesto, c in enumerate(lugares, start=1):
        lugar = lugar_de(c["conclusion"])
        exp = explicaciones.get(c["conclusion"], {})
        marcados[lugar.clave] = {
            "puesto": puesto,
            "score": int(c["score_hibrido"] * 100),
            "origen": "experto",
            "regla": exp.get("regla_num"),
            "motivo": " Y ".join(ETIQUETAS_HECHOS.get(h, h.replace("_", " "))
                                 for h in exp.get("condiciones", [])),
        }
    top = lugar_de(lugares[0]["conclusion"]).clave if lugares else None

    rutas = []                                     # rutas combinadas del motor (ej. Uros + Taquile)
    for c in conclusiones:
        if lugar_de(c["conclusion"]):
            continue
        claves = [lugar_de(h).clave for h in explicaciones.get(c["conclusion"], {}).get("condiciones", [])
                  if lugar_de(h)]
        if len(claves) > 1 and all(TODOS_LUGARES[k].categoria_precio in precios_ok for k in claves):
            rutas.append({"id": c["conclusion"], "detalle": c.get("detalle", ""), "claves": claves})

    intereses = intereses_de(hechos)               # sugerencias del catalogo (igual que /resultado)
    sugeridos = []
    for lc in VISITABLES:
        if lc.clave in marcados or lc.categoria_precio not in precios_ok:
            continue
        n = len(lc.categorias & intereses)
        if n:
            sugeridos.append((n, lc))
    sugeridos.sort(key=lambda x: x[0], reverse=True)
    for n, lc in sugeridos[:12]:
        pct = int(100 * n / len(intereses))
        marcados[lc.clave] = {"score": pct, "origen": "catalogo",
                              "motivo": f"coincide con el {pct}% de tus intereses"}

    return {"activo": True, "top": top, "lugares": marcados, "rutas": rutas,
            "intereses": [INTERESES[h] for h in hechos if h in INTERESES]}


@app.route("/api/mapa")
def api_mapa():
    """Todo lo que necesita el mapa 3D CHASKI GO en un solo JSON."""
    lugares = []
    for l in VISITABLES:                           # sitios a los que se puede ir
        if l.lat is None:
            continue
        tipo = "principal" if isinstance(l, LugarPrincipal) else "catalogo"
        lugares.append(_lugar_a_dict(l, l.clave, tipo))
    for l in CULTURA_VIVA:                         # fiestas, ferias y artesania (con su fecha)
        if l.lat is not None:
            lugares.append(_lugar_a_dict(l, l.clave, "cultura"))
    for locales in GASTRONOMIA_OCIO.values():      # restaurantes, bares, parques...
        for lg in locales:
            if lg.lat:
                lugares.append(_lugar_a_dict(lg, "g_" + lg.clave, "gastronomia"))

    usuario = session.get("usuario") if session.get("usuario_id") else None
    if session.get("usuario_id"):                  # los lugares que agrego el usuario (solo los suyos)
        for m in _marcadores_de(session["usuario_id"]):
            lugares.append(_lugar_a_dict(lugar_usuario_desde_fila(m), f"u_{m.id}", "mio"))
    return jsonify(
        lugares=lugares,
        categorias=CATEGORIAS_MAPA,
        tipos_marcador=[{"clave": k, "nombre": n, "simbolo": ico} for k, (n, ico) in TIPOS_MARCADOR.items()],
        equivalentes={},
        favoritos=sorted(claves_favoritas()),
        usuario={"nombre": usuario.get("nombre", "")} if usuario else None,
        para_ti=_para_ti_actual(),
    )


@app.route("/api/ruta/<ident>")
def api_ruta(ident):
    """Ruta mas rapida (Dijkstra) hacia un marcador del mapa 3D. Devuelve los
    tramos para dibujarlos; el navegador los ajusta a las calles con OSRM.
    Sin GPS (o fuera de Puno) parte de la Plaza de Armas de Puno."""
    lat = _coordenada(request.args.get("lat"), -90, 90)
    lon = _coordenada(request.args.get("lon"), -180, 180)
    desde_puno = lat is None or lon is None
    if desde_puno:
        lat, lon = PlanificadorRutas.PARTIDA_POR_DEFECTO
    if ident.startswith("u_"):                     # lugar marcado por el usuario: punto libre
        m = _marcador_propio(ident[2:])
        if m is None:
            return jsonify(ok=False, error="Ese lugar no existe."), 404
        r = PLANIFICADOR.calcular_a_punto(lat, lon, m.lat, m.lon, m.nombre)
    else:
        r = PLANIFICADOR.calcular(lat, lon, ident)
    if not r["ok"]:
        return jsonify(ok=False, error=r["error"]), 404
    p = r["principal"]
    return jsonify(
        ok=True,
        km=round(p.km, 1),
        minutos=round(p.minutos),
        tiempo=formato_tiempo(p.minutos),
        desde_puno=desde_puno or r["fuera_de_region"],
        segmentos=[{"tipo": a.tipo, "puntos": [[x.lon, x.lat], [y.lon, y.lat]]}
                   for x, y, a in p.tramos],
        pasos=[{k: paso[k] for k in ("via", "desde", "hasta", "km_txt", "tiempo_txt", "tipo")}
               for paso in r["pasos"]],
        maps=r["url_maps"],
    )


# ── Lugares de interes del usuario (marcadores propios) ──
REGION_PUNO = {"lat": (-17.6, -12.9), "lon": (-71.6, -68.4)}   # caja de la region (igual que el mapa)
MAX_MARCADORES = 200                               # tope por usuario
CARPETA_SUBIDAS = os.path.join(BASE, "subidas")    # fotos de los lugares del usuario (fuera de static/)
MAX_FOTO_BYTES = 3 * 1024 * 1024                   # 3 MB por foto (el navegador ya la reduce)
FIRMAS_FOTO = {b"\xff\xd8\xff": "jpg", b"\x89PNG\r\n\x1a\n": "png", b"RIFF": "webp"}


def _guardar_foto(data_url: str):
    """Recibe la foto como data URL (el mapa la reduce a JPEG antes de enviarla),
    revisa que de verdad sea una imagen y la guarda con un nombre al azar.
    Retorna (nombre_archivo, error)."""
    try:
        cabecera, datos = data_url.split(",", 1)
        if not cabecera.startswith("data:image/") or ";base64" not in cabecera:
            raise ValueError
        crudo = base64.b64decode(datos, validate=True)
    except (ValueError, TypeError):
        return None, "La foto no es valida."
    if len(crudo) > MAX_FOTO_BYTES:
        return None, "La foto pesa demasiado (maximo 3 MB)."
    ext = next((e for firma, e in FIRMAS_FOTO.items() if crudo.startswith(firma)), None)
    if ext == "webp" and crudo[8:12] != b"WEBP":
        ext = None
    if ext is None:                                # no es JPG, PNG ni WEBP de verdad
        return None, "Solo se aceptan fotos JPG, PNG o WEBP."
    os.makedirs(CARPETA_SUBIDAS, exist_ok=True)
    nombre = f"{uuid.uuid4().hex}.{ext}"
    with open(os.path.join(CARPETA_SUBIDAS, nombre), "wb") as f:
        f.write(crudo)
    return nombre, None


def _borrar_foto(nombre):
    if nombre:
        try:
            os.remove(os.path.join(CARPETA_SUBIDAS, os.path.basename(nombre)))
        except OSError:
            pass


@app.route("/api/marcadores/foto/<nombre>")
@login_requerido
def foto_marcador(nombre):
    """Entrega la foto SOLO a su dueno (los lugares propios son privados)."""
    m = MarcadorUsuario.query.filter_by(foto=nombre, usuario_id=session["usuario_id"]).first()
    if m is None:
        abort(404)
    return send_from_directory(CARPETA_SUBIDAS, m.foto)


def _marcadores_de(usuario_id):
    return (MarcadorUsuario.query.filter_by(usuario_id=usuario_id)
            .order_by(MarcadorUsuario.creado).all())


def _marcador_propio(ident):
    """El marcador SOLO si pertenece al usuario de la sesion (nadie ve los de otros)."""
    if not str(ident).isdigit() or not session.get("usuario_id"):
        return None
    return MarcadorUsuario.query.filter_by(id=int(ident), usuario_id=session["usuario_id"]).first()


def _validar_marcador(datos, parcial=False):
    """Limpia y valida lo que manda el mapa. Retorna (campos, error)."""
    campos = {}
    if not parcial or "nombre" in datos:
        nombre = " ".join(str(datos.get("nombre", "")).split())[:80]
        if not nombre:
            return None, "Ponle un nombre a tu lugar."
        campos["nombre"] = nombre
    if "nota" in datos:
        campos["nota"] = str(datos.get("nota") or "").strip()[:300]
    if "tipo" in datos:
        campos["tipo"] = datos["tipo"] if datos["tipo"] in TIPOS_MARCADOR else "otro"
    if "puntuacion" in datos:                      # 1 a 5 estrellas, o vacio
        p = datos.get("puntuacion")
        campos["puntuacion"] = int(p) if str(p) in ("1", "2", "3", "4", "5") else None
    if not parcial or "lat" in datos or "lon" in datos:
        lat = _coordenada(datos.get("lat"), *REGION_PUNO["lat"])
        lon = _coordenada(datos.get("lon"), *REGION_PUNO["lon"])
        if lat is None or lon is None:
            return None, "El punto debe estar dentro de la region Puno."
        campos.update(lat=lat, lon=lon)
    return campos, None


@app.route("/api/marcadores", methods=["POST"])
@login_requerido
def crear_marcador():
    """Agrega un lugar de interes propio en el punto que el usuario toco en el mapa."""
    usuario_id = session["usuario_id"]
    if MarcadorUsuario.query.filter_by(usuario_id=usuario_id).count() >= MAX_MARCADORES:
        return jsonify(ok=False, error=f"Llegaste al maximo de {MAX_MARCADORES} lugares."), 400
    datos = request.get_json(silent=True) or {}
    campos, error = _validar_marcador(datos)
    if error:
        return jsonify(ok=False, error=error), 400
    if datos.get("foto"):
        campos["foto"], error = _guardar_foto(datos["foto"])
        if error:
            return jsonify(ok=False, error=error), 400
    m = MarcadorUsuario(usuario_id=usuario_id, **campos)
    db.session.add(m)
    db.session.commit()
    return jsonify(ok=True, lugar=_lugar_a_dict(lugar_usuario_desde_fila(m), f"u_{m.id}", "mio"))


@app.route("/api/marcadores/<ident>", methods=["PUT", "DELETE"])
@login_requerido
def editar_marcador(ident):
    """Edita (nombre, nota, icono o posicion) o borra un lugar propio."""
    m = _marcador_propio(ident)
    if m is None:
        return jsonify(ok=False, error="Ese lugar no existe."), 404
    if request.method == "DELETE":
        _borrar_foto(m.foto)
        db.session.delete(m)
        db.session.commit()
        return jsonify(ok=True)
    datos = request.get_json(silent=True) or {}
    campos, error = _validar_marcador(datos, parcial=True)
    if error:
        return jsonify(ok=False, error=error), 400
    if datos.get("foto"):                          # foto nueva: reemplaza la anterior
        nueva, error = _guardar_foto(datos["foto"])
        if error:
            return jsonify(ok=False, error=error), 400
        _borrar_foto(m.foto)
        campos["foto"] = nueva
    elif datos.get("quitar_foto"):
        _borrar_foto(m.foto)
        campos["foto"] = None
    for k, v in campos.items():
        setattr(m, k, v)
    db.session.commit()
    return jsonify(ok=True, lugar=_lugar_a_dict(lugar_usuario_desde_fila(m), f"u_{m.id}", "mio"))


@app.route("/gastronomia")
@login_requerido
def gastronomia():
    categorias = list(GASTRONOMIA_OCIO.keys())     # pestanas desde la BD
    activa = request.args.get("categoria", categorias[0])  # pestana activa
    if activa not in GASTRONOMIA_OCIO:             # pestana invalida?
        activa = categorias[0]                     # vuelve a la primera
    lugares = GASTRONOMIA_OCIO[activa]             # locales de la pestana activa
    total = sum(len(v) for v in GASTRONOMIA_OCIO.values())  # total de locales verificados
    return render_template("gastronomia.html", categorias=categorias,
                           activa=activa, lugares=lugares, total=total)


@app.route("/arbol", methods=["GET", "POST"])
@login_requerido
def arbol_view():
    if request.args.get("reset"):                  # boton reiniciar
        session["arbol_camino"] = []               # borra el camino recorrido
        return redirect(url_for("arbol_view"))
    if request.args.get("back"):                   # boton atras
        camino = session.get("arbol_camino", [])   # camino actual
        session["arbol_camino"] = camino[:-1]      # quita la ultima respuesta
        return redirect(url_for("arbol_view"))

    camino = session.get("arbol_camino", [])       # camino recorrido hasta ahora

    if request.method == "POST":                   # el usuario respondio una pregunta
        respuesta = request.form.get("respuesta")  # respuesta elegida
        if respuesta:                              # si es valida...
            camino = camino + [respuesta]          # ...se agrega al camino
            session["arbol_camino"] = camino       # ...y se guarda en la sesion
        return redirect(url_for("arbol_view"))

    nodo = arbol.navegar(camino)                   # nodo alcanzado con el camino
    if nodo is None:                               # camino invalido (sesion vieja)
        session["arbol_camino"] = []               # reinicia el camino
        return redirect(url_for("arbol_view"))

    lugar = arbol.obtener_lugar(nodo)              # lugar recomendado si es hoja
    return render_template("arbol.html", nodo=nodo, camino=camino, lugar=lugar)


@app.route("/admin")
def admin():
    """Panel simple de estadisticas. Acceso: /admin?clave=chaski2026
    (o el valor de la variable de entorno CHASKI_ADMIN_CLAVE)."""
    if request.args.get("clave") != ADMIN_CLAVE:   # valida la clave de la URL
        return render_template("admin.html", autorizado=False), 403  # acceso denegado

    # ── LECTURA UNICA: cada tabla se lee UNA vez y todos los indicadores
    #    se derivan de esas listas en memoria ──
    usuarios = Usuario.query.order_by(Usuario.creado.desc()).all()
    recomendaciones = Recomendacion.query.all()
    favoritos_bd = Favorito.query.all()
    lugares_bd = Lugar.query.all()

    edades = [u.edad for u in usuarios]
    edad_promedio = round(sum(edades) / len(edades), 1) if edades else 0

    zona_de = {l.clave: (l.zona or "Sin zona") for l in lugares_bd}       # clave -> zona
    satisfaccion_de = {l.clave: l.satisfaccion for l in lugares_bd}       # clave -> satisfaccion real
    votados = [r for r in recomendaciones if r.util is not None]          # filas con pulgar
    conteo = Counter(r.lugar_clave for r in recomendaciones)              # veces recomendado
    conteo_zonas = Counter(zona_de[r.lugar_clave] for r in recomendaciones
                           if r.lugar_clave in zona_de)
    votos_por_lugar = Counter(r.lugar_clave for r in votados)
    rec_por_usuario = Counter(r.usuario_id for r in recomendaciones)
    fav_por_usuario = Counter(f.usuario_id for f in favoritos_bd)
    conteo_intereses = Counter(h for r in recomendaciones
                               for h in json.loads(r.hechos or "[]") if h.startswith("interes_"))
    positivos = sum(1 for r in votados if r.util)

    usuarios_tabla = [{
        "nombre": u.nombre,
        "edad": u.edad,
        "nacionalidad": u.nacionalidad or "-",
        "primera": "Si" if u.primera_visita else "No",
        "fecha": u.creado.strftime("%d/%m/%Y") if u.creado else "-",
        "n_recomendaciones": rec_por_usuario[u.id],
        "n_favoritos": fav_por_usuario[u.id],
    } for u in usuarios]

    mas_recomendados = [{                          # top 10
        "nombre": TODOS_LUGARES[clave].nombre if clave in TODOS_LUGARES else clave,
        "veces": n,
        "satisfaccion": satisfaccion_de.get(clave, 4.0),
        "votos": votos_por_lugar[clave],           # 0 => todavia es el 4.0 por defecto
    } for clave, n in conteo.most_common(10)]

    zonas_top = [{"nombre": z, "veces": n} for z, n in conteo_zonas.most_common()]
    intereses_top = [{"nombre": INTERESES.get(h, h), "veces": n}
                     for h, n in conteo_intereses.most_common()]
    pct_positivo = round(100 * positivos / len(votados)) if votados else None  # % de utilidad

    return render_template("admin.html", autorizado=True,
                           total_usuarios=len(usuarios),
                           total_recomendaciones=len(recomendaciones),
                           total_favoritos=len(favoritos_bd),
                           edad_promedio=edad_promedio,
                           usuarios_tabla=usuarios_tabla,
                           mas_recomendados=mas_recomendados,
                           zonas_top=zonas_top,
                           intereses_top=intereses_top,
                           votos_total=len(votados),
                           pct_positivo=pct_positivo)


if __name__ == "__main__":
    app.run(debug=True)                            # servidor de desarrollo en el puerto 5000
