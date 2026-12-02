from datetime import timedelta
from typing import Optional
from enum import Enum, auto


class LineMode(Enum):
    INSTRUMENTAL = auto()
    TEXT = auto()
    STANDARD = auto()
    EMPTY = auto()


class SectionMode(Enum):
    PARAGRAPH = auto()
    VERSE = auto()
    CHORUS = auto()
    TEXT = auto()


class Chord:
    def __init__(self, name: str, pos: int):
        """
        Chord wrapper class

        :param name: Name of the chord
        :param pos: Character index in the corresponding line
        """
        self.name = name
        self.pos = pos

    def __repr__(self) -> str:
        return f"Chord({self.name} at {self.pos})"


class Line:
    def __init__(self, text: Optional[str] = None, chords: Optional[list[Chord]] = None):
        self.text = text
        self.chords = chords

    @property
    def mode(self) -> LineMode:
        if self.text is None and self.chords is None:
            return LineMode.EMPTY
        elif self.text is None and self.chords is not None:
            return LineMode.INSTRUMENTAL
        elif self.text is not None and self.chords is None:
            return LineMode.TEXT
        else:
            return LineMode.STANDARD

    def __repr__(self) -> str:
        return f"Line({self.mode}, text: {self.text}, chords: {self.chords})"

class Section:
    def __init__(self, mode: SectionMode = SectionMode.TEXT, header: Optional[str] = None, lines: Optional[list[Line]] = None):
        self.mode = mode
        self.header = header
        self.lines = lines

    def __repr__(self) -> str:
        return f"Section({self.mode}, title: {self.header}, {len(self.lines) if self.lines is not None else 0} lines)"


class Document:
    def __init__(self, title: str, key: Optional[str], bpm: Optional[float] = None, duration: Optional[timedelta] = None, sections: Optional[list[Section]] = None):
        self.title = title
        self.key = key
        self.bpm = bpm
        self.duration = duration
        self.sections = sections

    def __repr__(self) -> str:
        return f"Document({self.title}, tune: {self.key}, bpm: {self.bpm}, {len(self.sections) if self.sections is not None else 0} sections)"