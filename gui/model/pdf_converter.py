from pathlib import Path
from chordpro import parse, render, PdfRenderer

input_file = Path(r"C:\Users\Simon\PycharmProjects\ChordConverter\archive\chordpro_docs\All I Want.chord")
output_file = Path(r"C:\Users\Simon\PycharmProjects\ChordConverter\archive\All I Want.pdf")

content = input_file.read_text(encoding="utf-8")

song = parse(content)
for b in song.body:
    print(b) # 371 in pdf.py => comment_font = bold_name
renderer = PdfRenderer._make(None, None)
renderer._setup_unicode_font()
buf, doc = renderer._make_doc()
styles, chord_color = renderer._make_styles()
styles["comment"] = styles["section_label"]
styles["comment"].spaceAfter = 2
styles["comment"].spaceBefore = 4
story = renderer._build_song_story(song, None, styles, chord_color, doc)
story = renderer._maybe_two_column(story, doc)
footer_cb = renderer._make_footer_cb(song.meta.copyright)
doc.build(story, onFirstPage=footer_cb, onLaterPages=footer_cb)
pdf_bytes = buf.getvalue()
# print(renderer.COMMENT_FONT)
# renderer.COMMENT_FONT = renderer.CHORD_FONT
# print(renderer.COMMENT_FONT)
# pdf_bytes = render(song, format="pdf")
# pdf_bytes = renderer.render(song)

output_file.write_bytes(pdf_bytes)

print(f"PDF created: {output_file}")