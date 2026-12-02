from copy import deepcopy
from typing import Optional, Literal

from PySide6.QtGui import QTextCursor, QFont, QTextBlockFormat, QColor, QPainter, QPen, QCursor
from PySide6.QtWidgets import QTextEdit
from PySide6.QtCore import QObject, Signal, QRect, Qt, QPoint

from gui.model.model import LineMode
from gui.model.transpose import transpose_chords


class VisualTextEdit(QTextEdit):
    """
    Read-only Song-Renderer mit verschiebbaren Akkorden.

    Akkordpositionen (Chord.pos) sind lokale Zeichenpositionen
    relativ zu Line.text.

    Signal:
        chordMoved(section_index, line_index, chord_index, new_pos)
    """

    chordMoved = Signal()  # Signal(int, int, int, int)

    def __init__(self, parent=None, document=None):
        super().__init__(parent)

        self.song = document

        self.setReadOnly(True)
        self.setAcceptRichText(False)
        self.setUndoRedoEnabled(False)
        # self.setDragEnabled(False)
        self.setAcceptDrops(False)

        self.setFont(QFont("Consolas", 12))
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)

        self.setFrameShape(self.Shape.NoFrame)

        # Layout-Konstanten
        self.chordHeight = 22
        self.chordGap = 3
        self.chordAreaHeight = 28
        self.line_length = 60

        # Interaktionszustand
        self.selectedChord = None  # (section, line, chord)
        self.dragChord = None  # (section, line, chord)
        self.dragging = False
        self.dragOffsetX = 0
        self.dragCurrentPos = 0

        # Zuordnung der dargestellten Songzeilen
        # Eintrag: (section_index, line_index, Line, block_start)
        self.lineEntries = []

        # Akkord-Hitboxen
        # Eintrag: (rect, section_index, line_index, chord_index)
        self.chordRects = []

        if document is not None:
            self.setDocumentModel(document)

    # ==================================================
    # Modell / Darstellung aufbauen
    # ==================================================

    def setDocumentModel(self, song):
        self.song = song
        self.selectedChord = None
        self.dragChord = None
        self.dragging = False

        self.clear()
        self.lineEntries.clear()
        self.chordRects.clear()

        if song is None:
            return

        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)

        for sectionIndex, section in enumerate(song.sections or []):

            # Section-Überschrift
            if section.header:
                headerFormat = QTextBlockFormat()
                headerFormat.setTopMargin(12)
                headerFormat.setBottomMargin(5)

                cursor.insertBlock(headerFormat)
                cursor.insertText("  " + section.header)

            for lineIndex, line in enumerate(section.lines or []):
                if line.chords is not None:
                    for c in line.chords:
                        c.pos += 2

                blockFormat = QTextBlockFormat()
                blockFormat.setTopMargin(self.chordAreaHeight)
                blockFormat.setBottomMargin(2)

                cursor.insertBlock(blockFormat)

                # Startposition des Textblocks merken
                blockStart = cursor.block().position()

                self.lineEntries.append(
                    (sectionIndex, lineIndex, line, blockStart)
                )

                # Zeilentext
                if line.text is not None:
                    cursor.insertText("  " + line.text + " " * (self.line_length - len(line.text) - 2))

                elif line.mode == LineMode.INSTRUMENTAL:
                    # Optionaler Platzhalter für Instrumentalzeilen
                    placeholderFormat = self._placeholderFormat()
                    cursor.insertText(" " * min(max([c.pos for c in line.chords]), self.line_length), placeholderFormat)

                elif line.mode == LineMode.EMPTY:
                    # Leere Zeile, nichts einfügen
                    pass

        # Cursor zurück an den Anfang
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.setTextCursor(cursor)

        self.viewport().update()

    def _placeholderFormat(self):
        from PySide6.QtGui import QTextCharFormat

        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#999999"))
        fmt.setFontItalic(True)
        return fmt

    # ==================================================
    # Line / Chord Mapping
    # ==================================================

    def _getLineEntry(self, sectionIndex, lineIndex):
        for entry in self.lineEntries:
            if entry[0] == sectionIndex and entry[1] == lineIndex:
                return entry
        return None

    def _getLineTextLength(self, line):
        if line.text is not None:
            return max(len(line.text), self.line_length)

        # Instrumental-Zeilen: Platzhaltertext
        if line.mode == LineMode.INSTRUMENTAL:
            return max([c.pos for c in line.chords])

        return 0

    def _cursorAtLinePos(self, entry, charPos):
        sectionIndex, lineIndex, line, blockStart = entry

        maxPos = self._getLineTextLength(line) + 2
        charPos = max(0, min(charPos, maxPos))

        cursor = QTextCursor(self.document())
        cursor.setPosition(blockStart + charPos)
        return cursor

    def _cursorXAtLinePos(self, entry, charPos):
        cursor = self._cursorAtLinePos(entry, charPos)
        return self.cursorRect(cursor).x()

    def _chordRect(self, entry, chord):
        cursor = self._cursorAtLinePos(entry, chord.pos)
        textRect = self.cursorRect(cursor)

        chordFont = QFont(self.font())
        chordFont.setBold(True)
        chordFont.setPointSize(11)

        fm = self.fontMetrics()
        width = fm.horizontalAdvance(chord.name) + 12
        height = self.chordHeight

        x = textRect.x() - width // 2
        y = textRect.top() - self.chordGap - height

        return QRect(x, y, width, height)

    def _getChordByIndex(self, chordRef):
        sectionIndex, lineIndex, chordIndex = chordRef

        section = self.song.sections[sectionIndex]
        line = section.lines[lineIndex]
        chord = line.chords[chordIndex]

        entry = self._getLineEntry(sectionIndex, lineIndex)

        return section, line, chord, entry

    def _visibleChordPos(self, chordRef, chord):
        if self.dragging and chordRef == self.dragChord:
            return self.dragCurrentPos
        return chord.pos

    # ==================================================
    # Zeichnen
    # ==================================================

    def paintEvent(self, event):
        super().paintEvent(event)

        if self.song is None:
            return

        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        self.chordRects.clear()

        chordFont = QFont(self.font())
        chordFont.setPointSize(11)
        chordFont.setBold(True)

        for sectionIndex, section in enumerate(self.song.sections or []):
            for lineIndex, line in enumerate(section.lines or []):

                if not line.chords:
                    continue

                entry = self._getLineEntry(sectionIndex, lineIndex)
                if entry is None:
                    continue

                for chordIndex, chord in enumerate(line.chords):
                    chordRef = (sectionIndex, lineIndex, chordIndex)

                    visiblePos = self._visibleChordPos(chordRef, chord)

                    # Temporär ein Chord-Objekt mit der Drag-Position
                    class _ChordProxy:
                        pass

                    proxy = _ChordProxy()
                    proxy.name = chord.name
                    proxy.pos = visiblePos

                    rect = self._chordRect(entry, proxy)

                    self.chordRects.append(
                        (rect, sectionIndex, lineIndex, chordIndex)
                    )

                    # Farben
                    if chordRef == self.selectedChord:
                        painter.setPen(QColor("#1565C0"))
                        painter.setBrush(QColor("#E3F2FD"))
                    else:
                        painter.setPen(QColor("#455A9C"))
                        painter.setBrush(QColor("#F0F2FA"))

                    painter.drawRoundedRect(rect, 5, 5)
                    painter.setFont(chordFont)
                    painter.drawText(
                        rect,
                        Qt.AlignmentFlag.AlignCenter,
                        chord.name
                    )

        # Roter Positionscursor beim Drag
        if self.dragging and self.dragChord is not None:
            _, _, chord, entry = self._getChordByIndex(self.dragChord)

            cursor = self._cursorAtLinePos(entry, self.dragCurrentPos)
            textRect = self.cursorRect(cursor)

            x = textRect.x()
            y = textRect.top() - self.chordGap

            painter.setPen(QPen(QColor("#E53935"), 2))

            # Senkrechte Linie
            painter.drawLine(x, y - 5, x, y + 3)

            # Marker-Spitze
            painter.drawLine(x - 4, y + 3, x + 4, y + 3)
            painter.drawLine(x - 4, y + 3, x, y + 7)
            painter.drawLine(x + 4, y + 3, x, y + 7)

        painter.end()

    # ==================================================
    # Mouse
    # ==================================================

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:

            for rect, sectionIndex, lineIndex, chordIndex in self.chordRects:
                if rect.contains(event.pos()):
                    chordRef = (
                        sectionIndex,
                        lineIndex,
                        chordIndex
                    )

                    self.selectedChord = chordRef
                    self.dragChord = chordRef
                    self.dragging = True

                    _, _, chord, entry = self._getChordByIndex(chordRef)
                    chordRect = self._chordRect(entry, chord)

                    # Greifpunkt innerhalb des Akkordes erhalten
                    self.dragOffsetX = (
                            event.pos().x() - chordRect.left()
                    )

                    self.dragCurrentPos = chord.pos

                    self.setCursor(Qt.CursorShape.ClosedHandCursor)
                    self.viewport().update()
                    return

        # Text selbst bleibt nicht editierbar
        event.accept()

    def mouseMoveEvent(self, event):
        if self.dragging and self.dragChord is not None:
            _, line, chord, entry = self._getChordByIndex(self.dragChord)

            chordRect = self._chordRect(entry, chord)
            chordWidth = chordRect.width()

            # Mittelpunkt der Akkordbox an Ziel-X ausrichten,
            # Greifpunkt-Offset aber berücksichtigen
            targetX = (
                    event.pos().x()
                    - self.dragOffsetX
                    + chordWidth // 2
            )

            # Cursorposition auf der zugehörigen Songzeile ermitteln
            # y bleibt an der ursprünglichen Songzeile gebunden.
            lineCursor = self.cursorForPosition(
                QPoint(targetX, self.cursorRect(
                    self._cursorAtLinePos(entry, chord.pos)
                ).center().y()))

            localPos = lineCursor.position() - entry[3]

            localPos = max(
                0,
                min(localPos, self._getLineTextLength(line) + 2)
            )

            self.dragCurrentPos = localPos
            self.viewport().update()
            event.accept()
            return

        # Cursor über Akkord?
        if any(rect.contains(event.pos())
               for rect, _, _, _ in self.chordRects):
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

        event.accept()

    def mouseReleaseEvent(self, event):
        if self.dragging and event.button() == Qt.MouseButton.LeftButton:
            sectionIndex, lineIndex, chordIndex = self.dragChord

            chord = self.song.sections[sectionIndex].lines[lineIndex].chords[chordIndex]

            newPos = self.dragCurrentPos

            # Modell direkt aktualisieren
            chord.pos = newPos

            self.dragging = False
            self.dragChord = None

            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.viewport().update()

            # Update position of the chord
            self.song.sections[sectionIndex].lines[lineIndex].chords[chordIndex].pos = newPos

            self.chordMoved.emit(
                # sectionIndex,
                # lineIndex,
                # chordIndex,
                # newPos
            )

            event.accept()
            return

        event.accept()

    # ==================================================
    # API
    # ==================================================

    def transpose(self, direction: Literal["up", "down"]):
        if self.song is None:
            return
        if direction == "up":
            shift = 1
        elif direction == "down":
            shift = -1
        else:
            return
        for s in self.song.sections:
            for l in s.lines:
                if l.chords is not None:
                    l.chords = transpose_chords(l.chords, shift)
        self.setDocumentModel(self.get_song())
        self.chordMoved.emit()

    def get_song(self):
        res_song = deepcopy(self.song)
        for s in res_song.sections:
            for l in s.lines:
                if l.chords is not None:
                    for chord in l.chords:
                        chord.pos -= 2
        return res_song