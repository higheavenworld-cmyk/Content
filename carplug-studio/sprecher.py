"""Voice-over window: type text -> your voice -> download as MP3/WAV. Usable on its own (Voiceover-Starten.bat)
or as its own page inside CarPlug Studio (http://127.0.0.1:7860/sprache)."""
from __future__ import annotations

import queue
import re
import threading
import time

import gradio as gr

from studio import voice
from studio.config import OUTPUT_DIR, load_settings

VO_DIR = OUTPUT_DIR / "voiceover"


def _run(fn, *args):
    q: queue.Queue = queue.Queue()
    box: dict = {}

    def work():
        try:
            box["r"] = fn(lambda m: q.put(str(m)), *args)
        except Exception as e:
            box["e"] = e
        q.put(None)

    threading.Thread(target=work, daemon=True).start()
    lines = []
    while True:
        try:
            m = q.get(timeout=0.8)
        except queue.Empty:
            yield "\n".join(lines[-50:]), None
            continue
        if m is None:
            break
        lines.append(m)
        yield "\n".join(lines[-50:]), None
    if "e" in box:
        lines.append(f"❌ {box['e']}")
    yield "\n".join(lines[-50:]), box.get("r")


def recent_files() -> list[str]:
    files = sorted(VO_DIR.glob("*.*"), key=lambda p: p.stat().st_mtime, reverse=True) if VO_DIR.exists() else []
    return [str(p) for p in files if p.suffix in (".mp3", ".wav")][:20]


def speak(text, vname, lang, style, speed, sound, room_amt, fmt, filename):
    if not (text or "").strip():
        yield "Bitte Text eingeben.", gr.skip(), gr.skip(), gr.skip()
        return
    VO_DIR.mkdir(parents=True, exist_ok=True)
    base = re.sub(r"[^\w\- ]", "", filename or "").strip() or \
        time.strftime("%Y-%m-%d_%H-%M-%S_") + re.sub(r"\W+", "-", text[:24].lower()).strip("-")
    out = VO_DIR / f"{base}.{fmt}"

    def job(log):
        return str(voice.text_to_speech(text, vname or voice.default_voice(), out, voice.LANGUAGES.get(lang, "de"),
                                        style, float(speed), log=log, sound=sound, room_amount=float(room_amt)))

    for log, res in _run(job):
        if res:
            yield log + f"\n✅ Fertig: {out.name}", res, gr.update(value=res, visible=True), recent_files()
        else:
            yield log, gr.skip(), gr.skip(), gr.skip()


def build(standalone: bool = True) -> None:
    """Builds the voice-over UI into the current Blocks/page."""
    s = load_settings()
    gr.Markdown("## 🗣️ Voice-Over – Text zu Sprache\nText eingeben → in deiner Stimme sprechen lassen → herunterladen "
                "und überall verwenden. Leerzeile = längere Pause.")
    with gr.Row():
        with gr.Column(scale=3):
            text = gr.Textbox(lines=12, label="Text", placeholder="Hier dein Voice-Over-Text…")
            chars = gr.Markdown("0 Zeichen")
        with gr.Column(scale=2):
            vname = gr.Dropdown(voice.list_voices(), value=voice.default_voice() or None, label="Stimme")
            lang = gr.Dropdown(list(voice.LANGUAGES), value="Deutsch", label="Sprache")
            style = gr.Dropdown(list(voice.STYLES), value=s.get("style") if s.get("style") in voice.STYLES
                                else "Natürlich", label="Stil")
            speed = gr.Slider(0.8, 1.3, value=1.0, step=0.05, label="Tempo (1,0 = natürlich)")
            sound = gr.Radio(voice.SOUNDS, value=s.get("klang") if s.get("klang") in voice.SOUNDS else voice.SOUNDS[0],
                             label="Klang", info="Handy im Zimmer = klingt wie live mit dem Handy aufgenommen")
            room_amt = gr.Slider(0, 1, value=float(s.get("raum", 0.5)), step=0.1, label="Abstand & Raumklang (0 = nah, 1 = weit weg)")
            fmt = gr.Radio(["mp3", "wav"], value="mp3", label="Format")
            filename = gr.Textbox(label="Dateiname (optional)", placeholder="z. B. audi-a5-voiceover")
            go = gr.Button("🗣️ Sprechen", variant="primary", size="lg")
    audio = gr.Audio(label="Anhören", type="filepath")
    dl = gr.DownloadButton("⬇️ Datei herunterladen", visible=False, variant="primary")
    log = gr.Textbox(label="Fortschritt", lines=3)
    with gr.Accordion("Zuletzt erstellt", open=False):
        files = gr.Files(value=recent_files(), label=f"Alle Voice-Overs liegen auch im Ordner {VO_DIR}")
    text.change(lambda t: f"{len(t or '')} Zeichen · ca. {len((t or '').split()) / 2.6:.0f} s", text, chars)
    go.click(speak, [text, vname, lang, style, speed, sound, room_amt, fmt, filename], [log, audio, dl, files])


def page() -> gr.Blocks:
    with gr.Blocks(title="CarPlug Voice-Over") as demo:
        build()
    return demo


if __name__ == "__main__":
    page().queue().launch(inbrowser=True, server_name="127.0.0.1", server_port=7861, allowed_paths=[str(OUTPUT_DIR)])
