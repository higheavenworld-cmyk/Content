"""Clips -> facts -> script -> your voice -> edit -> finished video (+ posting text). One or many variations."""
from __future__ import annotations

import json
import re
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import clips as cliplib
from . import edit, render, voice, writer
from .config import BRAND_HASHTAGS, LENGTHS, OUTPUT_DIR, WORK_DIR, load_settings
from .facts import Facts


@dataclass
class Result:
    video: Path
    script: writer.Script
    seconds: float
    info: str


def pauses(script: writer.Script, spoken: list, rng: np.random.Generator) -> list[float]:
    """Inside a paragraph the voice keeps its own natural pauses; between paragraphs a short breath."""
    out = []
    for i, sp in enumerate(spoken):
        p = sp.pause_after
        if p > 0:
            p += float(rng.uniform(0, 0.08))
            if i + 1 < len(script.lines) and script.lines[i + 1].role == "cta":
                p += 0.1
        out.append(p)
    return out


def make_video(script: writer.Script, clips: list[cliplib.Clip], facts: Facts, seed: int, settings: dict | None = None,
               log=print, name_hint: str = "") -> Result:
    s = settings or load_settings()
    t0 = time.time()
    work = WORK_DIR / f"job_{int(time.time() * 1000)}"
    work.mkdir(parents=True, exist_ok=True)
    try:
        vname = s.get("voice") or voice.default_voice()
        spoken = voice.ENGINE.speak_sentences([l.text for l in script.lines], vname, s.get("language", "de"),
                                              s.get("style", "Natürlich"), seed=seed, log=log)
        voice.ENGINE.unload_if_cpu()   # free the voice model (~7 GB on CPU) before sound and picture work
        speed = float(s.get("speed", 1.0))
        rng = np.random.default_rng(seed)
        sr = spoken[0].sr
        parts, words, sentences, t = [], [], [], 0.12
        parts.append(np.zeros(int(sr * 0.12), np.float32))
        for line, sp, pause in zip(script.lines, spoken, pauses(script, spoken, rng)):
            sw = [voice.Word(w.text, (t + w.start) / speed, (t + w.end) / speed) for w in sp.words]
            sentences.append(edit.Sentence(line.text, line.kind, line.focus, t / speed, (t + sp.seconds) / speed, sw))
            words += sw
            parts += [sp.audio, np.zeros(int(sr * pause), np.float32)]
            t += sp.seconds + pause
        total = t / speed + 0.35
        raw = work / "stimme_roh.wav"
        voice.write_wav(raw, np.concatenate(parts), sr)
        polished = work / "stimme.wav"
        voice.studio_sound(raw, polished, speed, voice=vname, sound=s.get("klang", voice.SOUNDS[0]),
                           room_amount=float(s.get("raum", 0.5)), seed=seed)
        log("✂️ KI wählt zu jedem Satz die passende Stelle aus deinen Clips…")
        shots = edit.plan(sentences, clips, facts, seed, total, zoom=bool(s.get("zoom", True)))
        mixed = work / "ton.wav"
        render.mix_audio(polished, shots, total, mixed, float(s.get("clip_sound", 0)), float(s.get("music_volume", 0)),
                         seed)
        stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        slug = re.sub(r"\W+", "-", (name_hint or facts.auto or "video").lower()).strip("-")[:30]
        out = OUTPUT_DIR / f"{stamp}_{slug}_v{seed % 100000}.mp4"
        render.render(shots, words, mixed, total, out, s.get("caption_style"), float(s.get("caption_pos", 0.75)), seed,
                      log, overlay=str(s.get("overlay_text", "")), overlay_pos=float(s.get("overlay_pos", 0.636)))
        writer.remember(script)
        post = posting_text(script, facts, seed)
        out.with_suffix(".txt").write_text(post, encoding="utf-8")
        out.with_suffix(".json").write_text(json.dumps({
            "seed": seed, "skript": [l.text for l in script.lines],
            "schnitt": [{"clip": Path(x.clip.path).name, "von": round(x.src_start, 2), "bei": round(x.start, 2),
                         "dauer": round(x.duration, 2), "warum": x.reason} for x in shots]},
            ensure_ascii=False, indent=2), encoding="utf-8")
        info = f"{out.name} · {total:.0f} s · fertig in {time.time() - t0:.0f} s"
        log("✅ " + info)
        return Result(out, script, total, info)
    finally:
        shutil.rmtree(work, ignore_errors=True)


CAPTION_LIMIT = 100   # YouTube Shorts title limit – the same text then also works on TikTok and Instagram


def ylen(text: str) -> int:
    """Length as YouTube may count it – an emoji to be safe as 2 characters."""
    return len(text) + sum(1 for ch in text if ord(ch) > 0xFFFF)


def short_caption(f: Facts, seed: int) -> str:
    """Low-key caption with the facts and a question, never longer than CAPTION_LIMIT (hashtags included)."""
    import random
    rng = random.Random(seed)
    car = f.auto or "dieses Auto"
    price = f"{f.preis} €" if f.preis else ""
    km = ""
    if f.km:
        n = int(re.sub(r"\D", "", f.km))
        km = f"{n // 1000}.000 km" if n >= 10000 else f.km + " km"
    score = f"{f.score}/100" if f.score else ""
    q = rng.choice(["Hättet ihr ihn gekauft?", "Hättet ihr zugeschlagen?", "Würdet ihr kaufen?", "Kaufen oder lassen?"])
    texts = []
    good = (f.score_int() or 0) >= 70   # "nur 78" would sound wrong for a good car
    if score and price:
        texts += [f"{car} für {price} – {'starke' if good else 'nur'} {score}/100 {'🔥' if good else '😬'} {q}",
                  f"{score} für einen {car} für {price} 👀 {q}"]
    if score and km and not good:
        texts += [f"{car} mit {km} – nur {score} 😬 {q}"]
    alt = f.alt_summary()
    if alt["identisch"] and alt["anzahl"] >= 2 and alt["km_min"]:
        n = int(re.sub(r"\D", "", alt["km_min"]))
        less = f"{n // 5000 * 5}.000" if n >= 20000 else alt["km_min"]
        texts += [f"{car} für {price} – es gibt {alt['anzahl']} identische mit über {less} km weniger 👀"
                  .replace(" für  –", " –")] * 2   # the strongest hook, so more likely
    elif f.alternative:
        texts += [f"{car} für {price}: Es gibt was Besseres 👀 {q}".replace(" für :", ":")]
    texts += [f"Guter Deal oder Falle? {car}{' für ' + price if price else ''} 👀"]
    text = rng.choice(texts)
    if ylen(text) > CAPTION_LIMIT - 12 and text.endswith(q):   # room for at least one hashtag: drop the question
        text = text[:-len(q)].rstrip()
    if ylen(text) > CAPTION_LIMIT:
        text = text[:CAPTION_LIMIT - 3].rsplit(" ", 1)[0] + "…"
    tags = []
    if f.auto:
        tags.append("#" + re.sub(r"\W", "", f.auto.split()[0].lower()))
    tags += ["#autokauf", "#gebrauchtwagen", "#carplug", "#autocheck", "#shorts", "#fyp"]
    out = text
    for t in dict.fromkeys(tags):   # as many hashtags as fit
        if ylen(out) + 1 + len(t) <= CAPTION_LIMIT:
            out += " " + t
    return out


def posting_text(script: writer.Script, f: Facts, seed: int = 0) -> str:
    cap = short_caption(f, seed)
    return (f"Caption ({ylen(cap)}/{CAPTION_LIMIT} Zeichen – passt als YouTube-Shorts-Titel, für TikTok und "
            f"Instagram):\n{cap}\n\n---\nSkript:\n{script.text}\n")


def batch(clips: list[cliplib.Clip], facts: Facts, count: int, wishes: str = "", own_script: str = "",
          length: str | None = None, use_ai: bool = False, log=print, stop=lambda: False):
    """Make `count` different videos. Yields each Result as soon as it is ready."""
    s = load_settings()
    target = LENGTHS.get(length or s.get("length"), 40)
    base = int(time.time()) % 1_000_000
    for i in range(count):
        if stop():
            log("⏹️ Angehalten.")
            return
        seed = base + i * 104729
        log(f"━━━ Video {i + 1}/{count} ━━━")
        if own_script.strip():
            script = writer.from_text(own_script, facts)
            script.seed = seed
            script.caption = script.caption or (writer._pick(__import__("random").Random(seed), writer.CAPTION,
                                                             writer._values(facts)) or "")
        else:
            script = writer.fresh(facts, seed, target, wishes, use_ai)
        yield make_video(script, clips, facts, seed, s, log)
