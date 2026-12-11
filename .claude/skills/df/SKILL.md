---
name: df
description: CarPlug-Werbung im „DF“-Format (lowkey Creator-Tipp, Referenz BMW 316d / Audi A5 42/100, 11.12.2026). Anwenden, wenn der Nutzer „DF“ sagt oder neue App-Aufnahmen (Inserat → carplug.online → Bericht) aus dem Ads-Ordner als Video umgesetzt werden sollen. Gilt für Hauptaccount, Lisa und carplug.de.
---

# DF – lowkey Creator-Tipp (CarPlug-App)

Ziel: Das Video darf **nicht wie Werbung** wirken, sondern wie eine beiläufige Bildschirmaufnahme eines Creators.
Referenz: das BMW-316d-Beispiel aus dem Ads-Ordner (`290fd64c13ee41a0b3b307d173e5ca17.mov`) und die freigegebene Version `A5_lowkey.mp4` (Audi A5, 42/100).
Ads-Ordner (Drive): `1EQVrjiFhSMbTTG5Xy0ewMs3RFer_fsak`. Neue Dateien mit `gdown.download_folder(id=…, skip_download=True)` auflisten und mit der letzten Liste vergleichen; laden mit `https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t`.

## 1. Skript (Ablauf fest, ca. 11 kurze Sätze, gesprochen 45–53 s)
1. Hook: „Ein perfektes Beispiel, warum man beim Autokauf einfach aufpassen muss.“ (Hauptaccount genau so; Lisa/carplug.de eigene Hooks, damit es keine Kopie ist)
2. Auto, Motor, Baujahr, km, Preis – so wie im Inserat.
3. „Natürlich überprüfen wir das Ganze einmal, mit carplug.online.“ (carplug.online genau einmal, beiläufig)
4. Link kopieren, einfügen. 5. Auf Analysieren, kurz warten.
6. Score „… von 100“, dann „also eher nicht empfehlenswert“ (bzw. passend zum Score).
7. **Ein** Grund, der jedem sofort klar ist und wörtlich im Bericht steht (keine verwinkelten Logik-Punkte wie „beschädigt, aber nur Parkschaden“).
8. Preiseinschätzung aus dem Bericht mit Bedingung („im jetzigen Zustand realistisch …“).
9. Alternative in einem Satz, App-Wortlaut („niedrigerer Angebotspreis“, „weniger Laufleistung“), Fahrzeugart korrekt (z. B. „A5 Cabrio“).
10. CTA: „Speichert euch das Video auf jeden Fall ab, um in Zukunft teure Fehlkäufe zu vermeiden.“
- Keine Werbesprache, keine Superlative, kein „kostenlos“, nie „15 €“. Nur Fakten aus Inserat/Bericht. Skript als unnummerierter Copy-Paste-Block, ElevenLabs-Tipps (Max bzw. Rachel für Lisa, s50/sim75).
- 3 Accounts: Hauptaccount (Max), Lisa (Rachel, arbeitet für CarPlug), carplug.de (Max) – je eigener Wortlaut/Hook und leicht anderer Schnitt (andere Startpunkte/Ausschnitte). Lisa und carplug.de als Werbung/Markeninhalt kennzeichnen.

## 2. Ton
- Pausen > 0,3 s auf 0,24 s kürzen (nie im Wort), dann `atempo` max. ~1,08–1,10. Nichts aus dem VO herausschneiden, außer der Nutzer will es.
- Zimmerklang (leichte Version): `afir=dry=8:wet=2` mit `c1/ir.wav`, highpass 110, lowpass 9500, EQ +1,5 dB @3 kHz, −1 dB @250 Hz, `acompressor` 2,5:1, Pink-Noise 0,0018 (hp 60/lp 4000) dazumischen, `loudnorm I=-14 TP=-1.5`. Keine Musik, keine Sounds.
- Danach mit Whisper (small, de, word_timestamps) neu ausrichten.

## 3. Bild – alles live
- **Nur laufende Aufnahme in Echtzeit** (kein Speed-Fit, keine Standbilder/Freeze-Frames, kein Push-in, kein Zoom-Effekt, keine Boxen/Markierungen, keine Einblendungen wie „Webseite: …“). Cuts sind erlaubt.
- Ein Shot pro Satz bzw. Satzteil, Startpunkt so wählen, dass das Gesagte gerade im Bild ist (Inserat am Stück, Link kopieren, Einfügen, Analysieren, Score, Grund-Zeile, Preis-Zeile, Alternative, ruhiges Scrollen im Bericht zum CTA). Shot darf das Clip-Ende nicht überschreiten.
- Statischer Ausschnitt pro Shot: z = 1,0–1,45 auf 1080x1920-Proxy (crop + scale), nur so eng, dass die Zeile lesbar ist. Score-Ring muss ganz im Bild sein.
- Untertitel wie Referenz: ein Wort zur Zeit, normale Schreibweise, Inter SemiBold 62 px weiß, weicher Schatten, Mitte x, y = 1500. Satzzeichen am Wortende weg. Zahlen zusammenführen (360.000, 9.900, 3.0), „kaplug .online“ → „carplug.online“, „Airbag -Warnleuchte“ → „Airbag-Warnleuchte“, Whisper-Fehler gegen das Skript korrigieren.
- Export libx264 slow, crf 19, maxrate 6M, AAC 256k, faststart, 30 fps.
- Vorlage: `df_render.py` in diesem Ordner (PLAN = Wortindex → Clip, Startzeit, x0, y0, z).

## 4. Datenschutz (Pflicht vor Lieferung)
- Ort/PLZ des Inserats und der Alternative, Kennzeichen, Händlername, Status-/Kontrollleiste, Kontakte im Teilen-Menü unkenntlich. Score, Preis, Auto nie verdecken.
- Ortszeile per OpenCV-Template-Matching verfolgen und weichzeichnen; Shots **nicht** in schnelle Scroll-Stellen legen (dort verwischt die Aufnahme und das Tracking springt).
- Prüfen: Tesseract-OCR über alle Frames (5 fps) nach Ort/PLZ, und bei dunklen Berichtsseiten zusätzlich jedes Bild der Alternative (alle 0,4 s) selbst ansehen.

## 5. Lieferung
- Kontaktbogen prüfen (Hook-Frame stark, Score lesbar, Untertitel korrekt), dann per SendUserFile.
- Caption lowkey, keine Werbesprache (z. B. Frage an die Zuschauer), ≤ 100 Zeichen (Emoji doppelt), genau 5 Hashtags inkl. #carplug; bei Lisa/carplug.de #werbung bzw. Markeninhalt-Schalter.
