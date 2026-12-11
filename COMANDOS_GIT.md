# 🚀 Guía rápida: subir Chaski a GitHub

Pasos concretos, en orden, desde cero.

---

## 1. Preparar la carpeta del proyecto

Copia estos archivos a la raíz de tu carpeta `chaski/`:

```
chaski/
├── README.md          ← reemplaza el actual
├── LICENSE            ← nuevo
├── .gitignore         ← reemplaza el actual
├── CONTRIBUTING.md    ← nuevo
└── docs/
    ├── uml/           ← los 5 archivos .puml
    └── informe/       ← el .tex y el .pdf
```

Crea las carpetas de documentación:

```bash
cd ruta/a/tu/chaski
mkdir -p docs/uml docs/informe
```

---

## 2. Crear el repositorio en GitHub

1. Entra a [github.com/new](https://github.com/new)
2. **Repository name:** `chaski`
3. **Description:** `Sistema recomendador de rutas turísticas para Puno — Flask, sistema experto y árbol de decisiones`
4. Marca **Public**
5. **NO** marques "Add a README", "Add .gitignore" ni "Choose a license" (ya los tienes)
6. Clic en **Create repository**

---

## 3. Inicializar Git y subir

```bash
cd ruta/a/tu/chaski

# Inicializar el repositorio local
git init
git branch -M main

# Configurar tu identidad (solo la primera vez en tu PC)
git config --global user.name "Nietoo2006"
git config --global user.email "tu-correo@ejemplo.com"

# Agregar todos los archivos (el .gitignore excluye chaski.db y __pycache__)
git add .

# Verificar qué se va a subir ANTES de confirmar
git status

# Primer commit
git commit -m "feat: version inicial de Chaski con sistema experto y arbol de decisiones"

# Conectar con GitHub
git remote add origin https://github.com/Nietoo2006/chaski.git

# Subir
git push -u origin main
```

> Si te pide contraseña, GitHub ya no acepta la de tu cuenta. Necesitas un **Personal Access Token**: Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token → marca el scope `repo`. Usa ese token como contraseña.

---

## 4. Verificar que `chaski.db` NO se subió

```bash
git ls-files | grep chaski.db
```

Si no devuelve nada, correcto. Si aparece, elimínalo del seguimiento:

```bash
git rm --cached chaski.db
git commit -m "chore: excluir base de datos del control de versiones"
git push
```

---

## 5. Commits siguientes (flujo diario)

```bash
git add .
git commit -m "feat(explorar): agregar filtro por rango de precio"
git push
```

O trabajando por ramas:

```bash
git checkout -b feat/filtro-precio
# ... haces cambios ...
git add .
git commit -m "feat(explorar): agregar filtro por rango de precio"
git push -u origin feat/filtro-precio
# luego abres el Pull Request desde la web de GitHub
```

---

## 6. Renderizar los diagramas UML como imágenes

Para que los diagramas se vean directamente en GitHub, genera los PNG:

**Opción A — En línea (sin instalar nada):**
1. Abre [plantuml.com/plantuml](https://www.plantuml.com/plantuml/uml/)
2. Pega el contenido de cada `.puml`
3. Descarga el PNG y guárdalo en `docs/uml/`

**Opción B — VS Code:**
1. Instala la extensión **PlantUML** (jebbs.plantuml)
2. Abre el `.puml` y pulsa `Alt+D` para previsualizar
3. `Ctrl+Shift+P` → *PlantUML: Export Current Diagram* → PNG

Luego puedes incrustarlos en el README:

```markdown
![Diagrama de clases](docs/uml/01_clases_dominio.png)
```

---

## 7. Comandos útiles de rescate

```bash
# Ver el historial resumido
git log --oneline --graph --all

# Deshacer el último commit SIN perder los cambios
git reset --soft HEAD~1

# Descartar cambios en un archivo concreto
git checkout -- app.py

# Ver qué cambió antes de confirmar
git diff

# Traer cambios del remoto
git pull origin main
```

---

## 8. Toques finales en la web de GitHub

Una vez subido:

- **About** (⚙️ arriba a la derecha): agrega la descripción y los *topics*:
  `python` `flask` `sqlite` `expert-system` `poo` `turismo` `puno` `peru` `sqlalchemy` `tailwindcss`
- **Releases** → *Create a new release* → tag `v1.0.0`, título "Chaski v1.0 — Versión final POO II"
- Verifica que el README se renderice bien (tablas, badges, emojis)
