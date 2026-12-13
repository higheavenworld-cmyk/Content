"""Paths, look and user settings for CarPlug Studio."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
CLIPS_DIR = ROOT / "clips"          # your own recordings (phone filming the laptop etc.)
VOICES_DIR = ROOT / "stimmen"       # your voice samples – never uploaded to the (public) repository
MUSIC_DIR = ROOT / "musik"          # optional background music (your own / royalty-free files)
OUTPUT_DIR = ROOT / "ausgabe"
WORK_DIR = ROOT / ".arbeit"
CACHE_DIR = ROOT / ".modelle"
SETTINGS_FILE = ROOT / "einstellungen.json"
HISTORY_FILE = ROOT / "verlauf.json"  # fingerprints of scripts already made, so no variant repeats

W, H, FPS = 1080, 1920, 30
FONT_CAPTION = FONTS / "Montserrat-ExtraBold.ttf"
FONT_CAPTION_CAPS = FONTS / "Montserrat-Black.ttf"     # UPPERCASE one-word captions (newest example)
FONT_OVERLAY = FONTS / "Montserrat-SemiBold.ttf"       # small permanent "Webseite: carplug.online"
BRAND_HASHTAGS = ["#carplug", "#autokauf", "#gebrauchtwagen", "#auto"]

SCRIPT_STYLES = ["Neu (wie Audi-Beispiel)", "Klassisch (wie BMW-Beispiel)", "Gemischt"]

LENGTHS = {"Kurz (~30 s)": 26, "Normal (~40 s)": 40, "Lang (~50 s)": 56}

CAPTION_STYLES = [
    "Ein Wort, GROSS (wie neues Beispiel)",
    "Ein Wort, weiß (wie BMW-Beispiel)",
    "Ein Wort, Schlüsselwörter rot",
    "2–3 Wörter, aktives Wort gelb",
    "Keine Untertitel",
]

DEFAULT_SETTINGS = {
    "voice": "",                          # default voice (empty = newest)
    "language": "de",
    "style": "Lebendig",                 # lively like your real recording (flatter takes lose, see voice.py)
    "speed": 1.0,                         # natural pace of your voice sample
    "klang": "Handy im Zimmer (wie Original)",   # or "Sauber (Studio)"
    "raum": 0.5,                          # room reverb (0 = none, 1 = clearly audible) – 0.5 = phone on the table, sounds live
    "caption_style": CAPTION_STYLES[0],
    "caption_pos": 0.75,                  # vertical position of captions (0 = top, 1 = bottom)
    "overlay_text": "",                   # optional small permanent line, e.g. "Webseite: …" (empty = off)
    "overlay_pos": 0.636,
    "script_style": "Neu (wie Audi-Beispiel)",
    "length": "Normal (~40 s)",
    "zoom": True,                         # slowly push in on what is being talked about
    "clip_sound": 0.0,                    # original sound of the clips under the voice (0 = off)
    "music_volume": 0.0,                  # background music from the folder `musik` (0 = off)
    "ollama_model": "qwen2.5:7b",         # optional local AI for free-form instructions
    "ollama_url": "http://localhost:11434",
    # pronunciation: written = spoken (captions keep the written word). English words like CarPlug, Deal, Score,
    # Smart-Repair are spoken correctly as they are written – a German-style respelling makes them sound worse.
    "aussprache": "",
}


def load_settings() -> dict:
    data = dict(DEFAULT_SETTINGS)
    try:
        data.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    if data.get("overlay_text") == "Webseite: carplug.online":   # old default – too much like an ad
        data["overlay_text"] = ""
    # old default "CarPlug = Kahr Plagg" made it sound German – CarPlug is now spoken in English as written
    data["aussprache"] = "\n".join(l for l in str(data.get("aussprache", "")).splitlines()
                                   if not re.fullmatch(r"\s*carplug\s*=\s*kahr\s*plagg\s*", l, re.I))
    return data


def save_settings(**changes) -> dict:
    data = load_settings()
    data.update(changes)
    SETTINGS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data


for _d in (CLIPS_DIR, VOICES_DIR, MUSIC_DIR, OUTPUT_DIR, WORK_DIR):
    _d.mkdir(parents=True, exist_ok=True)
