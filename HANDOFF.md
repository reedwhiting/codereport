# Building Code Report — Project Handoff

## Project Location

```
/Projects/building-code-api/
```

## What This Is

A web app that takes a US property address and generates a professional Building Code Report — showing the jurisdiction, adopted IRC/IECC editions, required roofing code items, energy code values, matching laws, state amendments, manufacturer specs, sales tax, and elevation. Competes with OneClick Code.

**Live locally:** `http://localhost:8100`
**Start:** `bash run.sh` (from the project root)
**API docs:** `http://localhost:8100/docs`

---

## Architecture

```
app/
  main.py              → FastAPI app, serves frontend at /
  config.py            → Settings (DB path, API keys)
  database.py          → SQLite connection
  models.py            → SQLAlchemy models (Jurisdiction, State, County, etc.)
  schemas.py           → Pydantic request/response schemas
  routers/
    lookup.py          → POST /api/v1/lookup (JSON) + /api/v1/report (full HTML)
    jurisdictions.py   → Jurisdiction CRUD endpoints
  services/
    code_engine.py     → Determines which code items are required per jurisdiction
    geocoder.py        → Geocodio API → lat/lng + FIPS codes
    jurisdiction.py    → FIPS codes → jurisdiction resolution
    elevation.py       → USGS Elevation API
    sales_tax.py       → zip.tax API + state-level JSON fallback
  static/
    index.html         → Frontend (address input → full report)

scripts/
  generate_report.py   → HTML report template (1,100 lines of styled HTML)
  seed_db.py           → Seeds jurisdictions, states, counties, IECC values
  populate_county_fips.py → Fills county FIPS → climate zone mapping
  parse_reports.py     → Parses raw jurisdiction data
  validate.py          → Data validation

data/
  buildcode.db         → SQLite database
  irc_code_text.json   → IRC code section text (THE FILE YOU'LL BE EXPANDING)
  manufacturer_specs.json → OC + GAF deck requirement specs
  matching_laws.json   → State matching law data
  state_amendments.json → State-specific code amendments
  state_sales_tax.json → Fallback sales tax rates by state
  iecc_rvalues.json    → R-values by climate zone + IECC edition
  jurisdictions_seed.json → Seed data for jurisdictions
  *.html               → Sample generated reports
```

## API Keys Required

Stored in `.env` (see `.env.example`):
- `GEOCODIO_API_KEY` — for address geocoding
- `ZIPTAX_API_KEY` — for sales tax lookup (optional, falls back to state JSON)

---

## YOUR TASK: Populate IRC Code Text from UpCodes

### The Problem

The report currently only shows ~12 roofing code sections. We need ~55+ sections covering roofing, siding, ventilation, windows, permits, and energy — across 4 IRC editions.

### The File to Edit

```
data/irc_code_text.json
```

This is the single source of truth for all code text that appears in reports. The report generator (`scripts/generate_report.py`) reads this file to populate the "Code Detail" section.

### Current State of irc_code_text.json

Has these sections (roofing only):
- R905.1.2 (Ice Barriers) ✅
- R905.2.8.5 (Drip Edge) ✅
- R905.2.8.2 (Valleys) ✅
- R905.1.1 (Underlayment) ✅
- R1003.20 (Chimney Crickets) ✅
- R803.2.1 (Roof Sheathing) ✅
- R905.2.2 (Slope) ✅
- R905.2.5 (Fasteners) ✅
- R905.2.6 (Attachment) ✅
- R104.1 (General Enforcement) ✅
- R903.1 (General Roof) ✅
- R904.1 (Scope) ✅

### What Needs to Be Added

Full details in `UPCODES-SCRAPING-PLAN.md`. Summary:

#### TIER 1 — Must Have (do first)

**Roofing (Chapter 9) — verify existing + add missing:**
- [ ] R905.2.8 — Flashing (General)
- [ ] R905.2.8.1 — Base/Step Flashing
- [ ] R905.2.8.3 — Sidewall Flashing (kick-out flashing — high value)
- [ ] R905.2.8.4 — Other Flashing
- [ ] R908.1 — General Re-roofing
- [ ] R908.3 — Recovering vs Replacement
- [ ] R908.3.1.1 — Roof Recover Not Permitted
- [ ] Verify existing 6 roofing sections match UpCodes text

**Siding (Chapter 7) — ALL NEW:**
- [ ] R703.1 — General (Exterior Walls)
- [ ] R703.1.1 — Water Resistance
- [ ] R703.2 — Water-Resistive Barrier (#1 siding supplement section)
- [ ] R703.4 — Flashing (Wall)
- [ ] R703.4.1 — Pan Flashing at Windows/Doors
- [ ] R703.10 — Fiber-Cement Siding
- [ ] R703.11 — Vinyl Siding

**Ventilation (Chapter 8) — ALL NEW:**
- [ ] R806.1 — Ventilation Required
- [ ] R806.2 — Minimum Vent Area (1/150 ratio — big supplement fight)
- [ ] R806.3 — Vent and Insulation Clearance
- [ ] R806.4 — Installation and Weather Protection
- [ ] R806.5 — Unvented Attic Assemblies

**Permits:**
- [ ] R105.1 — Permits Required
- [ ] R105.2 — Work Exempt from Permit

**Energy:**
- [ ] N1102.1.3 — Insulation R-Values

#### TIER 2 — High Value (do second)
- Additional siding: stucco, masonry, EIFS, manufactured stone, soffit, wood
- Windows/doors: safety glazing, egress, impact-rated, skylights
- Vapor retarders, fire resistance, wind/design loads
- (Full list in UPCODES-SCRAPING-PLAN.md)

#### TIER 3 — Completeness (if time allows)
- Alt roof types: tile, metal, slate, cedar, mod bit, roll roofing

### How to Pull from UpCodes

1. Log into UpCodes (Reed's account)
2. Navigate to: `https://up.codes/viewer/general/irc-{year}/chapter/{chapter}/`
3. Or use direct search: `https://up.codes/s/{section-slug}`
4. Copy the **exact code text** — do not paraphrase

### JSON Format for Each Section

```json
"R703.2": {
  "title": "Water-Resistive Barrier",
  "text": "[exact code text from UpCodes — use 2018 as baseline]",
  "editions": {
    "2015": "[only if different from baseline]",
    "2018": "[baseline — same as text field]",
    "2021": "[only if different]",
    "2024": "[only if different]"
  },
  "editions_checked": ["2015", "2018", "2021", "2024"],
  "verified_source": "UpCodes IRC 2018",
  "verified_date": "2026-03-XX",
  "claim_category": "siding",
  "claim_relevance": "WRB replacement is code-required when siding is removed"
}
```

If text is identical across all editions, skip the `editions` object and just use:
```json
"editions_checked": ["2015", "2018", "2021", "2024"]
```

### IRC Editions to Check

1. **2015 IRC** — still active in TX, some rural areas
2. **2018 IRC** — most widely adopted (use as baseline)
3. **2021 IRC** — ~20 states
4. **2024 IRC** — newest, being adopted

### State Amendments to Pull

While in UpCodes, also pull state-specific versions for these states (save to `data/state_amendments.json`):

1. **Florida** — `up.codes/viewer/florida/irc-2021/...` (hurricane/HVHZ focus)
2. **Texas** — `up.codes/viewer/texas/irc-2015/...` (windstorm counties)
3. **Colorado** — `up.codes/viewer/colorado/irc-2021/...`
4. **North Carolina** — if available
5. **Louisiana** — if available

### Estimated Scope

~55 sections x 4 editions = ~220 lookups. Most text is identical across editions, so realistically ~55 unique text pulls + spot-checking differences.

---

## How to Test Your Changes

1. Edit `data/irc_code_text.json` with new sections
2. Start the server: `bash run.sh`
3. Open `http://localhost:8100`
4. Search for an address (e.g. "4007 Alberta Dr, Rochester, MN 55906")
5. The report should show the new code sections in the Code Detail area

Note: The report template in `scripts/generate_report.py` currently only renders 6 specific code blocks (ice, drip, valley, underlayment, cricket, sheathing). New sections will need to be wired into the template to appear in reports — but getting the data into the JSON is the first priority.

---

## BONUS TASK: Jurisdiction Verification (If You Have Time)

The biggest accuracy problem isn't the code text — it's knowing which IRC edition each jurisdiction has adopted. We only have ~50 jurisdictions in the database. The US has ~20,000.

**What you can do while pulling UpCodes data:**

When you search a state on UpCodes, note the state-level adoption (e.g., "Arizona: 2018 IRC"). That helps us verify `data/state_adoptions.json`.

**Separate task (or ask Reed about it):**
Google "[City Name] building department building codes" for the top cities in each state. Many publish their adopted IRC/IECC edition right on their permits page. If you see it, add it to `data/jurisdictions_seed.json` in this format:

```json
{"name": "City of Surprise", "type": "city", "state": "AZ", "irc": "2018", "iecc": "2018", "enforced": true, "verified_date": "2026-03-06", "verification_source": "website", "source_url": "https://surpriseaz.gov/building"}
```

Focus on: AZ, TX, OK, FL, CO, NC, GA, SC, AL, LA — highest claims volume states.

---

## Other Things That Need Doing (Not Your Task, But FYI)

- **AI voice agent for jurisdiction verification** — planned project to auto-call building departments and verify adopted codes at scale
- **Report template expansion** — wire new siding/ventilation/window sections into `generate_report.py`
- **Deployment** — currently local only. Needs hosting (Railway, Fly.io, or VPS) + domain
- **Print/PDF polish** — print CSS needs tuning for page breaks
- **Full roadmap:** See `NEXT-STEPS.md`
