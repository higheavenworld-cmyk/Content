"""Make many videos without the browser, e.g. overnight:  python -m studio.cli 50 [--wunsch "kurz und warnend"]"""
from __future__ import annotations

import argparse

from . import clips, facts, pipeline


def main() -> None:
    ap = argparse.ArgumentParser(description="CarPlug Studio – viele Videos am Stück")
    ap.add_argument("anzahl", type=int, nargs="?", default=10, help="wie viele Videos (jedes anders)")
    ap.add_argument("--wunsch", default="", help="z. B. 'kurz und warnend'")
    ap.add_argument("--skript", default="", help="Textdatei mit eigenem Skript")
    ap.add_argument("--laenge", default=None, help="Kurz (~30 s) | Normal (~40 s) | Lang (~50 s)")
    a = ap.parse_args()
    own = open(a.skript, encoding="utf-8").read() if a.skript else ""
    lib = clips.load_library()
    f = facts.detect(lib)
    print("Erkannt:", ", ".join(f"{k}: {v}" for k, v in f.as_rows() if v))
    done = 0
    for r in pipeline.batch(lib, f, a.anzahl, a.wunsch, own, a.laenge):
        done += 1
        print(f"[{done}/{a.anzahl}] {r.video}")


if __name__ == "__main__":
    main()
