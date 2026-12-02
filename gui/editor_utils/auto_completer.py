import json
import re
from pathlib import Path

from PySide6.QtCore import QObject, QEvent, Qt
from PySide6.QtGui import QKeyEvent, QTextCursor
from PySide6.QtWidgets import QPlainTextEdit


class AutoCompleter(QObject):

    def __init__(
        self,
        parent: QObject,
        text_widget: QPlainTextEdit,
        config_file: Path,
        enabled: bool = True
    ):
        super().__init__(parent)

        self.text_widget = text_widget
        self.enabled = enabled
        self.rules = []

        self.load_config(config_file)

        self.text_widget.installEventFilter(self)

    def load_config(self, config_file: Path):
        """Load and compile completion rules from JSON."""

        with config_file.open("r", encoding="utf-8") as file:
            config = json.load(file)

        self.rules.clear()

        for rule in config.get("rules", []):

            compiled_rule = {
                **rule,
                "regex": re.compile(rule["pattern"])
            }

            self.rules.append(compiled_rule)

    def eventFilter(self, watched, event):

        if watched != self.text_widget or not self.enabled:
            return super().eventFilter(watched, event)

        if event.type() != QEvent.Type.KeyPress:
            return super().eventFilter(watched, event)

        if not isinstance(event, QKeyEvent):
            return super().eventFilter(watched, event)

        # Handle character completion
        if self.handle_key_pressed(event):
            return True

        # Handle Enter completion
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.handle_enter_pressed():
                return True

        return super().eventFilter(watched, event)

    def handle_key_pressed(self, event: QKeyEvent) -> bool:
        """Apply rules triggered by individual key presses."""

        char = event.text()

        if not char:
            return False

        for rule in self.rules:

            if not rule.get("key_pressed", False):
                continue

            if not rule["regex"].fullmatch(char):
                continue

            cursor = self.text_widget.textCursor()

            # Insert opening and closing characters
            cursor.insertText(char + rule["insert"])

            # Place cursor between them
            cursor.movePosition(
                QTextCursor.MoveOperation.Left
            )

            self.text_widget.setTextCursor(cursor)

            return True

        return False

    def handle_enter_pressed(self) -> bool:
        """Apply rules triggered by pressing Enter."""

        cursor = self.text_widget.textCursor()

        # Don't trigger when text is selected
        if cursor.hasSelection():
            return False

        block = cursor.block()
        line = block.text()

        # Only trigger at the end of the current line
        if cursor.positionInBlock() != len(line):
            return False

        for rule in self.rules:

            if not rule.get("enter_pressed", False):
                continue

            if not rule["regex"].fullmatch(line):
                continue

            # Insert configured text
            cursor.insertText(rule["insert"])

            # Move cursor to the empty line
            cursor.movePosition(
                QTextCursor.MoveOperation.PreviousBlock
            )

            cursor.movePosition(
                QTextCursor.MoveOperation.StartOfBlock
            )

            self.text_widget.setTextCursor(cursor)

            return True

        return False