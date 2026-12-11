"""What is the video about? Read from the clips: car, price, mileage, year, score, verdict, reasons, market value.

Every fact also remembers WHERE it was seen (clip, time, position on screen), so the edit can show and zoom
to exactly that spot while the voice says it.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from .clips import Clip, Moment, is_caption, norm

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
    (r"rost(?!ock)", "Rost ein Thema ist", "minus"),
    (r"beschadigtesfahrzeug.{0,60}obwohl.{0,40}(smart|parkschaden)|obwohlnureinpersmartrepair",
     "es beschädigt inseriert ist, aber nur ein Smart-Repair-Parkschaden genannt wird", "minus"),
    (r"inseratsstatusbeschadigt|alsbeschadigtesfahrzeuginseriert", "es als beschädigtes Fahrzeug inseriert ist", "minus"),
    (r"sehrhohelaufleistung|extremhohelaufleistung", "die Laufleistung sehr hoch ist", "minus"),
    (r"keinhinweisaufscheckheft|keinescheckheft|keinerechnungen", "es keinen Hinweis auf Scheckheft oder Rechnungen gibt",
     "minus"),
    (r"airbagwarn", "die Airbag-Warnung nicht gelöst ist", "minus"),
    (r"individualisiertenumbau|karosserieumbau|starkumgebaut", "das Auto stark umgebaut ist", "minus"),
    (r"softwareoptimierung|chiptuning|kennfeldoptimierung", "an der Motorsoftware rumgespielt wurde", "minus"),
    (r"familienbesitz", "es lange in Familienbesitz war", "plus"),
    (r"motorschaden|motorprobleme", "es Hinweise auf Motorprobleme gibt", "minus"),
    (r"getriebeschaden|getriebeprobleme", "es Hinweise auf Getriebeprobleme gibt", "minus"),
    (r"privaterverk", "es ein privater Verkäufer ist", "plus"),
    (r"scheckheftgepflegt|scheckheftvorhanden|scheckheftliegtvor", "es scheckheftgepflegt ist", "plus"),
    (r"unfallfrei(?!heit)", "es unfallfrei ist", "plus"),
    (r"hubis|tuvbis|neuehu|tuvneu", "noch lange TÜV drauf ist", "plus"),
    (r"unterdemmarktwert|unterdurchschnitt|gunstigeralsvergleich|guterpreis", "der Preis unter dem Marktwert liegt",
     "plus"),
]
# tips and warnings from the analysis (Kaufstipps, Händler-Check …) -> short spoken sentences
TIPS = [
    (r"bilderund?rechnung|rechnung(en)?(erfragen|verlangen|vorlegen)|schadenumfang", "Bilder und Rechnung verlangen."),
    (r"diagnoseallersteuergerat|fehlerspeicher", "Fehlerspeicher auslesen lassen."),
    (r"hebebuhne", "Auf jeden Fall auf die Hebebühne damit."),
    (r"hu-?bericht|tuv-?bericht", "Den HU-Bericht zeigen lassen."),
    (r"halterhistorie|fahrzeugpapiere", "Papiere und Halterhistorie genau prüfen."),
    (r"wartungsnachweis.{0,30}(zeigen|vorlegen|verlangen)|serviceheft", "Wartungsnachweise zeigen lassen."),
    (r"probefahrt", "Unbedingt eine ausführliche Probefahrt machen."),
]
WARNINGS = [
    (r"betriebserlaubnis|versicherungsschutz",
     "Nicht zulässige Umbauten können Betriebserlaubnis und Versicherungsschutz gefährden."),
    (r"steuerkette", "Und eine Steuerkette kann richtig teuer werden."),
    (r"zahnriemen", "Ist der Zahnriemen fällig, wird es schnell teuer."),
    (r"partikelfilter|dpf", "Beim Partikelfilter kann es richtig teuer werden."),
    (r"tachomanip|laufleistungunplausibel", "Hier könnte am Tacho gedreht worden sein."),
    (r"airbagwarn", "Eine Airbag-Warnung kann richtig ins Geld gehen."),
]
# advantages of the cheaper alternative the analysis found ("1 passende Alternative gefunden")
ALT_ADVANTAGES = [
    (r"gleichesbaujahr|gleichesbau", lambda m: "Gleiches Baujahr"),
    (r"(\d+)jahrejunger|(\d+)jahrneuer", lambda m: f"{m[1] or m[2]} Jahre jünger"),
    (r"neueresbaujahr|jungeresbaujahr", lambda m: "Neueres Baujahr"),
    (r"(\d{1,3}[.,]\d{3})km?wenigerlauf", lambda m: f"{_fmt_thousands(m[1])} Kilometer weniger"),
    (r"(\d{1,3}[.,]\d{3}|\d{2,3})e?niedriger(er)?(angebots)?preis|(\d{1,3}[.,]\d{3}|\d{2,3})e?gunstiger",
     lambda m: f"{_fmt_thousands(m[1] or m[4])} Euro günstiger"),
    (r"gleicheleistung", lambda m: "Gleiche Leistung"),
    (r"(\d{2,3})psmehr", lambda m: f"{m[1]} PS mehr"),
    (r"scheckheftgepflegt", lambda m: "Scheckheftgepflegt"),
    (r"unfallfrei", lambda m: "Unfallfrei"),
]
PRIORITY = {  # reasons that make a better story than the rest (said first)
    "es beschädigt inseriert ist, aber nur ein Smart-Repair-Parkschaden genannt wird": 4,
}
VERDICTS = [  # on-screen verdict -> how you would say it
    (r"nurnachumfassen|umfassenderfachprufung", "nur nach umfassender Fachprüfung zu empfehlen"),
    (r"nurnachgrundlicherpruf", "nur nach gründlicher Prüfung zu empfehlen"),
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
    preis_diff: str = ""      # "über 1.700–3.100" – asking price vs. realistic private-market price
    alternative: list[str] = field(default_factory=list)  # ["Gleiches Baujahr", "105.000 Kilometer weniger"]
    tipps: list[str] = field(default_factory=list)        # ["Bilder und Rechnung verlangen."]
    warnungen: list[str] = field(default_factory=list)
    # what the alternatives have in common: "2 × BMW 316d (identisch), alle ≥ 90.577 km weniger, alle günstiger"
    alternativen: str = ""
    seen: dict[str, Seen] = field(default_factory=dict)   # fact name -> where it is visible

    def as_rows(self) -> list[list[str]]:
        return [["Auto", self.auto], ["Preis (€)", self.preis], ["Kilometer", self.km], ["Baujahr", self.baujahr],
                ["PS", self.ps], ["Score (von 100)", self.score], ["Urteil", self.urteil],
                ["Minuspunkte", " | ".join(self.gruende_minus)], ["Pluspunkte", " | ".join(self.gruende_plus)],
                ["Realistischer Preis (€)", self.marktwert], ["Marktwert guter Zustand (€)", self.marktwert_gut],
                ["Über/unter realistischem Preis (€)", self.preis_diff],
                ["Bessere Alternative", " | ".join(self.alternative)], ["Tipps", " | ".join(self.tipps)],
                ["Warnungen", " | ".join(self.warnungen)], ["Gefundene Alternativen", self.alternativen]]

    @classmethod
    def from_rows(cls, rows, seen: dict | None = None) -> "Facts":
        d = {str(r[0]): str(r[1] or "").strip() for r in rows if r and len(r) > 1}
        split = lambda s: [x.strip() for x in s.split("|") if x.strip()]  # noqa: E731
        return cls(d.get("Auto", ""), d.get("Preis (€)", ""), d.get("Kilometer", ""), d.get("Baujahr", ""),
                   d.get("PS", ""), d.get("Score (von 100)", ""), d.get("Urteil", ""),
                   split(d.get("Minuspunkte", "")), split(d.get("Pluspunkte", "")),
                   d.get("Realistischer Preis (€)", ""), d.get("Marktwert guter Zustand (€)", ""),
                   d.get("Über/unter realistischem Preis (€)", ""), split(d.get("Bessere Alternative", "")),
                   split(d.get("Tipps", "")), split(d.get("Warnungen", "")), d.get("Gefundene Alternativen", ""),
                   seen or {})

    def alt_summary(self) -> dict:
        """{'anzahl': 2, 'identisch': True, 'modell': 'BMW 316d', 'km_min': '90.577', 'guenstiger': True}"""
        a = self.alternativen or ""
        n = re.match(r"\s*(\d+)", a)
        km = re.search(r"(\d{1,3}(?:\.\d{3})+)\s*km", a)
        mod = re.search(r"×\s*([^(,]+?)\s*\(identisch", a)
        return {"anzahl": int(n[1]) if n else 0, "identisch": "identisch" in a,
                "modell": mod[1].strip() if mod else self.auto, "km_min": km[1] if km else "",
                "guenstiger": "günstiger" in a}

    def score_int(self) -> int | None:
        return int(self.score) if self.score.isdigit() else None

    def diff(self) -> tuple[str, str]:
        """'über 1.700–3.100' -> ('über', '1.700–3.100')"""
        m = re.match(r"\s*(über|ueber|unter|\+|-)?\s*(.+)", self.preis_diff or "")
        if not m or not re.search(r"\d", m[2]):
            return "", ""
        return ("unter" if m[1] in ("unter", "-") else "über"), m[2].strip()


def _fmt_thousands(s: str) -> str:
    n = int(re.sub(r"\D", "", s))
    return f"{n:,}".replace(",", ".")


def _plausible_range(a: str, b: str) -> str | None:
    lo, hi = int(re.sub(r"\D", "", a)), int(re.sub(r"\D", "", b))
    if 300 <= lo < hi <= 3_000_000 and hi < lo * 3:
        return f"{_fmt_thousands(a)}–{_fmt_thousands(b)}"
    return None


def _alt_summary(clips: list[Clip], f: Facts, alt_votes: Counter) -> str:
    """How many alternatives were found, whether they are the same model, and what ALL of them have in common."""
    count, same = 0, 0
    code = norm(f.auto.split()[-1]) if f.auto and len(f.auto.split()) > 1 else ""
    for c in clips:
        for m in c.moments:
            n = m.ntext
            for k in re.findall(r"(\d)passende(?:n)?al\w{0,3}?[nm]ativ", n):
                count = max(count, int(k))
            if m.kind == "alternative" and code and re.search(r"\d", code):
                same = max(same, len(re.findall(re.escape(code), n)))
    if count < 1:
        return ""
    out = f"{count} × {f.auto} (identisch)" if code and count >= 2 and same >= count else str(count)
    # the values seen most often belong to the alternatives (rarer ones are OCR slips like "03.377")
    kms = [int(re.sub(r"\D", "", t)) for t, c in alt_votes.most_common()
           if t.endswith("Kilometer weniger") and c >= 2][:count]
    if count >= 2 and len(kms) >= count:
        out += f", alle ≥ {_fmt_thousands(str(min(kms)))} km weniger"
    cheaper = [t for t, c in alt_votes.items() if t.endswith("Euro günstiger") and c >= 2]
    if count >= 2 and len(cheaper) >= count:
        out += ", alle günstiger"
    return out


def detect(clips: list[Clip]) -> Facts:
    f = Facts()
    votes: dict[str, Counter] = {k: Counter() for k in
                                 ("auto", "preis", "km", "ez", "hu", "ps", "score", "urteil", "mw", "mwgut", "diff",
                                  "tipp", "warn", "alt")}
    dir_votes: Counter = Counter()
    alt_where: dict[str, set] = {}   # advantage -> moments it is visible in (to keep one alternative together)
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
                if is_caption(it):
                    continue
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
                low = it.text.replace(" ", "").lower()
                for p in re.findall(r"(\d{1,3}\.\d{3})(?:,-)?\s*(?:€|e|eur)", low):
                    if m.kind == "inserat" and len(low) <= 18 and "-" not in low and "bis" not in low:
                        vote("preis", _fmt_thousands(p), clip, m, it.box, 2 if "vb" in n else 1)
                # "9.900 € Finanzierung berechnen" – the € sign is often not read
                lone = re.fullmatch(r"(?:€|e)?(\d{1,3}\.\d{3})(?:,-)?\W{0,3}(?:vb)?(?:finanzierung\w*)?", low)
                if lone and m.kind == "inserat" and it.box[1] < 0.8:
                    # next to "Verhandlungsbasis"/"Festpreis"/"Finanzierung" it is the asking price for sure
                    sure = "finanz" in low or re.search(r"verhandlungsbasis|festpreis|preisbewertung|ubermarkt",
                                                         m.ntext)
                    vote("preis", _fmt_thousands(lone[1]), clip, m, it.box, 1.5 if sure else 0.5)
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
                # value ranges: "eher6.500-8.500e" (realistic) / "marktwert … 9.500-11.000" /
                # "Differenz beträgt rund 1.700 bis 3.100 € gegenüber einem realistischen Privatmarktpreis"
                for a, bb in re.findall(r"(\d{1,3}\.\d{3})(?:-|bis)(\d{1,3}\.\d{3})", n):
                    rng = _plausible_range(a, bb)
                    if not rng:
                        continue
                    if re.search(r"differenz|zuviel|zuteuer|uberdemrealist|unterdemrealist|gegenuber", n):
                        if int(re.sub(r"\D", "", a)) >= 300:
                            vote("diff", rng, clip, m, it.box)
                    elif re.search(r"abschlag|reparatur(?!stau)|diagnose|instandsetz|reifen|folie|kosten", n):
                        continue
                    elif re.search(r"reparaturstau|eher|realistisch|unbekannt|angebotenenzustand", n):
                        vote("mw", rng, clip, m, it.box)
                    elif re.search(r"marktwert|gutemzustand|wert", n):
                        vote("mwgut", rng, clip, m, it.box)
                for pat, text in VERDICTS:
                    if re.search(pat, n) and m.kind == "ergebnis":
                        vote("urteil", text, clip, m, it.box)
                        break
                for pat, text in TIPS:
                    if re.search(pat, n) and m.kind == "ergebnis":
                        vote("tipp", text, clip, m, it.box)
                for pat, text in WARNINGS:
                    if re.search(pat, n) and m.kind == "ergebnis":
                        vote("warn", text, clip, m, it.box)
                if m.kind == "alternative":
                    for pat, say in ALT_ADVANTAGES:
                        mm = re.search(pat, n)
                        if mm:
                            vote("alt", say(mm), clip, m, it.box)
                            alt_where.setdefault(say(mm), set()).add((clip.path, m.t))
            if m.kind == "ergebnis":
                _score_votes(clip, m, vote)
            if m.kind == "ergebnis":
                joined = m.ntext
                if re.search(r"uberteuert|sindhoch|zuteuer|zuviel", joined):
                    dir_votes["über"] += 1
                elif re.search(r"unterdemmarktwert|gunstig|schnappchen|unterdemrealist", joined):
                    dir_votes["unter"] += 1
                for pat, text, side in REASONS:
                    hit = re.search(pat, joined)
                    if hit and side == "plus" and re.search(r"kein|ohne|fehlt|nicht", joined[max(0, hit.start() - 25):
                                                                                         hit.start()]):
                        continue   # "kein Hinweis auf Scheckheft" is not a plus
                    if hit:
                        reason_hits[(text, side)] += 1
                        box = next((it.box for it in m.items if re.search(pat, norm(it.text))), None)
                        if box:
                            where.setdefault(("grund", text), Seen(clip.path, m.t, box))

    def best(kind: str) -> str:
        return votes[kind].most_common(1)[0][0] if votes[kind] else ""

    f.auto, f.preis, f.km, f.ps, f.score = best("auto"), best("preis"), best("km"), best("ps"), best("score")
    # "BMW 316" in the listing, "BMW 316d" in the analysis -> the more exact name
    longer = [a for a in votes["auto"] if a != f.auto and a.startswith(f.auto) and len(a) - len(f.auto) <= 3]
    if f.auto and longer:
        f.auto = max(longer, key=lambda a: votes["auto"][a])
    f.baujahr = best("ez")
    f.urteil = best("urteil")
    f.marktwert, f.marktwert_gut = best("mw"), best("mwgut")
    diff = best("diff")
    if diff:
        lo, hi = (int(re.sub(r"\D", "", x)) for x in diff.split("–"))
        price = int(re.sub(r"\D", "", f.preis)) if f.preis else 0
        mw_hi = int(re.sub(r"\D", "", f.marktwert.split("–")[-1])) if f.marktwert else 0
        direction = ("über" if price > mw_hi else "unter") if price and mw_hi else \
            (dir_votes.most_common(1)[0][0] if dir_votes else "über")
        f.preis_diff = f"{direction} {diff}"
    f.tipps = [t for t, c in votes["tipp"].most_common() if c >= 2][:3]
    f.warnungen = [t for t, c in votes["warn"].most_common() if c >= 2][:2]
    # several alternatives can be on screen: one value per kind (the one seen most), e.g. not two km numbers
    # values that are on screen together belong to the same alternative (the first one = the best match)
    kinds_seen, alt, together = set(), [], None
    ranked_alt = [t for t, _ in votes["alt"].most_common()]
    for t in sorted(ranked_alt, key=lambda t: (not re.search(r"\d", t), -votes["alt"][t])):
        kind = re.sub(r"[\d.]+", "#", t)
        if kind in kinds_seen:
            continue
        same = [u for u in ranked_alt if re.sub(r"[\d.]+", "#", u) == kind]
        if together is not None and len(same) > 1:
            t = max(same, key=lambda u: (len(alt_where.get(u, set()) & together), votes["alt"][u]))
        kinds_seen.add(kind)
        alt.append(t)
        together = alt_where.get(t, set()) if together is None else together | alt_where.get(t, set())
    f.alternative = alt[:3]
    order = ("Leistung", "Baujahr", "Jahre", "Kilometer", "Euro", "PS")   # same order as the analysis shows them
    f.alternative.sort(key=lambda t: next((i for i, o in enumerate(order) if o in t), 9))
    f.alternativen = _alt_summary(clips, f, votes["alt"])
    ranked = sorted(reason_hits.items(), key=lambda x: -x[1] * PRIORITY.get(x[0][0], 1))
    f.gruende_minus = [t for (t, s), c in ranked if s == "minus" and c >= 2][:4]
    f.gruende_plus = [t for (t, s), c in ranked if s == "plus" and c >= 2][:3]
    names = {"auto": "auto", "preis": "preis", "km": "km", "ez": "baujahr", "ps": "ps", "score": "score",
             "urteil": "urteil", "mw": "marktwert", "mwgut": "marktwert_gut"}
    for kind, name in names.items():
        v = best(kind)
        if v and (kind, v) in where:
            f.seen[name] = where[(kind, v)]
    if diff and ("diff", diff) in where:
        f.seen["preis_diff"] = where[("diff", diff)]
    for (kind, text), s in where.items():
        if kind == "grund":
            f.seen["grund:" + text] = s
        elif kind == "tipp" and text in f.tipps:
            f.seen["tipp:" + text] = s
        elif kind == "warn" and text in f.warnungen:
            f.seen["warnung:" + text] = s
        elif kind == "alt" and text in f.alternative[:1]:
            f.seen["alternative"] = s
    # a sentence that contradicts itself ("…, aber …") – remove the weaker duplicate reason
    if any(", aber " in g for g in f.gruende_minus):
        f.gruende_minus = [g for g in f.gruende_minus if g != "es als beschädigtes Fahrzeug inseriert ist"]
    return f


def model_name(rest: str) -> str:
    """Text right after the brand -> model: '316dautomatic' -> '316d', 'A4Avant' -> 'A4', 'Golf7GTI' -> 'Golf 7 GTI'."""
    m = re.match(r"([A-Za-z]?)(\d{1,3})([a-zA-Z]*)", rest)
    if m:
        letters = m[3]
        if re.fullmatch(r"(?i)d|i|e|s|li|xd|xi|sd|si|td|tdi|tsi|tfsi|cdi|gti|gtd|gte|hybrid", letters):
            return m[1] + m[2] + letters
        if re.match(r"(?i)d|i|e", letters[:1]) and letters[:1].islower() and letters[1:2].islower():
            return m[1] + m[2] + letters[:1]          # "316dautomatic" -> "316d"
        return m[1] + m[2]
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
