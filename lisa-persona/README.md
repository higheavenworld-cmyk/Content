# Lisa (@lisaa.bln003): komplettes Persona-Set-up für CarPlug

Faceless-Creatorin, 23, Berlin. Sie liebt Autos, hat aber keine Ahnung von Technik und lässt deshalb jedes
Inserat von der **CarPlug-KI** prüfen. Man sieht nie ihr Gesicht: nur Hände, Rücken, Haare, Outfit und ihr Auto.

| Datei | Inhalt |
|---|---|
| [01-PERSONA.md](01-PERSONA.md) | Charakter, Hintergrundgeschichte, Sprache, **Look-Bibel** (was in jedem Bild gleich bleiben muss) |
| [02-PROFIL-SETUP.md](02-PROFIL-SETUP.md) | Name, Bio, Profilbild, Highlights, Link, angepinnte Posts (TikTok + Instagram) |
| [03-CONTENT-STRATEGIE.md](03-CONTENT-STRATEGIE.md) | Formate, Hook-Bank, Caption-Formel, Hashtags, Sounds, Posting-Zeiten, Kennzahlen |
| [04-30-TAGE-PLAN.md](04-30-TAGE-PLAN.md) | 30 fertige Posts mit Slide-Texten und Captions |
| [05-PROMPTS.md](05-PROMPTS.md) | Master-Prompt plus alle Bild- und Video-Prompts für eine konstante Optik |
| [06-REGELN.md](06-REGELN.md) | Werbekennzeichnung, KI-Label, Bildrechte: damit der Account nicht gesperrt wird |
| [tools/karussell.py](tools/karussell.py) | Legt Text-Overlays im TikTok-Stil auf deine Bilder (wie im Referenzvideo) |

## Workflow pro Post (ca. 15 Minuten)

1. Inserat aussuchen (mobile.de / AutoScout24) → Screenshot.
2. Inserat in **carplug.online** analysieren → Screenshot vom Ergebnis (Score, Warnungen).
3. Passendes Lisa-Bild aus der Bildbank nehmen oder mit [05-PROMPTS.md](05-PROMPTS.md) neu erzeugen.
4. Slides bauen: `python tools/karussell.py plan.txt` (oder Text direkt in TikTok einfügen).
5. Hochladen mit Caption aus dem Plan, **KI-Label an**, **Werbung/Bezahlte Partnerschaft an**, Trend-Sound.

## Referenz: so sieht das Erfolgsformat aus (dein Video, 2.281 Aufrufe)

Foto-Karussell, 4 Slides, Sound „Mimosa“:
1. Inserat-Screenshot: **„21.000 km für 14.500 €?! Zu gut? 😳“**
2. CarPlug-App am Laptop: **„Ich lass die KI checken, ob der Deal echt ist 🤞“**
3. Ergebnis: **„82/100 – aber Laufleistung prüfen 👀“**
4. Hand am Audi-Lenkrad: **„Nach dem Check: 1. Fahrt 🥳“**

Caption: *„Wenn man keine Ahnung hat aber unbedingt den Audi will 😅😍“*
Das ist das Grundformat. Alles in diesem Ordner baut darauf auf.

## Karussell-Tool

Voraussetzung: Python mit Pillow (`pip install pillow`, ist mit CarPlug Studio schon installiert).

```
python tools/karussell.py mein-post/plan.txt
```
`plan.txt` (eine Slide pro Zeile, `/` = Zeilenumbruch, optional `| mitte` oder `| unten`):
```
inserat.png | 21.000 km für 14.500 €?! / Zu gut? 😳
carplug.png | Ich lass die KI checken, / ob der Deal echt ist 🤞
score.png   | 82/100 – aber / Laufleistung prüfen 👀
lenkrad.png | Nach dem Check: / 1. Fahrt 🥳 | mitte
```
Ergebnis: `mein-post/slides/01.png …` in 1080×1920, Emojis farbig (Windows, Mac und Linux mit Noto-Emoji).
