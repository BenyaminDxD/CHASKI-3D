# ============================================================
# ARBOL DE DECISIONES — Segundo modelo de IA del proyecto
# Universidad Nacional del Altiplano — Programacion Orientada a Objetos
# ============================================================
# Complementa al sistema experto (Forward Chaining): mientras el
# sistema experto evalua TODAS las reglas contra los hechos, el
# arbol de decisiones guia al usuario pregunta por pregunta hasta
# llegar a una recomendacion (recorrido de la raiz a una hoja)
# ============================================================

from typing import Dict, List, Optional           # anotaciones de tipos


class NodoDecision:
    """
    Nodo del arbol de decisiones.
    Encapsulamiento: atributos privados con acceso via @property.
    """

    def __init__(self, pregunta: str,
                 opciones: Dict[str, "NodoDecision"] = None,
                 clave_lugar: str = None):
        self._pregunta = pregunta                  # pregunta que muestra el nodo
        self._opciones = opciones or {}            # respuestas posibles -> nodos hijos
        self._clave_lugar = clave_lugar            # clave del lugar (solo en nodos hoja)

    @property
    def pregunta(self) -> str:
        return self._pregunta                      # expone la pregunta de solo lectura

    @property
    def opciones(self) -> Dict[str, "NodoDecision"]:
        return dict(self._opciones)                # copia defensiva de las opciones

    @property
    def clave_lugar(self) -> str:
        return self._clave_lugar                   # expone la clave del lugar (o None)

    def es_hoja(self) -> bool:
        """Un nodo hoja contiene una recomendacion final."""
        return self._clave_lugar is not None       # es hoja si tiene clave de lugar


class ArbolDecisiones:
    """
    Arbol de decisiones para recomendar destinos de Puno.
    El usuario responde 2-3 preguntas y llega a una recomendacion.
    """

    def __init__(self, lugares: Dict[str, object]):
        self._lugares = dict(lugares)              # dict {clave_motor: LugarPrincipal} desde la BD
        self._raiz = self._construir_arbol()       # construye el arbol al crearse

    def _construir_arbol(self) -> NodoDecision:
        """Construye el arbol con los lugares de la region Puno."""

        # ── Nodos hoja (recomendaciones finales) ──
        sillustani = NodoDecision("", clave_lugar="sillustani")        # hoja Sillustani
        pukara = NodoDecision("", clave_lugar="pukara")                # hoja Pukara
        cutimbo = NodoDecision("", clave_lugar="cutimbo")              # hoja Cutimbo
        uros = NodoDecision("", clave_lugar="uros")                    # hoja Islas Uros
        taquile = NodoDecision("", clave_lugar="taquile")              # hoja Isla Taquile
        amantani = NodoDecision("", clave_lugar="amantani")            # hoja Isla Amantani
        capachica = NodoDecision("", clave_lugar="capachica")          # hoja Capachica
        juli = NodoDecision("", clave_lugar="juli")                    # hoja Juli
        lampa = NodoDecision("", clave_lugar="lampa")                  # hoja Lampa
        aramu_muru = NodoDecision("", clave_lugar="aramu_muru")        # hoja Aramu Muru
        chucuito = NodoDecision("", clave_lugar="chucuito")            # hoja Chucuito
        catedral = NodoDecision("", clave_lugar="catedral_puno")       # hoja Catedral de Puno
        kuntur_wasi = NodoDecision("", clave_lugar="kuntur_wasi")      # hoja Mirador Kuntur Wasi

        # ── Nivel 2: preguntas especificas por rama ──
        arqueologia_distancia = NodoDecision(
            "¿Prefieres quedarte cerca de Puno o viajar mas lejos?",   # pregunta de la rama arqueologia
            {
                "Cerca de Puno (menos de 35 km)": NodoDecision(
                    "¿Turismo clasico o fuera de lo comun?",           # sub-pregunta cercania
                    {"Clasico y bien conservado": sillustani,          # opcion clasica
                     "Poco concurrido y aventurero": cutimbo},         # opcion aventurera
                ),
                "Mas lejos (vale la pena el viaje)": pukara,           # opcion lejana
            },
        )

        lago_experiencia = NodoDecision(
            "¿Que tipo de experiencia buscas en el lago?",             # pregunta de la rama lago
            {
                "Visita corta de medio dia": uros,                     # visita corta
                "Dia completo con caminata": taquile,                  # dia completo
                "Dormir con una familia local": amantani,              # experiencia vivencial
            },
        )

        vivencial_tipo = NodoDecision(
            "¿Isla o peninsula?",                                      # pregunta de la rama vivencial
            {"Isla (Titicaca adentro)": amantani,                      # opcion isla
             "Peninsula (accesible por tierra)": capachica},           # opcion peninsula
        )

        colonial_tipo = NodoDecision(
            "¿Que te atrae mas?",                                      # pregunta de la rama colonial
            {"Iglesias y arte virreinal": juli,                        # opcion iglesias
             "Catacumbas y pueblo rosado": lampa,                      # opcion catacumbas
             "Algo rapido en el centro de Puno": catedral},            # opcion rapida
        )

        mistico_tipo = NodoDecision(
            "¿Que experiencia mistica prefieres?",                     # pregunta de la rama mistica
            {"Portal de piedra legendario": aramu_muru,                # opcion Aramu Muru
             "Templo de la fertilidad inca": chucuito},                # opcion Inca Uyo
        )

        rapido_tipo = NodoDecision(
            "¿Que prefieres hacer en pocas horas?",                    # pregunta de la rama rapida
            {"Vista panoramica de la ciudad": kuntur_wasi,             # opcion mirador
             "Visitar la catedral e iglesias": catedral},              # opcion catedral
        )

        # ── Raiz ──
        return NodoDecision(
            "¿Que tipo de experiencia buscas en Puno?",                # pregunta inicial
            {
                "Arqueologia preinca": arqueologia_distancia,          # rama arqueologia
                "Lago Titicaca e islas": lago_experiencia,             # rama lago
                "Turismo vivencial con comunidades": vivencial_tipo,   # rama vivencial
                "Historia y arquitectura colonial": colonial_tipo,     # rama colonial
                "Misticismo y espiritualidad": mistico_tipo,           # rama mistica
                "Tengo pocas horas en la ciudad": rapido_tipo,         # rama rapida
            },
        )

    def navegar(self, camino: List[str]) -> Optional[NodoDecision]:
        """
        Recorre el arbol siguiendo la lista de respuestas dadas.
        Retorna el nodo alcanzado, o None si el camino es invalido.
        """
        nodo = self._raiz                          # empieza en la raiz
        for respuesta in camino:                   # sigue cada respuesta del usuario
            opciones = nodo.opciones               # opciones disponibles del nodo actual
            if respuesta not in opciones:          # si la respuesta no existe...
                return None                        # ...el camino es invalido
            nodo = opciones[respuesta]             # avanza al nodo hijo elegido
        return nodo                                # retorna el nodo alcanzado

    def obtener_lugar(self, nodo: NodoDecision):
        """Si el nodo es hoja, retorna el LugarPrincipal recomendado."""
        if nodo is not None and nodo.es_hoja():    # solo las hojas tienen lugar
            return self._lugares.get(nodo.clave_lugar)  # busca el objeto en el dict de la BD
        return None                                # los nodos internos no recomiendan lugar
