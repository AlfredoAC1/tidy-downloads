"""Interfaz de línea de comandos para tidy-downloads."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from tidy_downloads.history import undo_last_run
from tidy_downloads.organizer import organize_directory


def build_parser() -> argparse.ArgumentParser:
    """Construye el parser de argumentos CLI."""
    parser = argparse.ArgumentParser(
        prog="tidy-downloads",
        description="Organiza automáticamente los archivos de una carpeta de descargas.",
    )
    parser.add_argument(
        "--path",
        type=Path,
        default=Path.home() / "Downloads",
        help="Ruta a organizar (por defecto: carpeta Downloads del usuario).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Ruta a un archivo config.json personalizado.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra los movimientos que se harían sin mover ningún archivo.",
    )
    parser.add_argument(
        "--undo",
        action="store_true",
        help="Revierte los movimientos de la última ejecución usando .tidy_history.json.",
    )
    parser.add_argument(
        "--by-date",
        action="store_true",
        help="Agrupa los archivos dentro de subcarpetas YYYY-MM por categoría.",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Vigila la carpeta en tiempo real y organiza archivos nuevos (requiere watchdog).",
    )
    return parser


def _print_moves(moves: list[tuple[Path, Path]], base_path: Path, dry_run: bool) -> None:
    prefix = "[DRY-RUN] " if dry_run else ""
    for src, dst in moves:
        try:
            src_rel = src.relative_to(base_path)
        except ValueError:
            src_rel = src
        try:
            dst_rel = dst.relative_to(base_path)
        except ValueError:
            dst_rel = dst
        print(f"{prefix}{src_rel} -> {dst_rel}")


def _watch_directory(
    target_path: Path,
    config_path: Path | None,
    by_date: bool,
    dry_run: bool,
) -> int:
    try:
        from watchdog.events import FileSystemEventHandler
        from watchdog.observers import Observer
    except ImportError:
        print(
            "El modo --watch requiere la librería opcional 'watchdog'. "
            "Instálala con: pip install 'tidy-downloads[watch]'",
            file=sys.stderr,
        )
        return 1

    class _TidyHandler(FileSystemEventHandler):
        def _handle(self) -> None:
            moves = organize_directory(
                target_path=target_path,
                config_path=config_path,
                dry_run=dry_run,
                by_date=by_date,
            )
            if moves:
                _print_moves(moves, target_path, dry_run)

        def on_created(self, event) -> None:  # type: ignore[no-untyped-def]
            if not event.is_directory:
                self._handle()

        def on_moved(self, event) -> None:  # type: ignore[no-untyped-def]
            if not event.is_directory:
                self._handle()

    observer = Observer()
    observer.schedule(_TidyHandler(), str(target_path), recursive=False)
    observer.start()
    print(f"Vigilando {target_path}... (Ctrl+C para detener)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada principal de la CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    target_path: Path = args.path.expanduser().resolve()

    if args.undo:
        reverted = undo_last_run(target_path, dry_run=args.dry_run)
        if not reverted:
            print("No hay movimientos para revertir.")
            return 0
        _print_moves(reverted, target_path, args.dry_run)
        action = "Se revertirían" if args.dry_run else "Se revirtieron"
        print(f"{action} {len(reverted)} archivo(s).")
        return 0

    try:
        if args.watch:
            return _watch_directory(
                target_path=target_path,
                config_path=args.config,
                by_date=args.by_date,
                dry_run=args.dry_run,
            )

        moves = organize_directory(
            target_path=target_path,
            config_path=args.config,
            dry_run=args.dry_run,
            by_date=args.by_date,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not moves:
        print("No hay archivos para organizar.")
        return 0

    _print_moves(moves, target_path, args.dry_run)
    action = "Se moverían" if args.dry_run else "Se movieron"
    print(f"{action} {len(moves)} archivo(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
