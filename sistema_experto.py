# ============================================================
# SISTEMA EXPERTO — Motor de inferencia Forward Chaining
# Universidad Nacional del Altiplano — Programacion Orientada a Objetos
# ============================================================


class SistemaExperto:
    """
    Motor de inferencia con Forward Chaining.

    Encapsulamiento: atributos privados; solo se exponen las explicaciones
    (de solo lectura) y los metodos para cargar reglas, hechos e inferir.
    """

    def __init__(self):
        self._reglas = []                          # base de conocimiento (lista de reglas)
        self._hechos = set()                       # memoria de trabajo (hechos conocidos)
        self._conclusiones = []                    # conclusiones 'recomendar_*' disparadas
        self._explicaciones = {}                   # explicacion de cada conclusion

    @property
    def explicaciones(self):
        return dict(self._explicaciones)           # copia defensiva de las explicaciones

    def agregar_regla(self, condiciones, conclusion, detalle="", puntaje=1.0):
        """Agrega una regla SI...ENTONCES a la base de conocimiento."""
        self._reglas.append({
            "condiciones": condiciones,            # lista de hechos requeridos
            "conclusion": conclusion,              # hecho que se deriva
            "detalle": detalle,                    # texto explicativo de la regla
            "puntaje": puntaje,                    # puntaje base de la regla
            "disparada": False,                    # bandera de control del motor
        })

    def agregar_hecho(self, hecho):
        """Agrega un hecho a la memoria de trabajo."""
        self._hechos.add(hecho)                    # inserta el hecho en el set

    def inferir(self):
        """Motor de inferencia — Forward Chaining."""
        self._conclusiones = []                    # arranca sin conclusiones
        self._explicaciones = {}                   # arranca sin explicaciones
        for r in self._reglas:                     # asegura banderas limpias
            r["disparada"] = False

        hubo_cambio = True                         # bandera del ciclo de inferencia
        while hubo_cambio:                         # repite mientras se deriven hechos nuevos
            hubo_cambio = False                    # asume que no habra cambios
            for i, regla in enumerate(self._reglas):   # evalua cada regla
                if regla["disparada"]:             # si ya se disparo antes...
                    continue                       # ...se salta
                if all(c in self._hechos for c in regla["condiciones"]):  # si TODAS las condiciones se cumplen
                    regla["disparada"] = True      # marca la regla como usada
                    c = regla["conclusion"]        # hecho derivado por la regla
                    self._hechos.add(c)            # lo agrega a la memoria de trabajo
                    if c.startswith("recomendar_"):    # si es una recomendacion...
                        self._conclusiones.append({    # ...la registra como conclusion
                            "conclusion": c,           # hecho concluido
                            "detalle": regla["detalle"],   # texto explicativo
                            "regla_num": i + 1,        # numero de regla (para el modo explicacion)
                            "puntaje": regla["puntaje"],   # puntaje base
                        })
                    self._explicaciones[c] = {     # guarda la explicacion de la conclusion
                        "condiciones": regla["condiciones"],   # condiciones que la activaron
                        "regla_num": i + 1,        # numero de regla
                    }
                    hubo_cambio = True             # hubo un hecho nuevo: otra pasada

        vistos, unicos = set(), []                 # estructuras para eliminar duplicados
        for c in sorted(self._conclusiones, key=lambda x: x["puntaje"], reverse=True):  # ordena por puntaje
            if c["conclusion"] not in vistos:      # si la conclusion no se registro aun...
                vistos.add(c["conclusion"])        # ...se marca como vista
                unicos.append(c)                   # ...y se conserva
        self._conclusiones = unicos                # se queda solo con conclusiones unicas
        return self._conclusiones                  # retorna la lista ordenada


def construir_motor(stats: dict, lugares: dict) -> SistemaExperto:
    """
    Construye el motor con las reglas del proyecto (14 lugares + 5 rutas).

    Parametros:
    - stats: dict {nombre_lugar: {"satisfaccion": float, "visitantes": int}}
             con datos REALES leidos de la tabla Lugar de la BD.
    - lugares: dict {clave_motor: LugarPrincipal} con los 14 lugares del
               catalogo marcados con 'Clave del motor' en el CSV (ver app.py).
    """
    motor = SistemaExperto()                       # crea el motor vacio

    def pts(clave):
        """Puntaje base de la regla = satisfaccion real del lugar en la BD."""
        nombre = lugares[clave].nombre             # nombre visible del lugar
        if nombre in stats:                        # si hay estadisticas del lugar...
            return float(stats[nombre]["satisfaccion"])    # ...usa su satisfaccion real
        return 3.5                                 # valor neutro si no hay datos

    def det(clave, texto):
        """Texto explicativo de la regla con datos del lugar y su satisfaccion."""
        lugar = lugares[clave]                     # objeto del lugar principal
        base = f"{lugar.nombre}: {texto} | Entrada: {lugar.etiqueta_precio} | Duracion: {lugar.duracion}"
        if lugar.nombre in stats:                  # si hay estadisticas...
            s = stats[lugar.nombre]                # ...las obtiene
            base += f" | Satisfaccion: {s['satisfaccion']:.2f}/5"  # ...y las agrega al detalle
        return base                                # retorna el detalle completo

    # ── Reglas — lugares originales ───────────────────────────────
    motor.agregar_regla(["interes_arqueologia", "tiempo_medio_dia"], "recomendar_sillustani", det("sillustani", "Torres funerarias preincas."), pts("sillustani"))
    motor.agregar_regla(["interes_arqueologia", "tiempo_dia_completo"], "recomendar_sillustani", det("sillustani", "Visita extendida con caminata."), pts("sillustani"))
    motor.agregar_regla(["interes_historia", "tiempo_medio_dia"], "recomendar_sillustani", det("sillustani", "Ideal para amantes de la historia."), pts("sillustani"))
    motor.agregar_regla(["interes_naturaleza", "tiempo_dia_completo"], "recomendar_uros", det("uros", "Islas flotantes en el Titicaca."), pts("uros"))
    motor.agregar_regla(["interes_cultura", "tiempo_dia_completo"], "recomendar_uros", det("uros", "Experiencia cultural con la comunidad Uro."), pts("uros"))
    motor.agregar_regla(["interes_fotografia", "tiempo_medio_dia"], "recomendar_uros", det("uros", "Paisajes unicos para fotografia."), pts("uros"))
    motor.agregar_regla(["interes_cultura", "tiempo_dia_completo", "presupuesto_medio"], "recomendar_taquile", det("taquile", "Textiles UNESCO y tradiciones."), pts("taquile"))
    motor.agregar_regla(["interes_aventura", "tiempo_dia_completo"], "recomendar_taquile", det("taquile", "Senderismo con vistas al Titicaca."), pts("taquile"))
    motor.agregar_regla(["interes_arqueologia", "presupuesto_bajo"], "recomendar_cutimbo", det("cutimbo", "Chullpas y pinturas rupestres."), pts("cutimbo"))
    motor.agregar_regla(["interes_aventura", "presupuesto_bajo"], "recomendar_cutimbo", det("cutimbo", "Aventura fuera del turismo masivo."), pts("cutimbo"))
    motor.agregar_regla(["interes_arqueologia", "transporte_propio"], "recomendar_pukara", det("pukara", "Ciudad preinca con museo."), pts("pukara"))
    motor.agregar_regla(["interes_historia", "transporte_propio"], "recomendar_pukara", det("pukara", "Museo con piezas de la cultura Pukara."), pts("pukara"))
    motor.agregar_regla(["interes_misticismo", "presupuesto_bajo"], "recomendar_aramu_muru", det("aramu_muru", "Entrada gratuita. Espiritualidad andina."), pts("aramu_muru"))
    motor.agregar_regla(["interes_misticismo", "transporte_propio"], "recomendar_aramu_muru", det("aramu_muru", "Portal de piedra inca."), pts("aramu_muru"))
    motor.agregar_regla(["interes_fotografia", "transporte_propio"], "recomendar_aramu_muru", det("aramu_muru", "Fotografia unica al atardecer."), pts("aramu_muru"))

    # ── Reglas — lugares nuevos ────────────────────────────────────
    motor.agregar_regla(["interes_vivencial", "tiempo_dia_completo"], "recomendar_amantani", det("amantani", "Turismo vivencial con familias de la isla."), pts("amantani"))
    motor.agregar_regla(["interes_naturaleza", "tiempo_dia_completo", "presupuesto_medio"], "recomendar_amantani", det("amantani", "Cerros Pachatata y Pachamama con vista al lago."), pts("amantani"))
    motor.agregar_regla(["interes_misticismo", "transporte_propio"], "recomendar_chucuito", det("chucuito", "Templo de la Fertilidad (Inca Uyo)."), pts("chucuito"))
    motor.agregar_regla(["interes_historia", "presupuesto_bajo"], "recomendar_chucuito", det("chucuito", "Sitio inca-colonial muy cercano a Puno."), pts("chucuito"))
    motor.agregar_regla(["interes_colonial", "transporte_propio"], "recomendar_juli", det("juli", "Cuatro iglesias coloniales, la Roma de America."), pts("juli"))
    motor.agregar_regla(["interes_historia", "tiempo_dia_completo"], "recomendar_juli", det("juli", "Arte y arquitectura religiosa virreinal."), pts("juli"))
    motor.agregar_regla(["interes_colonial", "presupuesto_bajo"], "recomendar_lampa", det("lampa", "Catacumbas y la Capilla Sixtina del Altiplano."), pts("lampa"))
    motor.agregar_regla(["interes_misticismo", "transporte_propio"], "recomendar_lampa", det("lampa", "Catacumbas con restos humanos, ambiente unico."), pts("lampa"))
    motor.agregar_regla(["interes_vivencial", "presupuesto_medio"], "recomendar_capachica", det("capachica", "Turismo vivencial en la peninsula Capachica."), pts("capachica"))
    motor.agregar_regla(["interes_naturaleza", "tiempo_dia_completo"], "recomendar_capachica", det("capachica", "Miradores naturales y comunidades locales."), pts("capachica"))
    motor.agregar_regla(["interes_colonial", "tiempo_pocas_horas"], "recomendar_catedral_puno", det("catedral_puno", "Catedral barroca-mestiza en la Plaza de Armas."), pts("catedral_puno"))
    motor.agregar_regla(["interes_historia", "tiempo_pocas_horas"], "recomendar_catedral_puno", det("catedral_puno", "Patrimonio religioso del centro historico."), pts("catedral_puno"))
    motor.agregar_regla(["interes_fotografia", "tiempo_pocas_horas"], "recomendar_kuntur_wasi", det("kuntur_wasi", "Vista panoramica de Puno y el lago."), pts("kuntur_wasi"))
    motor.agregar_regla(["interes_aventura", "presupuesto_bajo"], "recomendar_kuntur_wasi", det("kuntur_wasi", "Caminata corta con recompensa visual."), pts("kuntur_wasi"))
    motor.agregar_regla(["interes_arqueologia", "tiempo_pocas_horas"], "recomendar_museo_dreyer", det("museo_dreyer", "Coleccion arqueologica y colonial."), pts("museo_dreyer"))
    motor.agregar_regla(["interes_historia", "presupuesto_bajo"], "recomendar_museo_dreyer", det("museo_dreyer", "Museo con piezas precolombinas."), pts("museo_dreyer"))

    # ── Rutas combinadas ────────────────────────────────────────────
    motor.agregar_regla(["recomendar_sillustani", "recomendar_cutimbo"], "recomendar_ruta_arqueologica",
                        "RUTA ARQUEOLOGICA: Sillustani (manana) + Cutimbo (tarde). Transporte propio.", 4.5)
    motor.agregar_regla(["recomendar_uros", "recomendar_taquile"], "recomendar_ruta_lago",
                        "RUTA DEL LAGO: Islas Uros (manana) + Isla Taquile (tarde). Costo S/80-150.", 4.8)
    motor.agregar_regla(["recomendar_catedral_puno", "recomendar_museo_dreyer"], "recomendar_ruta_ciudad",
                        "RUTA CIUDAD DE PUNO: Catedral + Museo Carlos Dreyer + Mirador Kuntur Wasi, todo a pie.", 4.2)
    motor.agregar_regla(["recomendar_amantani", "recomendar_capachica"], "recomendar_ruta_vivencial",
                        "RUTA VIVENCIAL: Amantani (noche en familia) + Capachica/Llachon. 2 dias.", 4.6)
    motor.agregar_regla(["recomendar_juli", "recomendar_lampa"], "recomendar_ruta_colonial",
                        "RUTA COLONIAL: Juli (Roma de America) + Lampa (Ciudad Rosada).", 4.3)

    return motor                                   # retorna el motor listo para inferir


def intereses_de(hechos) -> set:
    """Categorias pedidas por el usuario: 'interes_arqueologia' -> 'arqueologia'.
    La usan el score hibrido y las sugerencias del catalogo (app.py)."""
    return {h[len("interes_"):] for h in hechos or [] if h.startswith("interes_")}


def calcular_score_hibrido(conclusiones, stats, lugares, hechos=None):
    """
    Capa de filtrado hibrido que complementa el sistema experto.
    score_final = 0.50 * puntaje_reglas
                + 0.30 * coincidencia_categorias (guardadas en la BD)
                + 0.10 * popularidad (visitas REALES: cuantas veces
                         se recomendo el lugar, contador de la BD)
                + 0.10 * satisfaccion (promedio REAL del feedback
                         pulgar arriba / pulgar abajo de los usuarios)

    Parametros:
    - stats: dict {nombre: {"satisfaccion": float, "visitantes": int}}
    - lugares: dict {clave: objeto lugar} con atributo .categorias
    """
    if not conclusiones:                           # si no hay conclusiones...
        return conclusiones                        # ...no hay nada que puntuar

    visitantes_max = max((v["visitantes"] for v in stats.values()), default=0)  # visitas maximas del catalogo
    if visitantes_max == 0:                        # si nadie tiene visitas todavia...
        visitantes_max = 1.0                       # ...evita la division entre cero

    intereses = intereses_de(hechos)               # categorias pedidas por el usuario

    for c in conclusiones:                         # recorre cada conclusion del motor
        clave = c["conclusion"].replace("recomendar_", "")  # clave del lugar recomendado
        lugar = lugares.get(clave)                 # objeto del lugar (o None si es una ruta)
        nombre = lugar.nombre if lugar else ""     # nombre visible del lugar

        pop_norm = 0.0                             # popularidad normalizada (0 a 1)
        sat_norm = 0.0                             # satisfaccion normalizada (0 a 1)
        if nombre in stats:                        # si el lugar tiene estadisticas en la BD...
            pop_norm = float(stats[nombre]["visitantes"]) / visitantes_max  # ...normaliza sus visitas
            sat_norm = float(stats[nombre]["satisfaccion"]) / 5.0           # ...normaliza su satisfaccion

        cat_norm = 0.0                             # proporcion de intereses que el lugar cubre (0 a 1)
        if intereses and lugar is not None:
            cat_norm = len(intereses & lugar.categorias) / len(intereses)

        reglas_norm = min(c["puntaje"], 5.0) / 5.0 # normaliza el puntaje de las reglas
        c["score_hibrido"] = round(
            0.50 * reglas_norm + 0.30 * cat_norm
            + 0.10 * pop_norm + 0.10 * sat_norm, 4)  # combina los 4 factores con sus pesos
        c["coincidencia_categorias"] = round(cat_norm, 2)  # se muestra en resultado.html

    conclusiones.sort(key=lambda x: x["score_hibrido"], reverse=True)  # ordena de mayor a menor
    return conclusiones                            # retorna la lista puntuada y ordenada
