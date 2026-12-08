from pathlib import Path
from typing import Optional

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QMainWindow

from gui.model.parser import from_chordpro, to_chordpro
from gui.ui.main_window import Ui_MainWindow
from gui.io_utils.io import open_chordpro, save_chordpro, save_chordpro_as


class Chordzilla(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.opened_filename: Optional[Path] = None

        self.ui.actionOpen.triggered.connect(self.open_file)
        self.ui.actionSave.triggered.connect(self.save_file)
        self.ui.actionSave_As.triggered.connect(self.save_file_as)
        self.ui.actionClose.triggered.connect(self.close)

        # self.ui.textButton.clicked.connect(lambda _: self.ui.stackedWidget.setCurrentWidget(self.ui.text))
        # self.ui.visualButton.clicked.connect(lambda _: self.ui.stackedWidget.setCurrentWidget(self.ui.visual))

        self.ui.editor.ui.plainTextEdit.textChanged.connect(lambda: self.ui.visual_editor.ui.textEdit.setDocumentModel(from_chordpro(self.ui.editor.get_text()), clearUndoStack=False))
        self.ui.visual_editor.ui.textEdit.chordMoved.connect(lambda: self.ui.editor.set_text(to_chordpro(self.ui.visual_editor.ui.textEdit.get_song())))

    @Slot()
    def open_file(self):
        initial_path = Path(__file__).parent.parent / "chordpro_docs"
        if not initial_path.exists():
            initial_path = None
        filepath, file_contents = open_chordpro(self, initial_path=initial_path)
        if filepath and file_contents:
            self.opened_filename = filepath
            self.ui.editor.set_text(file_contents)
            self.ui.visual_editor.ui.textEdit.setDocumentModel(from_chordpro(file_contents))

            # print(self.ui.editor.get_text() == to_chordpro(self.ui.visual_editor.ui.textEdit.getSong()))

    @Slot()
    def save_file(self):
        if not self.opened_filename:
            return
        save_chordpro(self.opened_filename, self.ui.editor.get_text())

    @Slot()
    def save_file_as(self):
        if not self.opened_filename:
            return
        save_chordpro_as(self, self.ui.editor.get_text())