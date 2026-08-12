#!/usr/bin/env python3
"""
Build two minimal PDFs that each reproduce exactly one veraPDF Type 3 font bug.

  repro-issueA-tj-reversal.pdf
      Type 3 font with /FontMatrix [1 0 0 1 0 0] (identity) and a *valid*
      /FontBBox.  The content stream uses a TJ array with positive kerning
      between three glyphs.  Only bug A (TJ kerning scaled by FontMatrix) can
      fire here.

  repro-issueB-zero-fontbbox.pdf
      Type 3 font with the conventional /FontMatrix [0.001 ...] and an
      all-zero /FontBBox, and no /Ascent or /Descent in the descriptor.  The
      content stream is a plain Tj with no kerning at all.  Only bug B
      (all-zero FontBBox treated as zero height) can fire here.

Everything is emitted as raw PDF bytes with a classic cross-reference table so
the files stay a couple of kilobytes and remain readable in a text editor --
that matters for a bug report, where the reader wants to see the font
dictionary without opening a tool.
"""

import os
import sys

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def build_pdf(objects, root_num):
    """Assemble numbered objects into a PDF with a plain xref table.

    `objects` maps object number -> body bytes (without the "N 0 obj" wrapper).
    """
    header = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    out = bytearray(header)
    offsets = {}

    for num in sorted(objects):
        offsets[num] = len(out)
        out += b"%d 0 obj\n" % num
        out += objects[num]
        out += b"\nendobj\n"

    xref_pos = len(out)
    max_num = max(objects)
    out += b"xref\n0 %d\n" % (max_num + 1)
    out += b"0000000000 65535 f \n"
    for num in range(1, max_num + 1):
        if num in offsets:
            out += b"%010d 00000 n \n" % offsets[num]
        else:
            out += b"0000000000 65535 f \n"

    out += b"trailer\n<< /Size %d /Root %d 0 R >>\n" % (max_num + 1, root_num)
    out += b"startxref\n%d\n%%%%EOF\n" % xref_pos
    return bytes(out)


def stream_obj(dict_body, data):
    """A stream object; /Length is filled in from the actual payload."""
    return b"<< " + dict_body + b" /Length %d >>\nstream\n" % len(data) + data + b"\nendstream"


def to_unicode_cmap(mapping):
    """A minimal ToUnicode CMap. `mapping` is [(code, 'A'), ...]."""
    lines = [
        b"/CIDInit /ProcSet findresource begin",
        b"12 dict begin",
        b"begincmap",
        b"/CMapName /Custom def",
        b"/CMapType 2 def",
        b"/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
        b"1 begincodespacerange",
        b"<00> <ff>",
        b"endcodespacerange",
        b"%d beginbfchar" % len(mapping),
    ]
    for code, char in mapping:
        lines.append(b"<%02x> <%04x>" % (code, ord(char)))
    lines += [
        b"endbfchar",
        b"endcmap",
        b"CMapName currentdict /CMap defineresource pop",
        b"end",
        b"end",
    ]
    return b"\n".join(lines)


# --------------------------------------------------------------------------
# Issue A: identity FontMatrix + TJ kerning, valid FontBBox
# --------------------------------------------------------------------------
def make_issue_a():
    # With an identity FontMatrix, glyph space == text space, so widths, the
    # font bounding box and the glyph procedures are all in the 0..1 range.
    #
    #   glyph advance : 0.5 * 20 (Tf) = 10 units
    #   TJ adjustment : 5
    #     correct  -> -5 * (1/1000) * 20 =  -0.1  -> net +9.9, moves right
    #     current  -> -5 * 1.0      * 20 = -100.0 -> net -90,  moves LEFT
    #
    # Three glyphs at Td x=300 therefore land at 300/309.9/319.8 when correct
    # ("ABC") and at 300/210/120 when the bug fires ("CBA") -- both fully on
    # the page, so the reversal is visible rather than clipped away.
    glyphs = [(1, "A", 0.30), (2, "B", 0.36), (3, "C", 0.42)]

    objects = {}
    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[2] = b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"
    objects[3] = (
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
    )

    content = b"BT\n/F1 20 Tf\n300 700 Td\n[ (\\001) 5 (\\002) 5 (\\003) ] TJ\nET\n"
    objects[4] = stream_obj(b"", content)

    objects[5] = (
        b"<< /Type /Font /Subtype /Type3\n"
        b"   /FontMatrix [ 1 0 0 1 0 0 ]\n"
        b"   /FontBBox [ 0 -0.2 1 0.8 ]\n"
        b"   /FirstChar 1 /LastChar 3\n"
        b"   /Widths [ 0.5 0.5 0.5 ]\n"
        b"   /CharProcs 6 0 R\n"
        b"   /Encoding 7 0 R\n"
        b"   /ToUnicode 8 0 R\n"
        b"   /FontDescriptor 12 0 R\n"
        b">>"
    )
    objects[6] = b"<< /GlyphA 9 0 R /GlyphB 10 0 R /GlyphC 11 0 R >>"
    objects[7] = b"<< /Type /Encoding /Differences [ 1 /GlyphA /GlyphB /GlyphC ] >>"
    objects[8] = stream_obj(b"", to_unicode_cmap([(c, ch) for c, ch, _ in glyphs]))

    # One filled rectangle per glyph, in glyph space (== text space here).
    for obj_num, (_, _, height) in zip((9, 10, 11), glyphs):
        proc = b"0.5 0 0 -0.2 0.45 0.8 d1\n0 0 %.2f %.2f re f\n" % (0.45, height)
        objects[obj_num] = stream_obj(b"", proc)

    # Ascent/Descent are deliberately present so that bug B cannot fire here.
    objects[12] = (
        b"<< /Type /FontDescriptor /FontName /ReproType3A /Flags 32\n"
        b"   /FontBBox [ 0 -0.2 1 0.8 ] /ItalicAngle 0\n"
        b"   /Ascent 0.8 /Descent -0.2 /CapHeight 0.7 /StemV 80\n"
        b">>"
    )
    return build_pdf(objects, 1)


# --------------------------------------------------------------------------
# Issue B: all-zero FontBBox, no Ascent/Descent, no kerning
# --------------------------------------------------------------------------
def make_issue_b():
    # Conventional FontMatrix, so this font is completely ordinary except that
    # its FontBBox carries no size information.  No TJ kerning is used, so bug
    # A is out of the picture and any failure is attributable to the bounding
    # box alone.
    glyphs = [(1, "A"), (2, "B"), (3, "C")]

    objects = {}
    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[2] = b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"
    objects[3] = (
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
    )

    content = b"BT\n/F1 20 Tf\n100 700 Td\n(\\001\\002\\003) Tj\nET\n"
    objects[4] = stream_obj(b"", content)

    objects[5] = (
        b"<< /Type /Font /Subtype /Type3\n"
        b"   /FontMatrix [ 0.001 0 0 0.001 0 0 ]\n"
        b"   /FontBBox [ 0 0 0 0 ]\n"
        b"   /FirstChar 1 /LastChar 3\n"
        b"   /Widths [ 500 500 500 ]\n"
        b"   /CharProcs 6 0 R\n"
        b"   /Encoding 7 0 R\n"
        b"   /ToUnicode 8 0 R\n"
        b"   /FontDescriptor 12 0 R\n"
        b">>"
    )
    objects[6] = b"<< /GlyphA 9 0 R /GlyphB 10 0 R /GlyphC 11 0 R >>"
    objects[7] = b"<< /Type /Encoding /Differences [ 1 /GlyphA /GlyphB /GlyphC ] >>"
    objects[8] = stream_obj(b"", to_unicode_cmap(glyphs))

    for obj_num, height in zip((9, 10, 11), (300, 360, 420)):
        proc = b"500 0 0 -200 450 800 d1\n0 0 450 %d re f\n" % height
        objects[obj_num] = stream_obj(b"", proc)

    # No /Ascent and no /Descent: the descriptor forces the FontBBox fallback,
    # and the FontBBox is all zero in both places.
    objects[12] = (
        b"<< /Type /FontDescriptor /FontName /ReproType3B /Flags 32\n"
        b"   /FontBBox [ 0 0 0 0 ] /ItalicAngle 0 /StemV 80\n"
        b">>"
    )
    return build_pdf(objects, 1)


def main():
    targets = [
        ("repro-issueA-tj-reversal.pdf", make_issue_a()),
        ("repro-issueB-zero-fontbbox.pdf", make_issue_b()),
    ]
    for name, data in targets:
        path = os.path.join(OUT_DIR, name)
        with open(path, "wb") as fh:
            fh.write(data)
        print("%-34s %6d bytes" % (name, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
