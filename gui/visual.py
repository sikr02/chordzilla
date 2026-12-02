from typing import Optional
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QWidget

from gui.ui.visual import Ui_Visual


class Visual(QWidget):
    def __init__(self, parent: Optional[QObject]):
        super().__init__(parent)
        self.ui = Ui_Visual()
        self.ui.setupUi(self)
        self.ui.transpose_up_button.clicked.connect(lambda: self.ui.textEdit.transpose("up"))
        self.ui.transpose_down_button.clicked.connect(lambda: self.ui.textEdit.transpose("down"))

    def get_text(self):
        return self.ui.textEdit.toPlainText()

    def set_text(self, text):
        self.ui.textEdit.setText(text)