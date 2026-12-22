"""Lógica principal de clasificación y organización de archivos."""

from __future__ import annotations

import json
import shutil
import stat
from datetime import datetime
from pathlib import Path

from tidy_downloads.history import HISTORY_FILENAME, save_history

DEFAULT_CATEGORY = "Otros"
DEFAULT_IGNORED_EXTENSIONS: frozenset[str] = frozenset(
    {".crdownload", ".part", ".tmp"}
)
DEFAULT_CONFIG_FILENAME = "config.json"


def resolve_config_path(
    config_path: Path | None = None,
    target_path: Path | None = None,
) -> Path:
    """Encuentra el archivo config.json a utilizar."""
    candidates: list[Path] = []
    if config_path is not None:
        candidates.append(config_path)
    else:
        if target_path is not None:
            candidates.append(target_path / DEFAULT_CONFIG_FILENAME)
        candidates.append(Path.cwd() / DEFAULT_CONFIG_FILENAME)
        candidates.append(
            Path(__file__).resolve().parent.parent.parent / DEFAULT_CONFIG_FILENAME
        )

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    searched = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(f"No se encontró config.json. Rutas buscadas: {searched}")


def load_config(
    config_path: Path | None = None,
    target_path: Path | None = None,
) -> tuple[dict[str, str], str, set[str]]:
    """Carga categorías, categoría por defecto y extensiones ignoradas."""
    resolved = resolve_config_path(config_path=config_path, target_path=target_path)
    data = json.loads(resolved.read_text(encoding="utf-8"))

    ext_to_category: dict[str, str] = {}
    for category, extensions in data.get("categories", {}).items():
        for ext in extensions:
            normalized = ext.lower() if ext.startswith(".") else f".{ext.lower()}"
            ext_to_category[normalized] = category

    default_category = data.get("default_category", DEFAULT_CATEGORY)

    ignored_raw = data.get("ignored_extensions", list(DEFAULT_IGNORED_EXTENSIONS))
    ignored_extensions = {
        ext.lower() if ext.startswith(".") else f".{ext.lower()}"
        for ext in ignored_raw
    }

    return ext_to_category, default_category, ignored_extensions


def is_hidden(path: Path) -> bool:
    """Determina si un archivo está oculto (UNIX dotfile o atributo Windows)."""
    if path.name.startswith("."):
        return True
    try:
        file_attrs = getattr(path.stat(), "st_file_attributes", 0)
        return bool(file_attrs & getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0x2))
    except OSError:
        return False


def should_ignore(path: Path, ignored_extensions: set[str]) -> bool:
    """Indica si una entrada debe ignorarse al organizar."""
    if not path.is_file():
        return True
    if path.name == HISTORY_FILENAME:
        return True
    if is_hidden(path):
        return True
    if path.suffix.lower() in ignored_extensions:
        return True
    return False


def get_unique_destination(
    dest_dir: Path,
    filename: str,
    reserved: set[Path] | None = None,
) -> Path:
    """Resuelve colisiones de nombres agregando sufijos (1), (2), etc."""
    candidate = dest_dir / filename
    used = reserved if reserved is not None else set()
    if not candidate.exists() and candidate not in used:
        return candidate

    source = Path(filename)
    stem = source.stem
    suffix = source.suffix
    counter = 1
    while True:
        candidate = dest_dir / f"{stem} ({counter}){suffix}"
        if not candidate.exists() and candidate not in used:
            return candidate
        counter += 1


def get_date_subfolder(file_path: Path) -> str:
    """Obtiene el nombre de subcarpeta YYYY-MM según la fecha de modificación."""
    return datetime.fromtimestamp(file_path.stat().st_mtime).strftime("%Y-%m")


def plan_moves(
    target_path: Path,
    config_path: Path | None = None,
    by_date: bool = False,
) -> list[tuple[Path, Path]]:
    """Calcula la lista de movimientos (origen, destino) sin modificar archivos."""
    if not target_path.exists():
        raise FileNotFoundError(f"La ruta no existe: {target_path}")
    if not target_path.is_dir():
        raise NotADirectoryError(f"La ruta no es un directorio: {target_path}")

    ext_to_category, default_category, ignored_extensions = load_config(
        config_path=config_path,
        target_path=target_path,
    )

    moves: list[tuple[Path, Path]] = []
    reserved: set[Path] = set()

    for entry in sorted(target_path.iterdir(), key=lambda p: p.name.lower()):
        if should_ignore(entry, ignored_extensions):
            continue

        category = ext_to_category.get(entry.suffix.lower(), default_category)
        dest_dir = target_path / category
        if by_date:
            dest_dir = dest_dir / get_date_subfolder(entry)

        destination = get_unique_destination(dest_dir, entry.name, reserved=reserved)
        reserved.add(destination)
        moves.append((entry, destination))

    return moves


def organize_directory(
    target_path: Path,
    config_path: Path | None = None,
    dry_run: bool = False,
    by_date: bool = False,
) -> list[tuple[Path, Path]]:
    """Organiza los archivos de target_path y guarda historial si no es dry_run."""
    moves = plan_moves(
        target_path=target_path,
        config_path=config_path,
        by_date=by_date,
    )

    if dry_run or not moves:
        return moves

    executed: list[tuple[Path, Path]] = []
    for src, dst in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        executed.append((src, dst))

    save_history(target_path, executed)
    return executed
