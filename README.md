# 🧭 Chaski — Sistema Recomendador de Rutas Turísticas para la Región Puno

> Aplicación web con Flask, SQLite, sistema experto *forward chaining* y árbol de decisiones.
> Proyecto de **Programación Orientada a Objetos II** — Universidad Nacional del Altiplano, Puno.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0+-000000?style=flat-square&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Licencia](https://img.shields.io/badge/Licencia-MIT-green?style=flat-square)

---

## 📖 Descripción

**Chaski** —nombre del mensajero del Tahuantinsuyo— resuelve un problema concreto del turismo en Puno: existen más de cien atractivos documentados en trece provincias, pero ninguna herramienta cruza las preferencias reales del visitante con ese catálogo para entregar una recomendación justificada.

El sistema captura cuatro dimensiones del viajero (intereses, tiempo disponible, presupuesto y transporte) y las procesa con dos modelos de inteligencia artificial simbólica complementarios, entregando destinos ordenados y **explicando qué reglas motivaron cada recomendación**.

## 🗺️ CHASKI GO — Mapa 3D (novedad)

Al abrir http://localhost:5000 aparece el mapa de Puno en 3D a pantalla completa:

- **Mapa vectorial 3D** (MapLibre GL + OpenFreeMap) con **terreno 3D** de los Andes (las montañas se levantan con su altura real), relieve sombreado, edificios en 3D, cielo y modo día/noche (automático según la hora o manual). La brújula cambia entre vista 2D y 3D inclinada.
- **Marcadores por categoría** con icono propio (arqueología, historia, museos, plazas, miradores, naturaleza, lago e islas, comida, bares y cultura viva). De lejos se agrupan en burbujas.
- **Tarjeta y ficha** de cada lugar: fotos, datos de `ficha()`, intereses, Google Maps, guardar en *Mi viaje* y compartir. Las fiestas de *Cultura viva* muestran su **fecha** en dorado.
- **Ver ruta**: la ruta se calcula en el servidor con **Dijkstra** (`/api/ruta/<id>`) y se dibuja siguiendo las calles reales (OSRM); el tramo en lancha va punteado.
- **Para ti**: el mismo sistema experto marca en dorado los lugares recomendados según `/preferencias` y dibuja las rutas combinadas.
- Ubicación GPS en tiempo real, **radar** de lugares cercanos (2 km) y **búsqueda** por nombre, pueblo o categoría.
- **Mis lugares**: cada usuario agrega sus propios lugares de interés con el botón **+** (o clic derecho / mantener presionado en el mapa). Elige nombre, uno de **27 iconos** (hospedaje, comida, café, mercado, mirador, montaña, lago, iglesia, fiesta, transporte, salud, cajero, wifi, precaución…), una **puntuación de 1 a 5 estrellas**, una **foto** (el navegador la reduce a 1280 px; se guarda en `subidas/` y solo la ve su dueño) y una nota; puede arrastrar el marcador para ajustar el punto, editarlo, borrarlo y pedir la **ruta con Dijkstra** hasta él. Se guardan en la tabla `MarcadorUsuario` y solo los ve su dueño (`/api/marcadores`, clase `LugarUsuario` en `modelos.py`).
- **Arquitectura en 3D** (`static/chaskigo/monumentos.js`): la Catedral de Puno con sus dos torres y cúpula, el Arco Deustua, las chullpas de Sillustani, Cutimbo y Acora, los templos coloniales (Lampa en rosado, Juli en piedra), casonas con patio y balcón (Conde de Lemos, Casa del Corregidor, museos), el cóndor del Kuntur Wasi, el puma de Puma Uta y el buque Yavarí. Se ven al acercarse (zoom 13+) y al tocarlos se abre la ficha del lugar.
- **Fluidez**: los marcadores se recalculan como máximo cada 150 ms al mover el mapa, los pines dejan de flotar durante el gesto, la línea animada de la ruta no repinta mientras el mapa se mueve y en pantallas 3x se dibuja a 2x.
- **Cámara 3D**: *Vista 360°* gira alrededor de cualquier lugar, *Recorrido aéreo 3D* vuela por los lugares recomendados (o los imperdibles) y *Montañas más altas* exagera el relieve x2.

Archivos: `templates/mapa.html`, `static/chaskigo/chaskigo.css`, `static/chaskigo/chaskigo.js`, `static/chaskigo/monumentos.js`, y en `app.py` las rutas `/`, `/api/mapa` y `/api/ruta/<id>`. Cada clase de `modelos.py` implementa `categoria_mapa()` (polimorfismo). El resto de pantallas usa la paleta CHASKI GO (azul Titicaca + oro Inti). Servicios externos (sin claves de API): OpenFreeMap, OpenStreetMap, AWS Terrain Tiles, OSRM y unpkg (MapLibre).

## ✨ Características

| | Funcionalidad |
|---|---|
| 🧠 | **Sistema experto** con 36 reglas y encadenamiento hacia adelante |
| 🌳 | **Árbol de decisiones** navegable pregunta por pregunta |
| 📊 | **Score híbrido** que combina reglas, categorías, popularidad y satisfacción real |
| 💰 | **Precios con estadística**: entrada estimada por lugar (imputación por mediana de grupo) y niveles Accesible / Intermedio / Premium definidos por terciles |
| 🔍 | **Modo explicación**: muestra las reglas que se dispararon y por qué |
| 🗺️ | **401 lugares** en 13 provincias (320 sitios visitables + 81 de *cultura viva*), con GPS y categoría de precio; 14 de ellos son los que recomienda el sistema experto |
| 🍽️ | **21 establecimientos** de gastronomía y ocio en seis categorías |
| 🔐 | **Autenticación propia** con contraseñas cifradas (werkzeug) |
| ⭐ | **Favoritos** persistentes por usuario |
| 📈 | **Panel administrativo** con métricas agregadas de uso |
| 📍 | **Rutas en Google Maps** desde la ubicación GPS del navegador |
| 🧭 | **Ruta más rápida** desde tu ubicación GPS con **Dijkstra** sobre un grafo de la red vial de Puno (carreteras + lanchas del Titicaca) |

---

## 🚀 Instalación

```bash
# Clonar el repositorio
git clone https://github.com/Nietoo2006/chaski.git
cd chaski

# Crear entorno virtual (recomendado)
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
.venv\Scripts\activate           # Windows

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar
python app.py
```

Abre **http://localhost:5000** en el navegador.

En el **primer arranque** la aplicación crea `chaski.db` y siembra la gastronomía. Todos los lugares salen de una sola tabla, **`lugares_turisticos_puno.csv`** (401 lugares: provincia, distrito, precio, categoría de precio, tipos de turismo, clasificación MINCETUR y coordenadas GPS). Los 14 lugares que usa el sistema experto son filas normales del CSV con la columna **`Clave del motor`** llena (más duración, dificultad, transporte y consejo).

En **cada arranque** el catálogo se sincroniza con el CSV: si editas el CSV, los cambios se aplican sin perder usuarios, favoritos, historial ni la satisfacción acumulada de cada lugar. Una base `chaski.db` antigua se migra sola: se agregan las columnas nuevas y los favoritos, votos e historial de las claves antiguas de los principales (p. ej. `sillustani`) pasan a la fila del catálogo (`chullpas_de_sillustani`).

> Para reiniciar la base desde cero: elimina `chaski.db` y vuelve a ejecutar `python app.py`. El archivo `lugares_turisticos_puno.csv` debe estar junto a `app.py`.

### Variables de entorno

| Variable | Uso | Valor por defecto |
|---|---|---|
| `CHASKI_SECRET_KEY` | Clave secreta de las sesiones Flask | `chaski-dev-no-usar-en-produccion` |
| `CHASKI_ADMIN_CLAVE` | Clave del panel `/admin?clave=...` | `chaski2026` |

⚠️ Los valores por defecto son **solo para desarrollo local**. Define ambas variables antes de cualquier despliegue.

Copia `.env.example` como `.env` y ajusta los valores:

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # genera una clave segura
```

---

## 🖼️ Sobre las imágenes

Las 126 fotografías de `static/imagenes/` están optimizadas como JPEG progresivo a un ancho máximo de 1400 px y calidad 82. El conjunto pesa **26 MB** en lugar de los 471 MB de los PNG originales, sin pérdida perceptible en pantalla.

El código resuelve las extensiones dinámicamente (`imagen_de()` prueba `.jpg`, `.jpeg`, `.png` y `.webp`), así que puedes sustituir cualquier foto sin tocar el código: basta con respetar el *slug* del lugar como nombre de archivo.

---

## 🏗️ Arquitectura

```
chaski/
├── app.py                    # Servidor Flask: 20 rutas HTTP y orquestación
├── database.py               # Capa ORM: 6 tablas, migración y siembra inicial
├── modelos.py                # Dominio POO: jerarquía de lugares + fábricas
├── sistema_experto.py        # Motor forward chaining + score híbrido
├── arbol_decisiones.py       # Segundo modelo: árbol navegable
├── requirements.txt
├── templates/                # 15 plantillas Jinja2 con Tailwind CSS
│   ├── base.html
│   ├── registro.html
│   ├── login.html
│   ├── preferencias.html
│   ├── resultado.html
│   ├── explorar.html
│   ├── gastronomia.html
│   ├── arbol.html
│   ├── favoritos.html
│   └── admin.html
├── static/imagenes/          # 126 fotografías de los destinos
└── docs/
    ├── uml/                  # 5 diagramas PlantUML
    └── informe/              # Informe técnico en LaTeX
```

### Capas

| Capa | Módulo | Responsabilidad |
|---|---|---|
| Presentación | `templates/` | Interfaz móvil con Jinja2 y Tailwind |
| Controlador | `app.py` | Rutas HTTP, sesión y orquestación |
| Dominio | `modelos.py` | Jerarquía POO y funciones de fábrica |
| Inteligencia | `sistema_experto.py`, `arbol_decisiones.py` | Inferencia y puntuación |
| Persistencia | `database.py` | Tablas ORM sobre SQLite |

---

## 🎓 Pilares POO aplicados

**Abstracción** — `LugarBase` hereda de `ABC` y declara los métodos abstractos `ficha()` y `precio_estimado()`, que toda subclase está obligada a implementar.

**Encapsulamiento** — Todos los atributos usan prefijo `_` y se exponen exclusivamente mediante `@property` de solo lectura. El manejo de contraseñas queda confinado a `establecer_contrasena()` y `verificar_contrasena()`, de modo que resulta estructuralmente difícil almacenar texto plano por descuido.

**Herencia** — Tres clases concretas, en dos niveles, derivan de `LugarBase`:

| Clase | Cantidad | Particularidad |
|---|---|---|
| `LugarCatalogo` | 387 | Fila del CSV: GPS, provincia, distrito, precio y clasificación MINCETUR |
| `LugarPrincipal` (hereda de `LugarCatalogo`) | 14 | Además la clave de las reglas, duración, dificultad, transporte y consejo |
| `LugarGastronomico` | 21 | Calificación y reseñas de Google Maps |

**Polimorfismo** — `precio_estimado()` responde con datos de naturaleza distinta según el tipo: costo de entrada, rango de consumo o precio referencial. Lo común a todos los lugares (clave, nombre, GPS, categorías y `url_google_maps()`) vive una sola vez en `LugarBase`.

**Componentes de interfaz** — `templates/_componentes.html` reúne en macros Jinja la cabecera, la tarjeta de lugar, la ficha, el chip de precio y los botones de favorito y ruta, que antes se repetían en varias plantillas.

**Factory** — Las funciones de fábrica en `modelos.py` convierten filas planas de la base en objetos con comportamiento.

---

## 🧠 Motor de inferencia

El sistema experto implementa **encadenamiento hacia adelante**: parte de los hechos declarados, dispara las reglas cuyas condiciones se satisfacen y agrega las conclusiones a la memoria de trabajo. El ciclo se repite mientras se produzcan hechos nuevos.

Esa repetición habilita el encadenamiento entre niveles. Las reglas de segundo nivel operan sobre conclusiones previas:

```python
# Primer nivel: hechos del usuario → destino
motor.agregar_regla(["interes_naturaleza", "tiempo_dia_completo"],
                    "recomendar_uros", ...)

motor.agregar_regla(["interes_cultura", "tiempo_dia_completo",
                     "presupuesto_medio"],
                    "recomendar_taquile", ...)

# Segundo nivel: conclusiones previas → ruta combinada
motor.agregar_regla(["recomendar_uros", "recomendar_taquile"],
                    "recomendar_ruta_lago",
                    "RUTA DEL LAGO: Uros (mañana) + Taquile (tarde).", 4.8)
```

### Ruta más rápida (`rutas.py`)

La región se modela como un **grafo ponderado** (364 nodos, 380 aristas):

- **Nodos**: 44 pueblos y puertos (`red_vial_nodos.csv`), los 320 sitios visitables y, en cada consulta, la ubicación GPS del usuario.
- **Aristas**: carreteras asfaltadas y afirmadas (`red_vial_aristas.csv`), rutas en lancha a las islas y caminos de acceso a cada lugar.
- **Peso**: tiempo de viaje en minutos = distancia Haversine × factor de sinuosidad ÷ velocidad promedio de la vía (asfaltada 60 km/h, afirmada 30, lancha 15, acceso 25).

Algoritmo: **Dijkstra** (clase `Dijkstra`) con cola de prioridad (`heapq`). En cada paso saca el nodo con menor tiempo acumulado desde el origen y relaja sus aristas. Como todos los pesos son positivos, cuando el destino sale de la cola su tiempo ya es el mínimo: Dijkstra devuelve la ruta más rápida posible. La ficha de cada lugar también muestra los km y minutos desde la Plaza de Armas, calculados con Dijkstra.

### Niveles de precio (`precios.py`)

1. **Conversión**: el precio en texto del CSV se convierte a soles usando la mediana de los montos que menciona (`"S/ 10 - S/ 20"` → 15; `"Entrada libre"` → 0).
2. **Imputación por mediana de grupo**: los lugares sin precio publicado reciben la mediana de los lugares con precio de su mismo subtipo MINCETUR (o tipo, o categoría si hay pocos datos).
3. **Terciles**: los cortes entre *Accesible*, *Intermedio* y *Premium* son los terciles de las entradas publicadas pagadas, de modo que se recalculan solos si cambian los datos. Los mismos cortes definen las opciones de presupuesto *Ahorrador*, *Equilibrado* y *Sin límites*, que se aplican **tanto al lugar #1 del sistema experto como a las rutas combinadas y a las sugerencias**. Si ningún lugar recomendado entra en el presupuesto, se muestra el mejor con un aviso, y el modo explicación marca las reglas descartadas por precio.

### Score híbrido

Las conclusiones se reordenan combinando cuatro factores normalizados:

```
score = 0.50 · reglas + 0.30 · categorías + 0.10 · popularidad + 0.10 · satisfacción
```

El peso dominante recae sobre las reglas expertas; los tres factores restantes actúan como ajuste fino. La popularidad y la satisfacción provienen de datos reales acumulados en la base, de modo que **el sistema mejora sus recomendaciones conforme acumula retroalimentación**.

---

## 🗄️ Modelo de datos

| Tabla | Contenido |
|---|---|
| `usuario` | Turistas registrados con credenciales cifradas |
| `lugar` | 401 filas (una por fila del CSV); `clave_motor` marca los 14 del sistema experto |
| `lugar_gastronomia` | 21 establecimientos con rating y dirección |
| `recomendacion` | Historial con los hechos serializados en JSON |
| `favorito` | Lugares guardados, con unicidad compuesta por usuario |

---

## 🌐 Rutas

| Ruta | Método | Función |
|---|---|---|
| `/` | GET | Portada de acceso |
| `/inicio` | GET | Bienvenida con destino destacado |
| `/registro` | GET·POST | Alta de usuario con cifrado |
| `/login` | GET·POST | Autenticación |
| `/logout` | GET | Cierre de sesión |
| `/preferencias` | GET·POST | Captura de hechos |
| `/resultado` | GET | Inferencia y recomendaciones 🔒 |
| `/feedback` | POST | Valoración y recálculo de satisfacción |
| `/favorito/<clave>` | POST | Alternancia de favorito 🔒 |
| `/favoritos` | GET | Lugares guardados 🔒 |
| `/explorar` | GET | Catálogo con filtros |
| `/gastronomia` | GET | Locales por categoría |
| `/arbol` | GET·POST | Árbol de decisiones |
| `/ruta/<clave>` | GET | Camino más rápido desde la ubicación del usuario (Dijkstra) |
| `/admin` | GET | Panel de métricas 🔑 |

🔒 requiere sesión · 🔑 requiere clave de administrador

---

## 📊 Diagramas UML

Los cinco diagramas están en `docs/uml/` como archivos PlantUML:

| Archivo | Contenido |
|---|---|
| `01_clases_dominio.puml` | Jerarquía `LugarBase` y sus especializaciones |
| `02_clases_persistencia.puml` | Entidades ORM y sus relaciones |
| `03_casos_de_uso.puml` | Interacciones de visitante, turista y administrador |
| `04_secuencia_recomendacion.puml` | Flujo completo de una consulta |
| `05_actividad_forward_chaining.puml` | Lógica del ciclo de inferencia |

**Para renderizarlos:** pega el contenido en [plantuml.com/plantuml](https://www.plantuml.com/plantuml/uml/) o instala la extensión *PlantUML* en VS Code (`Alt+D` para previsualizar).

---

## 📈 Métricas del proyecto

| Indicador | Valor |
|---|---:|
| Módulos Python | 5 |
| Clases definidas | 10 |
| Líneas de código Python | 1 146 |
| Plantillas HTML | 15 |
| Reglas del sistema experto | 36 |
| Rutas HTTP | 13 |
| Tablas en la base | 5 |
| Lugares catalogados | 401 |
| Provincias cubiertas | 13 |
| Fotografías | 126 |

---

## 🛠️ Tecnologías

`Python 3.11` · `Flask 3.0` · `Flask-SQLAlchemy 3.1` · `SQLite 3` · `Jinja2` · `Tailwind CSS` · `Leaflet` · `Werkzeug` · `pandas`

---

## 🔮 Trabajo futuro

- [ ] Batería de pruebas unitarias con `pytest` sobre el motor de inferencia
- [ ] Rol de administrador integrado en la tabla `usuario`
- [x] Coordenadas GPS para los lugares del catálogo regional (CSV)
- [ ] Verificar las coordenadas aproximadas de los lugares sin ficha MINCETUR
- [ ] Ordenamiento geográfico de rutas por proximidad real
- [ ] Interfaz multilingüe (inglés y quechua)
- [ ] Despliegue con PostgreSQL

---

## 👥 Autores

| Nombre | Código |
|---|---|
| Nieto Paco, Juan Diego | 251126 |
| Chuquimia Arroyo, Benjamín | — |
| Hermosilla Coila, Abraham | — |

**Docente:** Mg. Aldo Hernán Zanabria Gálvez
**Curso:** Programación Orientada a Objetos II — Semestre III
**Escuela Profesional de Ingeniería de Sistemas — UNA Puno**

---

## 📄 Licencia

Distribuido bajo licencia MIT. Ver [`LICENSE`](LICENSE) para más información.
