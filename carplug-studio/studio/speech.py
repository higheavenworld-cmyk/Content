"""Written text -> how it is spoken (numbers, units, model names), word by word.

Every written word keeps its spoken form next to it, so the voice says "einhundertachtundsiebzigtausend"
while the caption shows "178.000".
"""
from __future__ import annotations

import re

from .config import load_settings

UNITS = {"km": "Kilometer", "km/h": "Kilometer pro Stunde", "€": "Euro", "eur": "Euro", "%": "Prozent",
         "ps": "PS", "kw": "Kilowatt", "kwh": "Kilowattstunden", "nm": "Newtonmeter", "kg": "Kilogramm",
         "l": "Liter", "ccm": "Kubikzentimeter", "$": "Dollar", "tkm": "tausend Kilometer"}
ABBREV = {"ca.": "circa", "z.b.": "zum Beispiel", "u.a.": "unter anderem", "bzw.": "beziehungsweise",
          "inkl.": "inklusive", "mio.": "Millionen", "mrd.": "Milliarden", "d.h.": "das heißt", "nr.": "Nummer",
          "usw.": "und so weiter", "ggf.": "gegebenenfalls", "evtl.": "eventuell", "bj.": "Baujahr",
          "ez": "Erstzulassung", "&": "und", "vs.": "gegen", "tsd.": "tausend"}
NUM = r"\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?"


MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember"]


def number_words(s: str, year_ok: bool = True) -> str:
    """German number words as people say them: 'hundertachtundsiebzigtausend', not 'einhundert…'."""
    w = _number_words(s, year_ok)
    return re.sub(r"(^|\s)ein(hundert|tausend)", r"\1\2", w)


def _number_words(s: str, year_ok: bool = True) -> str:
    from num2words import num2words
    s = s.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        return num2words(int(s.replace(".", "")), lang="de")
    if "," in s:
        a, b = s.split(",", 1)
        return f"{num2words(int(a), lang='de')} Komma {' '.join(num2words(int(c), lang='de') for c in b)}"
    n = int(s)
    if year_ok and 1900 <= n <= 2099 and len(s) == 4:
        return num2words(n, lang="de", to="year")
    return num2words(n, lang="de")


BUILTIN = {  # the voice model knows abbreviations like BMW, VW, TÜV, PS – only expand what it cannot know
    "ez": "Erstzulassung", "vb": "Verhandlungsbasis", "bj.": "Baujahr",
    "carplug.online": "CarPlug Punkt online",
    # one word with long vowels: tested 5/5 crisp and German (bare "GTI" often ends in an English "Ei")
    "gti": "Geh-Teh-Ih", "gtd": "Geh-Teh-Deh", "gte": "Geh-Teh-Eh", "tsi": "Teh-Es-Ih", "tdi": "Teh-Deh-Ih",
    "dsg": "Deh-Es-Geh",
    "abt": "Abt",   # the tuner ABT is a name, said as one word, never spelled out
}


def rules() -> list[tuple[str, str]]:
    out = list(BUILTIN.items())
    for line in str(load_settings().get("aussprache", "")).splitlines():
        if "=" in line:
            w, sp = (x.strip() for x in line.split("=", 1))
            if w and sp:
                out.append((w.lower(), sp))
    return out


def spoken_token(tok: str, nxt: str = "", rule_map: dict | None = None) -> str:
    """One written token (punctuation attached) -> spoken words ('' = silent)."""
    rule_map = rule_map or {}
    m = re.fullmatch(r"([\"„“'(\[]*)(.*?)([.,!?:;)\]\"“”']*)", tok)
    pre, core, post = m.groups()
    low = core.lower()
    if low in rule_map:
        return rule_map[low] + post
    if (low + ".") in ABBREV and post.startswith("."):
        return ABBREV[low + "."] + post[1:]
    if low in ABBREV:
        return ABBREV[low] + post
    if low in UNITS:
        return UNITS[low] + post
    if re.fullmatch(r"https?://\S+|www\.\S+|#\w+|@\w+", core):
        return ""
    # 6.500–8.500 / 6.500-8.500
    r = re.fullmatch(rf"({NUM})\s*[–-]\s*({NUM})(.*)", core)
    if r:
        return f"{number_words(r[1])} bis {number_words(r[2])} {spoken_token(r[3]) if r[3] else ''}".strip() + post
    # 10/2027 -> Oktober zweitausendsiebenundzwanzig
    r = re.fullmatch(r"(\d{1,2})/((?:19|20)\d\d)", core)
    if r and 1 <= int(r[1]) <= 12:
        return f"{MONTHS[int(r[1]) - 1]} {number_words(r[2])}" + post
    # 38/100 -> achtunddreißig von hundert
    r = re.fullmatch(rf"({NUM})/({NUM})", core)
    if r:
        return f"{number_words(r[1], False)} von {number_words(r[2], False)}" + post
    # 12.000€, 5,5l, 150PS, 20%
    r = re.fullmatch(rf"({NUM})([€$%]|km|ps|kw|kwh|nm|kg|l|tkm)", core, re.I)
    if r:
        return f"{number_words(r[1])} {UNITS[r[2].lower()]}" + post
    if re.fullmatch(NUM, core):
        year_ok = not re.match(r"(km|kilometer|euro|€|ps|kw|nm|kg|prozent|%)", nxt.lower())
        return number_words(core, year_ok) + post
    # model names: 316d -> drei sechzehn d (said like that, not "dreihundertsechzehn"), A4 -> A vier, X5 -> X fünf
    r = re.fullmatch(r"([1-9])(\d\d)([a-zA-Z]{1,3})", core)
    if r:
        tail = number_words(r[2], False) if r[2] != "00" else "hundert"
        if r[2].startswith("0") and r[2] != "00":
            tail = "null " + number_words(r[2][1], False)
        return f"{number_words(r[1], False)} {tail} {r[3].upper() if len(r[3]) > 1 else r[3]}" + post
    r = re.fullmatch(r"(\d+)([a-zA-Z]{1,3})", core)
    if r:
        return f"{number_words(r[1], False)} {r[2].upper() if len(r[2]) > 1 else r[2]}" + post
    r = re.fullmatch(r"([A-Za-z]{1,3})-?(\d{1,3})", core)
    if r:
        return f"{r[1].upper()} {number_words(r[2], False)}" + post
    if re.fullmatch(r"\d+\.\d+", core):  # 2.0 (engine)
        a, b = core.split(".")
        return f"{number_words(a, False)} Komma {number_words(b, False)}" + post
    core = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️*_#~|]", "", core)
    return (core + post) if core else ""


def tokens(sentence: str) -> list[tuple[str, str]]:
    """[(written token for captions, spoken form for the voice)] – silent tokens are dropped."""
    sentence = re.sub(rf"({NUM})\s+(€|%)", r"\1\2", sentence)          # "12.000 €" stays one caption word
    sentence = re.sub(r"\s*[–—]\s*(?!\d)", ", ", sentence)              # dash between words = short breath
    rule_map = dict(rules())
    toks = sentence.split()
    out = []
    i = 0
    while i < len(toks):
        # multi-word pronunciation rules (e.g. "Mercedes-AMG GT")
        hit = None
        for w, sp in rule_map.items():
            n = len(w.split())
            if n > 1 and " ".join(t.lower().strip(".,!?:;") for t in toks[i:i + n]) == w:
                hit = (" ".join(toks[i:i + n]), sp + re.sub(r"^.*?([.,!?:;]*)$", r"\1", toks[i + n - 1]), n)
                break
        if hit:
            out.append(hit[:2])
            i += hit[2]
            continue
        sp = spoken_token(toks[i], toks[i + 1] if i + 1 < len(toks) else "", rule_map)
        if sp:
            out.append((toks[i], sp))
        i += 1
    return out


def spoken_sentence(sentence: str) -> str:
    s = " ".join(sp for _, sp in tokens(sentence))
    s = re.sub(r"\s+([.,!?:;])", r"\1", s).strip()
    s = re.sub(r"(?<!\d):(?!\d)", ",", s)   # a colon makes the voice read out a list – flowing text
    return s if re.search(r"[.!?…]$", s) else s + "."


def split_sentences(text: str, max_chars: int = 240) -> list[str]:
    """Paragraphs -> sentences; very long sentences are cut at commas (the model gets unstable past ~300 chars)."""
    out = []
    for para in re.split(r"\n\s*\n|\n(?=[-•*]\s)", text.strip()):
        para = " ".join(para.split()).lstrip("-•* ")
        for sent in re.split(r"(?<=[.!?…])\s+(?=[^\s])", para):
            if not sent.strip():
                continue
            while len(sent) > max_chars:
                cut = max(sent.rfind(", ", 0, max_chars), sent.rfind(" ", 0, max_chars))
                cut = cut if cut > 40 else max_chars
                out.append(sent[:cut].rstrip(",") + ",")
                sent = sent[cut:].lstrip(", ")
            out.append(sent)
    return [s.strip() for s in out if re.search(r"\w", s)]
