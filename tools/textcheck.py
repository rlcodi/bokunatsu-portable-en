"""Check a story translation offline, without game files: glyphs, wrapping, page splits, choice widths.

usage: python3 tools/textcheck.py [lang]          (en reads work/tr/, fr reads work/tr_fr/, ...)

Runs the same layout code as the build (tools/entext.py) on every line of docs/translation-table[-lang].tsv.
The font codes come from work/glyphs.txt, assigned the way tools/fontpack.py packs them (the code also carries
the glyph advance), so a missing glyph or an overflowing page shows up here as it would in build_patch.py.
Speaker ids, page counts and page timings come from the table; the real build reads them from script_v3.json.
"""
import csv
import json
import os
import re
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import entext  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..')
SMALL = {114: 'ぁ', 116: 'ぃ', 118: 'ぅ', 120: 'ぇ', 122: 'ぉ', 148: 'っ', 180: 'ゃ', 182: 'ゅ', 184: 'ょ',
         191: 'ゎ', 195: 'ァ', 197: 'ィ', 199: 'ゥ', 201: 'ェ', 203: 'ォ', 229: 'ッ', 261: 'ャ', 263: 'ュ',
         265: 'ョ', 272: 'ヮ', 277: 'ヵ', 278: 'ヶ'}    # same as bnnlib.SMALL (bnnlib is not imported: needs no zlib data)


def font_maps():
    """plain and outline code maps, laid out like fontpack.pack (rows 18..31 of page 1, row = advance + 15)."""
    used = {r: 0 for r in range(18, 32)}
    plain = {}

    def prio(line):
        c = chr(int(line.split()[0]))
        return 0 if c.islower() and c.isascii() else 1 if c in ' .,!?\'"-' else 2 if c.isupper() and c.isascii() else 3 if c.isdigit() else 4
    for line in sorted(open(os.path.join(ROOT, 'work', 'glyphs.txt'), encoding='utf8'), key=prio):
        cp, adv, _ = line.split()
        a = 4 if int(cp) == 32 else max(3, min(16, round(float(adv))))
        row = a + 15
        while row < 32 and used[row] >= 32:
            row += 1
        if row >= 32:
            raise SystemExit('font full: no room for U+%04X' % int(cp))
        plain[chr(int(cp))] = 1024 + row * 32 + used[row]
        used[row] += 1
    for a in (3, 4, 5, 16):
        row = a + 15
        plain[chr(0xE000 + a)] = 1024 + row * 32 + used[row]
        used[row] += 1
    return plain, {ch: c + 1024 for ch, c in plain.items()}


def main(lang='en'):
    plain, outline = font_maps()
    adv = {ch: ((c >> 5) & 31) - 15 for ch, c in plain.items()}
    table = open(os.path.join(ROOT, 'work', 'bnn-table.txt'), encoding='utf8').read()
    rev = {}
    for i, c in enumerate(table):
        if c != '　' and c not in rev:
            rev[c] = i
    for i, c in SMALL.items():
        rev[c] = i
    rev[' '] = rev['　'] = 0

    tsv = os.path.join(ROOT, 'docs', 'translation-table.tsv' if lang == 'en' else 'translation-table-%s.tsv' % lang)
    rows = list(csv.DictReader(open(tsv, encoding='utf8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    sheet = []
    for r in rows:
        if r['kind'] == 'choice':     # options are " / "-separated in the Japanese column
            opts = [o.strip() for o in re.split(r'\s+/(?=\s|$)', r['japanese']) if o.strip()]
            jp, params = ['\n'.join(opts) + '\n'], []
        else:
            jp = r['japanese'].split(' || ')
            params = [90] * (len(jp) - 1)
        sheet.append(dict(id=int(r['id']), kind=r['kind'], spk=r['speaker_jp'], params=params, jp=jp,
                          raw=struct.pack('<I', int(r['id'])).hex()))

    with tempfile.TemporaryDirectory() as S:
        json.dump(sheet, open(S + '/script_v3.json', 'w', encoding='utf8'), ensure_ascii=False)
        d = entext.TR_DIR.get(lang, 'tr_' + lang)
        os.symlink(os.path.abspath(os.path.join(ROOT, 'work', d)), S + '/' + d)
        repl, problems = entext.load(S, outline, rev, lang=lang)

    nbsp = entext.NBSP
    width = lambda t: sum(adv.get(' ' if ch == nbsp else ch, 16) for ch in t)
    widest = []
    for f in sorted(os.listdir(os.path.join(ROOT, 'work', d))):
        for ln in open(os.path.join(ROOT, 'work', d, f), encoding='utf8'):
            i, t = ln.rstrip('\n').split('|', 1)
            if rows[int(i)]['kind'] == 'choice':
                widest += [(width(o.strip()), int(i), o.strip()) for o in t.split('||')]
    widest.sort(reverse=True)

    hard = [p for p in problems if 'no glyph' in p or 'choice has' in p or 'too wide' in p]
    soft = [p for p in problems if p not in hard]
    print('language %s: %d lines laid out, %d problems (%d page splits)' % (lang, len(repl), len(hard), len(soft)))
    for p in hard[:60]:
        print('  !', p)
    print('widest choice options (px, id, text):')
    for w, i, o in widest[:8]:
        print('  %4d  %4d  %s' % (w, i, o))
    return 1 if hard else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:2]))
