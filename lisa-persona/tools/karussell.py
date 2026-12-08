"""Lisa-Karussell: legt Text-Overlays im TikTok-Stil auf Bilder (weisser Kasten, schwarze fette Schrift).

Aufruf:
    python karussell.py plan.txt [ausgabeordner]

plan.txt, eine Slide pro Zeile:
    bildpfad | Zeile 1 / Zeile 2
Leere Zeilen und Zeilen mit # werden ignoriert. Relative Bildpfade gelten ab dem Ordner von plan.txt.
Optional am Zeilenende: "| oben", "| mitte" oder "| unten" fuer die Textposition (Standard: oben).

Beispiel:
    inserat.png | 21.000 km für 14.500 €?! / Zu gut? 😳
    carplug.png | Ich lass die KI checken, / ob der Deal echt ist 🤞
    score.png   | 82/100 – aber / Laufleistung prüfen 👀
    lenkrad.png | Nach dem Check: / 1. Fahrt 🥳 | mitte

Ergebnis: 1080x1920-PNG-Dateien (01.png, 02.png, ...), bereit fuer TikTok/Instagram-Karussells.
Emojis werden farbig gezeichnet, wenn die Schrift "Noto Color Emoji" installiert ist; sonst werden sie
weggelassen und du fuegst sie in der App hinzu.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
REPO_FONT = Path(__file__).resolve().parents[2] / "carplug-studio/assets/fonts/DejaVuSansCondensed-Bold.ttf"
FONT_CANDIDATES = [REPO_FONT, Path("C:/Windows/Fonts/arialbd.ttf"), Path("/Library/Fonts/Arial Bold.ttf")]
EMOJI_CANDIDATES = [
    Path("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"),
    Path("/System/Library/Fonts/Apple Color Emoji.ttc"),
    Path("C:/Windows/Fonts/seguiemj.ttf"),
]
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\U0001F3FB-\U0001F3FF\u2190-\u21FF\u2300-\u23FF]+"
)
POSITIONS = {"oben": 0.30, "mitte": 0.50, "unten": 0.68}


def load_font(size):
    for p in FONT_CANDIDATES:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


def load_emoji_font():
    for p in EMOJI_CANDIDATES:
        if p.exists():
            for size in (109, 96):  # Noto Color Emoji gibt es nur in Groesse 109
                try:
                    return ImageFont.truetype(str(p), size)
                except OSError:
                    pass
    return None


def background(img):
    """Bild komplett zeigen (wie TikTok), Raender mit unscharfer, abgedunkelter Kopie fuellen."""
    img = img.convert("RGB")
    scale = max(W / img.width, H / img.height)
    bg = img.resize((round(img.width * scale), round(img.height * scale)))
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    bg = bg.filter(ImageFilter.GaussianBlur(40)).point(lambda v: v * 0.35)
    scale = min(W / img.width, H / img.height)
    fg = img.resize((round(img.width * scale), round(img.height * scale)))
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    return bg


def split_runs(line, emoji_font):
    """Zeile in (text, ist_emoji)-Stuecke teilen."""
    runs, pos = [], 0
    for m in EMOJI_RE.finditer(line):
        if m.start() > pos:
            runs.append((line[pos:m.start()], False))
        if emoji_font:
            runs.append((m.group(), True))
        pos = m.end()
    if pos < len(line):
        runs.append((line[pos:], False))
    return runs


def draw_line(canvas, line, cy, font, emoji_font, size):
    runs = split_runs(line, emoji_font)
    if not runs:
        return
    if not any(t.strip() for t, _ in runs):
        return
    # Breite messen
    widths, emoji_px = [], round(size * 1.05)
    for text, is_emoji in runs:
        if is_emoji:
            widths.append(emoji_px * len([c for c in text if c not in "\uFE0F\u200D"]) + 6)
        else:
            widths.append(font.getlength(text))
    text_w = sum(widths)
    pad_x, pad_y = round(size * 0.38), round(size * 0.22)
    box_h = round(size * 1.18) + 2 * pad_y
    x0 = round((W - text_w) / 2 - pad_x)
    y0 = round(cy - box_h / 2)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x0, y0, x0 + text_w + 2 * pad_x, y0 + box_h), radius=round(size * 0.32), fill="white")
    x = x0 + pad_x
    for (text, is_emoji), w in zip(runs, widths):
        if is_emoji:
            for ch in [c for c in text if c not in "\uFE0F\u200D"]:
                glyph = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
                ImageDraw.Draw(glyph).text((0, 0), ch, font=emoji_font, embedded_color=True)
                bbox = glyph.getbbox()
                if bbox:
                    glyph = glyph.crop(bbox).resize((emoji_px, emoji_px))
                    canvas.paste(glyph, (round(x) + 3, round(cy - emoji_px / 2)), glyph)
                x += emoji_px
            x += 6
        else:
            d.text((x, cy), text, font=font, fill="black", anchor="lm")
            x += w


def render_slide(img_path, lines, position, out_path, emoji_font):
    canvas = background(Image.open(img_path))
    size = 76
    font = load_font(size)
    # Schrift verkleinern, bis die laengste Zeile in den Rahmen passt (TikTok-Buttons rechts freilassen)
    while size > 40 and max(font.getlength(EMOJI_RE.sub("", ln)) + size * 1.2 * len(EMOJI_RE.findall(ln))
                            for ln in lines) > W - 260:
        size -= 4
        font = load_font(size)
    line_h = round(size * 1.18) + 2 * round(size * 0.22) - 6  # Kaesten ueberlappen leicht wie bei TikTok
    top = H * POSITIONS[position] - line_h * (len(lines) - 1) / 2
    for i, line in enumerate(lines):
        draw_line(canvas, line, top + i * line_h, font, emoji_font, size)
    canvas.save(out_path)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    plan = Path(sys.argv[1]).resolve()
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else plan.parent / "slides"
    out_dir.mkdir(parents=True, exist_ok=True)
    emoji_font = load_emoji_font()
    if not emoji_font:
        print("Hinweis: keine Emoji-Schrift gefunden, Emojis bitte in der App hinzufuegen.")
    n = 0
    for raw in plan.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        parts = [p.strip() for p in raw.split("|")]
        img = Path(parts[0])
        if not img.is_absolute():
            img = plan.parent / img
        lines = [ln.strip() for ln in (parts[1] if len(parts) > 1 else "").split(" / ") if ln.strip()]
        position = parts[2].lower() if len(parts) > 2 and parts[2].lower() in POSITIONS else "oben"
        n += 1
        out = out_dir / f"{n:02d}.png"
        render_slide(img, lines, position, out, emoji_font)
        print(f"Slide {n}: {out}")
    print(f"Fertig: {n} Slides in {out_dir}")


if __name__ == "__main__":
    main()
