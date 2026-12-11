# Guía de contribución

Gracias por tu interés en mejorar Chaski. Este documento describe el flujo de trabajo del proyecto.

## Flujo de trabajo

1. Haz un *fork* del repositorio y clónalo localmente.
2. Crea una rama descriptiva a partir de `main`:
   ```bash
   git checkout -b feat/nombre-de-la-funcionalidad
   ```
3. Realiza tus cambios en *commits* pequeños y atómicos.
4. Verifica que la aplicación arranca sin errores: `python app.py`.
5. Abre un *Pull Request* explicando qué problema resuelve el cambio.

## Convención de ramas

| Prefijo | Uso |
|---|---|
| `feat/` | Nueva funcionalidad |
| `fix/` | Corrección de un defecto |
| `docs/` | Documentación, README, diagramas |
| `refactor/` | Reestructuración sin cambio de comportamiento |
| `test/` | Pruebas |

## Convención de commits

Se sigue [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(experto): agregar reglas de ruta gastronomica
fix(login): corregir mensaje generico en credenciales invalidas
docs(readme): actualizar tabla de metricas
refactor(modelos): extraer validacion de coordenadas
```

## Estilo de código

- Se sigue **PEP 8** con líneas de hasta 100 caracteres.
- Toda clase y método público lleva *docstring* en español.
- Los atributos de instancia usan prefijo `_` y se exponen mediante `@property`.
- Los comentarios en línea explican el *porqué*, no el *qué*.

## Estructura de una nueva regla experta

Al agregar reglas a `sistema_experto.py`, respeta el formato existente:

```python
motor.agregar_regla(
    ["condicion_1", "condicion_2"],     # hechos requeridos
    "recomendar_destino",               # conclusión derivada
    det("destino", "Descripción breve."),
    pts("destino"),                     # puntaje desde la BD
)
```

## Reporte de errores

Al abrir un *issue*, incluye: pasos para reproducir, comportamiento esperado, comportamiento observado, versión de Python y sistema operativo.
