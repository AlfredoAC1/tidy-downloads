"""Gestión del historial de movimientos para soportar --undo."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

HISTORY_FILENAME = ".tidy_history.json"


def get_history_path(base_path: Path) -> Path:
    """Devuelve la ruta al archivo de historial dentro de base_path."""
    return base_path / HISTORY_FILENAME


def save_history(base_path: Path, moves: list[tuple[Path, Path]]) -> Path:
    """Guarda los movimientos realizados en .tidy_history.json."""
    history_path = get_history_path(base_path)
    payload = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "moves": [
            {"source": str(src), "destination": str(dst)}
            for src, dst in moves
        ],
    }
    history_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return history_path


def load_history(base_path: Path) -> dict | None:
    """Carga el historial de la última ejecución, o None si no existe."""
    history_path = get_history_path(base_path)
    if not history_path.is_file():
        return None
    return json.loads(history_path.read_text(encoding="utf-8"))


def _unique_restore_path(target: Path) -> Path:
    """Genera una ruta única si el archivo original ya existe al deshacer."""
    if not target.exists():
        return target
    counter = 1
    while True:
        candidate = target.parent / f"{target.stem} ({counter}){target.suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def _cleanup_empty_parents(directory: Path, stop_at: Path) -> None:
    """Elimina carpetas vacías creadas durante la organización."""
    resolved_stop = stop_at.resolve()
    current = directory.resolve()
    while current != resolved_stop and current.is_relative_to(resolved_stop):
        try:
            if any(current.iterdir()):
                break
            current.rmdir()
        except OSError:
            break
        current = current.parent


def undo_last_run(base_path: Path, dry_run: bool = False) -> list[tuple[Path, Path]]:
    """Revierte los movimientos registrados en .tidy_history.json."""
    history = load_history(base_path)
    if not history:
        return []

    moves = history.get("moves", [])
    reverted: list[tuple[Path, Path]] = []

    for entry in reversed(moves):
        original_src = Path(entry["source"])
        current_dst = Path(entry["destination"])
        if not current_dst.exists():
            continue

        restore_to = _unique_restore_path(original_src)
        reverted.append((current_dst, restore_to))

        if not dry_run:
            restore_to.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(current_dst), str(restore_to))
            _cleanup_empty_parents(current_dst.parent, base_path)

    if not dry_run:
        history_path = get_history_path(base_path)
        if history_path.exists():
            history_path.unlink()

    return reverted
