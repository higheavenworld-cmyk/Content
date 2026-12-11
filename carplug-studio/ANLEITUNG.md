# CarPlug Studio – Anleitung

Deine Clips + deine Stimme → beliebig viele Videos im Stil deines Beispielvideos.
Alles läuft **auf deinem PC**, ohne Konten und **ohne API-Kosten**.

## 1. Installieren (einmalig)

1. **`CarPlug-Studio-Installieren.bat`** doppelklicken.
   - Installiert Python 3.12 (falls nötig) und alle Bausteine und lädt die KI-Modelle (insgesamt ca. 6 GB).
   - Mit **NVIDIA-Grafikkarte** wird automatisch die schnelle Version installiert. Ohne Grafikkarte läuft alles
     auch, aber deutlich langsamer.
   - Eine alte Version von CarPlug Studio wird dabei ersetzt.
2. Danach startest du das Studio über das Symbol **„CarPlug Studio“** auf dem Desktop. Der Browser öffnet sich
   von selbst.

## 2. Deine Stimme (einmalig)

Tab **🎙️ Stimmen** → dein **Beispielvideo** hochladen → **„Stimme anlegen“**.
Das Studio sucht sich die Stellen, an denen du sprichst (ca. 30 Sekunden), säubert sie und lernt daraus deine
Stimme.

- Alternativ legst du das Video einfach in den Ordner `stimmen`. Beim nächsten Start wird daraus automatisch eine
  Stimme.
- Weitere Stimmen kannst du jederzeit hinzufügen. Mit **⭐ Als Standard** legst du fest, welche in den Videos spricht.
- Der Ordner `stimmen` wird **nie** ins Repository hochgeladen.
- Jede erzeugte Sprachdatei trägt ein unhörbares Wasserzeichen (vom Stimmen-Modell).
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
- Jeder Satz wird nach dem Sprechen **nachgehört**. Verspricht sich das Modell, wird der Satz neu gesprochen.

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

## 5. Text zu Sprache

Tab **🗣️ Text zu Sprache**: beliebigen Text in deiner Stimme als MP3 oder WAV ausgeben, zum Beispiel für andere
Videos. Möglich sind 23 Sprachen (Deutsch, Englisch, Türkisch, Arabisch …) und vier Sprech-Stile.

## 6. Einstellungen

| Einstellung | Bedeutung |
|---|---|
| Sprechtempo | 1,25 entspricht deinem Beispielvideo (das Modell spricht von sich aus etwas langsamer) |
| Sprech-Stil | Natürlich · Locker · Ruhig · Energisch |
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
| mit NVIDIA-Grafikkarte | ca. 1–3 Minuten |
| nur Prozessor | ca. 8–15 Minuten |

Die Clip-Analyse passiert nur einmal pro Clip.
