from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QFileDialog


def open_chordpro(parent: Optional[QObject] = None,
                  initial_path: Optional[Path] = None) -> tuple[Optional[Path], Optional[str]]:
    filename, _ = QFileDialog.getOpenFileName(
        parent,
        "Open File",
        initial_path.as_posix() if initial_path else "",
        "ChordPro files (*.chord)"
    )

    if filename:
        with Path(filename).open("r", encoding="utf-8") as f:
            text = f.read()
        if text:
            return Path(filename), text

    return None, None

def save_chordpro(filename: Path, content: str):
    if filename:
        with filename.open("w", encoding="utf-8") as f:
            f.write(content)

def save_chordpro_as(parent: Optional[QObject] = None, content: str = "", initial_path: Optional[Path] = None, initial_filename: str = "file.chord"):
    filename, _ = QFileDialog.getSaveFileName(
        parent,
        "Save File",
        (initial_path / initial_filename).as_posix() if initial_path else initial_filename,
        "ChordPro files (*.chord)"
    )

    if filename:
        with Path(filename).open("w", encoding="utf-8") as f:
            f.write(content)
