"""The edit: for every sentence (and every fact mentioned in it) pick the clip moment that shows exactly that.

- The recordings run forward like one continuous take (recording order, no jumping back and forth).
- A fact that is said ("38", "7.990 Euro") -> cut forward at that word to where it is visible, zoom in on it.
- Otherwise the footage keeps playing; if the scene does not fit (e.g. still the listing while the result is
  talked about) it cuts forward to the next scene of the right kind.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass

import numpy as np

from .clips import Clip, Moment, norm
from .facts import Facts
from .voice import Word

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
    rate: float = 1.0          # playback speed of the footage (< 1 = gently slowed down to hold a picture)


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
    if s.kind not in ("inserat", "any"):
        # car, price, km and year belong to the listing: said again later ("Und mit 11.990 Euro liegt er im
        # Marktwert …", "… den gleichen Golf GTI") they must not pull the picture to another card or page
        vals = {k: v for k, v in vals.items() if k not in ("auto", "preis", "km", "baujahr", "ps")}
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
# Like the original video: ONE recording that keeps running forward. The clips are put in recording order
# (file name) on one timeline; a "cursor" plays through it. When a fact is said, the edit cuts FORWARD to where
# it is visible (and zooms in); otherwise the footage simply keeps playing. It never goes back – except once
# for the closing "Link kopieren, einfügen …" scene, which shows the input steps again from the start.
CONTINUE_MAX = 4.5   # a continuous stretch gets a soft punch-in cut after this many seconds (same footage flows on)
LEAD = 0.3           # a jump lands this long before the thing becomes visible


class Planner:
    def __init__(self, clips: list[Clip], facts: Facts, seed: int, zoom: bool = True):
        self.clips = sorted(clips, key=lambda c: c.name.lower())   # recording order
        self.facts, self.rng, self.zoom = facts, random.Random(seed), zoom
        self.index = {c.path: i for i, c in enumerate(self.clips)}
        self.by_path = {c.path: c for c in self.clips}
        self.used: dict[str, list[tuple[float, float]]] = {c.path: [] for c in self.clips}
        self.cur = (0, 0.0)          # (clip number, seconds) – where the footage is playing now
        self.rewound = False
        self.values = fact_values(facts)
        # things that must never be on screen (e.g. an alternative that does not fit: "10.900 | sportsvan | 125PS")
        self.hide = [norm(x) for x in (facts.alt_ausblenden or "").split("|") if len(norm(x)) >= 3]

    def dirty(self, clip: Clip, t: float) -> bool:
        if not self.hide:
            return False
        m = min(clip.moments, key=lambda m: abs(m.t - t))
        return abs(m.t - t) < 0.6 and any(h in m.ntext for h in self.hide)

    def clean_len(self, clip: Clip, a: float, limit: float) -> float:
        """How long the footage from a on stays free of hidden things (0 = something hidden right now)."""
        if not self.hide:
            return limit
        for m in clip.moments:
            if a - 0.25 <= m.t <= a + limit + 0.25 and any(h in m.ntext for h in self.hide):
                return max(0.0, m.t - 0.25 - a)
        return limit

    def next_clean(self, ci: int, a: float, need: float = 1.0) -> tuple[int, float] | None:
        for cj in range(ci, len(self.clips)):
            c = self.clips[cj]
            for m in c.moments:
                if (cj > ci or m.t > a) and self.clean_len(c, m.t, need) >= need:
                    return cj, m.t
        return None

    # -- timeline helpers
    def ahead(self, ci: int, t: float, slack: float = 0.2) -> bool:
        return ci > self.cur[0] or (ci == self.cur[0] and t >= self.cur[1] - slack)

    def share(self, clip: Clip, a: float, d: float, kind: str) -> float:
        """Share of the window [a, a+d] that shows this kind."""
        if kind == "any":
            return 1.0
        ms = [m for m in clip.moments if a <= m.t < a + d] or [min(clip.moments, key=lambda m: abs(m.t - a))]
        return sum(1 for m in ms if m.kind == kind) / len(ms)

    def next_of_kind(self, kind: str, d: float, from_start: bool = False) -> tuple[int, float] | None:
        """First place at/after the cursor where `kind` is on screen for most of d seconds."""
        need = min(d, 2.0)
        for ci, c in enumerate(self.clips):
            for m in c.moments:
                if not from_start and not self.ahead(ci, m.t, 0.0):
                    continue
                if m.kind == kind and self.share(c, m.t, need, kind) >= 0.6:
                    return ci, m.t
        return None

    def sightings(self, name: str) -> list[tuple[int, float, tuple, str]]:
        """Every (clip, time, box, kind) where this fact / button is readable."""
        out = []
        if name in UI_TARGETS:
            for c, m, box in find_ui(self.clips, name):
                out.append((self.index[c.path], m.t, box, m.kind))
            return out
        pats = [norm(v) for v in self.values.get(name, []) if len(norm(v)) >= 2]
        seen = self.facts.seen.get(name)
        if seen and seen.clip in self.by_path:
            clip = self.by_path[seen.clip]
            key = norm(next((it.text for m in clip.moments if abs(m.t - seen.t) < 0.01 for it in m.items
                             if it.box == seen.box), ""))[:14]
            if key:
                pats.append(key)
            out.append((self.index[seen.clip], seen.t, seen.box,
                        min(clip.moments, key=lambda m: abs(m.t - seen.t)).kind))
        if name == "auto":   # the model name alone ("316d") is a weak hint; keep it to the listing
            pats = [x for x in pats if len(x) >= 3]
        for ci, c in enumerate(self.clips):
            for m in c.moments:
                for it in m.items:
                    t = norm(it.text)
                    if any(x and (t == x or (len(x) >= 4 and x in t)) for x in pats):
                        out.append((ci, m.t, it.box, m.kind))
                        break
        return out

    # -- shots
    def make(self, ci: int, a: float, start: float, d: float, box, why: str, punch: bool = False,
             rate: float = 1.0) -> Shot:
        clip = self.clips[ci]
        a = max(0.0, min(a, clip.duration - 0.05))
        self.used[clip.path].append((a, a + d * rate))
        self.cur = (ci, a + d * rate)
        if not self.zoom:
            z = 1.0
        elif box:
            bw = box[2] - box[0]
            z = float(np.clip(0.75 / max(bw, 0.05), 1.15, 2.1))   # the thing fills ~75 % of the width
        elif punch:
            z = self.rng.choice([1.08, 1.12])
        else:
            z = self.rng.choice([1.0, 1.0, 1.04])
        m = min(clip.moments, key=lambda m: abs(m.t - a - min(d, 1.0) / 2))
        return Shot(clip, a, start, d, box, z, why, m.kind, rate)

    def play(self, start: float, d: float, why: str, box=None, first_punch: bool = False) -> list[Shot]:
        """Keep the footage running from the cursor for d seconds (into the next recording when one ends)."""
        shots, t, left, k = [], start, d, 0
        while left > 0.02:
            ci, a = self.cur
            clip = self.clips[ci]
            room = clip.duration - 0.05 - a
            if room < min(MIN_SHOT, left):
                if ci + 1 < len(self.clips):
                    self.cur = (ci + 1, 0.0)
                    continue
                self.cur = (ci, max(0.0, clip.duration - 0.05 - left))   # end of all footage: hold the last part
                room = left
            piece = min(left, room) if box is not None else min(left, room, CONTINUE_MAX)   # zoomed: no break
            if left - piece < MIN_SHOT and room >= left:
                piece = left
            rate = 1.0
            clean = self.clean_len(clip, a, max(piece, left))
            if box is not None and k == 0 and self.hide and clean < left and clean >= min(1.5, left):
                piece = min(left, clean / 0.55)          # the whole sentence on the good part, gently slowed
            if clean < piece:   # something that must not be seen comes into view
                if box is not None and k == 0 and clean >= min(1.5, piece):
                    rate = max(0.55, clean / piece)          # hold the good part a little longer (slow motion)
                    if clean / piece < 0.55:
                        piece = clean / 0.55
                elif clean >= MIN_SHOT:
                    piece = clean                            # cut before it appears
                else:                                        # skip forward past it
                    nxt = self.next_clean(ci, a)
                    if nxt is None:
                        piece = max(piece, 0.3)
                    else:
                        self.cur = nxt
                        continue
            shots.append(self.make(self.cur[0], self.cur[1], t, piece, box if k == 0 else None, why,
                                   punch=(k % 2 == 1) or (k == 0 and first_punch), rate=rate))
            t, left, k = t + piece, left - piece, k + 1
        return shots

    def jump_to(self, ci: int, t: float, d: float = 0.0):
        """Cut to just before t – a bit earlier if the recording would end before the d seconds are over."""
        a = min(t - LEAD, self.clips[ci].duration - 0.05 - d)
        if ci == self.cur[0] and self.cur[1] <= t:
            a = max(a, self.cur[1])
        self.cur = (ci, max(0.0, a))

    def focus(self, name: str, kind: str, start: float, d: float) -> list[Shot]:
        hits = [h for h in self.sightings(name) if not self.dirty(self.clips[h[0]], h[1])]
        ahead = [h for h in hits if self.ahead(h[0], h[1])]
        # the listing part (hook / intro) only shows listing footage when there is some
        if kind in ("inserat", "eingabe") and any(h[3] == kind for h in ahead):
            ahead = [h for h in ahead if h[3] == kind]
        if kind == "eingabe" and not self.rewound and not any(h[3] == kind for h in ahead):
            back = [h for h in hits if h[3] == kind]   # the one allowed rewind: back to the input steps
            if back or not ahead:
                ahead = back or hits
                self.rewound = bool(ahead)
        if not ahead:
            return self.flow(kind, start, d, f"läuft weiter ({name.split(':')[0]} schon gezeigt)")
        ahead.sort(key=lambda h: (h[0], h[1]))
        ci, t, box, _ = ahead[0]
        # still on screen right now (or just ahead)? then don't cut, just zoom in
        if ci == self.cur[0] and t - self.cur[1] < 1.2:
            return self.play(start, d, f"zeigt {name.split(':')[0]}", box)
        self.jump_to(ci, t, d)
        return self.play(start, d, f"zeigt {name.split(':')[0]}", box)

    def flow(self, kind: str, start: float, d: float, why: str = "") -> list[Shot]:
        ci, a = self.cur
        clip = self.clips[ci]
        if self.share(clip, a, min(d, 2.0), kind) < 0.4:   # wrong scene here: jump forward to the right one
            nxt = self.next_of_kind(kind, d)
            if nxt is None and kind == "eingabe" and not self.rewound:
                nxt = self.next_of_kind(kind, d, from_start=True)
                self.rewound = nxt is not None
            if nxt:
                self.jump_to(*nxt, d)
                return self.play(start, d, why or f"weiter zu: {kind}")
        return self.play(start, d, why or f"läuft weiter: {kind}")

    def opening(self, kind: str):
        """Start where the first scene of this kind begins (a little later for some seeds: variations)."""
        nxt = self.next_of_kind(kind, 2.0, from_start=True) or (0, 0.0)
        c = self.clips[nxt[0]]
        self.cur = (nxt[0], min(nxt[1] + self.rng.choice([0.0, 0.0, 0.5, 1.0]), max(0.0, c.duration - 3)))


def plan(sentences: list[Sentence], clips: list[Clip], facts: Facts, seed: int, total: float,
         zoom: bool = True) -> list[Shot]:
    p = Planner(clips, facts, seed, zoom)
    shots: list[Shot] = []
    have = {m.kind for c in clips for m in c.moments}
    for s in sentences:   # e.g. no recording of the "Alternative" page -> show the analysis result instead
        if s.kind not in have and s.kind != "any":
            s.kind = "ergebnis" if "ergebnis" in have else "any"
    if sentences:
        p.opening(sentences[0].kind if sentences[0].kind != "any" else "inserat")
    for i, s in enumerate(sentences):
        s_end = sentences[i + 1].start if i + 1 < len(sentences) else total
        start = 0.0 if i == 0 else s.start   # the picture is there from the first frame
        ms = mentions(s, facts)
        cuts = [(start, None)] + [(t, name) for t, name in ms if t - s.start > 0.25]
        if ms and ms[0][0] - s.start <= 0.25:
            cuts[0] = (start, ms[0][1])
        merged = []   # cuts that are too close become one
        for t, name in cuts:
            if merged and t - merged[-1][0] < MIN_SHOT:
                merged[-1] = (merged[-1][0], merged[-1][1] or name)
            else:
                merged.append((t, name))
        for k, (t, name) in enumerate(merged):
            end = merged[k + 1][0] if k + 1 < len(merged) else s_end
            if end - t < 0.05:
                continue
            new = p.focus(name, s.kind, t, end - t) if name else p.flow(s.kind, t, end - t)
            for sh in new:   # the same footage running on with the same zoom is one shot, not a cut
                prev = shots[-1] if shots else None
                if (prev and prev.clip is sh.clip and prev.rate == sh.rate == 1.0
                        and abs(prev.src_start + prev.duration - sh.src_start) < 0.05
                        and (sh.focus == prev.focus or sh.reason == prev.reason
                             or sh.focus is None and prev.focus is not None and sh.duration < 1.5)):
                    prev.duration += sh.duration
                else:
                    shots.append(sh)
    clean = []   # a flash of a few frames looks like a glitch: the shot before simply runs on a little longer
    for sh in shots:
        if clean and sh.duration < 0.25:
            clean[-1].duration += sh.duration
        else:
            clean.append(sh)
    return clean
