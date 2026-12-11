"""The edit: for every sentence (and every fact mentioned in it) pick the clip moment that shows exactly that.

- A fact that is said ("38", "11.999 Euro") -> cut at that word to where it is visible, zoom in on it.
- Otherwise a moment of the right kind (listing / link entry / result) in story order.
- Footage is never repeated while there is unused footage; each seed picks differently (variations).
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass

import numpy as np

from . import vision
from .clips import STEP, Clip, Moment, norm
from .facts import Facts
from .voice import Word

MAX_SHOT = 2.6     # seconds – a new picture at least this often (retention)
MIN_SHOT = 0.7


@dataclass
class Shot:
    clip: Clip
    src_start: float           # where in the clip
    start: float               # where in the video
    duration: float
    focus: tuple[float, float, float, float] | None = None   # box to zoom to (fractions)
    zoom: float = 1.0          # final zoom factor
    reason: str = ""           # why this picture (shown in the log)
    kind: str = ""             # what is visible (inserat / eingabe / ergebnis / …)


@dataclass
class Sentence:
    text: str
    kind: str
    focus: list[str]
    start: float
    end: float
    words: list[Word]


# --- finding things on screen -------------------------------------------------------------
UI_TARGETS = {  # focus names that are buttons / fields rather than recognised facts
    "link": r"https|www\.|inseratlink|linkeinfug|kleinanzeigen\.de|mobile\.de",
    "analysieren": r"analysieren|analysestarten",
}


def fact_values(f: Facts) -> dict[str, list[str]]:
    """Fact name -> spellings that may appear in the spoken sentence."""
    out: dict[str, list[str]] = {}
    if f.score:
        out["score"] = [f.score]
    if f.preis:
        n = int(re.sub(r"\D", "", f.preis))
        out["preis"] = [f.preis, f"{round(n / 500) * 500:,}".replace(",", "."), f"{round(n / 100) * 100:,}".replace(",", ".")]
    if f.km:
        out["km"] = [f.km]
    if f.baujahr:
        out["baujahr"] = [f.baujahr]
    if f.auto:
        out["auto"] = [w for w in f.auto.split() if len(w) > 1]
    if f.marktwert:
        out["marktwert"] = [f.marktwert, f.marktwert.split("–")[0]]
    if f.marktwert_gut:
        out["marktwert_gut"] = [f.marktwert_gut, f.marktwert_gut.split("–")[0]]
    if f.ps:
        out["ps"] = [f.ps]
    direction, diff = f.diff()
    if diff:
        out["preis_diff"] = [diff.split("–")[0]]
    return out


REASON_START = {"weil", "da", "dass", "denn", "grund", "grund:"}   # a reason starts at one of these words
UI_WORDS = [(r"^kopier", "link"), (r"^einf[üu]g", "link"), (r"^analysier", "analysieren")]


def mentions(s: Sentence, f: Facts) -> list[tuple[float, str]]:
    """(time, fact) for every fact that is said in this sentence, at the moment its word is spoken."""
    vals = fact_values(f)
    out, used = [], set()
    for w in s.words:
        wt = w.text.lower().strip(".,!?:;")
        for name, spellings in vals.items():
            if name in used or name not in f.seen:
                continue
            if any(sp and (wt == sp.lower() or wt.startswith(sp.lower())) for sp in spellings):
                out.append((w.start, name))
                used.add(name)
    for fo in s.focus:  # reasons / verdict / UI targets: from the start of the sentence …
        if fo not in used and (fo in f.seen or fo in UI_TARGETS):
            t = s.start
            if fo.startswith("grund:") and out:   # … or, after the score, where "weil …" begins
                t = next((w.start for w in s.words if w.start > out[-1][0] and
                          w.text.lower().strip(".,:!?") in REASON_START), t)
            out.append((t, fo))
            used.add(fo)
    if s.kind == "eingabe":   # "Link kopieren, … einfügen, analysieren": cut on every step
        last = None
        for w in s.words:
            wt = w.text.lower().strip(".,:!?")
            for pat, target in UI_WORDS:
                if re.search(pat, wt) and target != last:
                    out.append((w.start, target))
                    last = target
    return sorted(out)


def find_ui(clips: list[Clip], target: str) -> list[tuple[Clip, Moment, tuple]]:
    pat = UI_TARGETS[target]
    hits = []
    for c in clips:
        for m in c.moments:
            for it in m.items:
                if re.search(pat, norm(it.text)):
                    hits.append((c, m, it.box))
                    break
    return hits


# --- planning -----------------------------------------------------------------------------
class Planner:
    def __init__(self, clips: list[Clip], facts: Facts, seed: int, zoom: bool = True):
        self.clips, self.facts, self.rng, self.zoom = clips, facts, random.Random(seed), zoom
        self.used: dict[str, list[tuple[float, float]]] = {c.path: [] for c in clips}
        self.by_path = {c.path: c for c in clips}
        self.story_pos = {c.path: 0.0 for c in clips}   # prefer moving forward through a clip like a real demo

    def overlap(self, clip: Clip, a: float, b: float) -> float:
        return sum(max(0.0, min(b, y) - max(a, x)) for x, y in self.used[clip.path])

    def window_score(self, clip: Clip, a: float, d: float, kind: str) -> float:
        ms = [m for m in clip.moments if a <= m.t < a + d] or [min(clip.moments, key=lambda m: abs(m.t - a))]
        right = sum(1 for m in ms if kind in ("any", m.kind)) / len(ms)
        sharp = np.median([m.sharp for m in ms])
        return right * 3 + min(sharp, 400) / 400 - 4 * self.overlap(clip, a, a + d) / d

    def place(self, clip: Clip, t: float, d: float) -> float:
        """Start time in the clip so that moment t is visible right at the beginning, within bounds."""
        a = max(0.0, t - min(0.3, d * 0.2))
        return max(0.0, min(a, clip.duration - d - 0.05))

    def best_for_kind(self, kind: str, d: float, text: str = "") -> tuple[Clip, float]:
        cands = []
        txt_emb = None
        if text and vision.available() and any(c.embeddings is not None for c in self.clips):
            try:
                txt_emb = vision.embed_texts([f"Bild: {text}"])[0]
            except Exception:
                txt_emb = None
        for c in self.clips:
            for a in np.arange(0, max(0.01, c.duration - d), STEP):
                s = self.window_score(c, float(a), d, kind)
                s += 0.6 if a >= self.story_pos[c.path] - 1 else -0.4   # story order
                if txt_emb is not None and c.embeddings is not None:
                    m = min(c.moments, key=lambda m: abs(m.t - a))
                    if m.emb >= 0:
                        s += 2.0 * float(c.embeddings[m.emb] @ txt_emb)
                cands.append((s, c, float(a)))
        cands.sort(key=lambda x: -x[0])
        top = cands[:6] if cands else []
        if not top:
            raise ValueError("Keine passenden Clips gefunden.")
        # variations: pick among the best few (weighted), not always the single best
        weights = np.exp((np.array([x[0] for x in top]) - top[0][0]) * 2.0)
        _, clip, a = top[self.rng.choices(range(len(top)), weights=weights)[0]]
        return clip, a

    def shot_for_focus(self, name: str, d: float) -> tuple[Clip, float, tuple | None]:
        if name in UI_TARGETS:
            hits = find_ui(self.clips, name)
            if hits:
                hits.sort(key=lambda h: self.overlap(h[0], h[1].t, h[1].t + d))
                c, m, box = self.rng.choice(hits[:3])
                return c, self.place(c, m.t, d), box
            return (*self.best_for_kind("eingabe", d), None)
        seen = self.facts.seen.get(name)
        clip = self.by_path.get(seen.clip) if seen else None
        if clip is None:
            return (*self.best_for_kind("ergebnis", d), None)
        # other moments where the same text is visible (more variety than always the first sighting)
        key = norm(next((it.text for m in clip.moments if abs(m.t - seen.t) < 0.01 for it in m.items
                         if it.box == seen.box), ""))[:14]
        options = [(clip, seen.t, seen.box)]
        if key:
            for c in self.clips:
                for m in c.moments:
                    for it in m.items:
                        if norm(it.text)[:14] == key and abs(m.t - seen.t) > 0.9:
                            options.append((c, m.t, it.box))
                            break
        options.sort(key=lambda o: self.overlap(o[0], o[1], o[1] + d))
        c, t, box = self.rng.choice(options[:3])
        return c, self.place(c, t, d), box

    def make(self, clip: Clip, a: float, start: float, d: float, box, why: str) -> Shot:
        a = max(0.0, min(a, clip.duration - d - 0.05))
        self.used[clip.path].append((a, a + d))
        self.story_pos[clip.path] = max(self.story_pos[clip.path], a)
        if not self.zoom:
            z = 1.0
        elif box:
            bw = box[2] - box[0]
            z = float(np.clip(0.75 / max(bw, 0.05), 1.15, 2.1))   # the thing fills ~75 % of the width
        else:
            z = self.rng.choice([1.0, 1.06, 1.1])
        m = min(clip.moments, key=lambda m: abs(m.t - a - min(d, 1.0) / 2))
        return Shot(clip, a, start, d, box, z, why, m.kind)


def plan(sentences: list[Sentence], clips: list[Clip], facts: Facts, seed: int, total: float,
         zoom: bool = True) -> list[Shot]:
    p = Planner(clips, facts, seed, zoom)
    shots: list[Shot] = []
    have = {m.kind for c in clips for m in c.moments}
    for s in sentences:   # e.g. no recording of the "Alternative" page -> show the analysis result instead
        if s.kind not in have and s.kind != "any":
            s.kind = "ergebnis" if "ergebnis" in have else "any"
    for i, s in enumerate(sentences):
        s_end = sentences[i + 1].start if i + 1 < len(sentences) else total
        cuts = [(s.start, None)] + [(t, name) for t, name in mentions(s, facts) if t - s.start > 0.25]
        first = mentions(s, facts)
        if first and first[0][0] - s.start <= 0.25:
            cuts[0] = (s.start, first[0][1])
        # merge cuts that are too close
        merged = []
        for t, name in cuts:
            if merged and t - merged[-1][0] < MIN_SHOT:
                merged[-1] = (merged[-1][0], merged[-1][1] or name)
            else:
                merged.append((t, name))
        for k, (t, name) in enumerate(merged):
            end = merged[k + 1][0] if k + 1 < len(merged) else s_end
            # long stretches get extra cuts
            n = max(1, int(np.ceil((end - t) / MAX_SHOT)))
            for j in range(n):
                a0 = t + (end - t) * j / n
                d = (end - t) / n
                if name and j == 0:
                    clip, src, box = p.shot_for_focus(name, d)
                    shots.append(p.make(clip, src, a0, d, box, f"zeigt {name.split(':')[0]}"))
                else:
                    clip, src = p.best_for_kind(s.kind, d, s.text)
                    shots.append(p.make(clip, src, a0, d, None, f"passend: {s.kind}"))
    return shots
