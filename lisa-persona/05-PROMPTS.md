# 05 – Prompts für Bilder und Videos

Alle Prompts sind auf Englisch, weil die Bild- und Video-KIs damit am zuverlässigsten arbeiten.
Ausgelegt für **Higgsfield** (Bild: GPT Image / Nano Banana Pro, Video: Seedance / Kling); funktionieren
auch in Midjourney, Flux oder Runway.

## So bleibt Lisa in jedem Bild gleich

1. **Master-Block** (unten) **immer** unverändert an jeden Prompt hängen.
2. Das erste gelungene Bild jeder Perspektive als **Referenzbild** speichern und bei allen weiteren Bildern als
   Referenz mitgeben (Higgsfield: als „Element“ anlegen, Name `lisa`, dann `<<<element_id>>>` im Prompt;
   Midjourney: `--cref`/`--oref`).
3. Für Videos **immer Bild → Video** (Startbild aus der Bildbank), nie reines Text → Video. So bleiben Hände, Nägel,
   Schmuck und Auto identisch.
4. Nach jeder Generierung prüfen (Checkliste ganz unten). Ein falsches Detail (andere Nagelfarbe, Silberring, falsches
   Auto) → verwerfen.

## Master-Block (an jeden Prompt anhängen)

```
Recurring character "Lisa": young woman, 23, face never visible. Very long straight dark-brown hair.
Light skin with warm undertone. Almond-shaped milky soft-pink nails, medium length. Thin gold ring on right
index finger, delicate gold chain bracelet on right wrist. Her car "Blanca": white Audi A5 coupe (2015, 8T),
S-line flat-bottom leather steering wheel, black wheels, license plate blurred. Phone: iPhone in a glossy red case.
Style: candid iPhone photo, slight film grain, warm natural colors, authentic social media look, not studio,
not overly perfect. No face, no text, no logos except the Audi rings.
```

Negativ-Prompt (wo möglich): `face, eyes, lips, profile view of face, silver jewelry, red nails, dark nails,
french nails, tattoos, watermark, text, different car, sedan, SUV, studio lighting, cartoon`

## Bild-Prompts

| ID | Verwendung | Format |
|---|---|---|
| P-01 | **Neues Profilbild**, Rückenansicht Motorhaube Sonnenuntergang | 1:1 |
| P-02 | POV Hand am Lenkrad (Signature-Shot) | 9:16 |
| P-03 | Over-the-shoulder, rotes iPhone mit CarPlug-Ergebnis | 9:16 |
| P-04 | Spiegel-Shot im Autohaus, Handy verdeckt Gesicht | 9:16 |
| P-05 | Laptop mit CarPlug, Matcha | 9:16 |
| P-06 | Waschanlage | 9:16 |
| P-07 | Iced Matcha im Getränkehalter | 9:16 |
| P-08 | Nachts mit Schlüssel vor Armaturenbrett | 9:16 |
| P-09 | Tankstelle nachts, Rückenansicht | 9:16 |
| P-10 | Autohaus-Hof, läuft zwischen Autos (von hinten) | 9:16 |

**P-01 Profilbild**
```
Photo from behind: Lisa sitting on the hood of her white Audi A5 coupe at the edge of a wide wheat field in
Brandenburg at sunset, one arm raised to the sky, long dark-brown hair falling down her back, wearing an
oversized cropped black hoodie and light-wash jeans. Orange and blue sky with scattered clouds, power pylon in the
distance. Composition centered for a circular profile crop. Seen only from the back.
```

**P-02 Lenkrad-POV**
```
POV from the driver's seat of the white Audi A5: Lisa's left hand resting on the S-line steering wheel,
sleeve of an oversized cream-white hoodie, her knees in light-wash wide jeans visible below, soft daylight through
the windshield.
```

**P-03 Handy mit Ergebnis**
```
Over-the-shoulder close-up: Lisa's hand holding her red-cased iPhone, the screen shows a dark app interface with
a red circular score gauge, cream-white hoodie sleeve, blurred used car dealership lot in the background, overcast
daylight.
```
Tipp: Das Handy-Display danach in Canva/CapCut mit einem **echten** CarPlug-Screenshot ersetzen.

**P-04 Spiegel im Autohaus**
```
Mirror selfie in the glass wall of a car dealership showroom: Lisa holds her red-cased iPhone directly in front
of her face so the face is fully hidden, oversized cream-white hoodie, light jeans, white sneakers, long dark-brown
hair, white cars in the showroom behind her.
```

**P-05 Laptop**
```
Top-down shot of a wooden desk: MacBook showing a dark website with a red and black car analysis dashboard,
Lisa's hands typing, cream-white hoodie sleeves, iced matcha latte in a clear cup next to the laptop, red hair tie
on her wrist, soft window light.
```
Tipp: Bildschirm durch echten Screenshot von carplug.online ersetzen.

**P-06 Waschanlage**
```
Inside the white Audi A5 in an automatic car wash, colorful foam on the windshield, Lisa's hand on the steering
wheel, oversized black hoodie sleeve, playful moody light.
```

**P-07 Matcha**
```
Close-up of the center console of the white Audi A5: Lisa's hand placing an iced matcha latte into the cup holder,
several hair ties around the cup holder, cream-white hoodie sleeve, daylight.
```

**P-08 Schlüssel nachts**
```
At night inside the white Audi A5: Lisa's hand holding the Audi car key with a small red keychain in front of the
illuminated dashboard, sleeve of an oversized black hoodie, city lights bokeh through the windshield.
```

**P-09 Tankstelle**
```
Night shot from behind: Lisa at a fuel pump refueling her white Audi A5, long dark-brown hair, oversized black
hoodie, light jeans, cold fluorescent station lights, wet asphalt reflections.
```

**P-10 Autohaus-Hof**
```
Seen from behind: Lisa walking between rows of used cars at an outdoor dealership lot, holding her red-cased
iPhone, long dark-brown hair, cream-white hoodie, light wide jeans, white sneakers, overcast afternoon.
```

## Video-Prompts (immer Bild → Video, 5–10 Sekunden, 9:16)

| ID | Startbild | Prompt |
|---|---|---|
| V-01 | P-02 | `The car drives slowly forward, her hand gently turns the steering wheel, light and shadows move across the hoodie sleeve, subtle handheld camera shake, natural.` |
| V-02 | P-01 (oder Feldweg-Variante) | `Wind blows through her long dark-brown hair, she slowly lowers her arm, clouds drift, sun sets, gentle handheld camera, cinematic but authentic.` |
| V-03 | Fahrerfenster-Shot | `Her hand stretches out of the open driver window, fingers gliding through the warm evening wind, wheat fields pass by in the background, golden hour.` |
| V-04 | P-02 | `Comedic: her hands quickly spin the steering wheel left and right while trying to park, slightly chaotic handheld camera, real-life funny moment.` |
| V-05 | P-09 | `She removes the fuel nozzle and hangs it back, walks to the driver door, neon station light flickers, camera stays behind her, no face.` |
| V-06 | P-03 (Display: Anruf) | `Her phone vibrates with an incoming call, she lifts it slightly and swipes to answer, camera over her shoulder, face never visible.` |

## Qualitäts-Checkliste (vor jedem Post)

- [ ] Kein Gesicht, auch nicht im Spiegel, Fenster oder im Handy-Display
- [ ] Nägel: Mandelform, milchiges Soft-Pink
- [ ] Goldring rechter Zeigefinger + Goldarmband
- [ ] Haare: lang, glatt, dunkelbraun
- [ ] Auto: weißer A5 **Coupé**, S-line-Lenkrad, Kennzeichen unscharf
- [ ] Handyhülle rot
- [ ] Keine KI-Fehler: Fingeranzahl, verbogene Lenkräder, falsche Logos, kaputte Schrift
- [ ] Display-Inhalte durch echte CarPlug-Screenshots ersetzt
- [ ] KI-Label in TikTok/Instagram gesetzt (siehe 06-REGELN.md)
