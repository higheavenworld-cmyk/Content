Bitte ERSETZE den kompletten Inhalt der Datei src/routes/start.tsx durch den folgenden Code, exakt 1:1, ohne etwas zu ändern oder zu kürzen. Die Datei src/lib/listing-parser.ts existiert bereits. Falls beim Bauen ein Fehler auftritt (z. B. weil previewListing andere Felder liefert), behebe nur diesen Fehler, ohne Design oder Texte zu ändern.

```tsx
import { createFileRoute } from "@tanstack/react-router";
import { useCallback, useEffect, useMemo, useState, type KeyboardEvent } from "react";
import { useServerFn } from "@tanstack/react-start";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Car,
  Check,
  CheckCircle2,
  Link2,
  Loader2,
  Lock,
  PencilLine,
  Scale,
  ShieldAlert,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Logo } from "@/components/carplug/Logo";
import { Paywall, type GuestSetup } from "@/components/carplug/Paywall";
import { DealRescueShowcase } from "@/components/carplug/DealRescueShowcase";
import { useI18n } from "@/lib/i18n";
import { getVisitorLocale } from "@/lib/locale.functions";
import { useOnboarding } from "@/lib/useOnboarding";
import { previewListing } from "@/lib/onboarding-preview.functions";
import { parseGermanNumber, parseSharedListing, summarizeListing } from "@/lib/listing-parser";
import logoAsset from "@/assets/carplug-icon.png.asset.json";

export const Route = createFileRoute("/start")({
  head: () => ({
    meta: [
      { title: "Dein Wunschauto prüfen & vergleichen – CarPlug" },
      {
        name: "description",
        content: "Fahrzeug-Link einfügen, Deal-Score berechnen und günstigere Alternativen finden.",
      },
      { property: "og:title", content: "Dein Wunschauto prüfen & vergleichen – CarPlug" },
      {
        property: "og:description",
        content: "Fahrzeugcheck, Marktwert und deutschlandweite Alternativensuche: dein Einstieg.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Start,
});

const QUICK_CAR_SUGGESTIONS = [
  "BMW 320d",
  "VW Golf 8",
  "Audi A4 Avant",
  "Mercedes C 220 d",
  "Tesla Model 3",
  "Porsche 911",
];

const SETUP_KEY = "carplug.setup";
const MAX_YEAR = new Date().getFullYear() + 1;

type InputTab = "link" | "manual";
type InputKind = "link" | "query" | "manual";

interface LoadingPhase {
  title: string;
  sub: string;
}

/** Alles, was wir über das Fahrzeug wissen – aus Link, Text oder manueller Eingabe. */
interface VehicleInfo {
  title: string;
  make?: string;
  model?: string;
  price?: number;
  mileage?: number;
  firstRegistration?: string;
  year?: string;
  engine?: string;
  powerPs?: number;
  fuel?: string;
  transmission?: string;
  modifications?: string;
  description?: string;
  listingUrl?: string;
  source?: string;
}

/** Gleiche Felder wie die manuelle Fahrzeuganalyse in der CarPlug-App. */
interface ManualForm {
  make: string;
  model: string;
  year: string;
  engine: string;
  mileage: string;
  power: string;
  transmission: "" | "Automatik" | "Manuell";
  price: string;
  modifications: string;
  description: string;
}

const EMPTY_MANUAL_FORM: ManualForm = {
  make: "",
  model: "",
  year: "",
  engine: "",
  mileage: "",
  power: "",
  transmission: "",
  price: "",
  modifications: "",
  description: "",
};

const PHASES_LINK: LoadingPhase[] = [
  {
    title: "Inserat-HTML & Verkäufer-Profil entschlüsselt",
    sub: "Fahrzeugdaten, Erstzulassung und Inseratstext erfasst",
  },
  {
    title: "Klausel- & Risikoscan im Inseratstext",
    sub: "Prüfung auf „Kundenauftrag“, Gewährleistungsausschluss & Warnsignale",
  },
  {
    title: "Ausstattungs-Audit & Marktwert-Modell geladen",
    sub: "Echtzeit-Abgleich mit über 480.000 aktuellen Vergleichsangeboten",
  },
  {
    title: "Deutschlandweiter Deal-Retter-Scan",
    sub: "Suche nach identischen Zwillingen mit weniger Kilometern oder besserem Preis",
  },
  {
    title: "Alternativen entdeckt · Deal-Score & Report versiegelt",
    sub: "Ergebnisbericht, Zielpreis und Verhandlungstipps bereitgestellt",
  },
];

const PHASES_QUERY: LoadingPhase[] = [
  {
    title: "Baureihen-Archiv & Spezifikationen geladen",
    sub: "Modellhistorie, Motorkennbuchstaben und Baujahre identifiziert",
  },
  {
    title: "Echtdaten-Mängelkatalog für Motor & Getriebe",
    sub: "Bekannte Schwachstellen, Reparaturkosten & Rückrufe abgerufen",
  },
  {
    title: "Marktwert-Kurve & Händlereinkaufspreise berechnet",
    sub: "Aktuelle Preisspannen und realer Verhandlungsspielraum ermittelt",
  },
  {
    title: "Deutschlandweiter Deal-Retter-Radar",
    sub: "Prüfung auf verfügbare Vergleichsangebote im Markt",
  },
  {
    title: "Realistischer Zielpreis & Checkliste versiegelt",
    sub: "Prüfpunkte für die Besichtigung und Verhandlungsgrundlage bereit",
  },
];

const PHASES_MANUAL: LoadingPhase[] = [
  {
    title: "Fahrzeugprofil & Laufleistungs-Plausibilität erfasst",
    sub: "Kilometerstand und Alter auf typische Verschleißgrenzen abgeglichen",
  },
  {
    title: "Verschleißintervall & anstehende Großwartungen ermittelt",
    sub: "Zahnriemen/Steuerkette, Bremsen, Getriebeöl und Fahrwerk geprüft",
  },
  {
    title: "Preis-Forensik & Händlerspielraum berechnet",
    sub: "Wunschpreis gegen den realen Marktspiegel abgeglichen",
  },
  {
    title: "Deutschlandweiter Deal-Retter-Scan",
    sub: "Günstigere Alternativen mit besserem Preis-Leistungs-Verhältnis gesucht",
  },
  {
    title: "Einsparpotenzial & Deal-Score versiegelt",
    sub: "Verhandlungs-Zielpreis und detaillierter Prüfbericht gesichert",
  },
];

const fieldClass =
  "h-11 w-full rounded-lg border border-input bg-surface px-3 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20";
const labelClass = "block text-xs font-semibold text-muted-foreground mb-1";

function str(v: unknown): string | undefined {
  if (typeof v === "string" && v.trim()) return v.trim();
  if (typeof v === "number" && Number.isFinite(v)) return String(v);
  return undefined;
}

function Start() {
  const { lang, t } = useI18n();
  const detectLocale = useServerFn(getVisitorLocale);
  const runPreview = useServerFn(previewListing);

  const [step, setStep] = useState(0); // 0: Input, 1: Loading, 2: Paywall
  const [tab, setTab] = useState<InputTab>("link");
  const [country, setCountry] = useState("DE");

  // Tab: Link oder Freitext (Link darf irgendwo im Text stehen)
  const [inputValue, setInputValue] = useState("");

  // Tab: Manuelle Eingabe (gleiche Felder wie in der App)
  const [manualForm, setManualForm] = useState<ManualForm>(EMPTY_MANUAL_FORM);
  const setField = <K extends keyof ManualForm>(key: K, value: ManualForm[K]) =>
    setManualForm((f) => ({ ...f, [key]: value }));

  const [inputKind, setInputKind] = useState<InputKind>("query");
  const [detectedVehicle, setDetectedVehicle] = useState<VehicleInfo | null>(null);
  const [readingListing, setReadingListing] = useState(false);

  const [scanProgress, setScanProgress] = useState(12);

  const funnel = useOnboarding(step, { goal: "buy", country, language: lang });

  // Live-Vorschau, was im Link-Feld erkannt wurde
  const livePreview = useMemo(() => parseSharedListing(inputValue), [inputValue]);
  const livePreviewSummary = summarizeListing(livePreview);

  const saveSetup = useCallback(
    (vehicle: VehicleInfo) => {
      try {
        sessionStorage.setItem(
          SETUP_KEY,
          JSON.stringify({
            brand: vehicle.title,
            country,
            language: lang,
            goal: "buy",
            make: vehicle.make,
            model: vehicle.model,
            year: vehicle.year,
            firstRegistration: vehicle.firstRegistration,
            mileage: vehicle.mileage,
            price: vehicle.price,
            engine: vehicle.engine,
            power: vehicle.powerPs,
            fuel: vehicle.fuel,
            transmission: vehicle.transmission,
            modifications: vehicle.modifications,
            description: vehicle.description,
            listingUrl: vehicle.listingUrl,
            source: vehicle.source,
          }),
        );
      } catch {}
    },
    [country, lang],
  );

  const startWith = useCallback(
    (vehicle: VehicleInfo, kind: InputKind) => {
      setInputKind(kind);
      setDetectedVehicle(vehicle);
      saveSetup(vehicle);
      setStep(1);
    },
    [saveSetup],
  );

  useEffect(() => {
    let active = true;
    void detectLocale()
      .then((data) => {
        if (!active) return;
        if (data.country) setCountry(data.country);
      })
      .catch(() => {});

    try {
      const isCancelled = new URLSearchParams(window.location.search).get("payment") === "cancelled";
      if (isCancelled) {
        // Nach abgebrochener Zahlung: erkanntes Fahrzeug wiederherstellen
        const saved = sessionStorage.getItem(SETUP_KEY);
        if (saved) {
          const s = JSON.parse(saved) as Record<string, unknown>;
          if (typeof s.brand === "string" && s.brand) {
            setDetectedVehicle({
              title: s.brand,
              price: typeof s.price === "number" ? s.price : undefined,
              mileage: typeof s.mileage === "number" ? s.mileage : undefined,
              firstRegistration: str(s.firstRegistration),
              powerPs: typeof s.power === "number" ? s.power : undefined,
              fuel: str(s.fuel),
            });
          }
        }
        setStep(2);
      } else {
        sessionStorage.removeItem(SETUP_KEY);
      }
    } catch {}

    return () => {
      active = false;
    };
  }, [detectLocale]);

  // Ladesequenz in Step 1 (4,8 Sekunden)
  useEffect(() => {
    window.scrollTo({ top: 0 });
    if (step !== 1) return;

    setScanProgress(8);
    const startTime = Date.now();
    const duration = 4800;
    let doneTimer: ReturnType<typeof setTimeout> | undefined;

    const interval = setInterval(() => {
      const elapsed = Date.now() - startTime;
      setScanProgress(Math.min(100, Math.round((elapsed / duration) * 100)));

      if (elapsed >= duration) {
        clearInterval(interval);
        doneTimer = setTimeout(() => setStep(2), 250);
      }
    }, 60);

    return () => {
      clearInterval(interval);
      if (doneTimer) clearTimeout(doneTimer);
    };
  }, [step]);

  // Wird Inseratstext in die Fahrzeugbeschreibung eingefügt, leere Felder automatisch füllen
  const autofillFromDescription = useCallback((text: string) => {
    const p = parseSharedListing(text);
    const detectedModel = p.make && p.title ? p.title.slice(p.make.length).trim() : "";
    setManualForm((f) => {
      return {
        ...f,
        make: f.make || (p.make ?? ""),
        model: f.model || detectedModel,
        year: f.year || (p.firstRegistration ?? ""),
        mileage: f.mileage || (p.mileage !== undefined ? String(p.mileage) : ""),
        power: f.power || (p.powerPs ? String(p.powerPs) : ""),
        price: f.price || (p.price ? String(p.price) : ""),
        transmission: f.transmission || ((p.transmission as ManualForm["transmission"]) ?? ""),
        engine: f.engine || (p.fuel ?? ""),
      };
    });
  }, []);

  const handleStartAnalysis = useCallback(async () => {
    // ---------- Manuelle Eingabe ----------
    if (tab === "manual") {
      const make = manualForm.make.trim();
      const model = manualForm.model.trim();
      if (!make || !model) return;

      const reg = parseSharedListing(`EZ ${manualForm.year}`);
      const year = reg.year ?? (manualForm.year.trim() || undefined);
      const title = `${make} ${model}${year ? ` (${year})` : ""}`;

      startWith(
        {
          title,
          make,
          model,
          year,
          firstRegistration: reg.firstRegistration,
          engine: manualForm.engine.trim() || undefined,
          mileage: parseGermanNumber(manualForm.mileage),
          powerPs: parseGermanNumber(manualForm.power),
          transmission: manualForm.transmission || undefined,
          price: parseGermanNumber(manualForm.price),
          modifications: manualForm.modifications.trim() || undefined,
          description: manualForm.description.trim() || undefined,
          source: "manual",
        },
        "manual",
      );
      return;
    }

    // ---------- Link / Freitext ----------
    const raw = inputValue.trim();
    if (!raw) return;

    const parsed = parseSharedListing(raw);
    const fromText: VehicleInfo = {
      title: parsed.title ?? "",
      make: parsed.make,
      price: parsed.price,
      mileage: parsed.mileage,
      firstRegistration: parsed.firstRegistration,
      year: parsed.year,
      powerPs: parsed.powerPs,
      fuel: parsed.fuel,
      transmission: parsed.transmission,
      listingUrl: parsed.url,
      source: parsed.host,
    };

    // Kein Link → Freitext wie "BMW 320d 2021"
    if (!parsed.url) {
      startWith({ ...fromText, title: fromText.title || raw.slice(0, 60) }, "query");
      return;
    }

    // Link vorhanden → Inserat serverseitig lesen, Text-Daten als Fallback
    setReadingListing(true);
    let fromServer: Partial<VehicleInfo> = {};
    try {
      const res = await runPreview({ data: { url: parsed.url } });
      if (res && res.status === "ok") {
        const f = res.fields as Record<string, unknown>;
        const make = str(f.make);
        const model = str(f.model);
        const name = [make, model].filter(Boolean).join(" ");
        const reg = parseSharedListing(`EZ ${str(f.firstRegistration) ?? str(f.year) ?? ""}`);
        fromServer = {
          title: name || undefined,
          make,
          model,
          price: parseGermanNumber(str(f.price)),
          mileage: parseGermanNumber(str(f.mileage)),
          engine: str(f.engine),
          fuel: str(f.fuel),
          powerPs: parseGermanNumber(str(f.power) ?? str(f.powerPs)),
          transmission: str(f.transmission),
          firstRegistration: reg.firstRegistration,
          year: reg.year,
        };
      }
    } catch {
      // Fallback: Daten aus Text und URL
    } finally {
      setReadingListing(false);
    }

    // Server-Daten haben Vorrang, Lücken füllt der geteilte Text
    const merged: VehicleInfo = { ...fromText };
    for (const [k, v] of Object.entries(fromServer)) {
      if (v !== undefined && v !== "") (merged as unknown as Record<string, unknown>)[k] = v;
    }
    if (!merged.title) {
      merged.title = parsed.host?.includes("mobile.de") ? "mobile.de Inserat" : "Wunschfahrzeug";
    }
    startWith(merged, "link");
  }, [tab, manualForm, inputValue, runPreview, startWith]);

  const guestSetup: GuestSetup = useMemo(
    () => ({
      brand:
        detectedVehicle?.title ||
        (tab === "manual" ? `${manualForm.make} ${manualForm.model}`.trim() : inputValue.trim()) ||
        "Fahrzeug",
      country,
      language: lang,
      goal: "buy",
      name: "",
    }),
    [detectedVehicle, tab, manualForm, inputValue, country, lang],
  );

  const activePhases = useMemo(() => {
    if (inputKind === "link") return PHASES_LINK;
    if (inputKind === "manual") return PHASES_MANUAL;
    return PHASES_QUERY;
  }, [inputKind]);

  const currentPhaseIndex = useMemo(() => {
    if (scanProgress < 20) return 0;
    if (scanProgress < 42) return 1;
    if (scanProgress < 68) return 2;
    if (scanProgress < 88) return 3;
    return 4;
  }, [scanProgress]);

  const vehicleSummary = detectedVehicle ? summarizeListing(detectedVehicle) : "";

  // Step 2: Paywall mit personalisiertem Banner
  if (step === 2) {
    return (
      <div className="min-h-dvh bg-background">
        <div className="border-b border-border bg-surface/90 px-4 py-3 sticky top-0 z-30 backdrop-blur">
          <div className="mx-auto flex max-w-2xl items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                <Car className="size-5" />
              </div>
              <div className="min-w-0">
                <span className="block truncate text-sm font-semibold">
                  {detectedVehicle?.title || "Dein Wunschfahrzeug"}
                </span>
                <span className="block text-xs text-muted-foreground truncate">
                  {vehicleSummary ? `${vehicleSummary} · ` : ""}
                  Deal-Score & deutschlandweite Alternativen bereit
                </span>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-1.5 rounded-full border border-primary/40 bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
              <Lock className="size-3.5" />
              <span>Gesperrt</span>
            </div>
          </div>
        </div>

        <Paywall guest={guestSetup} funnel={funnel ?? undefined} onBack={() => setStep(0)} />
      </div>
    );
  }

  const isSubmitDisabled =
    tab === "link"
      ? !inputValue.trim() || readingListing
      : !manualForm.make.trim() || !manualForm.model.trim();

  const submitOnEnter = (e: KeyboardEvent) => {
    if (e.key === "Enter" && !isSubmitDisabled) {
      e.preventDefault();
      void handleStartAnalysis();
    }
  };

  return (
    <div className="flex min-h-dvh flex-col bg-background">
      <header className="mx-auto flex w-full max-w-2xl items-center justify-between px-5 py-4">
        <Button variant="ghost" size="icon" aria-label={t("start.back")} onClick={() => window.location.assign("/")}>
          <ArrowLeft className="size-5" />
        </Button>
        <Logo />
        <span className="text-xs font-medium text-muted-foreground">Schritt {step + 1} / 3</span>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-5 pb-12 pt-2 sm:pt-4">
        {step === 0 && (
          <div className="space-y-6">
            <div className="text-center sm:text-left">
              <div className="inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary mb-2">
                <Sparkles className="size-3.5" />
                <span>CarPlug Fahrzeugprüfung & Deal-Retter</span>
              </div>
              <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
                Wunschauto prüfen & teure Fehlkäufe verhindern
              </h1>
              <p className="mt-2 text-sm text-muted-foreground">
                Inserats-Link einfügen oder Fahrzeug manuell eingeben. Wir ermitteln den wahren Marktwert,
                decken verdeckte Schwachstellen auf und suchen deutschlandweit günstigere Alternativen.
              </p>
            </div>

            <div className="rounded-2xl border border-border bg-card p-4 sm:p-5 shadow-sm space-y-4">
              {/* Tab Switcher */}
              <div className="grid grid-cols-2 gap-2 rounded-xl border border-border/80 bg-surface/80 p-1">
                <button
                  type="button"
                  onClick={() => setTab("link")}
                  className={`flex items-center justify-center gap-2 rounded-lg py-2 text-xs sm:text-sm font-semibold transition-all ${
                    tab === "link"
                      ? "bg-card text-foreground shadow-sm border border-border/60"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <Link2 className="size-4" />
                  <span>Inserats-Link</span>
                </button>
                <button
                  type="button"
                  onClick={() => setTab("manual")}
                  className={`flex items-center justify-center gap-2 rounded-lg py-2 text-xs sm:text-sm font-semibold transition-all ${
                    tab === "manual"
                      ? "bg-card text-foreground shadow-sm border border-border/60"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <PencilLine className="size-4" />
                  <span>Manuelle Eingabe</span>
                </button>
              </div>

              {/* Tab 1: Inserats-Link / geteilter Text / Schnelleingabe */}
              {tab === "link" && (
                <div className="space-y-3">
                  <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Inserats-Link, geteilter Text oder Marke & Modell
                  </label>
                  <div className="relative">
                    <textarea
                      value={inputValue}
                      onChange={(e) => setInputValue(e.target.value)}
                      onKeyDown={(e) => {
                        // Enter = Start, Shift+Enter = neue Zeile
                        if (e.key === "Enter" && !e.shiftKey) submitOnEnter(e);
                      }}
                      rows={inputValue.includes("\n") || inputValue.length > 60 ? 4 : 1}
                      placeholder="Link oder geteilten Text einfügen, z. B. BMW 320d …"
                      className="min-h-14 w-full resize-none rounded-xl border border-input bg-surface px-4 py-4 pr-11 text-base leading-snug placeholder:text-muted-foreground/60 focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
                      autoFocus
                    />
                    <Link2 className="pointer-events-none absolute right-3.5 top-[1.15rem] size-5 text-muted-foreground" />
                  </div>

                  {/* Live erkannt */}
                  {inputValue.trim() && (livePreview.title || livePreview.url) && (
                    <div className="flex items-start gap-2 rounded-lg border border-primary/30 bg-primary/5 p-2.5 text-xs">
                      <CheckCircle2 className="size-4 shrink-0 text-primary mt-0.5" />
                      <div className="min-w-0">
                        <span className="block font-semibold text-foreground truncate">
                          {livePreview.title ?? "Inserats-Link erkannt"}
                        </span>
                        <span className="block text-muted-foreground truncate">
                          {[livePreview.url ? livePreview.host : null, livePreviewSummary || null]
                            .filter(Boolean)
                            .join(" · ") || "Fahrzeugdaten werden beim Start ausgelesen"}
                        </span>
                      </div>
                    </div>
                  )}

                  <div>
                    <span className="text-xs text-muted-foreground">Schnell-Auswahl zum Testen:</span>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {QUICK_CAR_SUGGESTIONS.map((item) => (
                        <button
                          key={item}
                          type="button"
                          onClick={() => setInputValue(item)}
                          className="rounded-full border border-border bg-surface px-3 py-1 text-xs font-medium text-foreground hover:border-primary/50 hover:bg-primary/5 transition-colors"
                        >
                          {item}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Tab 2: Manuelle Eingabe – gleiche Felder wie die Fahrzeuganalyse in der App */}
              {tab === "manual" && (
                <div className="space-y-3">
                  <p className="text-xs text-muted-foreground">
                    Gib die Eckdaten deines Wunschautos ein. Je genauer deine Angaben, desto präziser die Marktwert-
                    und Mängel-Analyse.
                  </p>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div>
                      <label className={labelClass}>Marke *</label>
                      <input
                        type="text"
                        value={manualForm.make}
                        onChange={(e) => setField("make", e.target.value)}
                        onKeyDown={submitOnEnter}
                        placeholder="z. B. BMW, Audi, VW"
                        autoComplete="off"
                        className={fieldClass}
                        required
                      />
                    </div>
                    <div>
                      <label className={labelClass}>Modell *</label>
                      <input
                        type="text"
                        value={manualForm.model}
                        onChange={(e) => setField("model", e.target.value)}
                        onKeyDown={submitOnEnter}
                        placeholder="z. B. 320d Touring, Golf 8"
                        autoComplete="off"
                        className={fieldClass}
                        required
                      />
                    </div>
                    <div>
                      <label className={labelClass}>Baujahr / Erstzulassung</label>
                      <input
                        type="text"
                        inputMode="numeric"
                        value={manualForm.year}
                        onChange={(e) => setField("year", e.target.value.replace(/[^\d/.]/g, "").slice(0, 7))}
                        onKeyDown={submitOnEnter}
                        placeholder={`z. B. 2021 oder 03/2018 (bis ${MAX_YEAR})`}
                        className={fieldClass}
                      />
                    </div>
                    <div>
                      <label className={labelClass}>Motor</label>
                      <input
                        type="text"
                        value={manualForm.engine}
                        onChange={(e) => setField("engine", e.target.value)}
                        onKeyDown={submitOnEnter}
                        placeholder="z. B. 2.0 TDI, 3.0 V6 Benzin"
                        className={fieldClass}
                      />
                    </div>
                    <div>
                      <label className={labelClass}>Kilometerstand</label>
                      <input
                        type="text"
                        inputMode="numeric"
                        value={manualForm.mileage}
                        onChange={(e) => setField("mileage", e.target.value.replace(/[^\d.]/g, ""))}
                        onKeyDown={submitOnEnter}
                        placeholder="z. B. 65000"
                        className={fieldClass}
                      />
                    </div>
                    <div>
                      <label className={labelClass}>Leistung (PS)</label>
                      <input
                        type="text"
                        inputMode="numeric"
                        value={manualForm.power}
                        onChange={(e) => setField("power", e.target.value.replace(/[^\d]/g, "").slice(0, 4))}
                        onKeyDown={submitOnEnter}
                        placeholder="z. B. 190"
                        className={fieldClass}
                      />
                    </div>
                    <div>
                      <label className={labelClass}>Getriebe</label>
                      <div className="grid grid-cols-2 gap-2">
                        {(["Automatik", "Manuell"] as const).map((trans) => (
                          <button
                            key={trans}
                            type="button"
                            aria-pressed={manualForm.transmission === trans}
                            // Nochmal tippen = Auswahl aufheben (Angabe ist optional)
                            onClick={() => setField("transmission", manualForm.transmission === trans ? "" : trans)}
                            className={`h-11 rounded-lg border text-xs font-medium transition-all ${
                              manualForm.transmission === trans
                                ? "border-primary bg-primary/10 text-primary font-semibold"
                                : "border-border bg-surface text-muted-foreground hover:text-foreground"
                            }`}
                          >
                            {trans}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div>
                      <label className={labelClass}>Preis (€)</label>
                      <input
                        type="text"
                        inputMode="numeric"
                        value={manualForm.price}
                        onChange={(e) => setField("price", e.target.value.replace(/[^\d.]/g, ""))}
                        onKeyDown={submitOnEnter}
                        placeholder="z. B. 28500"
                        className={fieldClass}
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className={labelClass}>Modifikationen</label>
                      <input
                        type="text"
                        value={manualForm.modifications}
                        onChange={(e) => setField("modifications", e.target.value)}
                        onKeyDown={submitOnEnter}
                        placeholder="z. B. Chiptuning, Tieferlegung, Sportauspuff"
                        className={fieldClass}
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className={labelClass}>Fahrzeugbeschreibung</label>
                      <textarea
                        value={manualForm.description}
                        onChange={(e) => setField("description", e.target.value)}
                        onPaste={(e) => autofillFromDescription(e.clipboardData.getData("text"))}
                        onBlur={(e) => autofillFromDescription(e.target.value)}
                        rows={4}
                        placeholder="Inseratstext einfügen oder Zustand, Wartung, Vorbesitzer beschreiben …"
                        className="w-full rounded-lg border border-input bg-surface px-3 py-2.5 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
                      />
                      <span className="mt-1 block text-[11px] text-muted-foreground">
                        Tipp: Eingefügter Inseratstext füllt leere Felder automatisch aus.
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* DIE 5 VERKAUFSSTARKEN KÄSTEN */}
            <div className="space-y-4 pt-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Was du in jedem CarPlug Report erhältst
                </span>
                <span className="text-[11px] font-medium text-primary">Muster-Auswertung</span>
              </div>

              {/* Kasten 1: Deal-Score & Schonungsloses Urteil */}
              <div className="relative overflow-hidden rounded-2xl border border-destructive/40 bg-gradient-to-br from-destructive/10 via-card to-card p-4 sm:p-5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border/70">
                  <div className="flex items-center gap-2">
                    <span className="flex size-7 items-center justify-center rounded-lg bg-destructive/20 text-destructive">
                      <ShieldAlert className="size-4" />
                    </span>
                    <span className="text-xs font-bold uppercase tracking-wider text-destructive">
                      Deal-Score Analyse
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 rounded-full bg-destructive/20 px-3 py-1 text-xs font-bold text-destructive">
                    <span>Score: 38 / 100</span>
                    <span className="text-muted-foreground">·</span>
                    <span>Deutlich überteuert</span>
                  </div>
                </div>

                <div className="mt-3.5 space-y-1.5">
                  <h3 className="text-base sm:text-lg font-bold text-foreground">
                    „Finger weg oder knallhart nachverhandeln: Rund 8.000 € über Marktwert.“
                  </h3>
                  <p className="text-xs sm:text-sm text-muted-foreground leading-relaxed">
                    CarPlug deckt schonungslos auf, ob ein Inserat ein echter Glücksgriff oder eine überteuerte
                    Kostenfalle ist. Du siehst auf einen Blick das faire Preis-Leistungs-Verhältnis.
                  </p>
                </div>
              </div>

              {/* Kasten 2: Verhandlungs-Zielpreis & Einsparpotenzial */}
              <div className="rounded-2xl border border-border bg-card p-4 sm:p-5 shadow-sm space-y-3.5">
                <div className="flex items-center gap-2">
                  <span className="flex size-7 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <Scale className="size-4" />
                  </span>
                  <span className="text-xs font-bold uppercase tracking-wider text-primary">
                    Verhandlungs-Zielpreis & Hebel
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-2 rounded-xl border border-border/60 bg-surface/60 p-3 text-center">
                  <div>
                    <span className="block text-[11px] text-muted-foreground">Inseratspreis</span>
                    <span className="text-xs sm:text-sm font-semibold line-through text-muted-foreground">
                      54.900 €
                    </span>
                  </div>
                  <div>
                    <span className="block text-[11px] text-muted-foreground">Realer Marktwert</span>
                    <span className="text-xs sm:text-sm font-bold text-foreground">44.500 €</span>
                  </div>
                  <div>
                    <span className="block text-[11px] text-primary font-medium">Zielpreis-Empfehlung</span>
                    <span className="text-xs sm:text-sm font-extrabold text-primary">46.200 €</span>
                  </div>
                </div>

                <p className="text-xs text-muted-foreground">
                  <strong className="text-foreground font-semibold">Dein Verhandlungsvorteil: </strong>
                  CarPlug Käufer sparen im Schnitt <span className="text-foreground font-bold">1.850 €</span> bei der
                  Preisverhandlung durch konkrete Datenfakten statt unsicherem Bauchgefühl.
                </p>
              </div>

              {/* Kasten 3: Mängel-Radar & Klausel-Fallen */}
              <div className="rounded-2xl border border-border bg-card p-4 sm:p-5 shadow-sm space-y-3">
                <div className="flex items-center gap-2">
                  <span className="flex size-7 items-center justify-center rounded-lg bg-amber-500/10 text-amber-500">
                    <AlertTriangle className="size-4" />
                  </span>
                  <span className="text-xs font-bold uppercase tracking-wider text-amber-500">
                    Mängel-Radar & Klausel-Fallen
                  </span>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex items-start gap-2 rounded-lg border border-border/50 bg-surface/40 p-2.5">
                    <CheckCircle2 className="size-4 text-primary shrink-0 mt-0.5" />
                    <div>
                      <strong className="font-semibold text-foreground">Modellspezifische Schwachstellen: </strong>
                      <span className="text-muted-foreground">
                        Exakte Prüfpunkte für Motor, Getriebe, Steuerkette und Elektronik genau für diese Baureihe.
                      </span>
                    </div>
                  </div>
                  <div className="flex items-start gap-2 rounded-lg border border-border/50 bg-surface/40 p-2.5">
                    <CheckCircle2 className="size-4 text-primary shrink-0 mt-0.5" />
                    <div>
                      <strong className="font-semibold text-foreground">Juristischer Klausel-Scanner: </strong>
                      <span className="text-muted-foreground">
                        Warnt vor Tricks wie „Verkauf im Kundenauftrag“, um die gesetzliche Gewährleistung auszuhebeln.
                      </span>
                    </div>
                  </div>
                  <div className="flex items-start gap-2 rounded-lg border border-border/50 bg-surface/40 p-2.5">
                    <CheckCircle2 className="size-4 text-primary shrink-0 mt-0.5" />
                    <div>
                      <strong className="font-semibold text-foreground">Tacho- & Wartungs-Plausibilität: </strong>
                      <span className="text-muted-foreground">
                        Erkennt verdächtige Kilometerstände und typische Wartungsstaus vor dem Besichtigungstermin.
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Kasten 4: Deal-Retter-Vergleich (Live-Beispiel) */}
              <div className="space-y-2">
                <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Deutschlands Alternativensuche
                </span>
                <DealRescueShowcase compact />
              </div>

              {/* Kasten 5: Der Informationsvorsprung (Verkäufer vs. Du) */}
              <div className="rounded-2xl border border-primary/30 bg-gradient-to-br from-primary/5 via-card to-card p-4 sm:p-5 shadow-sm space-y-3.5">
                <div className="flex items-center gap-2">
                  <span className="flex size-7 items-center justify-center rounded-lg bg-primary/20 text-primary">
                    <UserCheck className="size-4" />
                  </span>
                  <span className="text-xs font-bold uppercase tracking-wider text-primary">
                    Der Informationsvorsprung
                  </span>
                </div>

                <h3 className="text-base sm:text-lg font-bold text-foreground">
                  Geh niemals unvorbereitet zur Besichtigung.
                </h3>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
                  <div className="rounded-xl border border-border/70 bg-surface/60 p-3">
                    <strong className="block font-semibold text-muted-foreground mb-1">Der Verkäufer weiß:</strong>
                    <p className="text-muted-foreground">
                      Jeden verdeckten Mangel, die Standzeit des Autos und seine absolute finanzielle Schmerzgrenze.
                    </p>
                  </div>
                  <div className="rounded-xl border border-primary/30 bg-primary/5 p-3">
                    <strong className="block font-semibold text-primary mb-1">Mit CarPlug weißt du:</strong>
                    <p className="text-foreground">
                      Den echten Marktwert, modellspezifische Schwachstellen des Motors und den realen Spielraum.
                    </p>
                  </div>
                </div>

                <div className="rounded-xl border border-primary/40 bg-primary/10 p-3.5 text-xs sm:text-sm font-medium text-foreground leading-relaxed">
                  „Egal ob Händler oder Privat: Wer ein Auto verkauft, kennt die Schwachstellen ganz genau. Mit CarPlug
                  nimmst du dem Verkäufer den Informationsvorsprung – und verhinderst, dass du für fremde Mängel bezahlst.“
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Step 1: Lade-Scan (ca. 4,8 Sekunden) */}
        {step === 1 && (
          <div className="flex min-h-[60dvh] flex-col items-center justify-center text-center space-y-6 max-w-lg mx-auto py-6">
            <div className="relative">
              <div className="absolute -inset-3 rounded-full bg-primary/15 animate-ping" />
              <div className="relative flex size-24 items-center justify-center rounded-2xl bg-card border-2 border-primary/40 shadow-glow">
                <img src={logoAsset.url} alt="CarPlug" className="size-16 rounded-xl" />
                <Loader2 className="absolute -bottom-2 -right-2 size-7 animate-spin text-primary bg-background rounded-full p-0.5" />
              </div>
            </div>

            <div className="space-y-2">
              <div className="inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
                <Sparkles className="size-3.5" />
                <span>CarPlug Forensik-Scan aktiv</span>
              </div>
              <h1 className="text-2xl font-bold tracking-tight">
                {detectedVehicle?.title
                  ? `${detectedVehicle.title} wird ausgewertet …`
                  : "Fahrzeugdaten werden ausgewertet …"}
              </h1>
              {vehicleSummary && (
                <p className="text-xs font-semibold text-foreground/80">{vehicleSummary}</p>
              )}
              <p className="text-xs sm:text-sm text-muted-foreground max-w-md mx-auto">
                Datenbank-Abgleich läuft: Marktwert, Prüfpunkte für Besichtigung und deutschlandweite
                Inserats-Alternativen werden vorbereitet.
              </p>
            </div>

            <div className="w-full space-y-1.5">
              <div className="flex justify-between text-xs font-semibold">
                <span className="text-muted-foreground">Scan-Fortschritt</span>
                <span className="text-primary font-bold">{scanProgress} %</span>
              </div>
              <div className="h-2.5 w-full rounded-full bg-surface border border-border overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-primary to-destructive transition-all duration-150 ease-out"
                  style={{ width: `${scanProgress}%` }}
                />
              </div>
            </div>

            <div className="w-full space-y-2.5 rounded-2xl border border-border bg-card p-4 text-left text-xs shadow-sm">
              {activePhases.map((phase, idx) => {
                const isDone = idx < currentPhaseIndex;
                const isCurrent = idx === currentPhaseIndex;
                return (
                  <div
                    key={phase.title}
                    className={`flex items-start gap-3 rounded-xl p-2.5 transition-colors ${
                      isCurrent
                        ? "bg-primary/10 border border-primary/30"
                        : isDone
                          ? "text-foreground"
                          : "text-muted-foreground/60"
                    }`}
                  >
                    <div className="shrink-0 mt-0.5">
                      {isDone ? (
                        <Check className="size-4 text-primary" />
                      ) : isCurrent ? (
                        <Loader2 className="size-4 animate-spin text-primary" />
                      ) : (
                        <div className="size-4 rounded-full border border-border/80" />
                      )}
                    </div>
                    <div className="min-w-0">
                      <strong className={`block font-semibold ${isCurrent ? "text-primary" : ""}`}>
                        {phase.title}
                      </strong>
                      <span className="text-[11px] text-muted-foreground leading-tight block">{phase.sub}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </main>

      {/* Sticky Footer (nur in Schritt 0) */}
      {step === 0 && (
        <footer className="sticky bottom-0 mx-auto w-full max-w-2xl border-t border-border bg-background/95 backdrop-blur px-5 py-4 pb-[max(1rem,env(safe-area-inset-bottom))] z-20">
          <Button
            className="h-14 w-full text-base font-semibold shadow-glow"
            disabled={isSubmitDisabled}
            onClick={() => void handleStartAnalysis()}
          >
            {readingListing ? (
              <>
                <Loader2 className="size-5 animate-spin mr-2" /> Inserat wird gelesen …
              </>
            ) : (
              <>
                Jetzt Analyse vorbereiten <ArrowRight className="ml-2 size-5" />
              </>
            )}
          </Button>
        </footer>
      )}
    </div>
  );
}
```
