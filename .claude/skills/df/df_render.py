# DF-Vorlage (Audi A5 lowkey). Pfade C1/px, trk*.json und PLAN pro Video anpassen.
import re, json, subprocess, sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
C1 = '../c1/'
FPS, OW, OH = 30, 1080, 1920
T11 = sorted((float(k), v) for k, v in json.load(open(C1 + 'trk11.json')).items())
T15 = sorted((float(k), v) for k, v in json.load(open(C1 + 'trk15m.json')).items() if v[0] >= 0.85)
LEN = {'3311': 13.23, '3312': 5.83, '3313': 7.9, '3314': 4.06, '3315': 82.56}

def interp(tr, t, lo, hi):
    if not tr or t < lo or t > hi: return None
    ts = [k for k, _ in tr]; i = int(np.searchsorted(ts, t))
    if i == 0: return tr[0][1][1:]
    if i >= len(tr): return tr[-1][1][1:]
    (t0, a), (t1, b) = tr[i - 1], tr[i]; f = (t - t0) / (t1 - t0) if t1 > t0 else 0
    return [a[j] + (b[j] - a[j]) * f for j in range(1, 5)]
def privbox(clip, ts):
    if clip == '3311': b = interp(T11, ts, 0, 99); p = (18, 14)
    elif clip == '3315': b = interp(T15, ts, 46.6, 78.3); p = (34, 30)
    else: return None
    return None if b is None else (b[0] - p[0], b[1] - p[1], b[2] + p[0], b[3] + p[1])
def blur_region(img, box):
    X0, Y0, X1, Y1 = [int(v) for v in box]
    X0, Y0 = max(0, X0), max(0, Y0); X1, Y1 = min(img.width, X1), min(img.height, Y1)
    if X1 - X0 < 4 or Y1 - Y0 < 4: return
    r = img.crop((X0, Y0, X1, Y1)); w, h = r.size
    r = r.resize((max(1, w // 16), max(1, h // 16))).resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(3, h // 8)))
    img.paste(r, (X0, Y0))

# word index -> (clip, src_start, x0, y0, z)   all real-time playback
PLAN = [
    (0,   ('3311', 0.0, 70, 0, 1.15)),
    (28,  ('3312', 0.0, 0, 0, 1.0)),
    (37,  ('3312', 3.4, 0, 0, 1.0)),
    (42,  ('3313', 4.3, 0, 0, 1.0)),
    (47,  ('3314', 1.0, 0, 0, 1.0)),
    (53,  ('3315', 0.0, 0, 250, 1.25)),
    (67,  ('3315', 5.45, 280, 100, 1.35)),
    (81,  ('3315', 9.5, 20, 0, 1.3)),
    (95,  ('3315', 50.6, 100, 0, 1.35)),
    (102, ('3315', 69.5, 300, 0, 1.45)),
    (113, ('3315', 22.0, 70, 0, 1.15)),
]

def build_words(W):
    out = []; i = 0
    while i < len(W):
        w, a, b = W[i][:3]; nx = W[i + 1][0] if i + 1 < len(W) else ''
        lw = w.lower().strip(',.')
        if lw in ('kaplug', 'carplug', 'k-plug', 'carplog') and nx.startswith('.online'):
            out.append(['carplug.online', a, W[i + 1][2]]); i += 2; continue
        if out and w[:1] == '-': out[-1][0] += w; out[-1][2] = b; i += 1; continue
        if out and w[:1] in '.,' and w[1:2].isdigit() and out[-1][0][-1:].isdigit():
            out[-1][0] += '.' + w[1:]; out[-1][2] = b; i += 1; continue
        out.append([w, a, b]); i += 1
    for o in out:
        t = o[0].rstrip('.,!?:')
        t = {'niedrigeren': 'niedrigerem'}.get(t, t)
        o[0] = t
    for k in range(len(out)):
        nxt = out[k + 1][1] if k + 1 < len(out) else out[k][2] + 0.5
        out[k].append(min(nxt, out[k][2] + 0.45))
    return out

FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 62)
_cache = {}
def cap_layer(txt):
    if txt in _cache: return _cache[txt]
    bb = FONT.getbbox(txt); w, h = bb[2] - bb[0], bb[3] - bb[1]; pad = 30
    lay = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('L', lay.size, 0); ImageDraw.Draw(sh).text((pad - bb[0], pad - bb[1] + 3), txt, font=FONT, fill=200)
    lay.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(lay).text((pad - bb[0], pad - bb[1]), txt, font=FONT, fill=(255, 255, 255, 255))
    _cache[txt] = lay; return lay
CAPY = 1500

def render_live(n, clip, a, x0, y0, z, emit):
    src = C1 + f'px/{clip}.mp4'; ww, wh = OW / z, OH / z
    vf = f'fps={FPS},crop={int(ww)}:{int(wh)}:{int(x0)}:{int(y0)},scale={OW}:{OH}:flags=lanczos'
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', src, '-an', '-vf', vf,
                            '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    last = None; short = 0
    for j in range(n):
        buf = dec.stdout.read(OW * OH * 3)
        if len(buf) < OW * OH * 3: buf = last; short += 1
        last = buf
        fr = Image.frombuffer('RGB', (OW, OH), buf).copy()
        ts = a + j / FPS
        pb = privbox(clip, ts)
        if pb: blur_region(fr, [(pb[0] - x0) * z, (pb[1] - y0) * z, (pb[2] - x0) * z, (pb[3] - y0) * z])
        emit(fr, clip, ts)
    dec.stdout.close(); dec.wait()
    if short: print('WARN short frames', clip, a, short, flush=True)

def main():
    W = json.load(open('words.json')); words = build_words(W)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'vo_room.wav'], capture_output=True, text=True).stdout) + 0.35
    shots = [(0.0 if k == 0 else W[wi][1] - 0.06, sh) for k, (wi, sh) in enumerate(PLAN)]
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                            '-i', 'vo_room.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '6M', '-bufsize', '12M',
                            '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', 'A5_lowkey.mp4'], stdin=subprocess.PIPE)
    fc = [0]; log = []
    def emit(fr, clip, ts):
        t = fc[0] / FPS; img = fr.convert('RGBA')
        for w, a, b, e in words:
            if a <= t < e:
                L = cap_layer(w); img.alpha_composite(L, ((OW - L.width) // 2, CAPY - L.height // 2)); break
        enc.stdin.write(img.convert('RGB').tobytes()); fc[0] += 1
        log.append((round(t, 3), clip, round(ts, 3)))
    total = round(dur * FPS)
    for i, (t0, sh) in enumerate(shots):
        t1 = shots[i + 1][0] if i + 1 < len(shots) else dur
        n = (round(t1 * FPS) if i + 1 < len(shots) else total) - fc[0]
        clip, a = sh[0], sh[1]
        if a + n / FPS > LEN[clip] - 0.05: print('WARN overrun', clip, a, n / FPS, flush=True)
        render_live(n, *sh, emit)
        print('shot', i, clip, a, round(n / FPS, 2), flush=True)
    enc.stdin.close(); enc.wait(); json.dump(log, open('framelog.json', 'w')); print('done', fc[0] / FPS)

if __name__ == '__main__':
    main()
