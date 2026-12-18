"""Write per-file story text (work/tr_<lang>/<file>.txt, `id|page || page`) from a translation table TSV.

usage: python3 tools/tsv2tr.py docs/translation-table-fr.tsv work/tr_fr [text-column]

The text column defaults to the 7th column (english / french / ...). Choice options may be separated by
"||" (English table) or " / " (as in the Japanese column); both become "||". For French, the space before
? ! : ; » and after « becomes a no-break space (U+00A0), so line wrapping never leaves the punctuation alone at
the start of a line. tools/entext.py draws U+00A0 with the normal space glyph.
"""
import csv
import os
import re
import sys

NBSP = '\u00a0'


def options(text):
    parts = [p.strip() for p in (text.split('||') if '||' in text else re.split(r'\s+/(?=\s|$)', text))]
    while parts and not parts[-1]:
        parts.pop()
    return parts


def french_spacing(text):
    text = re.sub(r'[ \u202f]+([?!:;»])', NBSP + r'\1', text)
    text = re.sub(r'«[ \u202f]+', '«' + NBSP, text)
    return text


def main(tsv, outdir, col=None):
    rows = list(csv.DictReader(open(tsv, encoding='utf8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    col = col or list(rows[0].keys())[6]
    fr = col == 'french'
    files = {}
    for r in rows:
        t = r[col].strip()
        if r['kind'] == 'choice':
            t = ' || '.join(options(t))
        if fr:
            t = french_spacing(t)
        files.setdefault(r['file'], []).append('%s|%s' % (r['id'], t))
    os.makedirs(outdir, exist_ok=True)
    for name, lines in sorted(files.items()):
        with open(os.path.join(outdir, name + '.txt'), 'w', encoding='utf8') as f:
            f.write('\n'.join(lines) + '\n')
    print('wrote', sum(map(len, files.values())), 'lines in', len(files), 'files to', outdir)


if __name__ == '__main__':
    main(*sys.argv[1:4])
