import re

from gui.model.model import Chord

CHORD_PATTERN = re.compile(r'[A-Z]#|[A-Z]b|[A-Z]')

UP = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
DOWN = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]


def transpose(chords: list[str], shift: int) -> list[str]:
    transposed_chords = []
    ref = UP if shift > 0 else DOWN
    other = DOWN if shift > 0 else UP
    for chord in chords:
        res = ""
        offset = 0
        for c in CHORD_PATTERN.finditer(chord):
            try:
                index = ref.index(c.group())
            except ValueError:
                index = other.index(c.group())
            res += chord[offset:c.start()] + ref[(index + shift) % len(ref)]
            offset = c.end()
        res += chord[offset:]
        # print(f"{chord} -> {res}")
        transposed_chords.append(res)
    return transposed_chords


def transpose_chords(chords: list[Chord], shift: int) -> list[Chord]:
    return [Chord(transpose([c.name], shift)[0], c.pos) for c in chords]


if __name__ == '__main__':
    cs = ["Em", "(Cdim)", "G", "D/F#", "Dbmaj7", "E/Asus2"]
    cs_t = transpose(cs, 1)
    cs_t = transpose(cs_t, -1)
    cs_t = transpose(cs_t, -1)
    cs_t = transpose(cs_t, 1)
    print(cs_t)