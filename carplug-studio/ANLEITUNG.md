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
- **Tonfall der Texte:** wie du selbst sprichst, nicht wie Werbung. Statt „Die KI sagt …“ heißt es „Wir überprüfen
  das mal“, „Ich hab das mal überprüft“, „Ich hab direkt was Besseres gefunden“ usw., immer abwechselnd. Die KI wird
  höchstens einmal pro Video erwähnt.
- **Wie im Originalvideo:** die Texte sind geschrieben, wie du im Beispielvideo sprichst – live zu dem, was man
  sieht („Den überprüfen wir natürlich einmal. So, der bekommt hier eine 78 von 100, also richtig gut. Unter anderem,
  weil …“). Die Stimme lernt von ca. 16 Sekunden deines lockeren Erzählteils, nicht vom Einstieg (der klingt wie eine
  Ansage). **Stimmen, die vor diesem Update angelegt wurden:** im Tab „Stimmen“ das Beispielvideo einmal neu
  hochladen – danach wählt das Studio den besten Teil bei späteren Updates selbst neu aus.
- **Fließtext statt Stichpunkte:** die Sätze hängen mit „und“, „weil“, „dass“ zusammen – keine Doppelpunkte, keine
  Satzfetzen wie „Passt also.“. Die Stimme spricht lange Absätze am Stück, und jede Aufnahme wird mit deiner
  Originalaufnahme verglichen: springt die Stimmlage deutlich stärker als bei dir, gewinnt eine ruhigere Aufnahme. Klingt eine Aufnahme deutlich flacher
  als du (gelangweilt, roboterhaft), verliert sie ebenfalls – es gewinnt die Aufnahme mit deinem natürlichen Auf und Ab.
- **„Meine Stimme Perfekt“ (Standard):** die Stimme aus Folge 1 (M5 E60). Probe: dein Beispielvideo von Sekunde
  10,4 bis 22,15 am Stück („Natürlich überprüfen wir das Ganze einmal … also nicht empfehlenswert.“), Stil
  **Lebendig**, Tempo 1,0, Klang „Handy im Zimmer“. Wichtig für diese Sprechweise: der ganze Text wird in **einem**
  Durchgang gesprochen, nie Sätze aus verschiedenen Aufnahmen zusammengesetzt, und das Tempo wird nicht nachträglich
  verändert. Die Dateien liegen in `stimmen/` (Meine Stimme Perfekt.wav/.json).
- **Satzenden:** Am Satzende rutscht die geklonte Stimme gern unter deine natürliche Stimmlage und bleibt dort hängen –
  das klingt roboterhaft. Das Studio hebt genau diese Enden wieder in deinen Bereich (gemessen an deiner Probe), der Rest
  der Aufnahme bleibt unverändert. Fragen am Satzende bleiben, wie sie sind.
- **Abkürzungen** wie GTI, TSI, TDI, DSG werden deutsch gesprochen („Geh-Teh-Ih“) und auf normales Sprechtempo
  gestrafft. Eine Aufnahme mit falsch gesprochener Zahl oder unklarer Abkürzung fällt durch die Prüfung.
- Alternativ legst du das Video in den Ordner `stimmen`. Beim nächsten Start wird daraus automatisch eine Stimme.
- Der Ordner `stimmen` wird **nie** ins Repository hochgeladen.
- Klone nur deine eigene Stimme oder die von Personen, die zugestimmt haben.

## 3. Clips

Tab **📁 Clips** → deine **Original-Aufnahmen** hochladen (oder in den Ordner `clips` legen).
Typisch sind Aufnahmen, in denen das Handy den Laptop filmt: Inserat → Link einfügen → CarPlug-Analyse.

Die KI schaut jeden Clip einmal an (danach geht es sofort) und merkt sich für jede halbe Sekunde:

- **was auf dem Bildschirm steht und wo**, zum Beispiel der Preis, die km, der Score, der realistische Preis
- **welche Art von Moment** es ist: Inserat, Link-Eingabe, Analyse-Ergebnis, Alternative oder Auto-Bild.
  Auch herangezoomte, angeschnittene Stellen (Händler-Check, Kaufstipps …) werden richtig zugeordnet.
- **wie scharf** das Bild ist (verwackelte Stellen werden gemieden)

Tipps:

- Nimm die **Originalaufnahmen ohne Untertitel**. Fertige Videos haben schon Untertitel, dann stehen später zwei
  übereinander (das Studio warnt dich).
- **Je mehr Clips, desto mehr Abwechslung.** Gleiche Bildausschnitte werden nicht wiederholt, solange es noch
  ungenutzte gibt.

## 4. Videos erstellen

Tab **🎬 Videos erstellen**:

1. **① Clips analysieren & Inhalt erkennen.** Rechts erscheinen die erkannten Daten: Auto, Preis, km, Baujahr,
   Score, Urteil, Gründe, realistischer Preis, **wie viel über/unter dem realistischen Preis**, **bessere
   Alternative** (z. B. „Gleiches Baujahr | 105.000 Kilometer weniger“), **Tipps** und **Warnungen**.
   **Prüfe sie kurz** und korrigiere bei Bedarf (anklicken). Mehrere Einträge trennst du mit `|`.
2. Optional unter **„Wie soll das Video sein?“** zum Beispiel:
   - `kurz und warnend` · `positiv` · `lang` · `Frage am Ende` · `ohne Aufruf`
   - `hook: Würdet ihr den kaufen?` (eigener erster Satz)
   - `erwähne Finanzierung möglich` (zusätzlicher Satz)
3. Optional **„Eigenes Skript eintippen“**: Dein Text wird mit deiner Stimme gesprochen, und die KI wählt zu jedem
   Satz die passenden Bilder. Mit **„Automatisches Skript als Vorlage holen“** bekommst du einen Vorschlag zum
   Bearbeiten.
4. **Länge**, **Aufbau** und **Anzahl** wählen → **② Videos erstellen**.

**Aufbau:**

- **Neu (wie Audi-Beispiel), Standard:** kurz und knackig. Hook → „Audi A5, 9.900 Euro.“ → „Die KI liest mehr
  raus: 42 von 100, weil …“ → „Das passt nicht zusammen.“ → Tipp („Bilder und Rechnung verlangen.“) → Warnung →
  „Unterm Strich 1.700 bis 3.100 Euro über dem realistischen Privatmarktpreis.“ → „Und die KI hat schon was
  Besseres. Gleiches Baujahr, 105.000 Kilometer weniger.“ → „Link kopieren, einfügen,
  analysieren.“ → „Speichert dieses Video ab.“
- **Mehrere identische Alternativen:** Findet die Analyse z. B. „2 passende Alternativen“ und sind es genau
  dieselben Autos (gleiches Modell), wird das am Ende extra betont: „Und jetzt kommt's: Die KI hat zwei identische
  Fahrzeuge gefunden. Gleicher BMW 316d, gleiche Leistung, aber beide über 90.000 Kilometer weniger und sogar
  günstiger.“ Gesagt wird nur, was für **alle** Alternativen stimmt (steht in der Faktentabelle unter
  „Gefundene Alternativen“ und lässt sich dort ändern).
- **Klassisch (wie BMW-Beispiel):** ausführlicher, mit „Wir kopieren einmal den Link …“.
- **Gemischt:** jedes Video zufällig einer der beiden.

Was im Bild nicht vorkommt, wird weggelassen: Ohne Alternative im Clip gibt es keinen Alternativen-Satz.

### Skript-Regel: offene Schleifen (Pflicht für jedes eigene Skript)

Jeder Satz **beantwortet** die Frage, die der Satz davor offen gelassen hat, und **öffnet sofort eine neue**.
Der Zuschauer denkt nach jedem Satz „Moment, was?“ und bleibt, um die Antwort zu hören. So entsteht die hohe
Watchtime. Messlatte ist das Video „RS6 Nogaro“: Jedes neue Skript muss mindestens so stark sein.

So sieht die Kette im Nogaro-Video aus (in Klammern: die Frage, die im Kopf entsteht):

1. „Diesen RS6 gibt's nur 150-mal auf der Welt – und genau deswegen würd ich ihn nicht kaufen.“ *(Warum?)*
2. „Ich hab nämlich fast exakt den gleichen gefunden. Für 7.100 Euro weniger.“ *(Echt? Zeig!)*
3. „Aber erst mal zu dem hier: … für 56.000 Euro. Klingt nach 'nem Deal, oder?“ *(Ist er einer?)*
4. „72 von 100. Eigentlich solide.“ – „Eigentlich.“ *(Was ist der Haken?)*
5. „… null Gewährleistung.“ → „Und genau da wird's teuer: …“ → „Das zahlst du dann alles selbst.“
6. „Und jetzt der, den ich wirklich meine.“ *(Wie viel günstiger?)*
7. Der letzte Satz schließt die allererste Schleife: „Würdest du 7.100 Euro mehr zahlen, nur damit Nogaro
   draufsteht?“

Prüfen vor jeder Aufnahme:

- **Erster Satz** ist eine Aussage mit Widerspruch oder Versprechen, keine Einleitung und keine Frage.
- **Eine große Klammer** über das ganze Video (z. B. „und die teuerste kommt zum Schluss“), die erst am Ende
  aufgelöst wird.
- **Kein Satz ohne offene Frage.** Folgen zwei Sätze, nach denen nichts offen ist (reine Tipps hintereinander),
  einen Übergang einbauen: „Woran du's merkst?“, „Eigentlich.“, „Und jetzt kommt's.“, „Das Gute: …“.
- **Erzählen statt aufzählen:** kein „Erstens, zweitens“, keine Stichpunkt-Sätze.
- **Zeichensetzung nach Sinn:** Punkt bei Aussagen (Stimme geht runter), Fragezeichen nur bei echten Fragen,
  Doppelpunkt vor Auflösungen, Gedankenstrich vor dem Nachsatz mit Betonung, kein Komma mitten in einer Aussage.
- **Aussprache:** keine englischen Wörter, wenn es ein deutsches gibt („Leistungssteigerung“ statt „Tuning“).
  Namen wie „Abt“ werden als Wort gesprochen.
- **Lowkey statt Werbung:** Das Auto ist das Thema. CarPlug kommt nur nebenbei vor („Hab ihn kurz gecheckt“).
- **Fakten:** Nur, was belegt ist. Forenangaben als solche kennzeichnen („berichten Halter“).
- **Gilt auch für Werbung:** Auch Werbespots laufen über offene Schleifen, nicht über Aufzählungen.

**Aus dem Retention-Clip (Loops-Video im Ordner):** Jede Zeile ist kurz und eine überraschende Tatsache, die
„Moment, was?“ auslöst („Mein Bruder war zwei Tage verschwunden.“ → „Wir fanden sein Auto am Flughafen.“ →
„Er hatte ein Ticket nach Vegas, nur Hinflug.“). Keine Anleitungs-Ketten („Schalte auf P, R, D …“), sondern
Story-Schritte. Tipps nur als Ereignis formulieren („Es fängt schon beim Kaltstart an.“).

### Skript-Regel: Positionierung und Gefühlsbogen (Pflicht für jedes Skript, auch Werbung)

Pflicht für jedes Video und jede Werbung sind ab jetzt **beide** Regeln zusammen: die offenen Schleifen
(oben) und dieser Gefühlsbogen. Die Schleifen halten den Zuschauer, der Gefühlsbogen bestimmt, womit er
rausgeht.

**Positionierung: CarPlug ist der Retter in Not („Deal-Retter“).** Der Gebrauchtwagenkauf ist von sich aus
eine Angst-Situation: abgezockt werden, versteckte Mängel, Privatkauf ohne Gewährleistung, zu viel zahlen.
Diese Angst ist schon da, wir nutzen sie. Aber **Angst ist nur der Auslöser, nie das Gefühl am Ende.**
Nur Angst wirkt wie Panikmache oder billige Werbung.

Jedes Skript läuft durch diesen Bogen:

1. **Angst (Auslöser, Satz 1–2):** konkrete Gefahr mit Zahl oder Detail. Nicht „Viele Autos haben Mängel“,
   sondern „Bei diesem S5 fehlt ein Papier, und das kann teuer werden.“
2. **Aha (Mitte):** Das versteckte Detail wird aufgedeckt. Der Zuschauer weiß jetzt etwas, das andere nicht
   wissen.
3. **Erleichterung (vor Schluss):** Es gibt einen Ausweg: Woran man es erkennt, wonach man fragt, wie man
   verhandelt, wo es dasselbe Auto günstiger gibt.
4. **Triumph (Schluss):** Der Zuschauer fühlt sich überlegen („Jetzt weißt du mehr als der Verkäufer“,
   „4.010 Euro gespart“). Danach schließt der letzte Satz die erste Schleife (Loop).

Prüfen vor jeder Aufnahme:

- **Der Zuschauer ist der Gerettete, CarPlug nur das Werkzeug.** „Du“ statt „wir“. CarPlug kommt in
  Content-Videos nur nebenbei vor („Hab ihn gecheckt“), in Werbung als Retter in Schritt 3.
- **Das Ende ist nie Angst.** Endet ein Skript mit einem Schock (z. B. einer hohen Summe), fehlt Schritt 3
  und 4: Ausweg und Überlegenheit nachliefern.
- **Gefühle erschaffen, nicht nur nutzen (Emotions-Video):** Bestehende Angst aufgreifen und dann gezielt
  Dopamin (Ersparnis-Zahl), Erleichterung (Ausweg, z. B. Gewährleistung) und Vorfreude („Und dann hat CarPlug
  etwas gefunden, womit keiner rechnet.“) auslösen. Angebote nie einfach „vor die Nase knallen“.
- Die Abgabe-Tabelle hat zusätzlich die Spalte **Rolle** (Gefahr / Retter / Gerettet), damit sichtbar ist, wo
  Angst ausgelöst wird und wo CarPlug rettet.
- **Gefühle verkaufen, nicht Funktionen.** Nicht „KI prüft 50 Datenpunkte“, sondern „das Gefühl, mehr zu
  wissen als der Verkäufer“.
- **Farben im Schnitt folgen dem Bogen:** Rot für Gefahr und Kosten, Grün für Rettung und Ersparnis.
- **App immer so stark wie möglich zeigen, keine Relativierungen:** Sätze wie „Prüfen musst du ihn trotzdem“
  oder „Der Preis sagt nichts über den Zustand“ heben die Auflösung wieder auf und gehören nicht ins Skript.
  Was CarPlug gefunden hat, steht als Ergebnis da („Gefunden hat ihn CarPlug“). Nichts Falsches behaupten,
  aber unnötige Einschränkungen weglassen.
- **Name im Skript:** immer nur „CarPlug“ sagen, nie „CarPlug AI“ (auch in Werbung).
- **Echte Stärken zeigen, nichts Offensichtliches:** CarPlug wird nur für das gefeiert, was ein Käufer allein
  nicht kann: was das Auto wirklich wert ist (Marktwert mit Abzug für Schäden), Zielpreis und fertiger
  Verhandlungssatz, typische Schwachstellen und Prüfpunkte, Kosten pro Jahr und die deutschlandweite Suche nach
  dem günstigeren Zwilling. Nie als Leistung verkaufen, was jeder selbst im Inseratstext lesen kann
  (z. B. „CarPlug hat die Unfallschäden gefunden“, wenn sie im Text stehen).

### Pflicht beim Abgeben jedes Skripts: Satz-für-Satz-Kette

Jedes Skript (Content und Werbung) wird immer in dieser Form abgegeben, damit die Prüfung sichtbar ist:

1. Das Skript zum Einsprechen in einem Codeblock.
2. Darunter eine Tabelle mit **jedem Satz**:

   | Satz | Frage im Kopf | Gefühl |
   |---|---|---|
   | Kurzfassung des Satzes | Welche Frage bleibt nach diesem Satz offen? | Angst / Aha / Erleichterung / Triumph |

Prüfen vor dem Abschicken:

- **Jeder Satz** beantwortet die Frage des vorigen und hinterlässt eine neue („Warum kostet der so viel?“,
  „Warum hätte ich zu viel gezahlt?“). Nur der letzte Satz darf ohne neue Frage sein: Er schließt die erste
  Schleife (Loop).
- Der Gefühlsbogen ist vollständig: Angst am Anfang, Aha, Erleichterung, Triumph am Ende, nie Angst am Schluss.
- Keine Relativierungen, nur „CarPlug“, nur echte Stärken der App, nur belegte Fakten.
- Caption mit Hashtags unter 100 Zeichen dazu.
- **Langfristig Bewegung:** Wiederkehrender Gedanke „Kauf nie wieder blind“. CarPlug-Zuschauer sind die,
  die vorher prüfen.

### So wird geschnitten

- **Wie eine durchgehende Aufnahme:** Die Clips laufen in Aufnahme-Reihenfolge (nach Dateiname) flüssig nach
  vorne – nie vor und wieder zurück. Geschnitten wird nur nach vorne, zu der Stelle, über die gerade gesprochen
  wird. Einzige Ausnahme: Für „Link kopieren, einfügen, analysieren“ am Ende werden die Eingabe-Schritte noch
  einmal gezeigt.
- Hook und Einstieg („BMW 3 16 d, 7.990 Euro.“) zeigen nur das Inserat, der Score das Analyse-Ergebnis.
- Wird eine Zahl genannt (Preis, km, Score, realistischer Preis), **schneidet das Studio genau bei diesem Wort**
  auf die Stelle, an der sie auf dem Bildschirm steht, und **zoomt darauf**.
- Läuft eine Stelle länger, bleibt das Bild in Bewegung (leichter Zoom), statt wild herumzuspringen.
- Beim Grund („…, weil …“) wird auf genau diese Zeile im Ergebnis geschnitten, bei der Alternative auf die
  Alternative, bei „Link kopieren … einfügen … analysieren“ auf jeden einzelnen Schritt.
- Untertitel erscheinen Wort für Wort wie im Audi-Video: **GROSSBUCHSTABEN mit Satzzeichen** („RAUS:“, „EURO.“).
  Zahlen bleiben als Zahl stehen („178.000“), auch wenn sie ausgesprochen werden.
- Keine Werbe-Einblendung und keine Nennung der Webseite – low-key, der Name ist in der Aufnahme ja zu sehen.
  (Wer doch eine feste Zeile will: Einstellungen → „Feste Einblendung“.)
- Modellnamen werden wie gesagt gesprochen: „316d“ → „drei sechzehn d“, „520d“ → „fünf zwanzig d“.
- **Stock-Footage variieren:** Nicht in jedem Video dieselben Stock-Clips nehmen. Für jedes neue Video zuerst
  frische, noch nicht benutzte Clips suchen, die genau zum gesagten Satz passen (z. B. Regen auf der Scheibe bei
  „innen feucht“, Zündschloss bei „Kaltstart“). Bereits benutzte Clips nur, wenn es nichts Passenderes gibt.
- **FESTE REGEL – Bericht-Zeilen markieren, nur saubere Standbilder (gilt für jedes Video und jede Werbung):**
  Jede gezeigte Berichtstelle ist markiert und deutlich lesbar: keine doppelte Schrift, kein Verwackeln, keine
  Unschärfe. Vor dem Liefern werden alle markierten Einstellungen in einem Vorschaubild geprüft (Schrift scharf,
  Rahmen sitzt auf der richtigen Zeile). Ein unsauberes Bild wird ersetzt, bevor das Video rausgeht.
- **Bericht-Zeilen markieren:** Wird eine Stelle aus dem Bericht gezeigt, wird genau diese Zeile markiert
  (farbiger Rahmen mit leichter Hinterlegung, wischt beim Einblenden von links nach rechts darüber). Rot für
  Gefahr, Grün für Rettung und Ersparnis, Gelb für neutrale Zahlen. So sieht jeder, dass es dort wirklich steht.
- **Nur gestochen scharfe Standbilder vom Bericht:** Nie ein Bild mitten im Scrollen nehmen. Die Stelle wird per
  Texterkennung gesucht, und genommen wird das Standbild, auf dem sich das Bild am wenigsten bewegt.
- **Farben folgen dem Gefühlsbogen:** Gefahr-Sätze („Lass ihn stehen.“, „Ärger bei der HU.“) in Rot, Rettung und
  Ersparnis („vorher prüfen“, Euro-Beträge) in Grün.

### Ergebnis

Im Ordner `ausgabe` liegt pro Video:

- das **MP4** (1080×1920, fertig für TikTok, Reels und Shorts)
- eine **.txt** mit der Caption und dem Skript zum Kopieren. Die Caption (Text + Hashtags) ist **immer höchstens
  100 Zeichen** lang, Emojis doppelt gezählt – passt so als YouTube-Shorts-Titel und genauso für TikTok und Instagram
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
| Klang der Stimme | **Handy im Zimmer (Standard):** klingt wie der Originalton, live mit dem Handy aufgenommen – nicht wie ein drübergelegtes Voice-Over. Klangfarbe, Raumhall und das leise Grundrauschen werden aus deiner echten Aufnahme gemessen. **Sauber (Studio):** ohne Raum |
| Abstand & Raumklang | wie weit die Stimme vom Handy weg ist (0 = nah am Mund, 0,15 = sehr klar, aber schnell nach KI-Voice-Over; 0,5 = Standard, Handy auf dem Tisch, klingt live; 1 = weit weg im Zimmer) |
| Untertitel | ein Wort GROSS (wie Audi-Beispiel) · ein Wort weiß (wie BMW-Beispiel) · Schlüsselwörter rot · 2–3 Wörter mit gelbem Wort · keine |
| Feste Einblendung | optional, standardmäßig aus: Text, der klein über den Untertiteln steht |
| Untertitel-Höhe | wo die Wörter stehen |
| Zoom | auf das Gesagte zoomen (Preis, Score …) |
| Originalton | Ton der Clips leise unter deine Stimme legen |
| Musik | eigene Musik in den Ordner `musik` legen und Lautstärke wählen |
| Aussprache | nur falls ein Wort falsch klingt, z. B. `Peugeot = Pöscho`. Englische Wörter (CarPlug, Deal, Score, Smart-Repair …) einfach normal schreiben, sie werden englisch gesprochen. Die Untertitel zeigen immer das geschriebene Wort |

**Optional: lokale KI (Ollama)** – Wenn [Ollama](https://ollama.com) installiert ist (`ollama pull qwen2.5:7b`),
kann im Tab „Videos erstellen“ die Option „Lokale KI schreibt das Skript frei“ genutzt werden. Dann werden auch
freie Wünsche umgesetzt. Auch das ist kostenlos und läuft lokal.

## Geschwindigkeit

| PC | Ein 40-Sekunden-Video |
|---|---|
| mit NVIDIA-Grafikkarte (ab 8 GB) | ca. 1–3 Minuten |
| nur Prozessor | ca. 10–20 Minuten (20 s Voice-Over: ca. 3 Minuten) |

Die Clip-Analyse passiert nur einmal pro Clip.
