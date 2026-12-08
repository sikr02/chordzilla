from typing import Optional
import re
from PySide6.QtCore import QObject
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QWidget, QInputDialog

from gui.ui.editor import Ui_Editor
from gui.editor_utils.syntax_highlighter import ChordProSyntaxHighlighter
from gui.editor_utils.auto_completer import AutoCompleter
from config import SYNTAX_RULES, COMPLETION_RULES


class Editor(QWidget):
    KW_ORDER = ["title", "key", "tempo", "duration"]

    KW_TEMPLATES = {
        "title": "{{title: {value}}}\n",
        "key": "{{key: {value}}}\n",
        "tempo": "{{tempo: {value}}}\n",
        "duration": "{{duration: {value}}}\n",
    }

    def __init__(self, parent: Optional[QObject]):
        super().__init__(parent)
        self.ui = Ui_Editor()
        self.ui.setupUi(self)

        self.highlighter = ChordProSyntaxHighlighter(self.ui.plainTextEdit.document(), json_file=SYNTAX_RULES)
        self.auto_completer = AutoCompleter(parent=self, text_widget=self.ui.plainTextEdit, config_file=COMPLETION_RULES, enabled=True)

        self.ui.edit_title_button.clicked.connect(lambda: self.modify_kw("title"))
        self.ui.edit_key_button.clicked.connect(lambda: self.modify_kw("key"))
        self.ui.edit_tempo_button.clicked.connect(lambda: self.modify_kw("tempo"))
        self.ui.edit_duration_button.clicked.connect(lambda: self.modify_kw("duration"))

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

    def _find_first(self, pattern: re.Pattern):
        text = self.ui.plainTextEdit.toPlainText()
        match = pattern.search(text)

        if match is None:
            return None

        return match.start(2), match.end(2), match.group(2)

    def modify_kw(self, kw: str):
        editor = self.ui.plainTextEdit

        pattern = self.highlighter.rules[
            self.highlighter.rule_names[kw]
        ][0]

        ret = self._find_first(pattern)

        default = ret[2] if ret is not None else ""

        value, accepted = QInputDialog.getText(
            self,
            f"Modify {kw}",
            f"Enter {kw}:",
            text=default
        )

        if not accepted:
            return

        cursor = QTextCursor(editor.document())

        if ret is not None:
            # Replace existing group 2
            start, end, _ = ret

            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cursor.insertText(value)

        else:
            wrapped = self.KW_TEMPLATES[kw].format(value=value)

            # Find the first existing keyword with a lower priority
            kw_index = self.KW_ORDER.index(kw)
            text = editor.toPlainText()

            insert_pos = 0

            for earlier_kw in self.KW_ORDER[:kw_index]:
                earlier_pattern = self.highlighter.rules[
                    self.highlighter.rule_names[earlier_kw]
                ][0]

                match = earlier_pattern.search(text)

                if match:
                    insert_pos = max(insert_pos, match.end())

            # Move to the beginning of the next line
            if insert_pos > 0:
                newline = text.find("\n", insert_pos)
                insert_pos = newline + 1 if newline != -1 else len(text)

            cursor.setPosition(insert_pos)
            cursor.insertText(wrapped)
