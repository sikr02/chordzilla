import json
import re
from pathlib import Path
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont


class ChordProSyntaxHighlighter(QSyntaxHighlighter):
    def __init__(self, document, json_file: Path):
        super().__init__(document)
        self.json_file = json_file
        self.rules = []
        self.rule_names = {}
        self.load_rules(json_file=json_file)

    def load_rules(self, json_file: Path):
        with json_file.open("r", encoding="utf-8") as file:
            data = json.load(file)

        self.rules.clear()

        for rule in data["rules"]:
            pattern = re.compile(rule["pattern"])
            color = QColor(rule.get("color", "#FFFFFF"))
            groups = rule.get("groups")

            self.add_rule(
                name=rule["name"],
                pattern=pattern,
                color=color,
                groups=groups,
                bold=rule.get("bold", False),
                italic=rule.get("italic", False),
                underline=rule.get("underline", False)
            )

    def add_rule(self, name, pattern, color, groups=None, bold=False, italic=False, underline=False):
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))

        if bold:
            fmt.setFontWeight(QFont.Weight.Bold)

        if italic:
            fmt.setFontItalic(True)

        if underline:
            fmt.setFontUnderline(True)

        self.rule_names[name] = len(self.rules)  # Store index
        self.rules.append((  # Append new rule => len(self.rules) += 1
            pattern,
            fmt,
            groups
        ))

    def highlightBlock(self, text):
        for pattern, fmt, groups in self.rules:
            for match in pattern.finditer(text):

                if groups is None:
                    self.setFormat(
                        match.start(),
                        match.end() - match.start(),
                        fmt
                    )
                else:
                    for group in groups:
                        start = match.start(group)
                        length = match.end(group) - start

                        self.setFormat(start, length, fmt)
