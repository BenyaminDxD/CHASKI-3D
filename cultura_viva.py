# ─────────────────────────────────────────────────────────────
# CULTURA VIVA: que se muestra y en que fecha se vive
# ─────────────────────────────────────────────────────────────
# En "Cultura viva" solo quedan fiestas, ceremonias, ferias y artesania.
# Los platos, bebidas, danzas y bailes NO se listan (siguen en el CSV).
# Cada fiesta o dia importante lleva su fecha para no generar confusion:
# no son un lugar fijo, se viven en su pueblo y en su fecha.

# Subtipos MINCETUR que se excluyen de Cultura viva
SUBTIPOS_EXCLUIDOS = {
    "Platos Típicos",
    "Bebidas Típicas",
    "Música y Danzas",
    "Danza",
}

# Nombres sueltos que tambien son comida o baile aunque su subtipo sea otro
NOMBRES_EXCLUIDOS = {
    "Pan de Acora",                      # gastronomia (subtipo 'Otros')
    "Wapululos - Carnaval de Lampa",     # danza de carnaval
}

# Fecha (o temporada) de cada fiesta, ceremonia o feria, por nombre exacto del CSV
FECHAS = {
    # ── Puno ──
    "Año Nuevo Andino": "21 de junio (solsticio de invierno)",
    "Feria de Arte Popular en Miniatura - Alasitas": "3 de mayo",
    "Festividad de la Virgen de la Candelaria": "Febrero · día central 2 de febrero",
    "Quqawi": "Semana Santa (fecha movil: marzo o abril)",
    "Ceremonia del Apu Kankawi de Juruhuanani": "Fecha variable · consultar en la comunidad",
    "Festividad de la Santisima Virgen de Natividad de Culta": "8 de septiembre",
    "Festividad del Señor de Exaltación Pataza": "14 de septiembre",
    "Festividad Octava de la Virgen de la Natividad de Acora": "Mediados de septiembre (octava del 8 de septiembre)",
    "Mercado Ancestral de Acora": "Todos los domingos",
    # ── Azangaro ──
    "Festividad de la Octava del Niño Jesús": "Inicios de enero (octava de Navidad)",
    # ── Carabaya ──
    "Festividad Patronal de la Virgen Inmaculada Concepción": "8 de diciembre",
    "Fiesta Allincápac Raymi (24 de junio)": "24 de junio (Día del Campesino)",
    # ── Chucuito ──
    "Festividad de la Exaltación de la Santa Cruz U Orqu Phista": "14 de septiembre",
    "Festividad Virgen de la Inmaculada Concepción": "8 de diciembre",
    "Roscasiri, Fiesta del Pan": "Primeros días de enero (cambio de autoridades)",
    # ── El Collao ──
    "Feria dominical de Ilave": "Todos los domingos",
    # ── Huancane ──
    "Festividad de la Santísima Cruz de Huancané": "Mayo · día central 3 de mayo",
    # ── Moho ──
    "Festividad Señor de la Exaltacion de Moho": "14 de septiembre",
    # ── San Roman ──
    "Feria de Alasitas y la Fiesta de las Cruces": "3 de mayo",
    # ── Sandia ──
    "Festividad del Señor de Pacaypampa": "Septiembre (octava hacia el 20 de septiembre)",
    # ── Yunguyo ──
    "Festividad de San Francisco de Borja - Tata Pancho": "Octubre · día central 10 de octubre",
}

# Subtipos que son fiestas o dias concretos (si faltara su fecha, se avisa)
SUBTIPOS_FIESTA = {"Fiestas religiosas-patronales", "Festivales", "Tradiciones", "Costumbres"}


def va_en_cultura_viva(lugar) -> bool:
    """True si el elemento de cultura se muestra (no es plato, bebida ni danza)."""
    return (lugar.subtipo not in SUBTIPOS_EXCLUIDOS
            and lugar.nombre not in NOMBRES_EXCLUIDOS)


def fecha_de(lugar) -> str:
    """Fecha o temporada en que se vive. Artesania, talleres y paisajes: todo el año."""
    if lugar.nombre in FECHAS:
        return FECHAS[lugar.nombre]
    if lugar.subtipo in SUBTIPOS_FIESTA:
        return "Fecha por confirmar"
    return "Todo el año"
