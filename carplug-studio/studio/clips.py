"""Your clip library: the AI watches every clip once and remembers what is visible when.

For every moment (every 0.5 s) it stores:
  - the text on screen and WHERE it is (OCR) – e.g. "38" inside "CarPlug Deal Score" at the top left
  - what kind of moment it is: listing (inserat), link entry (eingabe), analysis result (ergebnis),
    car photo/video (auto) or other (sonst)
  - how sharp the picture is (shaky/blurred moments are avoided)
  - a picture fingerprint (SigLIP) so typed sentences like "schaut euch den Innenraum an" find fitting pictures
The result is cached; a clip is only analysed again when the file changes.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from . import vision
from .config import CLIPS_DIR, WORK_DIR
from .voice import ffmpeg

INDEX_VERSION = 4
INDEX_DIR = WORK_DIR / "index"
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
STEP = 0.5                    # seconds between analysed moments
OCR_WIDTH = 720

KINDS = {
    "ergebnis": ["dealscore", "pluspunkte", "minuspunkte", "marktwert", "preisbewertung", "erklarungdes",
                 "folgekosten", "ingaragespeicher", "empfehl", "reparaturstau", "risiko", "score", "handler-check",
                 "handlercheck", "inserats&", "kaufstipp", "zielpreis", "wertmind", "belastend", "positiv:",
                 "auffallig", "abschlag", "werttrend", "privatmarkt", "fachprufung", "besichtigung", "hebebuhne",
                 "steuergerat", "betriebserlaubnis", "differenz", "verhandeln", "unterlagen", "erfragen",
                 "alltagstaug", "probefahrt", "plausibel", "orientierung"],
    "alternative": ["alternative", "ubereinstimmung", "deinangebot", "deinkilometerstand", "wenigerlaufleistung",
                    "niedrigererangebotspreis", "gleichesbaujahr", "passendeangebote", "weiteremoglich"],
    "eingabe": ["fahrzeuganalyse", "analysieren", "inseratlink", "inserat-link", "linkeinfugen", "linkhier",
                "urleinfugen", "analysestarten", "tiefen-check", "eckdaten", "denktnach", "auslesenistkostenlos",
                "kopieren", "einfugen", "kleinanzeigen.de/s-anzeige", "mobile.de/fahrzeuge", "autoscout24.de/angebote"],
    "inserat": ["kilometerstand", "erstzulassung", "fahrzeugzustand", "kraftstoff", "getriebe", "finanzierung",
                "fahrzeugtyp", "anzahlturen", "leistung", "kleinanzeigen", "mobilede", "autoscout", "hubis",
                "unfallfrei", "fahrzeugbeschreibung", "ausstattung"],
}
KIND_NAMES = {"inserat": "Inserat", "eingabe": "Link-Eingabe", "ergebnis": "Analyse-Ergebnis",
              "alternative": "Alternative", "auto": "Auto-Bild", "sonst": "Sonstiges"}


def norm(text: str) -> str:
    """Lower case, umlauts as OCR sees them (often without dots), no spaces – for robust matching."""
    t = text.lower().translate(str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss", "€": "e"}))
    return re.sub(r"[^a-z0-9.,/-]", "", t)


@dataclass
class TextItem:
    text: str
    box: tuple[float, float, float, float]   # x0, y0, x1, y1 as fraction of the picture
    conf: float


@dataclass
class Moment:
    t: float
    kind: str = "sonst"
    sharp: float = 0.0
    items: list[TextItem] = field(default_factory=list)
    emb: int = -1                              # row in the clip's embedding matrix (-1 = none)

    @property
    def text(self) -> str:
        return " ".join(i.text for i in self.items)

    @property
    def ntext(self) -> str:
        return norm(self.text)


@dataclass
class Clip:
    path: str
    duration: float
    width: int
    height: int
    hdr: bool
    moments: list[Moment]
    embeddings: np.ndarray | None = None

    @property
    def name(self) -> str:
        return Path(self.path).name

    @property
    def burned_captions(self) -> bool:
        """Finished videos already have big centred one-word captions – those clips would show double captions."""
        hits = 0
        for m in self.moments:
            for it in m.items:
                cx, h = (it.box[0] + it.box[2]) / 2, it.box[3] - it.box[1]
                if abs(cx - 0.5) < 0.1 and 0.5 < it.box[1] < 0.92 and h > 0.02 and len(it.text) <= 16 \
                        and " " not in it.text.strip():
                    hits += 1
                    break
        return len(self.moments) > 6 and hits / len(self.moments) > 0.3

    def summary(self) -> str:
        """e.g. 'Inserat 0–12 s · Link-Eingabe 12–18 s · Analyse-Ergebnis 18–39 s'"""
        runs, cur = [], None
        for m in self.moments:
            if cur and cur[0] == m.kind:
                cur[2] = m.t + STEP
            else:
                cur = [m.kind, m.t, m.t + STEP]
                runs.append(cur)
        merged = []
        for r in (r for r in runs if r[2] - r[1] >= 1.0 or len(runs) == 1):
            if merged and merged[-1][0] == r[0]:
                merged[-1][2] = r[2]
            else:
                merged.append(r)
        runs = merged
        text = " · ".join(f"{KIND_NAMES[k]} {a:.0f}–{b:.0f} s" for k, a, b in runs)
        if self.burned_captions:
            text += " · ⚠️ hat schon eingebrannte Untertitel – besser die Originalaufnahme ohne Untertitel nehmen"
        return text


# --- reading video -----------------------------------------------------------------
def probe(path: Path) -> dict:
    p = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    info = p.stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    vid = re.search(r"Stream #.*Video: .*?(\d{2,5})x(\d{2,5})", info)
    if not dur or not vid:
        raise ValueError(f"{path.name} ist kein lesbares Video.")
    w, h = int(vid[1]), int(vid[2])
    rot = re.search(r"rotation of (-?[\d.]+)|rotate\s*:\s*(-?\d+)", info)
    if rot and abs(float(rot[1] or rot[2])) % 180 == 90:
        w, h = h, w
    return {"duration": int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]), "width": w, "height": h,
            "hdr": bool(re.search(r"arib-std-b67|smpte2084|bt2020", info))}


def tonemap_filter(hdr: bool) -> str:
    """iPhone HDR (HLG/PQ) -> normal colours, otherwise everything looks grey and washed out."""
    if not hdr:
        return ""
    return ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def frames(path: Path, hdr: bool, step: float, width: int):
    """Yield (t, RGB array) every `step` seconds."""
    vf = f"fps={1 / step:.4f},scale={width}:-2,{tonemap_filter(hdr)}null"
    p = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-i", str(path), "-vf", vf, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    info = probe(path)
    h = int(round(info["height"] * width / info["width"] / 2) * 2)
    size = width * h * 3
    i = 0
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield i * step, np.frombuffer(buf, np.uint8).reshape(h, width, 3)
        i += 1
    p.wait()


# --- understanding a moment ----------------------------------------------------------
@lru_cache(maxsize=1)
def _ocr():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


_ocr_lock = threading.Lock()


def read_text(rgb: np.ndarray) -> list[TextItem]:
    h, w = rgb.shape[:2]
    with _ocr_lock:
        res, _ = _ocr()(rgb)
    out = []
    for quad, txt, conf in res or []:
        xs, ys = [p[0] for p in quad], [p[1] for p in quad]
        if float(conf) < 0.5 or not txt.strip():
            continue
        out.append(TextItem(txt.strip(), (min(xs) / w, min(ys) / h, max(xs) / w, max(ys) / h), round(float(conf), 3)))
    return out


def is_caption(it: TextItem) -> bool:
    """Text that is not part of the recording: burned-in one-word captions or the 'Webseite: …' line."""
    cx, h = (it.box[0] + it.box[2]) / 2, it.box[3] - it.box[1]
    word = it.text.strip()
    if re.search(r"webseite:|carplug\.onl", word.lower()) and abs(cx - 0.5) < 0.15:
        return True
    return (abs(cx - 0.5) < 0.12 and 0.55 < it.box[1] < 0.9 and h > 0.022 and " " not in word and len(word) <= 22
            and word.upper() == word and re.search(r"[A-ZÄÖÜ]{2}", word) is not None)


def classify(items: list[TextItem]) -> str:
    t = norm(" ".join(i.text for i in items if not is_caption(i)))
    hits = {k: sum(1 for kw in kws if kw in t) for k, kws in KINDS.items()}
    if re.search(r"\d{1,3}\.\d{3}e?vb", t) or (hits["inserat"] and re.search(r"\d{1,3}\.\d{3}km", t)):
        hits["inserat"] += 2
    best = max(hits, key=hits.get)
    if hits[best] >= 2:
        if best == "ergebnis" and hits["ergebnis"] < 3 and hits["eingabe"] >= 2:
            return "eingabe"
        if best == "inserat" and hits["alternative"] >= 2:
            return "alternative"
        return best
    if hits[best] == 1 and len(t) > 120:
        return best
    if len(t) < 40:
        return "auto"  # little text: most likely a car photo/video (checked with picture AI later)
    return "sonst"


def smooth_kinds(moments: list[Moment], reach: float = 2.0) -> None:
    """Zoomed-in, cut-off screen text is often not recognised on its own: a 'sonst' moment full of text between
    (or right next to) moments of one kind gets that kind – like a person who saw what came before."""
    kinds = [m.kind for m in moments]
    for i, m in enumerate(moments):
        if kinds[i] != "sonst" or len(m.ntext) < 60:
            continue
        before = next((kinds[j] for j in range(i - 1, -1, -1) if kinds[j] not in ("sonst", "auto")
                       and m.t - moments[j].t <= reach * 2), None)
        after = next((kinds[j] for j in range(i + 1, len(moments)) if kinds[j] not in ("sonst", "auto")
                      and moments[j].t - m.t <= reach * 2), None)
        if before and (before == after or after is None):
            m.kind = before
        elif after and before is None:
            m.kind = after
        elif before and after:   # between two different kinds: the closer one in text
            m.kind = before


def sharpness(rgb: np.ndarray) -> float:
    g = rgb.mean(axis=2)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def _small(rgb: np.ndarray) -> np.ndarray:
    return np.asarray(Image.fromarray(rgb).resize((32, 56)), dtype=np.float32)


# --- index ---------------------------------------------------------------------------
def _key(path: Path) -> str:
    st = path.stat()
    return hashlib.md5(f"{path.resolve()}|{st.st_size}|{st.st_mtime}|{INDEX_VERSION}".encode()).hexdigest()[:16]


def analyse(path: Path, log=print) -> Clip:
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    key = _key(path)
    jf, nf = INDEX_DIR / f"{key}.json", INDEX_DIR / f"{key}.npy"
    if jf.exists():
        d = json.loads(jf.read_text(encoding="utf-8"))
        moments = [Moment(m["t"], m["kind"], m["sharp"], [TextItem(i["text"], tuple(i["box"]), i["conf"])
                                                           for i in m["items"]], m.get("emb", -1))
                   for m in d["moments"]]
        return Clip(str(path), d["duration"], d["width"], d["height"], d["hdr"], moments,
                    np.load(nf) if nf.exists() else None)
    info = probe(path)
    log(f"🔍 KI schaut sich {path.name} an ({info['duration']:.0f} s)…")
    moments: list[Moment] = []
    pictures: list[Image.Image] = []
    last_small, last_items, last_kind = None, [], "sonst"
    total = max(1, int(info["duration"] / STEP))
    for t, rgb in frames(path, info["hdr"], STEP, OCR_WIDTH):
        small = _small(rgb)
        changed = last_small is None or float(np.abs(small - last_small).mean()) > 6.0
        if changed:  # only read the screen again when the picture really changed
            last_items = read_text(rgb)
            last_kind = classify(last_items)
            last_small = small
        m = Moment(round(t, 2), last_kind, round(sharpness(rgb), 1), last_items)
        if changed or len(moments) % 4 == 0:
            m.emb = len(pictures)
            pictures.append(Image.fromarray(rgb))
        moments.append(m)
        if len(moments) % 20 == 0:
            log(f"   {min(100, int(100 * len(moments) / total))} %")
    smooth_kinds(moments)
    emb = None
    if pictures and vision.available():
        log("   Bild-KI erstellt Fingerabdrücke…")
        emb = vision.embed_images(pictures)
        _refine_car_moments(moments, emb)
    else:
        for m in moments:
            m.emb = -1
    jf.write_text(json.dumps({"duration": info["duration"], "width": info["width"], "height": info["height"],
                              "hdr": info["hdr"], "moments": [asdict(m) for m in moments]}, ensure_ascii=False),
                  encoding="utf-8")
    if emb is not None:
        np.save(nf, emb)
    clip = Clip(str(path), info["duration"], info["width"], info["height"], info["hdr"], moments, emb)
    log(f"   ✅ {path.name}: {clip.summary()}")
    return clip


def _refine_car_moments(moments: list[Moment], emb: np.ndarray) -> None:
    """Moments with little text: is a car really visible? (picture AI) – otherwise 'sonst'."""
    probes = vision.embed_texts(["Foto eines Autos", "Bildschirm mit Text", "Tastatur und Laptop"])
    for m in moments:
        if m.kind == "auto" and m.emb >= 0:
            sims = emb[m.emb] @ probes.T
            if int(np.argmax(sims)) != 0:
                m.kind = "sonst"


def library_files() -> list[Path]:
    return sorted((p for p in CLIPS_DIR.rglob("*") if p.suffix.lower() in VIDEO_EXT and not p.name.startswith(".")),
                  key=lambda p: p.name.lower())


def load_library(files: list[Path] | None = None, log=print) -> list[Clip]:
    files = files if files is not None else library_files()
    if not files:
        raise ValueError("Noch keine Clips. Lege deine Aufnahmen im Tab „Clips“ ab (oder in den Ordner „clips“).")
    with ThreadPoolExecutor(max_workers=2) as ex:
        return list(ex.map(lambda f: analyse(f, log), files))
