---
name: af-stil-struktur
description: Immer anwenden, bevor ein Skript für ein CarPlug-Video im AF-Stil geschrieben wird (der Nutzer sagt „AF Stil“ oder schickt ein YouTube-Video/Ordner-Video zum Umsetzen). Legt fest, wie Hook, Struktur und Auflösung aus dem Originalvideo übernommen werden, damit Watchtime und Viralität maximal sind. Ergänzt den Skill af-stil (Schnitt/Look/Audio).
---

# AF-Stil – Skript-Struktur & Hook (Pflicht vor jedem Skript)

Ziel: maximale Watchtime. Bisher beste Videos: **Audi RS6** (Fluchtauto/Polizei-Story, mit Riesenabstand die meisten Views) und **Ford Mustang DTM** (David gegen Goliath, beste Watchtime). Polizei-/Flucht- und Außenseiter-Geschichten bevorzugen.

## 1. Erst das Original analysieren – nie direkt schreiben
1. Titel des Originals holen (YouTube oEmbed: `https://www.youtube.com/oembed?url=<URL>&format=json`).
2. Komplett transkribieren (Whisper) und die **Struktur des Originals** notieren:
   - Womit steigt es ein (Statistik, These, Szene)? Wird dort schon ein Auto genannt?
   - Wo stehen die offenen Schleifen („…und dafür gibt es sogar einen Namen“, „doch heute gibt es einen Nachfolger“)?
   - In welcher Reihenfolge kommen die Autos/Kapitel? Was ist der erste Höhepunkt, was das große Finale?
   - Wo kommt die Auflösung / die Belohnung?
3. Diese Analyse dem Nutzer kurz zeigen (nummerierte Liste), dann das Skript **in genau dieser Reihenfolge** schreiben.

## 2. Hook = Titel-Idee des Originals, 1:1
- Der erste Satz übernimmt die **Titel-Idee wörtlich** ins Deutsche – der Titel ist der Grund, warum das Video viral ist.
  - Beispiel: „The Car That Is Uncatchable“ → „Das ist das Auto, das niemand fangen kann.“
- **Keine Frage daraus machen**, wenn der Titel eine Aussage ist. Nicht umformulieren, nicht „verbessern“.
- Hook-Titel-Einblendung = derselbe Satz: weiße Zeile + Schlüsselwort groß in Rot (z. B. „Das Auto, das niemand“ / ***fangen kann***).
- Der Hook verrät **nie das Ergebnis** und **nennt das Hauptauto nicht**, wenn das Original es auch erst später nennt.

## 3. Belohnung immer erst am Ende
- Das Hauptauto / der Höhepunkt kommt an der Stelle, an der es auch im Original kommt (oft im letzten Drittel).
- Mindestens 2 offene Schleifen einbauen (Satz, der eine Frage im Kopf öffnet, die erst später beantwortet wird).
- Die stärkste Auflösung steht im **letzten Satz vor dem CTA** („Gefasst wurde er bis heute nicht.“).
- Info-Boxen dürfen nichts vorwegnehmen – Ergebnis-Zahlen (z. B. „14+ Verfolgungen“) erst am Ende zeigen.
- CTA immer **mit Grund, passend zum Thema** – nie nur „Mehr davon?“. Beispiele:
  - „Folgt CarPlug – für ehrliche Autofakten ohne Werbung.“
  - „Folgt CarPlug für mehr verbotene Rennwagen.“
  - „Folgt CarPlug, damit ihr beim nächsten Autokauf nicht reinfallt.“
  Die Endkarte im Video zeigt denselben Grund (weiße Zeile) + „Folgt CarPlug!“ (rot).

## 4. Form des Skripts
- Deutsch, kurze Sätze, ca. 16–18 Sätze, gesprochene Länge so, dass das fertige Video **1:01–1:03** lang ist (nie kürzer, nie länger).
- Nur belegte Fakten; Fehler des Originals korrigieren und dem Nutzer nennen; unbelegte Zahlen weglassen.
- Aussprache-Tipps für ElevenLabs angeben (Stimme Max, Stability 50, Similarity 75).

## 5. Schnitt (Kurzfassung, Details im Skill af-stil)
- Ab Frame 1 Action, kein Standbild, kein dunkler/unscharfer Erstframe.
- Schnelle Schnitte (~1,5 s), leichter Push-in, Text mit Kontur in der TikTok-Safe-Zone (x ≈ 100–900, y ≤ 1350).
- Schwarze Balken automatisch vermeiden, eingebrannte Labels/Logos des Originals wegschneiden, jede Clip-Kante prüfen.
- Voiceover nur in echter Stille schneiden (nie mitten im Wort), danach komplett transkribieren und prüfen.
- Ton: **keine Hintergrundmusik** – Musik komplett entfernen. Nur echte Originalgeräusche (ohne Sprecher, ohne Beat) und nur dort, wo das Original sie wirklich hat; keine eigenen Sounds dazuerfinden, die nicht passen.
- **Motorsounds aus dem Original immer übernehmen**, wenn welche vorhanden sind: Original-Ton der verwendeten Clips in Stems trennen (Higgsfield `separate_stems`, mode four), Sprecher-Spur verwerfen, `other`+`drums` nur in Clips mit echtem Motor-/Fahrgeräusch einmischen (Energie-Check pro Clip), durchgehenden Bass-Brummton (Musik) weglassen. Stimme bleibt laut vorne (VOXGAIN 7.2). Hat das Original keine Motorsounds, dem Nutzer das sagen.
- Voiceover laut im Vordergrund (VOXGAIN 7.2, Loudnorm −14 LUFS). Laute Clips nicht unter wichtige Wörter legen.
- Länge: Ziel 1:01–1:03, wenn das Skript länger ist, lieber bis max. 1:10 statt Sätze zu streichen.
- Info-Boxen: Text muss immer komplett in die Box passen (Box wächst mit, Schrift schrumpft notfalls).

## Caption
- **Caption: immer ≤ 100 Zeichen inkl. Emojis und Hashtags (YouTube-Shorts-Titel-Limit)** – 1 kurzer Satz/Hook + Frage, danach 5 Hashtags inkl. #carplug. Länge vor Abgabe zählen.
