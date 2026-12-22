# tidy-downloads

Herramienta CLI en Python 3.10+ para organizar automáticamente la carpeta de Descargas (o cualquier directorio indicado) usando únicamente la librería estándar (`pathlib`, `shutil`, `argparse`, `json`).

## Características

- Categorías y extensiones configurables desde `config.json` (`Documentos`, `Imágenes`, `Videos`, `Audio`, `Comprimidos`, `Instaladores`, `Código` y `Otros`).
- Ignora archivos ocultos, descargas incompletas (`.crdownload`, `.part`, `.tmp`) y carpetas existentes.
- Resuelve colisiones de nombres sin sobrescribir archivos (`archivo.pdf` → `archivo (1).pdf`).
- Modo simulación (`--dry-run`).
- Deshacer la última ejecución (`--undo`) usando `.tidy_history.json`.
- Agrupación opcional por fecha (`--by-date` en subcarpetas `YYYY-MM`).
- Modo vigilancia opcional (`--watch`) instalando `watchdog`.

## Instalación

```bash
pip install -e .
```

Para desarrollo y pruebas:

```bash
pip install -e ".[dev]"
```

Para usar el modo `--watch` (opcional):

```bash
pip install -e ".[watch]"
```

## Uso

```bash
# Organizar la carpeta Downloads del usuario
tidy-downloads

# Organizar una ruta específica
tidy-downloads --path /ruta/a/carpeta

# Simular sin mover archivos
tidy-downloads --dry-run

# Agrupar dentro de subcarpetas YYYY-MM
tidy-downloads --by-date

# Revertir la última ejecución
tidy-downloads --undo

# Usar un archivo config.json personalizado
tidy-downloads --config /ruta/a/config.json

# Vigilar cambios en tiempo real (requiere watchdog)
tidy-downloads --watch
```

## Estructura del proyecto

```text
tidy-downloads/
├── config.json
├── pyproject.toml
├── src/
│   └── tidy_downloads/
│       ├── __init__.py
│       ├── cli.py
│       ├── history.py
│       └── organizer.py
└── tests/
    └── test_organizer.py
```

## Pruebas

```bash
pytest
```
