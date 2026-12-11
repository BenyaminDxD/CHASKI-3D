# ============================================================
# PRECIOS — Analisis estadistico de los precios de entrada
# Universidad Nacional del Altiplano — Programacion Orientada a Objetos
# ============================================================
#
# Problema: el CSV trae el precio de entrada como TEXTO ("S/ 10 - S/ 20",
# "Entrada libre", "No publicado"...). Para comparar lugares y armar
# las categorias de precio se necesita un NUMERO.
#
# Metodo:
#   1. Conversion: del texto se extraen los montos en soles y se usa su
#      MEDIANA (ej. "S/ 30 extranjero / S/ 8-15 nacional" -> 15).
#      "Entrada libre", "gratis" o "donativo" -> S/ 0.
#   2. Imputacion por mediana de grupo: los lugares sin precio publicado
#      reciben la mediana de los lugares CON precio del mismo subtipo
#      MINCETUR; si el subtipo tiene pocos datos, la del tipo; luego la
#      de la categoria; y al final la mediana general.
#   3. Categorias por cuantiles: los umbrales salen de los TERCILES de
#      los precios PUBLICADOS pagados (> S/ 0); los imputados no entran
#      al calculo para no sesgarlo. Asi la division Bajo / Mediano / Alto
#      se adapta a los datos reales en lugar de usar cortes fijos.
# ============================================================

import re
import statistics

# Etiquetas visibles de cada nivel (los valores internos se mantienen
# 'Bajo', 'Mediano', 'Alto' por compatibilidad con la BD y el CSV).
NOMBRE_NIVEL = {"Bajo": "Accesible", "Mediano": "Intermedio", "Alto": "Premium"}

_PALABRAS_GRATIS = ("entrada libre", "gratis", "gratuit", "sin entrada", "donativo")
_MONTO = re.compile(r"(\d+(?:[.,]\d+)?)")


def costo_desde_texto(texto: str):
    """Convierte el precio en texto a soles. Retorna None si no hay dato."""
    t = (texto or "").strip().lower()
    if not t or t.startswith(("no publicado", "no confirmado", "no se encontr")):
        return None
    if t.startswith(_PALABRAS_GRATIS):             # el dato principal es gratis
        return 0.0
    t = re.sub(r"us\$\s*[\d.,\s-]+", " ", t)       # descarta montos en dolares
    if "s/" not in t:                              # sin montos en soles
        return None
    tramo = t[t.index("s/"):]                      # desde el primer 'S/'
    montos = [float(m.replace(",", ".")) for m in _MONTO.findall(tramo)]
    montos = [m for m in montos if m < 1000]       # descarta anios (ej. 'SERNANP 2023')
    return float(statistics.median(montos)) if montos else None


class AnalizadorPrecios:
    """Calcula el costo estimado de cada lugar, los umbrales por terciles
    y la categoria de precio. Recibe una lista de dicts con las claves:
    'precio' (texto), 'subtipo', 'tipo' y 'categoria' (MINCETUR)."""

    # minimo de precios conocidos para confiar en la mediana de cada nivel
    MIN_DATOS_GRUPO = {"subtipo": 2, "tipo": 3, "categoria": 3}

    def __init__(self, registros):
        self._registros = list(registros)
        conocidos = [costo_desde_texto(r.get("precio", "")) for r in self._registros]
        self._medianas = self._medianas_por_grupo(conocidos)
        self._costos = [round(self._imputar(r) if c is None else c, 1)   # sin dato: mediana del grupo
                        for r, c in zip(self._registros, conocidos)]
        pagados = sorted(c for c in conocidos if c is not None and c > 0)  # solo publicados
        if len(pagados) >= 3:                      # terciles de los precios pagados
            t1, t2 = statistics.quantiles(pagados, n=3, method="inclusive")
        else:                                      # muy pocos datos: cortes de respaldo
            t1, t2 = 10.0, 30.0
        self._umbrales = (round(t1, 1), round(t2, 1))
        self._pagados = pagados

    # ── Imputacion por mediana de grupo ──
    def _medianas_por_grupo(self, conocidos):
        grupos = {}
        for r, c in zip(self._registros, conocidos):
            if c is None:
                continue
            for nivel in ("subtipo", "tipo", "categoria"):
                grupos.setdefault((nivel, r.get(nivel, "")), []).append(c)
            grupos.setdefault(("general", ""), []).append(c)
        return {k: (statistics.median(v), len(v)) for k, v in grupos.items()}

    def _imputar(self, registro) -> float:
        for nivel in ("subtipo", "tipo", "categoria"):
            mediana, n = self._medianas.get((nivel, registro.get(nivel, "")), (None, 0))
            if n >= self.MIN_DATOS_GRUPO[nivel]:
                return float(mediana)
        return float(self._medianas.get(("general", ""), (0.0, 0))[0])

    # ── Consultas ──
    @property
    def costos(self) -> list:
        return list(self._costos)                  # costo estimado de cada registro, en orden

    def categoria(self, costo: float) -> str:
        """Bajo = gratis o hasta el 1er tercil; Mediano = hasta el 2do; Alto = mas."""
        t1, t2 = self._umbrales
        if costo <= t1:
            return "Bajo"
        return "Mediano" if costo <= t2 else "Alto"

    def resumen(self) -> dict:
        """Datos que muestra la app: total, % gratis, mediana y terciles."""
        n = len(self._costos)
        gratis = sum(1 for c in self._costos if c == 0)
        return {
            "total": n,
            "pct_gratis": round(100 * gratis / n) if n else 0,
            "mediana_pagados": round(statistics.median(self._pagados), 1) if self._pagados else 0,
            "t1": self._umbrales[0],
            "t2": self._umbrales[1],
        }


def soles(valor: float) -> str:
    """Formatea un monto: 15.0 -> 'S/ 15', 6.5 -> 'S/ 6.5'."""
    return f"S/ {valor:g}"


def etiqueta_costo(costo) -> str:
    """Texto corto para las tarjetas: 'Gratis' o 'S/ 15 aprox.'."""
    if costo is None:
        return ""
    return "Gratis" if costo == 0 else f"{soles(costo)} aprox."
