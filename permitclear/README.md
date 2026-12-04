# PermitClear

An open-source civic zoning diagnostic engine and structured municipal dataset, starting with accessory dwelling units (ADUs) in **Montgomery County, Maryland** after the October 5, 2026 overhaul (**Ordinance 20-36 / ZTA 26-06**).

A homeowner describes a project (jurisdiction, zone, structure type, floor area). PermitClear runs it through a deterministic, version-stamped JSON ruleset and returns:

- a verdict: `LIKELY ALLOWED`, `CONDITIONAL / NEEDS VARIANCE`, `RESTRICTED` or `INSUFFICIENT INFO`
- a rule audit where every `PASS` / `WARNING` / `BLOCKER` cites a code section
- hidden bureaucratic traps with estimated dollar impacts
- an agency-by-agency checklist (DHCA, DPS, WSSC, Municipality) in filing order
- three specific questions to ask the inspector

Gemini (`gemini-2.5-flash`) is optional. With a key, it rewrites the summary and looks for extra traps in the supplied document. It can never change a flag, fee or verdict. Without a key, or when Gemini is rate-limited or down, the app returns the deterministic report with `analysisMode: "DETERMINISTIC_ENGINE"` and never shows an error.

> **Not legal advice.** The dataset is compiled from public Planning Board and DHCA records (see `verification.sources` in the JSON). Numeric setback, coverage and fee values are marked as pending confirmation against the enacted ordinance text. Confirm everything with the issuing agency before filing.

## Quick start

```bash
npm install
```

```bash
cp .env.local.example .env.local   # optional: add GEMINI_API_KEY
```

```bash
npm run dev
```

Open http://localhost:3000 and click one of the three scenario buttons.

```bash
npm run build && npm start
```

### Deploy on Vercel (Hobby tier)

This app lives in the `permitclear/` folder of the repository. Import the repository in Vercel, set **Root Directory** to `permitclear`, and deploy. No other configuration is needed. Add `GEMINI_API_KEY` under Project Settings, Environment Variables, if you want Gemini enrichment.

There is no database. The ruleset is a JSON file bundled at build time; uploaded PDFs are parsed in memory and not stored. Uploads are limited to 4 MB to stay under Vercel's 4.5 MB request-body limit.

## Architecture

```
data/
  moco-adu-rules.json          The open dataset (single source of truth)
src/
  app/
    page.tsx                   Landing page + workbench (server component)
    api/extract-pdf/route.ts   PDF text extraction (pdf-parse) or built-in sample text
    api/analyze/route.ts       Deterministic engine, then optional Gemini enrichment
    data/moco-adu-rules.json/  Serves the dataset as a static file at /data/moco-adu-rules.json
  lib/
    deterministicEngine.ts     runDeterministicChecks(): rules -> AnalysisReport
    rules.ts                   Typed import of the dataset (schema checked at build time)
    gemini.ts                  @google/genai call in JSON mode, merge + validation
    sampleDocs.ts              3 built-in Montgomery County document excerpts
    report.ts                  Markdown export for the report and checklist
    types.ts                   AnalysisReport and input types
  components/                  Client components (framer-motion lives only here)
```

### API

**`POST /api/extract-pdf`**

- `multipart/form-data` with a `file` field (PDF, at most 4 MB), or
- JSON `{ "sampleDocId": "zta-26-06" | "dhca-class3" | "scanned-variance" }`

Returns `{ text, pageCount, charCount, needsLocalOCR, title, source }`. `charCount` counts non-whitespace characters; `needsLocalOCR` is `true` when `charCount < 100`.

**`POST /api/analyze`**

```json
{
  "documentText": "…",
  "documentTitle": "DPS ADU Guidelines",
  "userGoal": "Build a 750 sq ft cottage for my parents",
  "structuredInputs": {
    "municipality": "UNINCORPORATED",
    "zone": "R-60",
    "aduType": "DETACHED",
    "sqft": 750,
    "primaryDwellingSqFt": 2200,
    "lotSizeSqFt": 7500,
    "nearTransit": false,
    "sprinklersPlanned": true
  }
}
```

`municipality` is one of `UNINCORPORATED`, `ROCKVILLE`, `GAITHERSBURG`, `TAKOMA_PARK`. `aduType` is one of `DETACHED`, `ATTACHED`, `GARAGE_CONVERSION`. The last four inputs are optional; defaults are a 2,000 sq ft house, the zone's minimum lot size, not near transit, no sprinklers.

Returns an `AnalysisReport` plus `analysisMode` (`GEMINI_ENRICHED` or `DETERMINISTIC_ENGINE`), `modeReason`, the dataset version and the normalized inputs.

```ts
export interface AnalysisReport {
  verdict: "LIKELY ALLOWED" | "CONDITIONAL / NEEDS VARIANCE" | "RESTRICTED" | "INSUFFICIENT INFO";
  confidenceScore: number; // 0-100
  plainEnglishSummary: string;
  estimatedTimeline: string;
  deterministicFlags: Array<{ ruleId: string; status: "PASS" | "WARNING" | "BLOCKER"; label: string; citation: string }>;
  hiddenTraps: Array<{ title: string; explanation: string; ruleCitation: string; estimatedCostImpact: string }>;
  actionChecklist: Array<{ stepNumber: number; action: string; agency: "DHCA" | "DPS" | "WSSC" | "Municipality"; requiredFormOrDoc: string; estimatedFee: string; proTip: string }>;
  questionsToAskInspector: string[];
}
```

## The ZTA 26-06 dataset schema

`data/moco-adu-rules.json` is meant to be read by people as well as code. Top-level keys:

| Key | What it holds |
| --- | --- |
| `datasetVersion`, `ordinance`, `effectiveDate`, `supersedes` | Version stamp. `effectiveDate` is `2026-10-05`. |
| `verification` | Review status, date, notes on what is confirmed, source URLs, disclaimer |
| `floorArea` (`FA-01`) | ADU limited to 75% of the principal dwelling; legacy 1,200 sq ft cap recorded as removed |
| `zones` | `R-200`, `R-90`, `R-60`: minimum lot size, lot coverage, detached-ADU side/rear setbacks and height, with citations |
| `lotCoverage` (`COV-01`) | Coverage method and the warning margin |
| `setbacks` (`SB-01`, `SB-02`) | Tight-lot threshold; nonconforming garage conversion and Board of Appeals variance cost/timeline |
| `fireSuppression` (`FIRE-01`) | NFPA 13D required for detached ADUs and garage conversions; cost range; WSSC meter impact |
| `licensing` (`LIC-01`) | Strict sequence: $615 DHCA Class 3 license and 30-day yard sign notice before DPS issues the building permit |
| `parking` (`PARK-01`, `PARK-02`) | One space outside 0.5 mi of Metrorail or the Purple Line; garage-conversion replacement |
| `utilities` (`UTIL-01`) | WSSC service review and System Development Charge |
| `municipalCarveOuts` (`JUR-01`) | Rockville and Gaithersburg: full carve-out (own zoning and permits). Takoma Park: partial (county zoning and DPS, city rental licensing and tree permits) |
| `ownerOccupancy` (`OWN-01`) | Owner occupancy required; Bill 41-26 (which would remove it) was vetoed Nov 27, 2026 |

Every rule carries a `ruleId` that appears in the report, so any line of a verdict can be traced to the JSON. `src/lib/rules.ts` checks the file against a TypeScript schema with `satisfies`, so an edit that breaks the shape fails `npm run build`.

To add a jurisdiction, copy the file, change the values and stamp, and add an engine module that reads it.

## The local OCR compute bottleneck

Many county records, especially Board of Appeals variance decisions, exist only as flat scanned PDFs. Their text layer is empty or a handful of stray characters, so `pdf-parse` returns almost nothing. The built-in `scanned-variance` sample shows this: 14 pages, 36 selectable characters.

PermitClear handles it in three stages:

1. **Text-layer extraction** on the serverless function (`pdf-parse`), fast and cheap.
2. **Character gate:** under 100 selectable characters sets `needsLocalOCR: true`. The UI explains the bottleneck, the engine still runs on the structured inputs, and Gemini is skipped because there is no text to read.
3. **Local OCR:** layout-aware OCR models such as [Marker](https://github.com/VikParuchuri/marker) and [Surya](https://github.com/VikParuchuri/surya) turn scans into text. Batch-indexing the county's variance archive (thousands of pages) needs a high-VRAM GPU workstation with about 64 GB of RAM. That does not fit in a serverless function (no GPU, limited memory and execution time), so this stage runs offline and its output feeds back into the open dataset.

## Notes

- Built with Next.js 15 (App Router), TypeScript, Tailwind CSS 4, framer-motion (client components only), lucide-react, `@google/genai` and `pdf-parse`.
- Motion respects `prefers-reduced-motion`.
- `npm audit` reports a PostCSS advisory in the copy of PostCSS that Next.js 15 bundles internally; the fix ships in Next.js 16. It affects build-time CSS processing, not the deployed app.

## License

MIT
