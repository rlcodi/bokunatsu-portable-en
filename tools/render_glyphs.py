"""Portable stand-in for render_glyphs.swift (no macOS needed): prints `codepoint advance hex32x16` lines for glyphs.txt.

usage: python3 tools/render_glyphs.py <chars> [ttf] >> work/glyphs.txt
       python3 tools/render_glyphs.py --missing work/glyphs.txt <chars> [ttf]   (only chars not in glyphs.txt yet)

Needs Pillow with FreeType. Settings were fitted against the 121 CoreText glyphs already in work/glyphs.txt
(M PLUS Rounded 1c Medium 13 px, pen at x=1, baseline 11.875 px from the top, gamma 0.45 for CoreText's heavier
antialiasing): advances match to within 0.1 px and coverage to about 2/255 per pixel on average. For a pixel-exact
match, re-render the same characters with render_glyphs.swift on macOS.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SIZE, SS, BASE, GAMMA = 13, 8, 11.875, 0.45
TTF = os.path.join(os.path.dirname(__file__), '..', 'work', 'fontdl', 'MPLUSRounded1c-Medium.ttf')


def render(ch, font):
    im = Image.new('L', (32 * SS, 16 * SS), 0)
    ImageDraw.Draw(im).text((1 * SS, round(BASE * SS)), ch, font=font, fill=255, anchor='ls')
    im = im.resize((32, 16), Image.BOX)
    return bytes(round(255 * (v / 255) ** GAMMA) for v in im.tobytes())


def main(argv):
    have = set()
    if argv and argv[0] == '--missing':
        have = {chr(int(l.split()[0])) for l in open(argv[1], encoding='utf8') if l.strip()}
        argv = argv[2:]
    chars, ttf = argv[0], argv[1] if len(argv) > 1 else TTF
    font = ImageFont.truetype(ttf, SIZE * SS)
    for ch in dict.fromkeys(chars):
        if ch in have:
            continue
        adv = font.getlength(ch) / SS
        print(ord(ch), '%.2f' % adv, render(ch, font).hex())


if __name__ == '__main__':
    main(sys.argv[1:])
