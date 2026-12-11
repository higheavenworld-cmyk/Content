"""CarPlug Studio – your clips + your voice -> endless variations of your TikTok videos. Runs locally, no API costs."""
from __future__ import annotations

import queue
import shutil
import threading
import time
from pathlib import Path

import gradio as gr

from studio import clips as cliplib
from studio import facts as factlib
import sprecher
from studio import pipeline, voice, writer
from studio.config import (CAPTION_STYLES, CLIPS_DIR, LENGTHS, SCRIPT_STYLES, MUSIC_DIR, OUTPUT_DIR, VOICES_DIR, load_settings,
                           save_settings)

CSS = """
.gradio-container {max-width: 1180px !important}
#log textarea {font-family: ui-monospace, Consolas, monospace; font-size: 13px}
"""
_cache: dict = {"key": None, "clips": None}
_stop = threading.Event()


# --- helpers -----------------------------------------------------------------------------------
def library(log=print) -> list[cliplib.Clip]:
    files = cliplib.library_files()
    key = tuple((str(p), p.stat().st_mtime) for p in files)
    if _cache["key"] != key:
        _cache["clips"] = cliplib.load_library(files, log)
        _cache["key"] = key
    return _cache["clips"]


def status_md() -> str:
    v = voice.list_voices()
    n = len(cliplib.library_files())
    parts = [
        f"🎙️ Stimme: **{voice.default_voice()}**" if v else "🎙️ **Noch keine Stimme** – Tab „Stimmen“",
        f"📁 Clips: **{n}**" if n else "📁 **Noch keine Clips** – Tab „Clips“",
        "🤖 Lokale KI (Ollama): an" if writer.ollama_available() else "🤖 Lokale KI: aus (optional)",
    ]
    if not voice.ENGINE.installed():
        parts.append("⚠️ Stimmen-Modul fehlt – Installieren.bat erneut ausführen")
    return " · ".join(parts)


def run_in_thread(fn, *args):
    """Run fn(log, *args) in the background; yields (log text, result or None, done)."""
    q: queue.Queue = queue.Queue()
    lines: list[str] = []
    box: dict = {}

    def log(msg):
        q.put(str(msg))

    def work():
        try:
            box["result"] = fn(log, *args)
        except Exception as e:  # show the problem in the log instead of crashing the UI
            box["error"] = e
        q.put(None)

    threading.Thread(target=work, daemon=True).start()
    while True:
        try:
            item = q.get(timeout=0.8)
        except queue.Empty:
            yield "\n".join(lines[-300:]), None, False
            continue
        if item is None:
            break
        lines.append(time.strftime("%H:%M:%S  ") + item)
        yield "\n".join(lines[-300:]), None, False
    if "error" in box:
        lines.append(f"❌ {box['error']}")
    yield "\n".join(lines[-300:]), box.get("result"), True


# --- tab: create videos ----------------------------------------------------------------------------
def analyse_clicked():
    def job(log):
        cl = library(log)
        f = factlib.detect(cl)
        return cl, f
    for text, res, done in run_in_thread(job):
        if not done:
            yield text, gr.skip(), gr.skip(), gr.skip(), gr.skip()
        elif res is None:
            yield text, gr.skip(), gr.skip(), gr.skip(), gr.skip()
        else:
            cl, f = res
            info = "\n".join(f"- **{c.name}**: {c.summary()}" for c in cl)
            n = writer.variation_count(f)
            info += f"\n\n🔁 Mit diesen Daten sind **über {n:,} verschiedene Skripte** möglich.".replace(",", ".")
            yield text + "\n✅ Erkannt – prüfe die Daten rechts und korrigiere sie bei Bedarf.", f.as_rows(), \
                {k: v for k, v in f.seen.items()}, info, status_md()


def current_facts(rows, seen) -> factlib.Facts:
    rows = rows.values.tolist() if hasattr(rows, "values") else rows
    return factlib.Facts.from_rows(rows or [], dict(seen or {}))


def preview_clicked(rows, seen, wishes, length, use_ai):
    f = current_facts(rows, seen)
    if not f.auto and not f.score:
        return "Erst auf „Clips analysieren“ klicken (oder die Daten von Hand eintragen)."
    seed = int(time.time() * 1000) % 1_000_000
    target = LENGTHS.get(length, 40)
    sc = writer.ollama(f, wishes, target, seed) if use_ai and writer.ollama_available() else \
        writer.generate(f, seed, target, wishes)
    return "\n".join(l.text for l in sc.lines)


def create_clicked(rows, seen, wishes, own, length, count, use_ai):
    _stop.clear()
    f = current_facts(rows, seen)
    made: list[str] = []

    def job(log):
        cl = library(log)
        if not (f.auto or f.score or own.strip()):
            raise ValueError("Keine Daten: erst „Clips analysieren“ klicken oder ein eigenes Skript eintippen.")
        for r in pipeline.batch(cl, f, int(count), wishes, own, length, bool(use_ai), log, _stop.is_set):
            made.append(str(r.video))
        return made

    last = None
    for text, res, done in run_in_thread(job):
        newest = made[-1] if made else None
        video = gr.update(value=newest) if newest and newest != last else gr.skip()
        last = newest or last
        yield text, video, (list(made) or None), status_md()


# --- tab: clips -------------------------------------------------------------------------------------
def clips_md() -> str:
    files = cliplib.library_files()
    if not files:
        return "_Noch keine Clips._"
    out = []
    for p in files:
        out.append(f"- **{p.name}** ({p.stat().st_size / 1e6:.0f} MB)")
    return "\n".join(out) + f"\n\nOrdner: `{CLIPS_DIR}`"


def upload_clips(files):
    for f in files or []:
        src = Path(f if isinstance(f, str) else f.name)
        shutil.copy2(src, CLIPS_DIR / src.name)
    return clips_md(), status_md()


def analyse_library():
    def job(log):
        cl = library(log)
        return "\n".join(f"- **{c.name}** – {c.duration:.0f} s: {c.summary()}" for c in cl)
    for text, res, done in run_in_thread(job):
        yield text, (res if done and res else gr.skip())


def delete_clip(name):
    p = CLIPS_DIR / (name or "")
    if name and p.exists():
        p.unlink()
    return clips_md(), gr.update(choices=[x.name for x in cliplib.library_files()], value=None), status_md()


# --- tab: voices ------------------------------------------------------------------------------------
def voices_md() -> str:
    v = voice.list_voices()
    if not v:
        return "_Noch keine Stimme._ Lade dein Beispielvideo hoch – die Stimme wird automatisch herausgelöst."
    return "\n".join(f"- {'⭐ ' if x == voice.default_voice() else ''}**{x}**" for x in v)


def add_voice(name, media, mic):
    src = media or mic
    if not src:
        yield "Bitte ein Video, eine Audiodatei oder eine Aufnahme auswählen.", gr.skip(), gr.skip(), gr.skip()
        return

    def job(log):
        path = src if isinstance(src, str) else src.name
        return voice.create_voice(name, path, log)
    for text, res, done in run_in_thread(job):
        if done and res:
            p, secs, said = res
            save_settings(voice=p.stem)
            text += f"\n✅ Stimme „{p.stem}“ angelegt ({secs:.0f} s Sprache) und als Standard gesetzt."
            yield text, voices_md(), gr.update(choices=voice.list_voices(), value=p.stem), status_md()
        else:
            yield text, gr.skip(), gr.skip(), gr.skip()


def set_default(name):
    if name:
        save_settings(voice=name)
    return voices_md(), status_md()


def remove_voice(name):
    if name:
        voice.delete_voice(name)
    return voices_md(), gr.update(choices=voice.list_voices(), value=voice.default_voice() or None), status_md()


# --- tab: settings ------------------------------------------------------------------------------------
def save_cfg(style, speed, sound, room_amt, cap, pos, overlay, zoom, clip_vol, music_vol, speak, om, ou):
    save_settings(style=style, speed=float(speed), klang=sound, raum=float(room_amt), caption_style=cap, caption_pos=float(pos), zoom=bool(zoom),
                  overlay_text=overlay.strip(),
                  clip_sound=float(clip_vol), music_volume=float(music_vol), aussprache=speak, ollama_model=om,
                  ollama_url=ou)
    return "✅ Gespeichert."


# --- UI ----------------------------------------------------------------------------------------------
def build_ui() -> gr.Blocks:
    s = load_settings()
    with gr.Blocks(title="CarPlug Studio") as demo:
        gr.Markdown("# 🚗 CarPlug Studio\nDeine Clips + deine Stimme → beliebig viele Varianten. "
                    "Läuft komplett auf deinem PC, **ohne API-Kosten**.")
        with gr.Row():
            status = gr.Markdown(status_md())
            gr.HTML('<a href="/sprache" target="_blank" onclick="window.open(\'/sprache\', \'voiceover\', '
                    '\'width=1100,height=900\'); return false;" style="display:inline-block;padding:10px 18px;'
                    'border-radius:8px;background:#f97316;color:#fff;font-weight:600;text-decoration:none">'
                    '🗣️ Voice-Over-Fenster öffnen (Text zu Sprache + Download)</a>')

        with gr.Tab("🎬 Videos erstellen"):
            with gr.Row():
                with gr.Column(scale=5):
                    analyse_btn = gr.Button("① 🔍 Clips analysieren & Inhalt erkennen", variant="secondary")
                    clip_info = gr.Markdown()
                    wishes = gr.Textbox(label="Wie soll das Video sein? (optional)", lines=2,
                                        placeholder="z. B. kurz und warnend · Frage am Ende · positiv · "
                                                    "hook: Würdet ihr den kaufen? · erwähne Finanzierung möglich")
                    with gr.Accordion("✍️ Eigenes Skript eintippen (statt automatisch)", open=False):
                        own = gr.Textbox(label="Dein Skript – die KI wählt zu jedem Satz die passenden Bilder", lines=7,
                                         placeholder="Einfach Satz für Satz schreiben. Zahlen, die im Clip zu sehen sind "
                                                     "(Preis, Score …), werden beim Sprechen automatisch herangezoomt.")
                        with gr.Row():
                            prev_btn = gr.Button("👀 Automatisches Skript als Vorlage holen")
                    with gr.Row():
                        length = gr.Dropdown(list(LENGTHS), value=s.get("length") if s.get("length") in LENGTHS
                                             else "Normal (~40 s)", label="Länge")
                        sstyle = gr.Dropdown(SCRIPT_STYLES, value=s.get("script_style") if s.get("script_style") in
                                             SCRIPT_STYLES else SCRIPT_STYLES[0], label="Aufbau",
                                             info="Neu = kurz und knackig wie das Audi-Video")
                        count = gr.Slider(1, 100, value=1, step=1, label="Anzahl Videos (jedes anders)")
                    use_ai = gr.Checkbox(False, label="Lokale KI (Ollama) schreibt das Skript frei nach deinen Wünschen "
                                                      "(optional, kostenlos – sonst Vorlagen in deinem Stil)")
                    with gr.Row():
                        go = gr.Button("② 🎬 Videos erstellen", variant="primary", size="lg")
                        stop = gr.Button("⏹️ Stopp", size="lg")
                with gr.Column(scale=4):
                    facts_df = gr.Dataframe(headers=["Was", "Wert"], datatype=["str", "str"], interactive=True,
                                            label="Erkannte Daten (anklicken zum Korrigieren)",
                                            value=factlib.Facts().as_rows(), wrap=True, column_widths=["32%", "68%"])
                    seen = gr.State({})
                    video = gr.Video(label="Neuestes Video", height=520)
            files = gr.Files(label="Alle fertigen Videos dieser Runde (MP4 + Posting-Text liegt im Ordner „ausgabe“)")
            log = gr.Textbox(label="Fortschritt", lines=10, max_lines=18, elem_id="log", autoscroll=True)

            analyse_btn.click(analyse_clicked, None, [log, facts_df, seen, clip_info, status])
            prev_btn.click(preview_clicked, [facts_df, seen, wishes, length, use_ai], own)
            go.click(create_clicked, [facts_df, seen, wishes, own, length, count, use_ai], [log, video, files, status])
            stop.click(lambda: _stop.set() or "⏹️ Wird nach dem aktuellen Video angehalten…", None, clip_info)
            length.change(lambda v: save_settings(length=v) and None, length, None)
            sstyle.change(lambda v: save_settings(script_style=v) and None, sstyle, None)

        with gr.Tab("📁 Clips"):
            gr.Markdown("Lade hier deine **Aufnahmen** hoch (Handy filmt Inserat + CarPlug-Analyse, Auto-Videos …). "
                        "Je mehr Clips, desto mehr verschiedene Videos. Die KI schaut jeden Clip einmal an und merkt "
                        "sich, was wann zu sehen ist.")
            up = gr.File(file_count="multiple", file_types=["video"], label="Clips hinzufügen")
            clip_list = gr.Markdown(clips_md())
            with gr.Row():
                an_btn = gr.Button("🔍 Alle Clips analysieren", variant="primary")
                del_dd = gr.Dropdown([p.name for p in cliplib.library_files()], label="Clip entfernen")
                del_btn = gr.Button("🗑️ Entfernen")
            an_out = gr.Markdown()
            an_log = gr.Textbox(label="Fortschritt", lines=6, elem_id="log")
            up.upload(upload_clips, up, [clip_list, status]).then(
                lambda: gr.update(choices=[p.name for p in cliplib.library_files()]), None, del_dd)
            an_btn.click(analyse_library, None, [an_log, an_out])
            del_btn.click(delete_clip, del_dd, [clip_list, del_dd, status])

        with gr.Tab("🎙️ Stimmen"):
            gr.Markdown("Deine Stimme wird **direkt aus einem Video** (z. B. deinem Beispielvideo) oder einer Aufnahme "
                        "gelernt: nur die Stellen, an denen du sprichst, ca. 30 Sekunden reichen. Alles bleibt auf deinem "
                        "PC – der Ordner `stimmen` wird nie hochgeladen.\n\n⚠️ Nur deine eigene Stimme oder die von "
                        "Personen, die zugestimmt haben.")
            with gr.Row():
                with gr.Column():
                    vname = gr.Textbox("Meine Stimme", label="Name")
                    vmedia = gr.File(file_types=["video", "audio"], label="Video oder Audio mit deiner Stimme")
                    vmic = gr.Audio(sources=["microphone"], type="filepath", label="…oder direkt aufnehmen")
                    vadd = gr.Button("➕ Stimme anlegen", variant="primary")
                with gr.Column():
                    vlist = gr.Markdown(voices_md())
                    vdd = gr.Dropdown(voice.list_voices(), value=voice.default_voice() or None, label="Stimme")
                    with gr.Row():
                        vdef = gr.Button("⭐ Als Standard")
                        vdel = gr.Button("🗑️ Löschen")
            vlog = gr.Textbox(label="Fortschritt", lines=5, elem_id="log")
            vadd.click(add_voice, [vname, vmedia, vmic], [vlog, vlist, vdd, status])
            vdef.click(set_default, vdd, [vlist, status])
            vdel.click(remove_voice, vdd, [vlist, vdd, status])

        with gr.Tab("⚙️ Einstellungen"):
            st_style = gr.Dropdown(list(voice.STYLES), value=s.get("style") if s.get("style") in voice.STYLES else "Natürlich",
                                   label="Sprech-Stil im Video")
            st_speed = gr.Slider(0.8, 1.3, value=float(s.get("speed", 1.0)), step=0.05, label="Sprechtempo",
                                 info="1,0 = dein natürliches Tempo aus der Stimmprobe")
            st_sound = gr.Radio(voice.SOUNDS, value=s.get("klang") if s.get("klang") in voice.SOUNDS else
                                voice.SOUNDS[0], label="Klang der Stimme",
                                info="Handy im Zimmer = wie live mit dem Handy aufgenommen (Klang, Raum und "
                                     "Grundrauschen aus deiner echten Aufnahme gemessen)")
            st_room = gr.Slider(0, 1, value=float(s.get("raum", 0.5)), step=0.1,
                                label="Abstand & Raumklang (0 = nah am Mund, 0,5 = Handy auf dem Tisch, 1 = weit weg)")
            st_cap = gr.Dropdown(CAPTION_STYLES, value=s.get("caption_style") if s.get("caption_style") in
                                 CAPTION_STYLES else CAPTION_STYLES[0], label="Untertitel")
            st_pos = gr.Slider(0.35, 0.88, value=float(s.get("caption_pos", 0.75)), step=0.01,
                               label="Untertitel-Höhe (0,5 = Mitte)")
            st_over = gr.Textbox(s.get("overlay_text", ""), label="Feste Einblendung",
                                 info="Optional, standardmäßig aus. Erscheint klein über den Untertiteln, sobald die Webseite zu sehen ist "
                                      "(wie im Audi-Video). Leer lassen = aus.")
            st_zoom = gr.Checkbox(bool(s.get("zoom", True)), label="Auf das Gesagte zoomen (Preis, Score …)")
            st_clip = gr.Slider(0, 0.6, value=float(s.get("clip_sound", 0)), step=0.05,
                                label="Originalton der Clips leise drunter (0 = aus)")
            st_music = gr.Slider(0, 0.4, value=float(s.get("music_volume", 0)), step=0.02,
                                 label=f"Hintergrundmusik aus dem Ordner „musik“ (0 = aus) – {MUSIC_DIR}")
            st_speak = gr.Textbox(s.get("aussprache", ""), lines=4, label="Aussprache (geschrieben = gesprochen)",
                                  info="Untertitel zeigen weiter das geschriebene Wort. Z. B. „Peugeot = Pöscho“. Englische Wörter wie CarPlug, Deal oder Score werden schon richtig englisch gesprochen.")
            with gr.Accordion("Lokale KI (optional)", open=False):
                st_om = gr.Textbox(s.get("ollama_model"), label="Ollama-Modell")
                st_ou = gr.Textbox(s.get("ollama_url"), label="Ollama-Adresse")
            st_msg = gr.Markdown()
            gr.Button("Speichern", variant="primary").click(
                save_cfg, [st_style, st_speed, st_sound, st_room, st_cap, st_pos, st_over, st_zoom, st_clip, st_music, st_speak, st_om, st_ou],
                st_msg)
    with demo.route("Voice-Over", "/sprache"):
        sprecher.build(standalone=False)
    return demo


def main() -> None:
    build_ui().queue().launch(inbrowser=True, server_name="127.0.0.1", css=CSS,
                              allowed_paths=[str(OUTPUT_DIR), str(VOICES_DIR)])


if __name__ == "__main__":
    main()
