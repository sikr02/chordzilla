
from copy import deepcopy
from typing import Literal, Optional

from PySide6.QtGui import (
    QTextCursor,
    QFont,
    QTextBlockFormat,
    QTextCharFormat,
    QColor,
    QPainter,
    QPen,
    QUndoCommand,
    QUndoStack
)
from PySide6.QtWidgets import QTextEdit, QInputDialog
from PySide6.QtCore import Signal, QRect, Qt, QPoint, Slot

from gui.model.model import LineMode, Document, Chord
from gui.model.transpose import transpose_chords, transpose


# ==================================================
# Undo / Redo Command
# ==================================================

class SongChangeCommand(QUndoCommand):
    """
    Stores the song state before and after a modification.
    """

    def __init__(self, editor, before, after, description="Change song"):
        super().__init__(description)

        self.editor = editor
        self.before = deepcopy(before)
        self.after = deepcopy(after)

    def undo(self):
        self.editor._applySong(self.before)

    def redo(self):
        self.editor._applySong(self.after)


# ==================================================
# VisualTextEdit
# ==================================================

class VisualTextEdit(QTextEdit):
    """
    Read-only Song-Renderer mit verschiebbaren Akkorden.

    Akkordpositionen (Chord.pos) sind lokale Zeichenpositionen
    relativ zu Line.text.

    Signal:
        chordMoved()
    """

    chordMoved = Signal()
    # Emitted on double-click with (section_index, line_index, character_position).
    # Connect this to the chord editor/dialog in the parent widget.
    chordAddRequested = Signal(int, int, int)

    def __init__(self, parent=None, document: Optional[Document] = None):
        super().__init__(parent)

        self.song = document

        self.setReadOnly(True)
        self.setAcceptRichText(False)
        self.setUndoRedoEnabled(False)
        self.setAcceptDrops(False)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.setFont(QFont("Consolas", 12))
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)

        self.setFrameShape(self.Shape.NoFrame)

        # Undo / Redo
        self.undoStack = QUndoStack(self)

        # Layout-Konstanten
        self.chordHeight = 22
        self.chordGap = 3
        self.chordAreaHeight = 28
        self.line_length = 60

        # Interaktionszustand
        self.selectedChord = None
        self.dragChord = None
        self.dragging = False
        self.dragOffsetX = 0
        self.dragCurrentPos = 0
        self.dragTargetLine = None

        # Last clicked/double-clicked insertion position:
        # (section_index, line_index, character_position)
        self.selectedPosition = None

        # Zuordnung der dargestellten Songzeilen
        # (section_index, line_index, Line, block_start)
        self.lineEntries = []

        # Akkord-Hitboxen
        # (rect, section_index, line_index, chord_index)
        self.chordRects = []

        if document is not None:
            self.setDocumentModel(document)

        # Connect signal
        self.chordAddRequested.connect(self._insert_chord)

    # ==================================================
    # Modell / Darstellung aufbauen
    # ==================================================

    def setDocumentModel(self, song, clearUndoStack=True):

        scrollPosition = self.verticalScrollBar().value()

        self.song = deepcopy(song) if song is not None else None

        self.selectedChord = None
        self.dragChord = None
        self.dragging = False
        self.dragTargetLine = None
        self.selectedPosition = None

        self.clear()
        self.lineEntries.clear()
        self.chordRects.clear()

        if clearUndoStack:
            self.undoStack.clear()

        if self.song is None:
            return

        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)

        titleFormat = QTextBlockFormat()
        titleFormat.setTopMargin(12)
        titleFormat.setBottomMargin(5)

        cursor.insertBlock(titleFormat)
        cursor.insertText(f"  {self.song.title}")
        cursor.insertBlock(titleFormat)
        cursor.insertText(f"  Key: {self.song.key or '?'}")
        cursor.insertBlock(titleFormat)
        cursor.insertText(f"  Tempo: {self.song.bpm or '?'}")
        cursor.insertBlock(titleFormat)
        cursor.insertText(f"  Duration: {self.song.duration or '?'}")

        for sectionIndex, section in enumerate(self.song.sections or []):

            # Section-Überschrift
            if section.header:
                headerFormat = QTextBlockFormat()
                headerFormat.setTopMargin(12)
                headerFormat.setBottomMargin(5)

                textFormat = QTextCharFormat()
                textFormat.setFontWeight(QFont.Weight.Bold)

                cursor.insertBlock(headerFormat)
                cursor.insertText("  " + section.header, textFormat)

                # Reset character formatting
                normalFormat = QTextCharFormat()
                normalFormat.setFontWeight(QFont.Weight.Normal)
                cursor.setCharFormat(normalFormat)

            for lineIndex, line in enumerate(section.lines or []):

                # Interne Positionsverschiebung
                if line.chords is not None:
                    for c in line.chords:
                        c.pos += 2

                blockFormat = QTextBlockFormat()
                blockFormat.setTopMargin(self.chordAreaHeight)
                blockFormat.setBottomMargin(2)

                cursor.insertBlock(blockFormat)

                blockStart = cursor.block().position()

                self.lineEntries.append(
                    (sectionIndex, lineIndex, line, blockStart)
                )

                # Zeilentext
                if line.text is not None:
                    cursor.insertText(
                        "  " + line.text
                        + " " * max(
                            0,
                            self.line_length - len(line.text) - 2
                        )
                    )

                elif line.mode == LineMode.INSTRUMENTAL:

                    placeholderFormat = self._placeholderFormat()

                    placeholderLength = min(
                        max(
                            [c.pos for c in line.chords],
                            default=0
                        ),
                        self.line_length
                    )

                    cursor.insertText(
                        " " * placeholderLength,
                        placeholderFormat
                    )

                elif line.mode == LineMode.EMPTY:
                    pass

        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.setTextCursor(cursor)

        self.verticalScrollBar().setValue(scrollPosition)

        self.viewport().update()

    @Slot(int, int, int)
    def _insert_chord(self, section_idx: int, line_idx: int, char_idx: int):
        before = self.get_song()
        chord_name, accepted = QInputDialog.getText(
            self,
            f"Add chord at section \"{before.sections[section_idx].header}\", line {line_idx}, position {char_idx}",
            "Chord name:"
        )

        if not accepted or not chord_name.strip():
            return

        chord_name = chord_name.strip()

        after = deepcopy(before)

        line = after.sections[section_idx].lines[line_idx]

        if line.chords is None:
            line.chords = []

        # Create chord at selected character position
        new_chord = Chord(
            name=chord_name,
            pos=char_idx
        )

        line.chords.append(new_chord)

        # Keep chords sorted by position
        line.chords.sort(key=lambda chord: chord.pos)

        self.undoStack.push(
            SongChangeCommand(
                self,
                before,
                after,
                "Add chord"
            )
        )
        self.chordMoved.emit()

    def _placeholderFormat(self):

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

    def _lineEntryAtY(self, y):
        """Return the rendered song line whose text baseline is nearest to y."""
        if not self.lineEntries:
            return None

        return min(
            self.lineEntries,
            key=lambda entry: abs(
                self.cursorRect(
                    self._cursorAtLinePos(entry, 0)
                ).center().y() - y
            )
        )

    def _positionOnLine(self, entry, x):
        """Map an x coordinate to a character boundary on the given line."""
        _, _, line, blockStart = entry
        lineCursor = self.cursorForPosition(
            QPoint(
                x,
                self.cursorRect(self._cursorAtLinePos(entry, 0)).center().y()
            )
        )

        localPos = lineCursor.position() - blockStart
        return max(
            0,
            min(localPos, self._getLineTextLength(line) + 2)
        )

    def _getLineTextLength(self, line):

        if line.text is not None:
            return max(len(line.text), self.line_length)

        if line.mode == LineMode.INSTRUMENTAL:
            return max(
                [c.pos for c in line.chords],
                default=0
            )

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
    # Drawing
    # ==================================================

    def paintEvent(self, event):

        super().paintEvent(event)

        if self.song is None:
            return

        painter = QPainter(self.viewport())

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self.chordRects.clear()

        chordFont = QFont(self.font())
        chordFont.setPointSize(11)
        chordFont.setBold(True)

        for sectionIndex, section in enumerate(
            self.song.sections or []
        ):

            for lineIndex, line in enumerate(
                section.lines or []
            ):

                if not line.chords:
                    continue

                entry = self._getLineEntry(
                    sectionIndex,
                    lineIndex
                )

                if entry is None:
                    continue

                for chordIndex, chord in enumerate(line.chords):

                    chordRef = (
                        sectionIndex,
                        lineIndex,
                        chordIndex
                    )

                    # While dragging, render the chord at its target line below.
                    if self.dragging and chordRef == self.dragChord:
                        continue

                    chordRef = (
                        sectionIndex,
                        lineIndex,
                        chordIndex
                    )

                    visiblePos = self._visibleChordPos(
                        chordRef,
                        chord
                    )

                    # Temporäres Chord-Objekt
                    class _ChordProxy:
                        pass

                    proxy = _ChordProxy()
                    proxy.name = chord.name
                    proxy.pos = visiblePos

                    rect = self._chordRect(entry, proxy)

                    self.chordRects.append(
                        (
                            rect,
                            sectionIndex,
                            lineIndex,
                            chordIndex
                        )
                    )

                    # Farben
                    if chordRef == self.selectedChord:
                        painter.setPen(QColor("#1565C0"))
                        painter.setBrush(QColor("#E3F2FD"))
                    else:
                        painter.setPen(QColor("#1E821E"))
                        painter.setBrush(QColor("#AAFFAA"))

                    painter.drawRoundedRect(rect, 5, 5)

                    painter.setFont(chordFont)

                    painter.drawText(
                        rect,
                        Qt.AlignmentFlag.AlignCenter,
                        chord.name
                    )

        # Draw the dragged chord at its current target line/character position.
        if self.dragging and self.dragChord is not None:
            _, _, chord, _ = self._getChordByIndex(self.dragChord)
            targetEntry = self._getLineEntry(*self.dragTargetLine)

            if targetEntry is not None:
                class _ChordProxy:
                    pass

                proxy = _ChordProxy()
                proxy.name = chord.name
                proxy.pos = self.dragCurrentPos
                rect = self._chordRect(targetEntry, proxy)

                painter.setPen(QColor("#1565C0"))
                painter.setBrush(QColor("#E3F2FD"))
                painter.drawRoundedRect(rect, 5, 5)
                painter.setFont(chordFont)
                painter.drawText(
                    rect,
                    Qt.AlignmentFlag.AlignCenter,
                    chord.name
                )

                cursor = self._cursorAtLinePos(
                    targetEntry,
                    self.dragCurrentPos
                )
                textRect = self.cursorRect(cursor)
                x = textRect.x()
                y = textRect.top() - self.chordGap

                painter.setPen(QPen(QColor("#E53935"), 2))
                painter.drawLine(x, y - 5, x, y + 3)
                painter.drawLine(x - 4, y + 3, x + 4, y + 3)
                painter.drawLine(x - 4, y + 3, x, y + 7)
                painter.drawLine(x + 4, y + 3, x, y + 7)

        painter.end()

    # ==================================================
    # Mouse
    # ==================================================

    def mousePressEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:

            self.setFocus()

            clickedChord = None

            for rect, sectionIndex, lineIndex, chordIndex in self.chordRects:

                if rect.contains(event.pos()):

                    clickedChord = (
                        sectionIndex,
                        lineIndex,
                        chordIndex
                    )

                    break

            if clickedChord is not None:

                self.selectedChord = clickedChord
                self.dragChord = clickedChord
                self.dragging = False

                _, _, chord, entry = self._getChordByIndex(
                    clickedChord
                )

                chordRect = self._chordRect(entry, chord)

                self.dragOffsetX = (
                    event.pos().x() - chordRect.left()
                )

                self.dragCurrentPos = chord.pos
                self.dragTargetLine = (clickedChord[0], clickedChord[1])
                self.selectedPosition = (
                    clickedChord[0],
                    clickedChord[1],
                    chord.pos
                )

                self.viewport().setCursor(
                    Qt.CursorShape.OpenHandCursor
                )

            else:

                self.selectedChord = None
                self.dragChord = None
                self.dragging = False
                self.dragTargetLine = None

                # Keep the insertion caret position even when no chord was hit.
                entry = self._lineEntryAtY(event.pos().y())
                if entry is not None:
                    charPos = self._positionOnLine(entry, event.pos().x())
                    self.selectedPosition = (entry[0], entry[1], charPos)
                else:
                    self.selectedPosition = None

                self.viewport().setCursor(
                    Qt.CursorShape.ArrowCursor
                )

            self.viewport().update()

            event.accept()
            return

        event.accept()

    def mouseDoubleClickEvent(self, event):
        """Request creation of a chord at the clicked line/character position."""
        if event.button() == Qt.MouseButton.LeftButton:
            entry = self._lineEntryAtY(event.pos().y())
            if entry is not None:
                charPos = self._positionOnLine(entry, event.pos().x())
                self.selectedPosition = (entry[0], entry[1], charPos)
                self.selectedChord = None
                self.viewport().update()
                self.chordAddRequested.emit(entry[0], entry[1], charPos)
                event.accept()
                return

        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event):

        if (
            self.dragChord is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):

            _, _, chord, sourceEntry = self._getChordByIndex(
                self.dragChord
            )

            self.dragging = True

            chordRect = self._chordRect(sourceEntry, chord)
            targetX = (
                event.pos().x()
                - self.dragOffsetX
                + chordRect.width() // 2
            )

            targetEntry = self._lineEntryAtY(event.pos().y())
            if targetEntry is not None:
                self.dragTargetLine = (targetEntry[0], targetEntry[1])
                self.dragCurrentPos = self._positionOnLine(
                    targetEntry,
                    targetX
                )

            self.viewport().setCursor(
                Qt.CursorShape.ClosedHandCursor
            )

            self.viewport().update()

            event.accept()
            return

        # Cursor über Akkord?
        if any(
            rect.contains(event.pos())
            for rect, _, _, _ in self.chordRects
        ):

            self.viewport().setCursor(
                Qt.CursorShape.OpenHandCursor
            )

        else:

            self.viewport().setCursor(
                Qt.CursorShape.ArrowCursor
            )

        event.accept()

    def mouseReleaseEvent(self, event):

        if (
            self.dragChord is not None
            and event.button() == Qt.MouseButton.LeftButton
        ):

            if self.dragging:

                sourceSection, sourceLine, chordIndex = self.dragChord
                targetSection, targetLine = self.dragTargetLine or (
                    sourceSection, sourceLine
                )

                before = self.get_song()
                after = deepcopy(before)

                sourceChords = (
                    after.sections[sourceSection]
                    .lines[sourceLine]
                    .chords
                )
                if sourceChords is not None and chordIndex < len(sourceChords):
                    movedChord = sourceChords.pop(chordIndex)
                    movedChord.pos = self.dragCurrentPos - 2

                    targetLineModel = after.sections[targetSection].lines[targetLine]
                    if targetLineModel.chords is None:
                        targetLineModel.chords = []

                    targetLineModel.chords.append(movedChord)
                    targetLineModel.chords.sort(key=lambda item: item.pos)

                    self.undoStack.push(
                        SongChangeCommand(
                            self,
                            before,
                            after,
                            "Move chord"
                        )
                    )

            self.dragging = False
            self.dragChord = None
            self.dragTargetLine = None

            self.viewport().setCursor(
                Qt.CursorShape.ArrowCursor
            )

            self.viewport().update()

            event.accept()
            return

        event.accept()

    # ==================================================
    # Keyboard
    # ==================================================

    def keyPressEvent(self, event):

        modifiers = event.modifiers()

        # Ctrl + Z: Undo
        if (
            modifiers & Qt.KeyboardModifier.ControlModifier
            and event.key() == Qt.Key.Key_Z
        ):

            self.undoStack.undo()

            event.accept()
            return

        # Ctrl + Y: Redo
        if (
            modifiers & Qt.KeyboardModifier.ControlModifier
            and event.key() == Qt.Key.Key_Y
        ):

            self.undoStack.redo()

            event.accept()
            return

        # Escape: Deselect chord
        if event.key() == Qt.Key.Key_Escape:

            self.selectedChord = None
            self.dragChord = None
            self.dragging = False
            self.dragTargetLine = None

            self.viewport().setCursor(
                Qt.CursorShape.ArrowCursor
            )

            self.viewport().update()

            event.accept()
            return

        # Delete / Entf: Delete chord
        if event.key() in (
            Qt.Key.Key_Delete,
            Qt.Key.Key_Backspace
        ):

            self.deleteSelectedChord()

            event.accept()
            return

        super().keyPressEvent(event)

    # ==================================================
    # Song updates / Undo / Redo
    # ==================================================

    def _applySong(self, song):
        """
        Applies a complete song state.

        Called by SongChangeCommand.undo() and redo().
        """

        self.setDocumentModel(
            deepcopy(song),
            clearUndoStack=False
        )

        # Notify parent widget
        self.chordMoved.emit()

    # ==================================================
    # Chord deletion
    # ==================================================

    def deleteSelectedChord(self):

        if self.song is None or self.selectedChord is None:
            return

        sectionIndex, lineIndex, chordIndex = self.selectedChord

        # Previous state
        before = self.get_song()

        # New state
        after = deepcopy(before)

        line = after.sections[sectionIndex].lines[lineIndex]

        if (
            line.chords is None
            or chordIndex >= len(line.chords)
        ):
            return

        line.chords.pop(chordIndex)

        # Push command (automatically executes redo)
        self.undoStack.push(
            SongChangeCommand(
                self,
                before,
                after,
                "Delete chord"
            )
        )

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

        # Previous state
        before = self.get_song()

        # New state
        after = deepcopy(before)

        for s in after.sections:
            for l in s.lines:

                if l.chords is not None:

                    l.chords = transpose_chords(
                        l.chords,
                        shift
                    )
        if after.key is not None:
            after.key = transpose([after.key], shift)[0]

        # Push command
        self.undoStack.push(
            SongChangeCommand(
                self,
                before,
                after,
                "Transpose song"
            )
        )

    def get_song(self):

        if self.song is None:
            return None

        res_song = deepcopy(self.song)

        for s in res_song.sections:

            for l in s.lines:

                if l.chords is not None:

                    for chord in l.chords:
                        chord.pos -= 2

        return res_song