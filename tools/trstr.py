"""Per-language lookup for UI strings hardcoded in the build tools.

EN is the identity. Other languages read S/trui_<lang>/strings.txt:
one `english|translated` pair per line, '\\n' escapes for line breaks,
'#' comment lines. Each build entry point calls load(S, lang) once;
tr() then translates (identity when untranslated or EN)."""
import os

_cache = None
_lang = 'en'


def load(S, lang='en'):
    global _cache, _lang
    _lang = lang
    _cache = {}
    if lang == 'en':
        return
    p = os.path.join(S, 'trui_' + lang, 'strings.txt')
    if not os.path.exists(p):
        return
    for ln in open(p, encoding='utf8'):
        ln = ln.rstrip('\n')
        if not ln or ln.startswith('#'):
            continue
        k, v = ln.split('|', 1)
        _cache[k.replace('\\n', '\n')] = v.replace('\\n', '\n')


def tr(s):
    """Translate a hardcoded string; identity for EN or when untranslated."""
    if _lang == 'en' or not _cache:
        return s
    return _cache.get(s, s)
