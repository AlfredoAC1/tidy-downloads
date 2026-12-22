"""Pruebas unitarias para tidy-downloads."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from tidy_downloads.cli import main
from tidy_downloads.history import HISTORY_FILENAME, undo_last_run
from tidy_downloads.organizer import get_unique_destination, organize_directory


def _write_file(path: Path, content: str = "data") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_organize_by_category_and_otros(tmp_path: Path) -> None:
    _write_file(tmp_path / "informe.pdf")
    _write_file(tmp_path / "foto.JPG")
    _write_file(tmp_path / "video.mp4")
    _write_file(tmp_path / "cancion.mp3")
    _write_file(tmp_path / "respaldo.zip")
    _write_file(tmp_path / "setup.exe")
    _write_file(tmp_path / "script.py")
    _write_file(tmp_path / "raro.xyz")

    moves = organize_directory(tmp_path)

    assert len(moves) == 8
    assert (tmp_path / "Documentos" / "informe.pdf").is_file()
    assert (tmp_path / "Imágenes" / "foto.JPG").is_file()
    assert (tmp_path / "Videos" / "video.mp4").is_file()
    assert (tmp_path / "Audio" / "cancion.mp3").is_file()
    assert (tmp_path / "Comprimidos" / "respaldo.zip").is_file()
    assert (tmp_path / "Instaladores" / "setup.exe").is_file()
    assert (tmp_path / "Código" / "script.py").is_file()
    assert (tmp_path / "Otros" / "raro.xyz").is_file()
    assert (tmp_path / HISTORY_FILENAME).is_file()


def test_ignores_hidden_incomplete_and_folders(tmp_path: Path) -> None:
    _write_file(tmp_path / ".oculto.pdf")
    _write_file(tmp_path / "descarga.crdownload")
    _write_file(tmp_path / "archivo.part")
    _write_file(tmp_path / "temporal.tmp")
    existing_dir = tmp_path / "MiCarpeta"
    existing_dir.mkdir()
    _write_file(existing_dir / "dentro.pdf")

    moves = organize_directory(tmp_path)

    assert moves == []
    assert (tmp_path / ".oculto.pdf").is_file()
    assert (tmp_path / "descarga.crdownload").is_file()
    assert (tmp_path / "archivo.part").is_file()
    assert (tmp_path / "temporal.tmp").is_file()
    assert existing_dir.is_dir()
    assert (existing_dir / "dentro.pdf").is_file()
    assert not (tmp_path / HISTORY_FILENAME).exists()


def test_collision_resolution_without_overwrite(tmp_path: Path) -> None:
    docs_dir = tmp_path / "Documentos"
    _write_file(docs_dir / "archivo.pdf", content="original")
    _write_file(tmp_path / "archivo.pdf", content="nuevo")

    organize_directory(tmp_path)

    assert (docs_dir / "archivo.pdf").read_text(encoding="utf-8") == "original"
    assert (docs_dir / "archivo (1).pdf").read_text(encoding="utf-8") == "nuevo"


def test_get_unique_destination_increments(tmp_path: Path) -> None:
    _write_file(tmp_path / "archivo.pdf")
    _write_file(tmp_path / "archivo (1).pdf")

    result = get_unique_destination(tmp_path, "archivo.pdf")

    assert result == tmp_path / "archivo (2).pdf"


def test_dry_run_does_not_move_or_create_history(tmp_path: Path) -> None:
    src = _write_file(tmp_path / "notas.txt")

    moves = organize_directory(tmp_path, dry_run=True)

    assert len(moves) == 1
    assert src.is_file()
    assert not (tmp_path / "Documentos").exists()
    assert not (tmp_path / HISTORY_FILENAME).exists()


def test_undo_restores_files_and_cleans_empty_dirs(tmp_path: Path) -> None:
    _write_file(tmp_path / "a.pdf", content="pdf")
    _write_file(tmp_path / "b.png", content="png")

    organize_directory(tmp_path)
    assert (tmp_path / "Documentos" / "a.pdf").is_file()
    assert (tmp_path / "Imágenes" / "b.png").is_file()

    reverted = undo_last_run(tmp_path)

    assert len(reverted) == 2
    assert (tmp_path / "a.pdf").read_text(encoding="utf-8") == "pdf"
    assert (tmp_path / "b.png").read_text(encoding="utf-8") == "png"
    assert not (tmp_path / "Documentos").exists()
    assert not (tmp_path / "Imágenes").exists()
    assert not (tmp_path / HISTORY_FILENAME).exists()


def test_by_date_groups_into_year_month(tmp_path: Path) -> None:
    file_path = _write_file(tmp_path / "reporte.pdf")
    target_time = datetime(2024, 3, 15, 10, 30).timestamp()
    os.utime(file_path, (target_time, target_time))

    organize_directory(tmp_path, by_date=True)

    assert (tmp_path / "Documentos" / "2024-03" / "reporte.pdf").is_file()


def test_custom_config_file(tmp_path: Path) -> None:
    config_path = tmp_path / "custom_config.json"
    config_path.write_text(
        json.dumps(
            {
                "categories": {"Diseño": [".psd"]},
                "default_category": "SinCategoria",
                "ignored_extensions": [".bak"],
            }
        ),
        encoding="utf-8",
    )
    _write_file(tmp_path / "banner.psd")
    _write_file(tmp_path / "otro.txt")
    _write_file(tmp_path / "copia.bak")

    organize_directory(tmp_path, config_path=config_path)

    assert (tmp_path / "Diseño" / "banner.psd").is_file()
    assert (tmp_path / "SinCategoria" / "otro.txt").is_file()
    assert (tmp_path / "copia.bak").is_file()


def test_cli_dry_run_and_undo(tmp_path: Path) -> None:
    _write_file(tmp_path / "hola.txt")

    assert main(["--path", str(tmp_path), "--dry-run"]) == 0
    assert (tmp_path / "hola.txt").is_file()

    assert main(["--path", str(tmp_path)]) == 0
    assert (tmp_path / "Documentos" / "hola.txt").is_file()

    assert main(["--path", str(tmp_path), "--undo"]) == 0
    assert (tmp_path / "hola.txt").is_file()
