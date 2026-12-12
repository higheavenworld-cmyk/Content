"""Scripts in your style – thousands of variations from the recognised facts, or your own typed script.

Every sentence knows what should be visible while it is spoken:
  kind  = which kind of moment (inserat / eingabe / ergebnis / auto / any)
  focus = which fact to zoom to (price, score, …) – found on screen by the fact detection
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
import re
from dataclasses import dataclass, field

import requests

from .config import HISTORY_FILE, load_settings
from .facts import Facts

WORDS_PER_SECOND = 2.45   # only for the local-AI prompt
CHARS_PER_SECOND = 19.5   # measured: your cloned voice speaks ~19.5 spoken characters per second
PAUSE = 0.05


@dataclass
class Line:
    text: str
    kind: str = "any"                 # inserat | eingabe | ergebnis | auto | any
    focus: list[str] = field(default_factory=list)   # fact names, in the order they are said
    role: str = ""


@dataclass
class Script:
    lines: list[Line]
    caption: str = ""
    seed: int = 0

    @property
    def text(self) -> str:
        return " ".join(l.text for l in self.lines)

    def fingerprint(self) -> str:
        return hashlib.md5(re.sub(r"\W", "", self.text.lower()).encode()).hexdigest()[:12]

    def seconds(self, speed: float | None = None) -> float:
        """Expected length: numbers are counted as spoken ('178.000' = 'hundertachtundsiebzigtausend')."""
        from .speech import spoken_sentence
        speed = speed or float(load_settings().get("speed", 1.0))
        chars = sum(len(spoken_sentence(l.text)) for l in self.lines)
        return chars / CHARS_PER_SECOND / speed + PAUSE * len(self.lines)


# --- building blocks (your style: casual, "wir", "einmal", "das Ganze") -------------------------
# {auto} {jahr} {km} {preis} {preis_rund} {score} {urteil} {grund} {mw} {mw_gut} {plus}
HOOK = {
    "bad": [
        "Ein perfektes Beispiel, warum man beim Autokauf einfach aufpassen muss.",
        "Ein perfektes Beispiel, warum man einfach aufpassen muss, und zwar beim Autokauf.",
        "Genau deswegen muss man beim Gebrauchtwagenkauf so aufpassen.",
        "Dieses Inserat sieht erst mal gut aus, aber schaut mal, was dahintersteckt.",
        "Bevor ihr so ein Auto kauft, schaut euch bitte dieses Video an.",
        "Das hier ist der Grund, warum man kein Auto ungeprüft kaufen sollte.",
        "Auf den ersten Blick ein Schnäppchen, auf den zweiten eher nicht.",
        "Würdet ihr dieses Auto kaufen? Wartet mal ab, was die Analyse sagt.",
        "So schnell kann man beim Autokauf richtig Geld verbrennen.",
        "Lasst euch von so einem Inserat nicht blenden.",
        "Hier sieht man perfekt, warum man jedes Inserat prüfen sollte.",
        "Viele hätten hier sofort zugeschlagen, das wäre ein Fehler gewesen.",
    ],
    "mid": [
        "Lohnt sich dieses Auto wirklich? Wir schauen uns das Ganze einmal an.",
        "Ist das hier ein guter Deal oder nicht? Finden wir es heraus.",
        "Bevor man so ein Auto kauft, sollte man das hier machen.",
        "Würdet ihr dieses Auto kaufen? Schauen wir mal, was die Analyse sagt.",
        "Ein gutes Beispiel, warum man jedes Inserat einmal prüfen sollte.",
        "Auf den ersten Blick ganz okay, aber schauen wir mal genauer hin.",
        "Gebrauchtwagen gefunden, aber ist der Preis wirklich fair?",
        "So prüft ihr ein Inserat in wenigen Sekunden.",
    ],
    "good": [
        "Endlich mal ein Inserat, bei dem es sich lohnt, genauer hinzuschauen.",
        "Ist das hier ein echtes Schnäppchen? Wir prüfen das Ganze einmal.",
        "So findet ihr die guten Deals unter den ganzen Inseraten.",
        "Würdet ihr dieses Auto kaufen? Die Analyse ist eindeutig.",
        "Ein Beispiel, wie ein guter Gebrauchtwagen-Deal aussieht.",
        "Nicht jedes Inserat ist schlecht, dieses hier zum Beispiel.",
        "So erkennt ihr in Sekunden, ob ein Auto sein Geld wert ist.",
    ],
}
INTRO = [
    "Wir haben hier den {auto} aus dem Jahr {jahr}, {km} Kilometer gelaufen, für {preis_sag} Euro.",
    "Wir haben hier einen {auto} von {jahr} mit {km} Kilometern für {preis_sag} Euro.",
    "Hier haben wir einen {auto}, Baujahr {jahr}, {km} Kilometer auf der Uhr, für {preis_sag} Euro.",
    "Zu sehen ist ein {auto} aus {jahr}, {km} Kilometer gelaufen, und er soll {preis_sag} Euro kosten.",
    "Ein {auto}, Baujahr {jahr}, mit {km} Kilometern, angeboten für {preis_sag} Euro.",
    "Konkret geht es um einen {auto} aus dem Jahr {jahr} mit {km} Kilometern für {preis_sag} Euro.",
]
INTRO_SHORT = [  # fewer facts known
    "Wir haben hier einen {auto} für {preis_sag} Euro.",
    "Hier haben wir einen {auto}, angeboten für {preis_sag} Euro.",
    "Wir haben hier einen {auto} aus dem Jahr {jahr}.",
    "Wir haben hier einen {auto} mit {km} Kilometern.",
    "Wir haben hier einen {auto}.",
]
CHECK = [
    "Natürlich überprüfen wir das Ganze einmal.",
    "Das überprüfen wir natürlich einmal.",
    "Schauen wir uns das Ganze mal genauer an.",
    "Also prüfen wir das Ganze einmal.",
    "Bevor man da zuschlägt, prüfen wir das einmal.",
    "Ob das ein guter Deal ist, finden wir jetzt heraus.",
]
LINK = [
    "Wir kopieren einmal den Link und fügen das Ganze einmal hier ein.",
    "Dafür kopieren wir einfach den Link und fügen ihn hier ein.",
    "Einfach den Link vom Inserat kopieren und hier einfügen.",
    "Link kopieren, hier einfügen.",
    "Wir nehmen einfach den Link vom Inserat und packen ihn hier rein.",
]
ANALYSE = [
    "Dann auf analysieren und kurz warten.",
    "Dann auf analysieren klicken und kurz warten.",
    "Auf analysieren und ein paar Sekunden warten.",
    "Jetzt nur noch auf analysieren.",
    "Kurz auf analysieren drücken, und los geht's.",
]
SCORE = [
    "So, der bekommt hier nun eine {score} von 100 als Score.",
    "Und der bekommt hier eine {score} von 100.",
    "Ergebnis: {score} von 100 Punkten.",
    "Der Score liegt bei {score} von 100.",
    "So, und hier sehen wir: {score} von 100.",
    "Das Auto bekommt einen Score von {score} von 100.",
]
VERDICT = {
    "bad": ["Also nicht empfehlenswert.", "Also eher nicht empfehlenswert.", "Also lieber Finger weg.",
            "Das ist definitiv kein guter Deal.", "Also klar nicht zu empfehlen."],
    "mid": ["Also nur mit Vorsicht zu genießen.", "Also nur bedingt empfehlenswert.", "Also kein Top-Deal.",
            "Also schon okay, aber nicht perfekt."],
    "good": ["Also ein richtig guter Deal.", "Also absolut empfehlenswert.", "Also klare Empfehlung.",
             "Da kann man zuschlagen."],
}
VERDICT_FROM_SCREEN = ["Laut Analyse {urteil}.", "Also {urteil}.", "Das heißt: {urteil}."]
REASON = [
    "Unter anderem, weil {grund}.",
    "Unter anderem deshalb, weil {grund}.",
    "Ein Grund dafür: {grund_satz}.",
    "Vor allem, weil {grund}.",
    "Das liegt unter anderem daran, dass {grund_dass}.",
]
REASON_MORE = ["Dazu kommt, dass {grund_dass}.", "Außerdem: {grund_satz}.", "Und dann noch: {grund_satz}.",
               "Hinzu kommt, dass {grund_dass}."]
PLUS = ["Positiv ist immerhin, dass {plus_dass}.", "Pluspunkt: {plus_satz}.", "Gut ist, dass {plus_dass}."]
PRICE = [
    "Eine Preiseinschätzung haben wir hier auch noch: realistisch sind eher {mw} Euro.",
    "Eine Preiseinschätzung haben wir hier auch noch. Realistisch sind eher {mw} Euro.",
    "Und der realistische Preis? Eher {mw} Euro.",
    "Realistisch wären hier eher {mw} Euro.",
    "Laut Preiseinschätzung sind eher {mw} Euro realistisch.",
    "Fair wären hier eher {mw} Euro.",
]
PRICE_GOOD = ["In gutem Zustand wäre er etwa {mw_gut} Euro wert.", "Der Marktwert in gutem Zustand: etwa {mw_gut} Euro."]
MORE = ["Und noch vieles, vieles mehr.", "Und das ist noch lange nicht alles.", "Und noch einiges mehr.",
        "Und so weiter, und so weiter."]
CTA = [
    "Speichert euch das Video auf jeden Fall ab, um in Zukunft teure Fehlkäufe zu vermeiden.",
    "Speichert euch das Video ab, damit ihr beim nächsten Autokauf daran denkt.",
    "Folgt für mehr, damit ihr nie wieder einen Fehlkauf macht.",
    "Speichert euch das ab und prüft jedes Auto, bevor ihr kauft.",
    "Teilt das mit jemandem, der gerade ein Auto sucht.",
    "Prüft jedes Inserat, bevor ihr Geld überweist. Speichert euch das Video ab.",
    "Schreibt mir in die Kommentare, welches Auto ich als Nächstes prüfen soll.",
]
CAPTION = [
    "{auto} für {preis} € – lohnt sich das? 🤔 Die Analyse sagt: {score}/100.",
    "Würdet ihr diesen {auto} kaufen? Score: {score}/100 👀",
    "So prüft ihr ein Inserat in Sekunden ✅ {auto} im Check.",
    "Vorsicht beim Autokauf! {auto} im Check – {score}/100.",
    "Gebrauchtwagen-Check: {auto} für {preis} € 🚗",
]


def tone(f: Facts) -> str:
    s = f.score_int()
    if s is None:
        return "mid"
    return "bad" if s < 45 else "mid" if s < 70 else "good"


def _dass(reason: str) -> str:
    """'im Inserat steht, dass …' / 'es keine Wartungsnachweise gibt' -> works after 'dass' and as main clause."""
    return re.sub(r"^im Inserat steht, dass ", "", reason)


MAIN_CLAUSE = {  # reason (as after "weil/dass") -> the same as a normal sentence
    "einige Reparaturen anfallen, die nicht genannt werden": "Es fallen einige Reparaturen an, die nicht genannt werden",
    "es keine Wartungsnachweise gibt": "Es gibt keine Wartungsnachweise",
    "die Steuerkette bei diesem Motor ein bekanntes Problem ist": "Die Steuerkette ist bei diesem Motor ein bekanntes Problem",
    "hohe Folgekosten sehr wahrscheinlich sind": "Hohe Folgekosten sind sehr wahrscheinlich",
    "das Auto einen Unfallschaden hat": "Das Auto hat einen Unfallschaden",
    "die Laufleistung nicht plausibel ist": "Die Laufleistung ist nicht plausibel",
    "der Preis klar über dem Marktwert liegt": "Der Preis liegt klar über dem Marktwert",
    "Rost ein Thema ist": "Rost ist ein Thema",
    "es Hinweise auf Motorprobleme gibt": "Es gibt Hinweise auf Motorprobleme",
    "es Hinweise auf Getriebeprobleme gibt": "Es gibt Hinweise auf Getriebeprobleme",
    "es ein privater Verkäufer ist": "Es ist ein privater Verkäufer",
    "es scheckheftgepflegt ist": "Er ist scheckheftgepflegt",
    "es unfallfrei ist": "Er ist unfallfrei",
    "noch lange TÜV drauf ist": "Es ist noch lange TÜV drauf",
    "der Preis unter dem Marktwert liegt": "Der Preis liegt unter dem Marktwert",
    "so ein gepflegtes Original gefragt ist und seinen Wert hält":
        "So ein gepflegtes Original ist gefragt und hält seinen Wert",
    "es keine versteckten Klauseln gibt, kein Export, keine Vermittlung, kein Verkauf als defekt":
        "Es gibt keine versteckten Klauseln, kein Export, keine Vermittlung, kein Verkauf als defekt",
    "der Preis im fairen Marktbereich liegt": "Der Preis liegt im fairen Marktbereich",
    "die Pleuellager schon neu gemacht sind, und das ist bei dem Motor genau die Schwachstelle":
        "Die Pleuellager sind schon neu gemacht, und das ist bei dem Motor genau die Schwachstelle",
    "Getriebeservice, Zündkerzen und Zündspulen schon gemacht sind":
        "Getriebeservice, Zündkerzen und Zündspulen sind schon gemacht",
    "solche Modelle eher im Wert steigen": "Solche Modelle steigen eher im Wert",
    "sogar neue Reifen drauf sind": "Es sind sogar neue Reifen drauf",
    "die Vorbesitzer für das Alter völlig normal sind": "Die Vorbesitzer sind für das Alter völlig normal",
}


def _satz(reason: str) -> str | None:
    """'es keine Wartungsnachweise gibt' -> 'Es gibt keine Wartungsnachweise' (only for known reasons)."""
    r = _dass(reason)
    m = re.fullmatch(r"die Ausstattung rund (.+) Euro Mehrwert bringt", r)
    if m:
        return f"Die Ausstattung bringt rund {m[1]} Euro Mehrwert"
    return MAIN_CLAUSE.get(r)


def _reason_line(rng: random.Random, templates: list[str], reason: str, key: str) -> str:
    """Pick a template that works for this reason (main-clause templates only if the form is known)."""
    sat = _satz(reason)
    ok = [t for t in templates if "_satz}" not in t or sat]
    return rng.choice(ok).format(**{"grund": reason, "grund_dass": _dass(reason), "grund_satz": sat or "",
                                    "plus_dass": _dass(reason), "plus_satz": sat or ""})


def _values(f: Facts) -> dict[str, str]:
    preis_rund = ""
    if f.preis:
        n = int(re.sub(r"\D", "", f.preis))
        r = round(n / 500) * 500 if n >= 5000 else round(n / 100) * 100
        preis_rund = f"{r:,}".replace(",", ".") if abs(r - n) <= max(60, n * 0.01) and r != n else ""
    return {"auto": f.auto, "jahr": f.baujahr, "km": f.km, "preis": f.preis, "preis_rund": preis_rund,
            "score": f.score, "urteil": f.urteil, "mw": f.marktwert, "mw_gut": f.marktwert_gut}


def _fill(tpl: str, v: dict) -> str | None:
    keys = re.findall(r"{(\w+)}", tpl)
    if any(not v.get(k) for k in keys):
        return None
    return tpl.format(**v)


def _pick(rng: random.Random, options: list[str], v: dict) -> str | None:
    filled = [x for x in (_fill(t, v) for t in options) if x]
    return rng.choice(filled) if filled else None


def generate(f: Facts, seed: int, target_seconds: float = 40, wishes: str = "", style: str | None = None) -> Script:
    """One variation. Same seed = same script. Style: newest example (default), classic, or mixed."""
    style = style or str(load_settings().get("script_style", "Neu"))
    if style.startswith("Gemischt"):
        style = "Neu" if random.Random(seed ^ 0x5EED).random() < 0.6 else "Klassisch"
    if not style.startswith("Klassisch"):
        return generate_new(f, seed, target_seconds, wishes)
    return generate_classic(f, seed, target_seconds, wishes)


def generate_classic(f: Facts, seed: int, target_seconds: float = 40, wishes: str = "") -> Script:
    rng = random.Random(seed)
    w = wishes.lower()
    v = _values(f)
    v["preis_sag"] = (f"knapp {v['preis_rund']}" if v["preis_rund"] and rng.random() < 0.35 else
                      (v["preis_rund"] if v["preis_rund"] and rng.random() < 0.3 else v["preis"]))
    t = tone(f)
    if re.search(r"warn|negativ|vorsicht", w):
        t = "bad"
    elif re.search(r"positiv|empfehl|lob", w):
        t = "good"
    lines: list[Line] = []

    def add(text, kind, focus=(), role=""):
        if text:
            lines.append(Line(text, kind, list(focus), role))

    custom_hook = re.search(r"hook\s*[:=]\s*[\"„]?([^\"“\n]+)", wishes, re.I)
    add(custom_hook[1].strip() if custom_hook else rng.choice(HOOK[t]), "inserat", ["auto"], "hook")
    intro = _pick(rng, INTRO, v) or _pick(rng, INTRO_SHORT, v)
    add(intro, "inserat", [k for k in ("auto", "baujahr", "km", "preis") if k in f.seen], "intro")
    optional_check = rng.random() < 0.75
    if optional_check:
        add(rng.choice(CHECK), "inserat", [], "check")
    if rng.random() < 0.85:
        add(rng.choice(LINK), "eingabe", ["link"], "link")
    add(rng.choice(ANALYSE), "eingabe", ["analysieren"], "analyse")
    add(_pick(rng, SCORE, v), "ergebnis", ["score"], "score")
    if f.urteil and rng.random() < 0.4:
        add(_pick(rng, VERDICT_FROM_SCREEN, v), "ergebnis", ["urteil"], "verdict")
    else:
        add(rng.choice(VERDICT[t]), "ergebnis", ["urteil"], "verdict")
    reasons = list(f.gruende_minus if t != "good" else f.gruende_plus) or list(f.gruende_minus or f.gruende_plus)
    if t == "good" and price_fair(f):   # the price line says this with the numbers – not twice
        reasons = [r for r in reasons if "fairen Marktbereich" not in r] or reasons
    rng.shuffle(reasons)
    extra_pool: list[tuple[str, str, list[str], str]] = []
    if reasons:
        r0 = reasons[0]
        add(_reason_line(rng, REASON, r0, "grund"), "ergebnis", ["grund:" + r0], "reason")
        for r in reasons[1:3]:
            extra_pool.append((_reason_line(rng, REASON_MORE, r, "grund"), "ergebnis", ["grund:" + r], "reason"))
    if t != "good" and f.gruende_plus and rng.random() < 0.4:
        p = rng.choice(f.gruende_plus)
        extra_pool.append((_reason_line(rng, PLUS, p, "plus"), "ergebnis", ["grund:" + p], "plus"))
    price = _pick(rng, PRICE, v)
    if price:
        add(price, "ergebnis", ["marktwert"], "price")
    if f.marktwert_gut:
        extra_pool.append((_fill(rng.choice(PRICE_GOOD), v), "ergebnis", ["marktwert_gut"], "price2"))
    if rng.random() < 0.7:
        add(rng.choice(MORE), "ergebnis", [], "more")
    if not re.search(r"ohne\s+(cta|aufruf|call)", w):
        q = "frage" in w
        cta = rng.choice([c for c in CTA if c.endswith("?") or "Kommentare" in c] if q else CTA)
        add(cta, "any", [], "cta")

    # fit the length: add extra sentences (before "more"/CTA) while there is time, drop optional ones if too long
    if re.search(r"\bkurz", w):
        target_seconds = min(target_seconds, 25)
    if re.search(r"\blang", w):
        target_seconds = max(target_seconds, 60)
    rng.shuffle(extra_pool)
    insert_at = next((i for i, l in enumerate(lines) if l.role in ("more", "cta")), len(lines))
    for e in extra_pool:
        if e[0] and Script(lines + [Line(e[0])]).seconds() <= target_seconds + 3:
            lines.insert(insert_at, Line(e[0], e[1], e[2], e[3]))
            insert_at += 1
    for role in ("more", "check", "link", "price2", "plus", "reason2", "verdict"):
        if Script(lines).seconds() > target_seconds + 4:
            lines = [l for l in lines if l.role != role]
    for name in re.findall(r"erw[äa]hne\s+([^,.\n]+)", wishes, re.I):  # "erwähne Finanzierung möglich"
        lines.insert(max(1, len(lines) - 1), Line(name.strip().rstrip(".") + ".", "any", [], "wish"))
    cap = _pick(rng, CAPTION, v) or "Gebrauchtwagen-Check 🚗"
    return Script(lines, cap, seed)


# --- newest style (Audi example): short, punchy, the AI "reads more out" -------------------------
# "Ein perfektes Beispiel, warum man einfach aufpassen muss, und zwar beim Autokauf. Audi A5, 9.900 Euro.
#  Die KI liest mehr raus: 42 von 100, weil es beschädigt inseriert, aber nur ein Smart-Repair-Parkschaden genannt.
#  Das passt nicht zusammen. Bilder und Rechnung verlangen. Nicht zulässige Umbauten können Betriebserlaubnis und
#  Versicherungsschutz gefährden. Unterm Strich 1.700 bis 3.100 Euro über dem realistischen Privatmarktpreis.
#  Und die KI hat schon was Besseres. Gleiches Baujahr, 105.000 Kilometer weniger.
#  Link kopieren, einfügen, analysieren. Speichert dieses Video ab."
N_HOOK = {
    "bad": [
        "Ein perfektes Beispiel, warum man beim Autokauf einfach aufpassen muss.",
        "Genau deswegen muss man beim Autokauf aufpassen.",
        "Dieses Inserat sieht erstmal gut aus, ist es aber leider nicht.",
        "Bevor ihr so ein Auto kauft, schaut euch das hier mal an.",
        "Das hier ist genau der Grund, warum man kein Auto ungeprüft kauft.",
        "Auf den ersten Blick ist das ein Schnäppchen, auf den zweiten leider nicht.",
        "So schnell verbrennt man beim Autokauf sein Geld.",
        "Viele hätten hier sofort zugeschlagen, und das wäre ein Fehler gewesen.",
        "Lasst euch von so einem Inserat bloß nicht blenden.",
    ],
    "mid": [
        "Ein perfektes Beispiel, warum man jedes Inserat prüfen sollte.",
        "Guter Deal oder Falle, das ist hier die Frage.",
        "Das sieht erstmal fair aus, aber schaut mal genauer hin.",
        "Bevor ihr so ein Auto kauft, schaut euch das hier mal an.",
        "Ein perfektes Beispiel, warum man beim Autokauf einfach genau hinschauen muss.",
    ],
    "good": [   # spoken like a person, not like an ad (no "Die KI sagt ja")
        "Endlich mal ein Inserat, das sich wirklich lohnt.",
        "So sieht ein richtig guter Gebrauchtwagen-Deal aus.",
        "Endlich mal ein Auto, bei dem alles passt.",
        "Nicht jedes Inserat ist schlecht, und das hier ist das beste Beispiel.",
        "Das hier könnte ein richtig guter Deal sein.",
        "So sieht ein richtig guter Deal aus.",
    ],
}
# flowing text, like the original recording: whole sentences joined with "und", "weil", "dass" –
# no colons, no fragments ("Passt also.", "Link rein, fertig.") – those make the voice read out a list
N_INTRO = ["Wir haben hier einen {auto} für {preis_sag} Euro.", "Wir haben hier einen {auto} aus {jahr}, für {preis_sag} Euro.",
           "Wir haben hier einen {auto}, {km} gelaufen, für {preis_sag} Euro.",
           "Hier haben wir einen {auto} aus {jahr}, für {preis_sag} Euro."]
N_INTRO_SHORT = ["Wir haben hier einen {auto}.", "Hier haben wir einen {auto}."]
# talk around the tool: "we check it", not "the AI says" (too much like an ad) – AI at most once per video
N_SCORE = [  # {grund} = after "weil"; spoken live, like in your original recording
    "Den überprüfen wir natürlich einmal. So, der bekommt hier nur eine {score} von 100. Unter anderem, weil {grund}.",
    "Das überprüfen wir natürlich einmal. So, der bekommt hier eine {score} von 100, also nicht empfehlenswert. "
    "Unter anderem, weil {grund}.",
    "Den checken wir mal. So, hier kommt nur eine {score} von 100 raus, und zwar unter anderem, weil {grund}.",
]
N_SCORE_NO_REASON = ["Den überprüfen wir natürlich einmal. So, der bekommt hier eine {score} von 100.",
                     "Den checken wir mal. So, hier kommt eine {score} von 100 raus."]
N_SCORE_GOOD = ["Den überprüfen wir natürlich einmal. So, der bekommt hier eine {score} von 100, also richtig gut. "
                "Unter anderem, weil {grund}.",
                "Den checken wir mal. So, hier kommt eine starke {score} von 100 raus. Unter anderem, weil {grund}.",
                "Das überprüfen wir natürlich einmal. So, der bekommt hier eine {score} von 100, also wirklich gut. "
                "Unter anderem, weil {grund}."]
N_CONTRADICTION = ["Das passt nicht zusammen.", "Das passt einfach nicht zusammen."]
# (no "Und: …" – the voice turns it into a question: "Und? Die Steuerkette …")
N_MORE_REASON = ["Dazu kommt noch, dass {grund_dass}.", "Und dann steht hier noch, dass {grund_dass}.",
                 "Hinzu kommt, dass {grund_dass}."]
# ("Was man im Inserat nicht sieht" is kept for the last reason – it must not come twice)
N_MORE_REASON_GOOD = ["Dazu kommt noch, dass {grund_dass}.", "Und hier steht auch noch, dass {grund_dass}.",
                      "Und das Gute ist, dass {grund_dass}."]
N_PRICE_FAIR = ["Preislich liegt er mit {mw} Euro auch im Marktwert.",
                "Eine Preiseinschätzung haben wir hier auch noch, und mit {mw} Euro liegt er im Marktwert.",
                "Und preislich passt das auch, der Marktwert liegt hier bei {mw} Euro."]
N_DIFF = {
    "über": ["Und unterm Strich sind das {diff} Euro über dem realistischen Privatmarktpreis.",
             "Und am Ende liegt er {diff} Euro über dem realistischen Privatmarktpreis.",
             "Unterm Strich ist er also {diff} Euro zu teuer.",
             "Das heißt, er liegt {diff} Euro über dem, was realistisch ist."],
    "unter": ["Und unterm Strich liegt er {diff} Euro unter dem realistischen Privatmarktpreis.",
              "Und am Ende liegt er {diff} Euro unter dem, was realistisch ist."],
}
N_MW = ["Eine Preiseinschätzung haben wir hier auch noch, realistisch sind eher {mw} Euro.",
        "Realistisch wären hier eher {mw} Euro."]
N_ALT = ["Und dann gibt's hier sogar noch was Besseres, {alt}.", "Und hier hab ich direkt was Besseres gefunden, {alt}.",
         "Und es gibt hier schon eine bessere Alternative, {alt}."]
# one alternative that is exactly the same model (e.g. the same GTI Performance, one year younger)
N_ALT_ONE_SAME = [
    "Und dann gibt's hier sogar noch genau den gleichen {modell}, {alt}.",
    "Und hier hab ich direkt noch einen gleichen {modell} gefunden, {alt}.",
]
# when the analysis found several alternatives that are the SAME car (same model) – that convinces most
N_ALT_SAME = [
    "Und dann gibt's hier sogar noch {n} identische, mit über {km} Kilometern weniger{cheap}.",
    "Und hier hab ich direkt {n} identische gefunden, genau das gleiche Auto, nur mit über {km} Kilometern "
    "weniger{cheap}.",
    "Und es gibt hier sogar {n} identische, gleicher {modell}, und alle mit über {km} Kilometern weniger{cheap}.",
]
N_ALT_SAME_NO_KM = [
    "Und dann gibt's hier sogar noch {n} identische, nur in besserem Zustand{cheap}.",
    "Und hier hab ich direkt {n} identische gefunden, genau das gleiche Auto, nur besser{cheap}.",
]
NUM_WORDS = {2: "zwei", 3: "drei", 4: "vier", 5: "fünf"}

N_HOWTO = [  # low-key: no website name – you can see it in the clip anyway
    "Einfach den Link vom Inserat kopieren und hier einfügen.",
    "Dafür kopiert ihr einfach den Link vom Inserat und fügt ihn hier ein.",
    "Einfach den Link kopieren, hier einfügen und kurz warten."]
N_CTA = ["Speichert euch das Video auf jeden Fall ab, das spart euch echt Geld.",
         "Speichert euch das Video auf jeden Fall ab, um teure Fehlkäufe zu vermeiden.",
         "Speichert euch das Video am besten ab."]


def _join_alt(items: list[str]) -> str:
    """['Gleiches Baujahr', '105.000 Kilometer weniger'] -> 'Gleiches Baujahr, 105.000 Kilometer weniger'"""
    out = []
    for i, x in enumerate(items):
        out.append(x if i == 0 else x[:1].lower() + x[1:] if x.split()[0] in ("Gleiches", "Gleiche", "Neueres", "Unfallfrei",
                                                                                 "Scheckheftgepflegt") else x)
    return ", ".join(out)


def _alt_sentence(items: list[str]) -> str:
    """['Gleiche Leistung', 'ein Jahr jünger', '35.000 Kilometer weniger', 'nur 10 Euro Aufpreis']
    -> 'Gleiche Leistung, ein Jahr jünger, 35.000 Kilometer weniger, und das für nur 10 Euro mehr'"""
    extra = [x for x in items if "Aufpreis" in x]
    main = [x for x in items if "Aufpreis" not in x]
    text = _join_alt(main)
    for x in extra:
        n = re.search(r"\d[\d.]*", x)
        text += f", und das für nur {n[0]} Euro mehr" if n else ""
    return text[:1].upper() + text[1:]


def _mid_sentence(text: str) -> str:
    """the alternative now follows a comma (flowing text), so 'Gleiche Leistung' -> 'gleiche Leistung'"""
    first = text.split(" ", 1)[0]
    return text[:1].lower() + text[1:] if first.lower() in ("gleiche", "gleicher", "ein", "eine", "einer", "nur",
                                                            "mit", "sogar", "genau", "fast", "über") else text


def _pos(f: Facts, name: str) -> tuple | None:
    """Where a fact is on screen: (recording file name, seconds) – for putting sentences in screen order."""
    seen = f.seen.get(name)
    return (Path(seen.clip).name.lower(), seen.t) if seen else None


def price_fair(f: Facts) -> bool:
    """Asking price inside the market value range shown by the analysis."""
    mw = f.marktwert_gut or f.marktwert
    if not (mw and f.preis and "–" in mw):
        return False
    n = lambda x: int(re.sub(r"\D", "", x))  # noqa: E731
    lo, hi = (n(x) for x in mw.split("–"))
    return lo <= n(f.preis) <= hi


def _say_number(v: str) -> str:
    return v.replace("–", " bis ")


def generate_new(f: Facts, seed: int, target_seconds: float = 35, wishes: str = "") -> Script:
    rng = random.Random(seed)
    w = wishes.lower()
    v = _values(f)
    v["preis_sag"] = v["preis"]
    t = tone(f)
    if re.search(r"warn|negativ|vorsicht", w):
        t = "bad"
    elif re.search(r"positiv|empfehl|lob", w):
        t = "good"
    lines: list[Line] = []

    def add(text, kind, focus=(), role=""):
        if text:
            lines.append(Line(text, kind, list(focus), role))

    custom_hook = re.search(r"hook\s*[:=]\s*[\"„]?([^\"“\n]+)", wishes, re.I)
    add(custom_hook[1].strip() if custom_hook else rng.choice(N_HOOK[t]), "inserat", ["auto"], "hook")
    add(_pick(rng, N_INTRO, v) or _pick(rng, N_INTRO_SHORT, v), "inserat",
        [k for k in ("auto", "baujahr", "km", "preis") if k in f.seen], "intro")

    reasons = list(f.gruende_minus if t != "good" else f.gruende_plus) or list(f.gruende_minus or f.gruende_plus)
    if t == "good" and price_fair(f):   # the price line says this with the numbers – not twice
        reasons = [r for r in reasons if "fairen Marktbereich" not in r] or reasons
    # the strongest reason first (detection already ranks them), the rest shuffled for variety
    rest = reasons[1:]
    rng.shuffle(rest)
    reasons = reasons[:1] + rest
    if rng.random() < 0.25 and len(reasons) > 1:
        reasons[0], reasons[1] = reasons[1], reasons[0]
    if t == "good" and len(reasons) > 1 and all(_pos(f, "grund:" + r) for r in reasons[:3]):
        # like one recording running forward: start with the finding that comes first on screen, keep the
        # strongest (often further down in the report) as the climax
        top = reasons[:3]
        first = min(top, key=lambda r: _pos(f, "grund:" + r))
        reasons = [first] + [r for r in reasons if r != first]
    said: list[str] = []
    if f.score and reasons:
        r0 = reasons[0]
        tpl = rng.choice(N_SCORE_GOOD if t == "good" else N_SCORE)
        add(tpl.format(score=f.score, grund=r0), "ergebnis", ["score", "grund:" + r0], "score")
        said.append(r0)
        if ", aber " in r0 and rng.random() < 0.85:
            add(rng.choice(N_CONTRADICTION), "ergebnis", ["grund:" + r0], "contradiction")
    elif f.score:
        add(rng.choice(N_SCORE_NO_REASON).format(score=f.score), "ergebnis", ["score"], "score")
    elif reasons:
        add(_reason_line(rng, REASON, reasons[0], "grund"), "ergebnis", ["grund:" + reasons[0]], "score")
        said.append(reasons[0])

    optional: list[Line] = []   # added in this order while there is time
    if t == "good":   # a good car: more of the findings that speak for it – no tips or warnings that sound like doubt
        lead_ins = list(N_MORE_REASON_GOOD)
        for r in reasons[1:3]:
            if price_fair(f) and "fairen Marktbereich" in r:
                continue    # the price line says it with numbers
            usable = [x for x in lead_ins if "_satz}" not in x or _satz(r)]
            text = _reason_line(rng, usable or N_MORE_REASON, r, "grund")
            lead_ins = [x for x in lead_ins if x.split()[0] != text.split()[0]]
            optional.append(Line(text, "ergebnis", ["grund:" + r], "reason2"))
    tips = list(f.tipps) if t != "good" else []
    rng.shuffle(tips)
    # a tip that fits the first reason goes right after it (like "Bilder und Rechnung verlangen.")
    damage = bool(said) and re.search(r"schaden|beschädigt|unfall", said[0], re.I) is not None
    tips.sort(key=lambda x: 0 if damage and "Rechnung" in x else 1)
    if tips:
        optional.append(Line(tips[0], "ergebnis", ["tipp:" + tips[0]], "tip"))
    # a warning about something a reason already says (e.g. "Steuerkette") is left out
    all_reasons = " ".join(reasons).lower()
    warns = [x for x in f.warnungen if not any(k in all_reasons for k in re.findall(r"\w{7,}", x.lower()))] \
        if t != "good" else []
    if warns:
        wr = rng.choice(warns)
        optional.append(Line(wr, "ergebnis", ["warnung:" + wr], "warning"))
    lead_ins = list(N_MORE_REASON)   # never the same lead-in twice ("Dazu kommt … Dazu kommt …")
    for r in (reasons[1:3] if t != "good" else []):
        usable = [x for x in lead_ins if "_satz}" not in x or _satz(r)]
        text = _reason_line(rng, usable or N_MORE_REASON, r, "grund")
        lead_ins = [x for x in lead_ins if x.split()[0] != text.split()[0]]
        optional.append(Line(text, "ergebnis", ["grund:" + r], "reason2"))
    if len(tips) > 1:
        optional.append(Line(tips[1], "ergebnis", ["tipp:" + tips[1]], "tip2"))

    direction, diff = f.diff()
    price_line = None
    if t == "good" and price_fair(f):   # the price fits the market value – say it with the numbers
        mw = f.marktwert_gut or f.marktwert
        price_line = Line(rng.choice(N_PRICE_FAIR).format(mw=_say_number(mw), preis=f.preis), "ergebnis",
                          ["marktwert_gut" if f.marktwert_gut else "marktwert"], "price")
    elif diff:
        price_line = Line(rng.choice(N_DIFF[direction]).format(diff=_say_number(diff)), "ergebnis", ["preis_diff"],
                          "price")
    elif f.marktwert and f.preis and rng.random() < 0.7:   # work the difference out ourselves
        n = lambda x: int(re.sub(r"\D", "", x))  # noqa: E731
        lo, hi = (n(x) for x in f.marktwert.split("–")) if "–" in f.marktwert else (n(f.marktwert),) * 2
        price = n(f.preis)
        if price > hi or price < lo:
            d1, d2 = sorted((abs(price - hi), abs(price - lo)))
            r100 = lambda x: f"{round(x / 100) * 100:,}".replace(",", ".")  # noqa: E731
            text = r100(d1) if r100(d1) == r100(d2) else f"{r100(d1)} bis {r100(d2)}"
            price_line = Line(rng.choice(N_DIFF["über" if price > hi else "unter"]).format(diff=text), "ergebnis",
                              ["marktwert"], "price")
    if price_line is None and f.marktwert:
        price_line = Line(rng.choice(N_MW).format(mw=_say_number(f.marktwert)), "ergebnis", ["marktwert"], "price")
    alt_line = None
    alt_sum = f.alt_summary()
    if alt_sum["gleiches_modell"] and alt_sum["anzahl"] == 1 and f.alternative:
        alt_line = Line(rng.choice(N_ALT_ONE_SAME).format(modell=alt_sum["gleiches_modell"],
                                                          alt=_mid_sentence(_alt_sentence(f.alternative))),
                        "alternative", ["alternative"], "alt_same")
    elif alt_sum["identisch"] and alt_sum["anzahl"] >= 2:
        n = alt_sum["anzahl"]
        km = int(re.sub(r"\D", "", alt_sum["km_min"]) or 0)
        step = 5000 if km >= 20000 else 1000
        cheap = rng.choice([", und die sind sogar günstiger", ", und das sogar günstiger"]) if alt_sum["guenstiger"] else ""
        tpl = rng.choice(N_ALT_SAME if km >= 1000 else N_ALT_SAME_NO_KM)
        text = tpl.format(n=NUM_WORDS.get(n, str(n)), modell=alt_sum["modell"] or "Modell",
                          km=f"{km // step * step:,}".replace(",", "."), cheap=cheap)
        text = text.replace("die zwei", "zwei") if n == 2 and "alle" in text else text
        if n == 2:
            text = text.replace("alle über", "beide über").replace("alle mit über", "beide mit über")
        alt_line = Line(text, "alternative", ["alternative"], "alt_same")   # never dropped for length
    elif f.alternative:
        k = 2 if len(f.alternative) > 2 and rng.random() < 0.6 else len(f.alternative[:3])
        picked = f.alternative[:k]
        alt_line = Line(rng.choice(N_ALT).format(alt=_mid_sentence(_join_alt(picked))), "alternative", ["alternative"], "alt")
    howto = Line(rng.choice(N_HOWTO), "eingabe", ["link"], "howto")
    cta = None
    if not re.search(r"ohne\s+(cta|aufruf|call)", w):
        q = "frage" in w
        cta = Line(rng.choice(["Welches Auto soll ich als Nächstes prüfen?"] if q else N_CTA), "any", [], "cta")

    if re.search(r"\bkurz", w):
        target_seconds = min(target_seconds, 25)
    if re.search(r"\blang", w):
        target_seconds = max(target_seconds, 55)
    tail = [x for x in (price_line, alt_line, howto, cta) if x]
    for name in re.findall(r"erw[äa]hne\s+([^,.\n]+)", wishes, re.I):  # "erwähne Finanzierung möglich"
        optional.insert(0, Line(name.strip().rstrip(".") + ".", "any", [], "wish"))
    for o in optional:
        if Script(lines + [o] + tail).seconds() <= target_seconds + 2:
            lines.append(o)
    if t == "good" and price_line is not None and price_line in tail:
        # the findings in the order they appear on screen (the edit never jumps back)
        mid = [x for x in lines if x.role in ("reason2", "tip", "tip2", "warning")] + [price_line]
        if all(_pos(f, x.focus[0]) for x in mid if x.focus):
            rest = [x for x in lines if x not in mid]
            mid.sort(key=lambda x: _pos(f, x.focus[0]) if x.focus else (99, 0))
            if mid[-1].role == "reason2" and mid[-1].text.startswith(("Dazu kommt", "Und dann steht", "Hinzu kommt", "Und hier steht", "Und das Gute")):
                r = mid[-1].focus[0].split(":", 1)[1]
                if _satz(r):   # the last finding is the climax
                    mid[-1] = Line(f"Und was man im Inserat nicht sieht, ist, dass {_dass(r)}.", "ergebnis", mid[-1].focus,
                                   "reason2")
            lines = rest + mid
            tail = [x for x in tail if x is not price_line]
    # too long even without extras: drop parts of the ending in this order
    for role in ("alt", "howto", "contradiction", "reason2"):
        if Script(lines + tail).seconds() > target_seconds + 5:
            tail = [x for x in tail if x.role != role]
            lines = [x for x in lines if x.role != role]
    lines += tail
    cap = _pick(rng, CAPTION, v) or "Gebrauchtwagen-Check 🚗"
    return Script(lines, cap, seed)


def variation_count(f: Facts) -> int:
    v = _values(f)
    t = tone(f)
    new = len(N_HOOK[t]) * max(1, len([x for x in N_INTRO if _fill(x.replace("{preis_sag}", "{preis}"), v)]))
    new *= len(N_SCORE) * max(1, len(f.gruende_minus)) * 3 * max(1, len(f.tipps)) * len(N_DIFF["über"])
    new *= len(N_ALT) * len(N_HOWTO) * len(N_CTA) * max(1, len(f.warnungen) + 1)
    n = len(HOOK[tone(f)]) * max(1, len([t for t in INTRO if _fill(t, v)])) * 3 * 7 * 6 * len(ANALYSE)
    n *= len(SCORE) * (len(VERDICT[tone(f)]) + 3) * len(REASON) * max(1, len(f.gruende_minus)) * len(PRICE)
    return n * 5 * len(CTA) + new


# --- own script -------------------------------------------------------------------------
GUESS = [  # words in a typed sentence -> what to show
    (r"besseres|alternative|identische|gleiches baujahr|kilometer weniger|günstiger", "alternative", "alternative"),
    (r"unterm strich|privatmarkt|zu teuer|über dem|unter dem", "ergebnis", "preis_diff"),
    (r"liest mehr raus|ki sagt|ki gibt|von 100", "ergebnis", "score"),
    (r"score|punkte|von 100|bewert|analyse sagt|ergebnis", "ergebnis", "score"),
    (r"marktwert|realistisch|preiseinsch|wert\b|fair", "ergebnis", "marktwert"),
    (r"weil|grund|reparatur|wartung|unfall|steuerkette|folgekosten|rost|mangel", "ergebnis", ""),
    (r"empfehl|finger weg|deal|lohnt", "ergebnis", "urteil"),
    (r"link|kopier|einf[üu]g", "eingabe", "link"),
    (r"analysier|warten|ki\b|carplug", "eingabe", "analysieren"),
    (r"inserat|anzeige|kilometer|km\b|baujahr|gelaufen|kostet|euro|€|preis", "inserat", ""),
]


def from_text(text: str, f: Facts | None = None) -> Script:
    """Your own typed script: the AI decides per sentence what to show."""
    from .speech import split_sentences
    f = f or Facts()
    lines = []
    for s in split_sentences(text):
        low = s.lower()
        kind, focus = "any", []
        for pat, k, fo in GUESS:
            if re.search(pat, low):
                kind = k
                if fo:
                    focus.append(fo)
                break
        # facts that are literally mentioned ("38", "11.999", "BMW") -> zoom to them, in spoken order
        mentions = []
        for name, value in (("score", f.score), ("preis", f.preis), ("km", f.km), ("baujahr", f.baujahr),
                            ("auto", f.auto.split()[-1] if f.auto else ""), ("marktwert", f.marktwert.split("–")[0])):
            if value and value.lower() in low:
                mentions.append((low.find(value.lower()), name))
        focus = [n for _, n in sorted(mentions)] or focus
        if kind == "any" and focus:
            kind = {"score": "ergebnis", "marktwert": "ergebnis"}.get(focus[0], "inserat")
        if kind == "ergebnis" and not focus:
            focus = [k for k in f.seen if k.startswith("grund:") and
                     any(w in k for w in re.findall(r"\w{6,}", low))][:1]
        lines.append(Line(s, kind, focus, "own"))
    if not lines:
        raise ValueError("Das Skript ist leer.")
    return Script(lines, "", 0)


# --- local AI (optional, free): free-form wishes -------------------------------------------
PROMPT = """Du schreibst gesprochene Skripte für kurze TikTok-Videos (Hochformat). Im Video wird ein Auto-Inserat
mit der App CarPlug AI geprüft. Stil: locker, Du/Ihr, kurze Sätze, wie gesprochen. Beispiel (genau so kurz und knackig):
"Ein perfektes Beispiel, warum man einfach aufpassen muss, und zwar beim Autokauf. Audi A5, 9.900 Euro. Die KI liest
mehr raus: 42 von 100, weil es beschädigt inseriert ist, aber nur ein Smart-Repair-Parkschaden genannt wird. Das passt
nicht zusammen. Bilder und Rechnung verlangen. Nicht zulässige Umbauten können Betriebserlaubnis und
Versicherungsschutz gefährden. Unterm Strich 1.700 bis 3.100 Euro über dem realistischen Privatmarktpreis. Und die KI
hat schon was Besseres. Gleiches Baujahr, 105.000 Kilometer weniger. Link kopieren, einfügen, analysieren. Speichert
dieses Video ab."
Nenne keine Webseite und mach keine Werbung, ganz beiläufig bleiben.

Fakten (nur diese verwenden, nichts erfinden): {facts}
Wünsche des Nutzers: {wishes}
Länge: etwa {words} Wörter.

Antworte NUR als JSON: {{"saetze": [{{"text": "...", "zeigt": "inserat|eingabe|ergebnis|alternative|egal"}}], "caption": "..."}}"""


def ollama(f: Facts, wishes: str, target_seconds: float, seed: int) -> Script:
    s = load_settings()
    facts = json.dumps({r[0]: r[1] for r in f.as_rows() if r[1]}, ensure_ascii=False)
    r = requests.post(f"{s['ollama_url'].rstrip('/')}/api/generate", timeout=600, json={
        "model": s["ollama_model"], "stream": False, "format": "json",
        "prompt": PROMPT.format(facts=facts, wishes=wishes or "keine", words=int(target_seconds * WORDS_PER_SECOND)),
        "options": {"temperature": 0.9, "seed": seed}})
    r.raise_for_status()
    d = json.loads(r.json()["response"])
    text = " ".join(str(x.get("text", "")).strip() for x in d.get("saetze", []) if x.get("text"))
    script = from_text(text, f)
    script.caption, script.seed = str(d.get("caption", "")), seed
    return script


def ollama_available() -> bool:
    try:
        s = load_settings()
        return requests.get(f"{s['ollama_url'].rstrip('/')}/api/tags", timeout=1.5).ok
    except Exception:
        return False


# --- never the same script twice ------------------------------------------------------------
def _history() -> set[str]:
    try:
        return set(json.loads(HISTORY_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return set()


def remember(script: Script) -> None:
    h = _history()
    h.add(script.fingerprint())
    HISTORY_FILE.write_text(json.dumps(sorted(h)), encoding="utf-8")


def fresh(f: Facts, start_seed: int, target_seconds: float, wishes: str = "", use_ai: bool = False) -> Script:
    """A variation that was never made before."""
    used = _history()
    for k in range(200):
        seed = start_seed + k * 7919
        if use_ai:
            try:
                sc = ollama(f, wishes, target_seconds, seed)
            except Exception:
                use_ai = False
                continue
        else:
            sc = generate(f, seed, target_seconds, wishes)
        if sc.fingerprint() not in used:
            return sc
    return generate(f, start_seed, target_seconds, wishes)
