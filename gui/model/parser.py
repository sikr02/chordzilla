import re
from pathlib import Path
from chordpro import PdfRenderer, parse

from gui.model.model import *

TITLE_MATCH = re.compile(r"(\{title: )(.*?)(})")
KEY_MATCH = re.compile(r"(\{key: )(.*?)(})")
BPM_MATCH = re.compile(r"(\{tempo: )(.*?)(})")
DURATION_MATCH = re.compile(r"(\{duration: )(.*?)(})")
SECTION_START_MATCH = re.compile(r"(\{)(.*?)(:)(.*?)(})")
CURLY_BRACKETS_PATTERN = re.compile(r"\{([^}]*)}")
SQUARE_BRACKETS_PATTERN = re.compile(r"\[([^]]*)]")


def from_chordpro(chordpro_text: str) -> Document:
    # Parse title
    title_match = TITLE_MATCH.search(chordpro_text)
    assert title_match is not None, "ChordPro has no title!"
    title = title_match.group(2)
    # print(f"Title: {title}")

    # Parse key
    key_match = KEY_MATCH.search(chordpro_text)
    key = key_match.group(2) if key_match else None
    # print(f"Key: {key}")

    # Parse bpm
    bpm_match = BPM_MATCH.search(chordpro_text)
    bpm = None
    if bpm_match is not None:
        try:
            bpm = float(bpm_match.group(2))
        except ValueError:
            bpm = None
    # print(f"BPM: {bpm}")

    # Parse duration
    duration_match = DURATION_MATCH.search(chordpro_text)
    duration = duration_match.group(2) if duration_match else None
    if duration:
        try:
            split_time = [int(i) for i in duration.split(":")]
            duration = timedelta(minutes=split_time[0], seconds=split_time[1]) if len(split_time) == 2 else None
        except ValueError:
            duration = None
    # print(f"Duration: {duration}")

    sections = []
    current_lines = []
    current_section: Optional[Section] = None
    # Iterate over lines
    for line in chordpro_text.splitlines():
        # Check if curly brackets match
        match_curly = CURLY_BRACKETS_PATTERN.search(line)
        if match_curly:
            # Check if it is start of a section
            start_match = SECTION_START_MATCH.search(line)
            if start_match:
                match start_match.group(2):
                    case "sov":
                        t = SectionMode.VERSE
                    case "soc":
                        t = SectionMode.CHORUS
                    case "c":
                        t = SectionMode.PARAGRAPH
                    case _:
                        # Metadata => skip lines
                        continue
                # Close last section, save current_lines, respectively
                if current_section is None:
                    if len(current_lines) > 0:
                        sections.append(Section(SectionMode.TEXT, lines=current_lines.copy()))
                else:
                    current_section.lines = current_lines.copy()
                current_lines.clear()

                # Start new section
                current_section = Section(t, header=start_match.group(4).strip())
                sections.append(current_section)
            else:
                # End match
                if current_section is not None:
                    current_section.lines = current_lines.copy()
                    current_lines.clear()
                current_section = None
        else:
            # Normal line
            if SQUARE_BRACKETS_PATTERN.search(line):
                match_square = SQUARE_BRACKETS_PATTERN.finditer(line)
                chord_info = [(m.group(1), m.start(1), len(m.group(0))) for m in match_square]
                new_chords = []
                offset = 0
                for name, pos, length in chord_info:
                    new_chords.append(Chord(name=name, pos=pos - offset - 1))
                    offset += length
                new_text = re.sub(SQUARE_BRACKETS_PATTERN, "", line)
                new_line = Line(text=new_text, chords=new_chords.copy())
            else:
                new_line = Line(text=line)
            current_lines.append(new_line)
    if len(current_lines) > 0:
        if current_section is not None:
            current_section.lines = current_lines.copy()
    return Document(
        title=title,
        key=key,
        bpm=bpm,
        duration=duration,
        sections=sections
    )


def _insert_chords(text: str, chords: list[Chord]) -> str:
    text_length = len(text)
    for c in chords[::-1]:
        if c.pos >= text_length:
            text += " " * (c.pos - text_length)
        text = text[:c.pos] + f"[{c.name}]" + text[c.pos:]
    return text


def _handle_lines(src_lines: list[Line], dst_lines: list[str]):
    for l in src_lines:
        match l.mode:
            case LineMode.TEXT:
                dst_lines.append(l.text)
            case LineMode.INSTRUMENTAL:
                dummy_text = " " * max([c.pos for c in l.chords])
                dst_lines.append(_insert_chords(dummy_text, l.chords))
            case LineMode.STANDARD:
                dst_lines.append(_insert_chords(l.text, l.chords))


def to_chordpro(doc: Document) -> str:
    # Parse title
    lines = ["{title: " + doc.title + "}"]
    # Parse key
    if doc.key:
        lines.append("{key: " + doc.key + "}")
    # Parse bpm
    if doc.bpm:
        lines.append("{tempo: " + str(doc.bpm) + "}")
    # Parse duration
    if doc.duration:
        m, s = divmod(doc.duration.total_seconds(), 60)
        lines.append("{duration: " + f"{m:02d}:{s:02d}" + "}")

    # Parse sections
    for s in doc.sections:
        match s.mode:
            case SectionMode.TEXT:
                _handle_lines(s.lines, lines)
            case SectionMode.PARAGRAPH:
                lines.append("{c: " + s.header + "}")
                _handle_lines(s.lines, lines)
            case SectionMode.VERSE:
                lines.append("{sov: " + s.header + "}")
                _handle_lines(s.lines, lines)
                lines.append("{eov}")
            case SectionMode.CHORUS:
                lines.append("{soc: " + s.header + "}")
                _handle_lines(s.lines, lines)
                lines.append("{eoc}")

    return "\n".join(lines)


def to_pdf(text: Document | str, filepath: Path) -> None:
    if isinstance(text, Document):
        text = to_chordpro(text)
    song = parse(text)
    renderer = PdfRenderer._make(None, None)
    renderer._setup_unicode_font()
    buf, doc = renderer._make_doc()
    styles, chord_color = renderer._make_styles()
    # Manually override comment rendering style: {c: <...>} section should render like a section label
    styles["comment"] = styles["section_label"]
    styles["comment"].spaceAfter = 2
    styles["comment"].spaceBefore = 4
    story = renderer._build_song_story(song, None, styles, chord_color, doc)
    story = renderer._maybe_two_column(story, doc)
    footer_cb = renderer._make_footer_cb(song.meta.copyright)
    doc.build(story, onFirstPage=footer_cb, onLaterPages=footer_cb)
    pdf_bytes = buf.getvalue()
    filepath.write_bytes(pdf_bytes)


def from_pdf(filepath: Path):
    pass
