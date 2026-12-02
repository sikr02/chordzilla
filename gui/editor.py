from typing import Optional
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QWidget

from gui.ui.editor import Ui_Editor
from gui.editor_utils.syntax_highlighter import ChordProSyntaxHighlighter
from gui.editor_utils.auto_completer import AutoCompleter
from config import SYNTAX_RULES, COMPLETION_RULES


class Editor(QWidget):
    def __init__(self, parent: Optional[QObject]):
        super().__init__(parent)
        self.ui = Ui_Editor()
        self.ui.setupUi(self)

        self.highlighter = ChordProSyntaxHighlighter(self.ui.plainTextEdit.document(), json_file=SYNTAX_RULES)
        self.auto_completer = AutoCompleter(parent=self, text_widget=self.ui.plainTextEdit, config_file=COMPLETION_RULES, enabled=True)

    def get_text(self):
        return self.ui.plainTextEdit.toPlainText()

    def set_text(self, text):
        # Save scroll position
        scrollbar = self.ui.plainTextEdit.verticalScrollBar()
        scroll_position = scrollbar.value()

        # Replace text
        self.ui.plainTextEdit.setPlainText(text)

        # Restore scroll position
        scrollbar.setValue(scroll_position)