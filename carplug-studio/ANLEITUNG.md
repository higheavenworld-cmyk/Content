# CarPlug Studio – Anleitung

Deine Clips + deine Stimme → beliebig viele Videos im Stil deines Beispielvideos.
Alles läuft **auf deinem PC**, ohne Konten und **ohne API-Kosten**.

## 1. Installieren (einmalig)

1. **`CarPlug-Studio-Installieren.bat`** doppelklicken.
   - Installiert Python 3.12 (falls nötig) und alle Bausteine und lädt die KI-Modelle (insgesamt ca. 7 GB).
   - Mit **NVIDIA-Grafikkarte** wird automatisch die schnelle Version installiert. Ohne Grafikkarte läuft alles
     auch, aber deutlich langsamer.
   - Eine alte Version von CarPlug Studio wird dabei ersetzt.
2. Danach startest du das Studio über das Symbol **„CarPlug Studio“** auf dem Desktop. Der Browser öffnet sich
   von selbst.

## 2. Deine Stimme (einmalig)

Tab **🎙️ Stimmen** → dein **Beispielvideo** (z. B. das BMW-316d-Video) hochladen → **„Stimme anlegen“**.

- Das Studio sucht sich daraus die besten **~10 Sekunden am Stück**, in denen du sprichst, samt Abschrift. Daraus
  lernt das Stimmen-Modell (**Qwen3-TTS**) Klang **und** Sprechweise, also dein Tempo und deine Betonung.
- Die Probe wird **nicht** entrauscht oder komprimiert, weil das den Klon metallisch klingen lässt.
- Gesprochen wird in **ganzen Absätzen** statt Satz für Satz, dadurch sind Pausen und Betonung natürlich. Die
  Sprache ist fest Deutsch.
- Jeder Absatz wird nachgehört. Verspricht sich das Modell, wird er neu gesprochen.
- Alternativ legst du das Video in den Ordner `stimmen`. Beim nächsten Start wird daraus automatisch eine Stimme.
- Der Ordner `stimmen` wird **nie** ins Repository hochgeladen.
- Klone nur deine eigene Stimme oder die von Personen, die zugestimmt haben.

## 3. Clips

Tab **📁 Clips** → deine **Original-Aufnahmen** hochladen (oder in den Ordner `clips` legen).
Typisch sind Aufnahmen, in denen das Handy den Laptop filmt: Inserat → Link einfügen → CarPlug-Analyse.

Die KI schaut jeden Clip einmal an (danach geht es sofort) und merkt sich für jede halbe Sekunde:

- **was auf dem Bildschirm steht und wo**, zum Beispiel der Preis, die km, der Score, der realistische Preis
- **welche Art von Moment** es ist: Inserat, Link-Eingabe, Analyse-Ergebnis oder Auto-Bild
- **wie scharf** das Bild ist (verwackelte Stellen werden gemieden)

Tipps:

- Nimm die **Originalaufnahmen ohne Untertitel**. Fertige Videos haben schon Untertitel, dann stehen später zwei
  übereinander (das Studio warnt dich).
- **Je mehr Clips, desto mehr Abwechslung.** Gleiche Bildausschnitte werden nicht wiederholt, solange es noch
  ungenutzte gibt.

## 4. Videos erstellen

Tab **🎬 Videos erstellen**:

1. **① Clips analysieren & Inhalt erkennen.** Rechts erscheinen die erkannten Daten: Auto, Preis, km, Baujahr,
   Score, Urteil, Gründe und realistischer Preis. **Prüfe sie kurz** und korrigiere bei Bedarf (anklicken).
2. Optional unter **„Wie soll das Video sein?“** zum Beispiel:
   - `kurz und warnend` · `positiv` · `lang` · `Frage am Ende` · `ohne Aufruf`
   - `hook: Würdet ihr den kaufen?` (eigener erster Satz)
   - `erwähne Finanzierung möglich` (zusätzlicher Satz)
3. Optional **„Eigenes Skript eintippen“**: Dein Text wird mit deiner Stimme gesprochen, und die KI wählt zu jedem
   Satz die passenden Bilder. Mit **„Automatisches Skript als Vorlage holen“** bekommst du einen Vorschlag zum
   Bearbeiten.
4. **Länge** und **Anzahl** wählen → **② Videos erstellen**.

### So wird geschnitten

- Jeder Satz zeigt das, worüber gesprochen wird: Beim Auto und Preis ist das Inserat zu sehen, beim Link die
  Link-Eingabe, beim Score das Analyse-Ergebnis.
- Wird eine Zahl genannt (Preis, km, Score, realistischer Preis), **schneidet das Studio genau bei diesem Wort**
  auf die Stelle, an der sie auf dem Bildschirm steht, und **zoomt darauf**.
- Spätestens alle ~2,5 Sekunden kommt ein neues Bild.
- Untertitel erscheinen Wort für Wort wie in deinem Beispiel. Zahlen bleiben als Zahl stehen („178.000“), auch wenn
  sie ausgesprochen werden („hundertachtundsiebzigtausend“).

### Ergebnis

Im Ordner `ausgabe` liegt pro Video:

- das **MP4** (1080×1920, fertig für TikTok, Reels und Shorts)
- eine **.txt** mit Beschreibung, Hashtags und dem Skript zum Kopieren
- eine **.json** mit dem Schnittplan (welche Stelle wann und warum)

### Tausende Varianten

Für jedes Auto gibt es aus Hook, Formulierungen, Gründen, Aufruf und Bildauswahl über eine Milliarde Kombinationen.
Das Studio merkt sich jedes erstellte Skript (`verlauf.json`) und macht **nie zweimal dasselbe**.

**Viele Videos am Stück**, zum Beispiel über Nacht: **`Viele-Videos-erstellen.bat`** doppelklicken, Anzahl
eingeben, fertig.

## 5. Voice-Over-Fenster (Text zu Sprache + Download)

Oben im Studio auf **„🗣️ Voice-Over-Fenster öffnen“** klicken oder direkt **`Voiceover-Starten.bat`** starten.
Dort Text eingeben → **Sprechen** → anhören → **⬇️ Datei herunterladen** (MP3 oder WAV). So kannst du das
Voice-Over auch in anderen Programmen verwenden.

- Eine Leerzeile im Text ergibt eine längere Pause.
- Alle Voice-Overs liegen zusätzlich im Ordner `ausgabe/voiceover`.
- Sprachen: Deutsch, Englisch, Französisch, Spanisch, Italienisch, Portugiesisch, Russisch, Japanisch, Koreanisch,
  Chinesisch.

## 6. Einstellungen

| Einstellung | Bedeutung |
|---|---|
| Sprechtempo | 1,0 = dein natürliches Tempo aus der Stimmprobe (Änderungen klangschonend) |
| Sprech-Stil | Natürlich · Ruhig/gleichmäßig · Lebendig |
| Untertitel | ein Wort weiß (wie Beispiel) · Schlüsselwörter rot · 2–3 Wörter mit gelbem Wort · keine |
| Untertitel-Höhe | wo die Wörter stehen |
| Zoom | auf das Gesagte zoomen (Preis, Score …) |
| Originalton | Ton der Clips leise unter deine Stimme legen |
| Musik | eigene Musik in den Ordner `musik` legen und Lautstärke wählen |
| Aussprache | z. B. `CarPlug = Kahr Plagg`. Die Untertitel zeigen trotzdem das geschriebene Wort |

**Optional: lokale KI (Ollama)** – Wenn [Ollama](https://ollama.com) installiert ist (`ollama pull qwen2.5:7b`),
kann im Tab „Videos erstellen“ die Option „Lokale KI schreibt das Skript frei“ genutzt werden. Dann werden auch
freie Wünsche umgesetzt. Auch das ist kostenlos und läuft lokal.

## Geschwindigkeit

| PC | Ein 40-Sekunden-Video |
|---|---|
| mit NVIDIA-Grafikkarte (ab 8 GB) | ca. 1–3 Minuten |
| nur Prozessor | ca. 10–20 Minuten (20 s Voice-Over: ca. 3 Minuten) |

Die Clip-Analyse passiert nur einmal pro Clip.
