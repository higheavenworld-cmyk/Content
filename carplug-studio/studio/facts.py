"""What is the video about? Read from the clips: car, price, mileage, year, score, verdict, reasons, market value.

Every fact also remembers WHERE it was seen (clip, time, position on screen), so the edit can show and zoom
to exactly that spot while the voice says it.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from .clips import Clip, Moment, norm

BRANDS = ["Alfa Romeo", "Aston Martin", "Audi", "BMW", "Bentley", "BYD", "Citroen", "Citroën", "Cupra", "Dacia",
          "Dodge", "Ferrari", "Fiat", "Ford", "Honda", "Hyundai", "Jaguar", "Jeep", "Kia", "Lamborghini",
          "Land Rover", "Range Rover", "Lexus", "Maserati", "Mazda", "McLaren", "Mercedes-Benz", "Mercedes", "AMG",
          "Mini", "MINI", "Mitsubishi", "Nissan", "Opel", "Peugeot", "Polestar", "Porsche", "Renault", "Rolls-Royce",
          "Seat", "SEAT", "Skoda", "Škoda", "Smart", "Subaru", "Suzuki", "Tesla", "Toyota", "Volvo", "VW",
          "Volkswagen"]
MONTHS = "jan|feb|mar|apr|mai|jun|jul|aug|sep|okt|oct|nov|dez|dec"

# reasons found on screen (normalised OCR text) -> clean sentence part ("…, weil {part}")
REASONS = [
    (r"reparatur.{0,25}(ohnebenenn|nichtgenannt|unbekannt)|einigereparaturen",
     "im Inserat steht, dass einige Reparaturen anfallen, die nicht genannt werden", "minus"),
    (r"keine?wartungsnachweis|ohnewartungsnachweis|keinscheckheft", "es keine Wartungsnachweise gibt", "minus"),
    (r"steuerkette", "die Steuerkette bei diesem Motor ein bekanntes Problem ist", "minus"),
    (r"folgekosten", "hohe Folgekosten sehr wahrscheinlich sind", "minus"),
    (r"unfall(schaden|wagen|fahrzeug)|nichtunfallfrei", "das Auto einen Unfallschaden hat", "minus"),
    (r"laufleistung.{0,40}(falsch|unplausibel|widerspr)|tachomanip", "die Laufleistung nicht plausibel ist", "minus"),
    (r"uberteuert|deutlichubermarktwert|zuteuer|uberdemmarktwert", "der Preis klar über dem Marktwert liegt", "minus"),
    (r"rost", "Rost ein Thema ist", "minus"),
    (r"motorschaden|motorprobleme", "es Hinweise auf Motorprobleme gibt", "minus"),
    (r"getriebeschaden|getriebeprobleme", "es Hinweise auf Getriebeprobleme gibt", "minus"),
    (r"privaterverk", "es ein privater Verkäufer ist", "plus"),
    (r"scheckheft(gepflegt)?(?!fehlt)", "es scheckheftgepflegt ist", "plus"),
    (r"unfallfrei", "es unfallfrei ist", "plus"),
    (r"hubis|tuvbis|neuehu|tuvneu", "noch lange TÜV drauf ist", "plus"),
    (r"unterdemmarktwert|unterdurchschnitt|gunstigeralsvergleich|guterpreis", "der Preis unter dem Marktwert liegt",
     "plus"),
]
VERDICTS = [  # on-screen verdict -> how you would say it
    (r"nurnachfachkundig|vorabprufung|vorprufung", "nur nach fachkundiger Vorprüfung zu empfehlen"),
    (r"nichtempfehl|fingerweg|abzuraten", "nicht empfehlenswert"),
    (r"bedingtempfehl|mitvorsicht", "nur bedingt empfehlenswert"),
    (r"topdeal|sehrguterdeal|klareempfehlung", "ein echter Top-Deal"),
    (r"guterdeal|empfehlenswert", "empfehlenswert"),
    (r"fairerpreis|fairesangebot", "ein faires Angebot"),
]


@dataclass
class Seen:
    clip: str
    t: float
    box: tuple[float, float, float, float]


@dataclass
class Facts:
    auto: str = ""            # "BMW 316d"
    preis: str = ""           # "11.999"  (Euro)
    km: str = ""              # "178.000"
    baujahr: str = ""         # "2012"
    ps: str = ""
    score: str = ""           # "38"
    urteil: str = ""          # "nur nach fachkundiger Vorprüfung zu empfehlen"
    gruende_minus: list[str] = field(default_factory=list)
    gruende_plus: list[str] = field(default_factory=list)
    marktwert: str = ""       # "6.500–8.500" (realistic, e.g. with repair backlog)
    marktwert_gut: str = ""   # "9.500–11.000" (in good condition)
    seen: dict[str, Seen] = field(default_factory=dict)   # fact name -> where it is visible

    def as_rows(self) -> list[list[str]]:
        return [["Auto", self.auto], ["Preis (€)", self.preis], ["Kilometer", self.km], ["Baujahr", self.baujahr],
                ["PS", self.ps], ["Score (von 100)", self.score], ["Urteil", self.urteil],
                ["Minuspunkte", " | ".join(self.gruende_minus)], ["Pluspunkte", " | ".join(self.gruende_plus)],
                ["Realistischer Preis (€)", self.marktwert], ["Marktwert guter Zustand (€)", self.marktwert_gut]]

    @classmethod
    def from_rows(cls, rows, seen: dict | None = None) -> "Facts":
        d = {str(r[0]): str(r[1] or "").strip() for r in rows if r and len(r) > 1}
        split = lambda s: [x.strip() for x in s.split("|") if x.strip()]  # noqa: E731
        return cls(d.get("Auto", ""), d.get("Preis (€)", ""), d.get("Kilometer", ""), d.get("Baujahr", ""),
                   d.get("PS", ""), d.get("Score (von 100)", ""), d.get("Urteil", ""),
                   split(d.get("Minuspunkte", "")), split(d.get("Pluspunkte", "")),
                   d.get("Realistischer Preis (€)", ""), d.get("Marktwert guter Zustand (€)", ""), seen or {})

    def score_int(self) -> int | None:
        return int(self.score) if self.score.isdigit() else None


def _fmt_thousands(s: str) -> str:
    n = int(re.sub(r"\D", "", s))
    return f"{n:,}".replace(",", ".")


def _plausible_range(a: str, b: str) -> str | None:
    lo, hi = int(re.sub(r"\D", "", a)), int(re.sub(r"\D", "", b))
    if 300 <= lo < hi <= 3_000_000 and hi < lo * 3:
        return f"{_fmt_thousands(a)}–{_fmt_thousands(b)}"
    return None


def detect(clips: list[Clip]) -> Facts:
    f = Facts()
    votes: dict[str, Counter] = {k: Counter() for k in
                                 ("auto", "preis", "km", "ez", "hu", "ps", "score", "urteil", "mw", "mwgut")}
    where: dict[tuple[str, str], Seen] = {}
    reason_hits: Counter = Counter()

    def vote(kind: str, value: str, clip: Clip, m: Moment, box, weight: float = 1.0) -> None:
        votes[kind][value] += weight
        where.setdefault((kind, value), Seen(clip.path, m.t, box))

    brand_re = re.compile(r"(" + "|".join(re.escape(b.replace(" ", "")) for b in BRANDS) + r")", re.I)
    for clip in clips:
        for m in clip.moments:
            items = m.items
            for it in items:
                raw = it.text.replace(" ", "")
                n = norm(it.text)
                # car: brand + model code ("BMW316dautomatic" -> "BMW 316d", "VWGolf7" -> "VW Golf 7")
                b = brand_re.search(raw)
                if b and m.kind in ("inserat", "ergebnis") and len(raw) < 40:
                    rest = raw[b.end():]
                    model = model_name(rest)
                    if model:
                        brand = next(x for x in BRANDS if x.replace(" ", "").lower() == b[1].lower())
                        vote("auto", f"{brand} {model}", clip, m, it.box, 2 if m.kind == "inserat" else 1)
                # price: "11.999EVB", "11.999 €"
                for p in re.findall(r"(\d{1,3}\.\d{3})(?:,-)?\s*(?:€|e|eur)", it.text.replace(" ", "").lower()):
                    if m.kind == "inserat":
                        vote("preis", _fmt_thousands(p), clip, m, it.box, 2 if "vb" in n else 1)
                # mileage: "178.000km", "178:000:km"
                for k in re.findall(r"(\d{1,3}[.:,]\d{3})[.:]?km", n):
                    vote("km", _fmt_thousands(k), clip, m, it.box)
                # first registration / HU dates: "September2012", "Oktober.2027", "09/2012"
                for y in re.findall(rf"(?:{MONTHS})[a-z]*[.]?((?:19|20)\d\d)|\b\d{{2}}/((?:19|20)\d\d)", n):
                    year = int(y[0] or y[1])
                    vote("hu" if year >= date.today().year else "ez", str(year), clip, m, it.box)
                for y in re.findall(r"baujahr((?:19|20)\d\d)|erstzulassung((?:19|20)\d\d)", n):
                    vote("ez", y[0] or y[1], clip, m, it.box, 2)
                for p in re.findall(r"(\d{2,4})ps\b", n):
                    if 40 <= int(p) <= 1500:
                        vote("ps", p, clip, m, it.box)
                # value ranges: "eher6.500-8.500e" (realistic) / "marktwert … 9.500-11.000"
                for a, bb in re.findall(r"(\d{1,3}\.\d{3})-(\d{1,3}\.\d{3})", n):
                    rng = _plausible_range(a, bb)
                    if rng:
                        kind = "mw" if re.search(r"reparaturstau|eher|realistisch|unbekannt", n) else "mwgut"
                        vote(kind, rng, clip, m, it.box)
                for pat, text in VERDICTS:
                    if re.search(pat, n) and m.kind == "ergebnis":
                        vote("urteil", text, clip, m, it.box)
                        break
            if m.kind == "ergebnis":
                _score_votes(clip, m, vote)
                joined = m.ntext
                for pat, text, side in REASONS:
                    if re.search(pat, joined):
                        reason_hits[(text, side)] += 1
                        box = next((it.box for it in m.items if re.search(pat, norm(it.text))), None)
                        if box:
                            where.setdefault(("grund", text), Seen(clip.path, m.t, box))

    def best(kind: str) -> str:
        return votes[kind].most_common(1)[0][0] if votes[kind] else ""

    f.auto, f.preis, f.km, f.ps, f.score = best("auto"), best("preis"), best("km"), best("ps"), best("score")
    f.baujahr = best("ez")
    f.urteil = best("urteil")
    f.marktwert, f.marktwert_gut = best("mw"), best("mwgut")
    f.gruende_minus = [t for (t, s), c in reason_hits.most_common() if s == "minus" and c >= 2][:4]
    f.gruende_plus = [t for (t, s), c in reason_hits.most_common() if s == "plus" and c >= 2][:3]
    names = {"auto": "auto", "preis": "preis", "km": "km", "ez": "baujahr", "ps": "ps", "score": "score",
             "urteil": "urteil", "mw": "marktwert", "mwgut": "marktwert_gut"}
    for kind, name in names.items():
        v = best(kind)
        if v and (kind, v) in where:
            f.seen[name] = where[(kind, v)]
    for (kind, text), s in where.items():
        if kind == "grund":
            f.seen["grund:" + text] = s
    return f


def model_name(rest: str) -> str:
    """Text right after the brand -> model: '316dautomatic' -> '316d', 'A4Avant' -> 'A4', 'Golf7GTI' -> 'Golf 7 GTI'."""
    m = re.match(r"([A-Za-z]?)(\d{1,3})([a-zA-Z]*)", rest)
    if m:
        letters = m[3]
        if len(letters) > 3 or (letters[:1].isupper() and len(letters) > 1 and letters[1:2].islower()):
            letters = letters[:1] if letters[:1].islower() and len(letters) > 3 and letters[1:2].islower() else ""
        return m[1] + m[2] + letters
    m = re.match(r"([A-Z][a-z]{1,12})(\d{0,2})([A-Z]{2,3}(?![a-z]))?", rest)
    if m:
        return " ".join(x for x in m.groups() if x)
    m = re.match(r"([A-Z]{1,3}\d{0,3})(?![a-z])", rest)
    return m[1] if m else ""


def _score_votes(clip: Clip, m: Moment, vote) -> None:
    """The score is a lone number (0–100) right next to the word 'Score'."""
    labels = [it for it in m.items if "score" in norm(it.text)]
    if not labels:
        return
    for it in m.items:
        if re.fullmatch(r"\d{1,3}", it.text.strip()) and int(it.text) <= 100:
            cx, cy = (it.box[0] + it.box[2]) / 2, (it.box[1] + it.box[3]) / 2
            for lb in labels:
                lx, ly = (lb.box[0] + lb.box[2]) / 2, (lb.box[1] + lb.box[3]) / 2
                if abs(cx - lx) < 0.25 and abs(cy - ly) < 0.15:
                    vote("score", it.text.strip(), clip, m, it.box)
                    break
