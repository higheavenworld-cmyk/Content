Bitte lege eine NEUE Datei an: src/lib/listing-parser.ts
Übernimm den folgenden Code exakt 1:1, ohne etwas zu ändern oder zu kürzen. Ändere sonst keine anderen Dateien.

```ts
/**
 * Liest geteilte Inserats-Texte aus (mobile.de, AutoScout24, Kleinanzeigen, Heycar,
 * Autohero, Händlerseiten …). Der Link darf irgendwo im Text stehen: davor, danach
 * oder dazwischen. Erkannt werden Fahrzeugname, Preis, Kilometerstand, Erstzulassung,
 * Leistung und Kraftstoff, aus dem Begleittext und aus der URL selbst.
 */

export interface ParsedListing {
  url?: string;
  host?: string;
  /** z. B. "Audi S5 Cabriolet Quattro" */
  title?: string;
  make?: string;
  price?: number;
  mileage?: number;
  /** "MM/JJJJ" oder "JJJJ" */
  firstRegistration?: string;
  year?: string;
  powerPs?: number;
  fuel?: string;
  transmission?: string;
}

// Mehrteilige Marken zuerst, damit "land-rover" nicht als "land" endet.
const MULTI_WORD_BRANDS: Record<string, string> = {
  "mercedes benz": "Mercedes-Benz",
  "land rover": "Land Rover",
  "alfa romeo": "Alfa Romeo",
  "aston martin": "Aston Martin",
  "rolls royce": "Rolls-Royce",
  "lynk co": "Lynk & Co",
};

const BRANDS: Record<string, string> = {
  abarth: "Abarth",
  alpina: "Alpina",
  alpine: "Alpine",
  audi: "Audi",
  bentley: "Bentley",
  bmw: "BMW",
  byd: "BYD",
  cadillac: "Cadillac",
  chevrolet: "Chevrolet",
  chrysler: "Chrysler",
  citroen: "Citroën",
  cupra: "Cupra",
  dacia: "Dacia",
  dodge: "Dodge",
  ds: "DS",
  ferrari: "Ferrari",
  fiat: "Fiat",
  ford: "Ford",
  genesis: "Genesis",
  honda: "Honda",
  hyundai: "Hyundai",
  infiniti: "Infiniti",
  jaguar: "Jaguar",
  jeep: "Jeep",
  kia: "Kia",
  lamborghini: "Lamborghini",
  lancia: "Lancia",
  lexus: "Lexus",
  maserati: "Maserati",
  mazda: "Mazda",
  mclaren: "McLaren",
  mercedes: "Mercedes-Benz",
  mg: "MG",
  mini: "MINI",
  mitsubishi: "Mitsubishi",
  nissan: "Nissan",
  opel: "Opel",
  peugeot: "Peugeot",
  polestar: "Polestar",
  porsche: "Porsche",
  renault: "Renault",
  saab: "Saab",
  seat: "Seat",
  skoda: "Škoda",
  smart: "smart",
  ssangyong: "SsangYong",
  subaru: "Subaru",
  suzuki: "Suzuki",
  tesla: "Tesla",
  toyota: "Toyota",
  volkswagen: "Volkswagen",
  volvo: "Volvo",
  vw: "Volkswagen",
};

const FUELS: Record<string, string> = {
  benzin: "Benzin",
  diesel: "Diesel",
  elektro: "Elektro",
  hybrid: "Hybrid",
  "plug-in-hybrid": "Plug-in-Hybrid",
  lpg: "Autogas (LPG)",
  autogas: "Autogas (LPG)",
  erdgas: "Erdgas (CNG)",
  cng: "Erdgas (CNG)",
  wasserstoff: "Wasserstoff",
};

/** Wörter, ab denen ein URL-Slug nicht mehr zum Modellnamen gehört. */
const SLUG_STOP_WORDS = new Set([
  ...Object.keys(FUELS),
  "electric",
  "petrol",
  "gasoline",
  // Farben
  "schwarz", "weiss", "weiß", "blau", "rot", "grau", "silber", "gruen", "grün", "gelb",
  "orange", "braun", "beige", "gold", "violett", "lila", "black", "white", "blue", "red",
  "grey", "gray", "silver", "green",
  // Ausstattung / Füllwörter
  "navi", "led", "ahk", "leder", "pano", "panorama", "kamera", "sitzheizung", "acc",
  "garantie", "scheckheft", "unfallfrei", "tuev", "tüv", "neu", "top", "mwst", "vb",
  "sitze", "sportsitze", "massage", "bo", "bang", "olufsen", "matrix", "hud", "headup",
  "standheizung", "keyless", "virtual", "cockpit", "carplay", "memory", "luft", "luftfederung",
  "xenon", "laser", "distronic", "burmester", "harman", "kardon", "soft", "close", "softclose",
  "cat", "id", "angebot", "angebote", "inserat", "details", "gebrauchtwagen",
]);

const SLUG_SKIP_WORDS =
  /^(kauf|kaufen|gebraucht|gebrauchtwagen|auto|autos|fahrzeug|fahrzeuge|angebot|angebote|details|inserat|anzeige|s-anzeige|de|fr|nl|en|at|ch|www|html?|php)$/i;

const UPPERCASE_TOKENS = new Set([
  "tdi", "tsi", "tfsi", "gti", "gtd", "gte", "gtc", "amg", "rs", "st", "gt", "gts", "cdi",
  "hdi", "dci", "crdi", "vtec", "mpi", "ev", "phev", "suv", "xdrive", "sdrive", "4matic",
  "awd", "4x4", "dsg", "cvt", "svr", "svo", "jcw", "r", "m", "e-tron",
]);

const FIELD_LABEL =
  /^(preis|kaufpreis|verkaufspreis|km|kilometer|kilometerstand|laufleistung|erstzulassung|ez|baujahr|bj|leistung|ps|kw|kraftstoff|getriebe|motor|farbe|standort|händler|haendler|verkäufer|price|mileage)\b/i;

const SHARE_PHRASE =
  /(angebot|gefunden|schau dir|sieh dir|guck dir|check|inserat|anzeige|teilen|geteilt|wie findest|was hältst|was haeltst|link|https?:)/i;

// ---------------------------------------------------------------------------

/** "35.500" → 35500, "35.500,00 €" → 35500, "63 000" → 63000 */
export function parseGermanNumber(raw: string | number | undefined | null): number | undefined {
  if (raw === undefined || raw === null) return undefined;
  if (typeof raw === "number") return Number.isFinite(raw) && raw > 0 ? Math.round(raw) : undefined;
  const cleaned = raw
    .trim()
    .replace(/,-$/, "")
    .replace(/,\d{1,2}$/, "") // Nachkommastellen abschneiden
    .replace(/[^\d]/g, "");
  if (!cleaned) return undefined;
  const n = Number(cleaned);
  return Number.isFinite(n) && n > 0 ? n : undefined;
}

function titleCaseToken(word: string): string {
  const lower = word.toLowerCase();
  if (UPPERCASE_TOKENS.has(lower)) return lower === "e-tron" ? "e-tron" : lower.toUpperCase();
  // Kurze Modellkürzel wie a4, s5, x5, q7, rs6, gle → großschreiben
  if (/^[a-z]{1,3}\d{1,3}[a-z]?$/.test(lower)) return lower.toUpperCase();
  // Zahl-Modelle wie 320d, 118i, 2008 unverändert lassen
  if (/^\d/.test(lower)) return lower;
  return lower.charAt(0).toUpperCase() + lower.slice(1);
}

/** Sucht Marke in einer Wortliste, gibt Index, Länge und Anzeigename zurück. */
function findBrand(words: string[]): { index: number; length: number; name: string } | null {
  const lower = words.map((w) =>
    w.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""),
  );
  for (let i = 0; i < lower.length; i++) {
    const joined = lower[i].replace(/-/g, " "); // "mercedes-benz" als ein Wort
    if (MULTI_WORD_BRANDS[joined]) return { index: i, length: 1, name: MULTI_WORD_BRANDS[joined] };
    const pair = `${lower[i]} ${lower[i + 1] ?? ""}`;
    if (MULTI_WORD_BRANDS[pair]) return { index: i, length: 2, name: MULTI_WORD_BRANDS[pair] };
  }
  for (let i = 0; i < lower.length; i++) {
    if (BRANDS[lower[i]]) {
      // "mercedes benz" bereits oben, "mercedes" + "benz" getrennt abfangen
      const length = lower[i] === "mercedes" && lower[i + 1] === "benz" ? 2 : 1;
      return { index: i, length, name: BRANDS[lower[i]] };
    }
  }
  return null;
}

function extractFuel(text: string): string | undefined {
  const m = text.toLowerCase().match(/\b(plug-in-hybrid|benzin|diesel|elektro|hybrid|lpg|autogas|erdgas|cng|wasserstoff)\b/);
  return m ? FUELS[m[1]] : undefined;
}

// ---------------------------------------------------------------------------
// URL → Fahrzeugname

function titleFromUrl(url: URL): { title?: string; make?: string; fuel?: string; transmission?: string } {
  let path: string;
  try {
    path = decodeURIComponent(url.pathname);
  } catch {
    path = url.pathname;
  }

  const segments = path.split("/").filter(Boolean);
  const candidates = segments
    .map((seg) =>
      seg
        .replace(/\.(html?|php|aspx?)$/i, "")
        // AutoScout24: "...-cat_ma9gr2026...-<uuid>" → alles ab "-cat_" weg
        .replace(/[-_]cat_.*$/i, "")
        // UUID / lange Hex-IDs am Ende
        .replace(/[-_]?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i, "")
        .replace(/[-_][a-f0-9]{16,}$/i, ""),
    )
    .filter(Boolean);

  for (const seg of candidates) {
    const words = seg
      .split(/[-_+\s]+/)
      .filter((w) => w && !/^\d{5,}$/.test(w) && !SLUG_SKIP_WORDS.test(w));
    const brand = findBrand(words);
    if (!brand) continue;

    const fuel = extractFuel(words.join(" "));
    const transmission = extractTransmission(words.join(" "));
    const modelWords: string[] = [];
    for (const w of words.slice(brand.index + brand.length)) {
      if (SLUG_STOP_WORDS.has(w.toLowerCase())) break;
      // Ausstattungs-Präfix wie "rs-sitze", "m-paket", "s-line-sitze": nächstes Wort prüfen
      const next = words[words.indexOf(w, brand.index + brand.length) + 1]?.toLowerCase();
      if (/^(sitze|sportsitze|paket|lenkrad|felgen|fahrwerk|optik)$/.test(next ?? "")) break;
      // Einzelbuchstabe nach Zahl bleibt klein: "220 d", "330 e"
      if (/^[a-z]$/i.test(w) && /^\d+$/.test(modelWords[modelWords.length - 1] ?? "")) {
        modelWords.push(w.toLowerCase());
        if (modelWords.length >= 4) break;
        continue;
      }
      if (/^\d{4,}$/.test(w) && !/^(19|20)\d{2}$/.test(w)) break; // IDs
      if (/^(19|20)\d{2}$/.test(w)) break; // Baujahr nicht in den Namen
      modelWords.push(titleCaseToken(w));
      if (modelWords.length >= 4) break;
    }
    const deduped = modelWords.filter((w, i, a) => i === 0 || w.toLowerCase() !== a[i - 1].toLowerCase());
    const title = [brand.name, ...deduped].join(" ").trim();
    return { title, make: brand.name, fuel, transmission };
  }
  return {};
}

// ---------------------------------------------------------------------------
// Begleittext → Felder

function extractPrice(text: string): number | undefined {
  const patterns = [
    /(?:preis|kaufpreis|verkaufspreis|price|vb)\s*[:\-]?\s*(?:€|eur|euro)?\s*(\d{1,3}(?:[.\s']\d{3})+|\d{3,7})(?:,\d{1,2}|,-)?/i,
    /(?:€|eur)\s*(\d{1,3}(?:[.\s']\d{3})+|\d{3,7})(?:,\d{1,2}|,-)?/i,
    /(\d{1,3}(?:[.\s']\d{3})+|\d{3,7})(?:,\d{1,2}|,-)?\s*(?:€|eur\b|euro\b)/i,
  ];
  for (const p of patterns) {
    const m = text.match(p);
    const n = parseGermanNumber(m?.[1]);
    if (n && n >= 300 && n <= 5_000_000) return n;
  }
  return undefined;
}

function extractMileage(text: string): number | undefined {
  const patterns = [
    /(?:kilometerstand|km-stand|kilometer|laufleistung|mileage)\s*[:\-]?\s*(\d{1,3}(?:[.\s']\d{3})+|\d{1,7})/i,
    /(\d{1,3}(?:[.\s']\d{3})+|\d{1,7})\s*km\b/i,
  ];
  for (const p of patterns) {
    const m = text.match(p);
    const n = parseGermanNumber(m?.[1]);
    if (n !== undefined && n <= 2_000_000) return n;
  }
  return undefined;
}

function extractFirstRegistration(text: string): { firstRegistration?: string; year?: string } {
  const labelled = text.match(
    /(?:erstzulassung|ez|baujahr|bj)\.?\s*[:\-]?\s*(?:(0?[1-9]|1[0-2])\s*[/.\-]\s*)?((?:19|20)\d{2})/i,
  );
  const loose = text.match(/\b(0?[1-9]|1[0-2])\/((?:19|20)\d{2})\b/);
  const m = labelled ?? loose;
  if (!m) return {};
  const month = m[1] ? m[1].padStart(2, "0") : undefined;
  const year = m[2];
  return { firstRegistration: month ? `${month}/${year}` : year, year };
}

function extractPower(text: string): number | undefined {
  const kwPs = text.match(/(\d{2,4})\s*kw\s*\(\s*(\d{2,4})\s*ps\s*\)/i);
  if (kwPs) return Number(kwPs[2]);
  const ps = text.match(/(\d{2,4})\s*(?:ps|hp)\b/i);
  if (ps) return Number(ps[1]);
  const kw = text.match(/(\d{2,4})\s*kw\b/i);
  if (kw) return Math.round(Number(kw[1]) * 1.36);
  return undefined;
}

function extractTransmission(text: string): string | undefined {
  if (/\b(automatik|automatic|dsg|s[- ]?tronic|steptronic|tiptronic|pdk|cvt)\b/i.test(text)) return "Automatik";
  if (/\b(schaltgetriebe|manuell|schalter|manual)\b/i.test(text)) return "Manuell";
  return undefined;
}

/** Freitext ohne URL und ohne Feldzeilen → Fahrzeugname (wenn vorhanden). */
function titleFromText(text: string): { title?: string; make?: string } {
  const parts = text
    .split(/\n|(?<=[.!?])\s+/)
    .map((p) => p.trim())
    .filter(Boolean)
    .filter((p) => !FIELD_LABEL.test(p));

  // 1. Satz/Zeile mit Markenname
  for (const part of parts) {
    const cleaned = part
      .replace(/^(?:gerade\s+)?bei\s+#?[\w.-]+\s+gefunden[.:!]?\s*/i, "")
      .replace(/\s*bei\s+(?:mobile\.de|autoscout24|kleinanzeigen|heycar|autohero|carwow|pkw\.de)\s+gefunden[.:!]?/i, "")
      .replace(/^(?:schau|sieh|guck)\s+dir\s+(?:dieses|das|mal)\s+(?:angebot|inserat|auto)\s+an[:.!]?\s*/i, "")
      .replace(/[,;:\s]+$/, "")
      .trim();
    const words = cleaned.split(/\s+/);
    const brand = findBrand(words.map((w) => w.replace(/[^\p{L}\p{N}-]/gu, "")));
    if (brand) {
      const rest = words
        .slice(brand.index + brand.length)
        .join(" ")
        .replace(/\s*(?:[|–—,;]|\s-\s).*$/, "") // "BMW 320d | 25.900 €" / "E 220 d, 2019, …" abschneiden
        .replace(/\s*\b(?:ez|erstzulassung|bj|baujahr)\b.*$/i, "")
        .replace(/\s*(?:€|eur)\s*[\d.,]+.*$/i, "")
        .replace(/\s*\d[\d.,]*\s*(?:€|km|ps|kw)\b.*$/i, "")
        .trim();
      const title = `${brand.name} ${rest}`.trim().slice(0, 60);
      return { title, make: brand.name };
    }
  }

  // 2. Kurze, nicht-generische Zeile (z. B. "Golf 8 GTI")
  for (const part of parts) {
    if (part.length >= 3 && part.length <= 60 && !SHARE_PHRASE.test(part) && !/^\d+$/.test(part)) {
      return { title: part };
    }
  }
  return {};
}

// ---------------------------------------------------------------------------

export function extractUrl(raw: string): string | undefined {
  const m = raw.match(/https?:\/\/[^\s<>"'„“]+/i) ?? raw.match(/\b(?:www\.)?(?:[a-z0-9-]+\.)+(?:de|com|at|ch|eu|net)\/[^\s<>"']*/i);
  if (!m) return undefined;
  const url = m[0].replace(/[.,;:!?)\]]+$/, "");
  return /^https?:\/\//i.test(url) ? url : `https://${url}`;
}

/**
 * Hauptfunktion: nimmt den kompletten eingefügten Text (Link + beliebiger Text
 * davor/danach) und gibt alle erkennbaren Fahrzeugdaten zurück.
 */
export function parseSharedListing(raw: string): ParsedListing {
  const input = raw.trim();
  if (!input) return {};

  const result: ParsedListing = {};
  const url = extractUrl(input);
  let parsedUrl: URL | undefined;
  if (url) {
    try {
      parsedUrl = new URL(url);
      result.url = parsedUrl.toString();
      result.host = parsedUrl.hostname.toLowerCase().replace(/^www\./, "");
    } catch {
      parsedUrl = undefined;
    }
  }

  // Text ohne URL(s) für die Feldsuche
  const text = input.replace(/https?:\/\/\S+/gi, " ").replace(/[ \t]+/g, " ").trim();

  result.price = extractPrice(text);
  result.mileage = extractMileage(text);
  Object.assign(result, extractFirstRegistration(text));
  result.powerPs = extractPower(text);
  result.transmission = extractTransmission(text);
  result.fuel = extractFuel(text);

  // Name: zuerst aus Begleittext mit Marke, sonst aus URL-Slug, sonst kurzer Freitext
  const fromText = titleFromText(text);
  const fromUrl = parsedUrl ? titleFromUrl(parsedUrl) : {};

  if (fromText.make) {
    result.title = fromText.title;
    result.make = fromText.make;
  } else if (fromUrl.title) {
    result.title = fromUrl.title;
    result.make = fromUrl.make;
  } else if (fromText.title) {
    result.title = fromText.title;
  }
  result.fuel ??= fromUrl.fuel;
  result.transmission ??= fromUrl.transmission;

  // Leere Felder entfernen
  for (const key of Object.keys(result) as (keyof ParsedListing)[]) {
    if (result[key] === undefined || result[key] === "") delete result[key];
  }
  return result;
}

/** Kurze Zusammenfassung, z. B. "35.500 € · 63.000 km · EZ 03/2018" */
export function summarizeListing(p: {
  price?: number;
  mileage?: number;
  firstRegistration?: string;
  powerPs?: number;
  fuel?: string;
}): string {
  const fmt = new Intl.NumberFormat("de-DE");
  return [
    p.price ? `${fmt.format(p.price)} €` : null,
    p.mileage !== undefined ? `${fmt.format(p.mileage)} km` : null,
    p.firstRegistration ? `EZ ${p.firstRegistration}` : null,
    p.powerPs ? `${p.powerPs} PS` : null,
    p.fuel ?? null,
  ]
    .filter(Boolean)
    .join(" · ");
}
```
