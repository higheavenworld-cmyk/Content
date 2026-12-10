---
name: carplug-werbung
description: Immer anwenden, wenn Werbung für die CarPlug-AI-App erstellt wird (Werbeclips, Varianten, TikTok-Slideshows). Legt Quellordner, Logo und feste Regeln fest.
---

# CarPlug AI – Werbung

## Quellmaterial
- **Werbe-Content (Bildschirmvideos, Clips, Fotos) liegt ab jetzt in diesem Drive-Ordner:**
  https://drive.google.com/drive/folders/1EQVrjiFhSMbTTG5Xy0ewMs3RFer_fsak
- Der alte Ordner (1GtaBw6vohzxjIOIPYvZKVWV6IiAhZU6w) ist nur noch für die AF-Stil-Videos (YouTube-Originale).

## Feste Regeln
- **Neues Logo** verwenden (rotes App-Icon: weißes „C“ mit schwarzem Stecker + roter KI-Stern), Wortmarke „CarPlug“ + „AI“-Pille, URL carplug.online.
- **Nie „kostenlos“** – auch nicht der App-Hinweis „Das Auslesen ist kostenlos …“ unter dem Link-Feld: Zeile herausschneiden (nicht übermalen).
- **Keine privaten Daten**: keine Kontakte/Teilen-Menü, kein App-Umschalter, kein Kontrollzentrum, keine Statusleiste (Uhrzeit/Netz).
- **Keine Bearbeitungsschritte zeigen** (z. B. Link korrigieren/löschen) – nur den fertigen, sauberen Zustand.
- Score, Marktwert, Preis und das Auto nie mit Text verdecken.
- TikTok-Format 1080×1920, **alles Wichtige (Text, Preis, Score, Badges) nur im sicheren Bereich x 60–940, y 260–1400** (oben TikTok-Leiste, rechts Buttons, unten Caption). Vor Abgabe mit tools/safecheck.py prüfen. Keine Statusleiste der Quelle (Quell-Crop erst ab y 150). Karussells für TikTok: 4:5-Slide in den sicheren Bereich setzen, Rest flacher Hintergrund.
- CTA immer mit Grund (z. B. „Check jedes Inserat, bevor du kaufst.“).

## Hauptformat: „Deal oder kein Deal?“ (Pflicht, Stand 04.12.2026)
- Bestes Format laut Nutzer – **muss ab jetzt immer dabei sein** (jede Content-Runde mind. ein neues Deal-oder-kein-Deal-Video, dazu gern 3 Varianten).
- Vorlage: CarPlug_DealOderKeinDeal_1_X6.mp4 (tools/ugc.py, Spec 'X6'; Varianten 'X6_v2'–'X6_v4').
- Aufbau ~11 s, 5 harte Schnitte, Vollbild-Screens, weiße TikTok-Textboxen, kein Ton (Nutzer legt Sound in TikTok an):
  1. Inserat (Auto + Preis, Kennzeichen verpixelt) + rotes Badge „DEAL ODER KEIN DEAL?“ + Hook mit Preis/km und Zweifel (2,4 s)
  2. Link einfügen / „Erstmal KI-Check 🤖“ (1,6 s)
  3–4. Score bzw. Marktwert / Kosten / Warnsignale aus dem Bericht (je ~2,2 s)
  5. Zielpreis oder Fazit + Frage „Deal oder kein Deal? 👇“ (2,6 s)
- Varianten-Winkel: Preis/Zielpreis, Folgekosten, Red Flags im Inserat, Score zuerst.

## Slideshows (Foto-Karussell)
- Volle 9:16-Ausschnitte aus Bildschirmvideos in Originalauflösung (kein Rand, kein Letterbox), leicht nachgeschärft, JPG q97.
- TikTok-Textstil: weiße abgerundete Box, schwarze fette Schrift, Farb-Emojis; Ich-Perspektive, Hook als Frage.
- Keine erfundenen „Besichtigungs“-Bilder.
- Generator: scratchpad tools/slides.py (textbox, cover).

## Learnings aus TikTok-Analysen (Stand 03.12.2026)
- **Slideshow schlägt Video:** X5-Slideshow „29.900 € für einen X5 M50d mit 381 PS?! 😳“ → 795 Aufrufe, 19 Likes, 6 Saves, Ø 2,5 von 4 Fotos angesehen, 2 h Gesamtwiedergabezeit.
- **Animiertes Werbevideo** (RS6, 20 s, Gitter-Hintergrund, Karte fliegt rotiert rein) → 577 Aufrufe, Ø 3,1 s angesehen (16 %), nur 1,38 % bis zum Ende, die meisten springen bei **0:01** ab.
- Folgerungen:
  - Native/UGC-Look gewinnt: Vollbild-Screenshot + weiße TikTok-Textbox, Ich-Perspektive. Nichts, was nach Werbung aussieht (Gitter, Karten, Logo-Animation) in den ersten Sekunden.
  - Frame 1 muss sofort lesbar sein: Auto + Preis + Frage-Hook vom ersten Frame an, keine Einflug-Animation, kein Blitz.
  - Hook = Preis + auffällige Zahl (PS/km) + Frage mit Zweifel („Schnäppchen?“, „fair?“), Ergebnis erst auf späterer Slide.
  - Score unter 70 / Warnung („nur nach Fachprüfung“, „weitersuchen“) erzeugt mehr Neugier als ein guter Score.
  - Videos künftig im Slideshow-Stil schneiden (Vollbild-Screen-Recording, harte Schnitte, TikTok-Textboxen, 8–12 s), CTA/Logo nur kurz am Ende oder gar nicht.

## Positionierung & Plan (Stand 04.12.2026)
- Fakten carplug.online: 11 Funktionen, Credits ohne Abo (14,99 € / 30 Cr · 29,99 € / 90 Cr · 59,99 € / 300 Cr), Fahrzeug-Check 8 Cr. **Kein Gratis-Einstieg** (Konto erst nach Zahlung) → Content ist die Probefahrt: immer echten, vollständigen Bericht zeigen.
- Hauptclaim „Bevor du ein Auto kaufst, frag CarPlug.“, Kampagnenzeile „Erst prüfen. Dann kaufen.“ CarPlug = Filter vor der Besichtigung, nie „ersetzt Gutachter“, keine Superlative.
- Markenfarbe Rot #D7282F auf #120D0D, Inter Tight; Grün/Orange nur als Score-Signal.
- Kanäle: TikTok + Instagram (getrennt von den AF-Videos). Serien: Deal oder kein Deal? #n, Autokauf-Falle #n, CarPlug erklärt, Community-Deal, Motor der Woche.
- Kennzeichen von Privatverkäufern immer verpixeln.
- 30-Tage-Plan: https://claude.ai/artifact/CPHu1G4js1HcfF1bw7Rr2X

## Caption
- **Caption: immer ≤ 100 Zeichen inkl. Emojis und Hashtags (YouTube-Shorts-Titel-Limit)** – 1 kurzer Satz/Hook + Frage, danach 5 Hashtags inkl. #carplug. Länge vor Abgabe zählen.

## Learnings (Stand 05.12.2026)
- Bester TikTok-Post: Foto-Karussell X6 „„Fast neuwertig“ mit 145.000 km? 🤨“ – 1,3K Aufrufe, 97 % For You. Hook = **Zitat aus dem Inserat + Widerspruch** schlägt reine Preisfrage (35–289 Aufrufe). Auf TikTok Deal-Inhalte zusätzlich als Foto-Karussell posten.
- Bestes Insta-Reel: Golf GTI #2 – 2,2K Views, Ø 5 s von 11 s, Abbruch-Knick bei 0:03–0:04 (Übergang Hook → App-Screen). Deshalb: Ergebnis-Teaser (Score/Marktwert) spätestens bei Sekunde 3, App-Screen nicht als zweiten Schnitt.
- Reichweite ≠ Follower (0–1 neue): letzter Slide braucht einen Grund zu folgen („Teil 3: …“ / „Schick mir dein Inserat“).
- **Bericht-Slides immer markieren:** die Zeile, auf die sich der Text bezieht (Score-Ring, Marktwert, Zielpreis, Zitat), mit rotem abgerundetem Rahmen (#EB2D37, 8 px) im Quellbild umranden – für Übersicht.
- **Keine zusammengeflickten Screens:** keine leeren dunklen Flächen oder abgeschnittenen Abschnitte. Lieber einen späteren Frame der Bildschirmaufnahme wählen, in dem der Abschnitt natürlich oben steht.

## Standard-Stil (Stand 08.12.2026)
- Ads bleiben im Stil der letzten Serie (X6 M / M5 / A5): 5 Slideshows + 5 Videos pro Auto, jede mit eigener Story, echte App-Screenshots, native TikTok-Textbox, rote Boxen nur auf der genau gemeinten Stelle, Zoom + Sounds.
- Das rohe ATH-Format (Handy filmt Laptop, eigene Stimme, nur Wort-Untertitel) **nur**, wenn der Nutzer „ATH“ sagt – Details im Skill carplug-content-strategie, Abschnitt 10.
