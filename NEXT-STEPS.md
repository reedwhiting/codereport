# Building Code Report — Next Steps & Roadmap

**Last updated:** March 6, 2026

---

## The North Star

A web tool where anyone enters a US property address and gets an accurate, professional building code report — jurisdiction, adopted codes, required items, matching laws, manufacturer specs, state amendments — with verified data they can cite in supplements and claims.

---

## Priority 1: Jurisdiction Verification (THE CRITICAL PATH)

**Why this is #1:** The report template, code text, and frontend all work. But the jurisdiction → IRC edition mapping is only 36% accurate. Nothing else matters if the adopted code edition is wrong.

### Phase A — Honest Labeling (Do Immediately)
- [ ] Add verification status to reports: "Verified [date]" vs "State Baseline — Verify With Local AHJ"
- [ ] Add `verified_date`, `verified_by`, `verification_source` fields to Jurisdiction model
- [ ] Update report template to show verification badge
- [ ] Update confidence logic: HIGH = verified < 12 months, MEDIUM = in DB but unverified, LOW = state fallback

### Phase B — Google Scrape (Week 1-2)
- [ ] Start with top 200 jurisdictions by claims volume (AZ, TX, OK, FL, CO, NC)
- [ ] Search "[City] building department" → find permits/codes page
- [ ] Record: IRC edition, IECC edition, any local amendments, source URL
- [ ] Store in `jurisdictions_seed.json` with `verified_date` and `verification_source: "website"`
- [ ] Target: 60-70% of common lookups covered
- [ ] Can be done by employee — simple research task, no coding needed

### Phase C — AI Voice Agent (Week 3-4)
- [ ] Spec the call script: "Confirming building code adoption for [jurisdiction]. What IRC edition are you currently enforcing? IECC? Any local amendments?"
- [ ] Choose platform: Bland AI, Vapi, or Twilio + LLM
- [ ] Build call routing: jurisdiction name → phone number lookup
- [ ] Build data capture: parse the response → store IRC/IECC/amendments/enforcement
- [ ] Store call transcript/recording as verification proof
- [ ] Run in batches by state, M-F business hours
- [ ] Target: remaining 30-40% of jurisdictions verified
- [ ] Ongoing: re-verify every 12 months (jurisdictions update adoption annually)

### Phase D — Continuous Verification Pipeline
- [ ] Auto-queue re-verification when `verified_date` > 12 months
- [ ] Flag jurisdictions where adoption year likely changed (state adopted new edition)
- [ ] Dashboard showing verification coverage by state

---

## Priority 2: IRC Code Text Expansion (Employee Task)

**Handoff doc:** `HANDOFF.md`
**Detailed plan:** `UPCODES-SCRAPING-PLAN.md`

### Tier 1 — Must Have (covers 80% of claims)
- [ ] **Chapter 9 Roofing** — 7 new sections (flashing, re-roofing, tear-off) + verify 6 existing
- [ ] **Chapter 7 Siding** — 7 new sections (WRB, wall flashing, pan flashing, vinyl, fiber-cement)
- [ ] **Chapter 8 Ventilation** — 5 new sections (vent area, clearance, unvented attic)
- [ ] **Permits** — 2 sections (R105.1, R105.2)
- [ ] **Energy** — 1 section (N1102.1.3 insulation R-values)

### Tier 2 — High Value
- [ ] Additional siding (stucco, masonry, EIFS, soffit, wood)
- [ ] Windows/doors (safety glazing, egress, impact-rated, skylights)
- [ ] Vapor retarders, fire resistance, wind/design loads

### Tier 3 — Completeness
- [ ] Alt roof types (tile, metal, slate, cedar, mod bit)

### Editions to Cover
- [ ] 2015 IRC
- [ ] 2018 IRC (baseline)
- [ ] 2021 IRC
- [ ] 2024 IRC

### State Amendments
- [ ] Florida (hurricane/HVHZ)
- [ ] Texas (windstorm counties)
- [ ] Colorado
- [ ] North Carolina
- [ ] Louisiana

---

## Priority 3: Report Template Expansion

Once new code text is in `irc_code_text.json`, wire it into the report.

- [ ] Add siding code detail section to `generate_report.py`
- [ ] Add ventilation code detail section
- [ ] Add window/door code detail section (when Tier 2 data is ready)
- [ ] Add permit section
- [ ] Make code detail sections dynamic — render whatever sections exist in the JSON for that claim category, instead of hardcoding 6 blocks

---

## Priority 4: Deployment

Currently runs on localhost only.

- [ ] Choose hosting: Railway, Fly.io, or VPS
- [ ] Set up domain: `codes.claimscale.ai` or similar
- [ ] Move SQLite → PostgreSQL (or keep SQLite if traffic stays low)
- [ ] Environment variables for API keys
- [ ] HTTPS / SSL
- [ ] Basic auth or API key for access control (this is a paid product)

---

## Priority 5: Data Coverage Expansion

### More Jurisdictions
- [ ] Expand beyond the current ~50 to top 500 cities by population
- [ ] Focus on states with highest claims volume: TX, FL, AZ, OK, CO, NC, GA, SC, AL, LA
- [ ] Add jurisdiction contact info (phone, website, email, building official)

### More Matching Laws
- [ ] Currently have data for ~15 states
- [ ] Need all 50 states + DC
- [ ] Some states have no matching law — that's still valuable data ("No statute — policy language controls")

### More State Amendments
- [ ] Currently have data for a few states
- [ ] Need FL, TX, CO, NC, LA, GA, SC at minimum
- [ ] Focus on amendments that affect claim-relevant sections (roofing, siding, wind)

---

## Priority 6: Product Features (Later)

- [ ] PDF export (server-side, polished print layout)
- [ ] Batch lookup (upload CSV of addresses → get reports)
- [ ] Report history / saved reports per user
- [ ] API access for integration partners
- [ ] White-label option for IA firms
- [ ] Comparison view (what changed between IRC editions for this jurisdiction)

---

## Architecture Notes

### What Doesn't Need to Change
- FastAPI backend — solid, fast, well-structured
- Geocodio for geocoding — good accuracy, FIPS codes included
- SQLite for now — fine for single-server deployment
- Report template design — enterprise quality, matches ClaimScale brand

### What Needs Attention
- **Jurisdiction resolution logic** (`app/services/jurisdiction.py`) — currently relies on FIPS matching against a tiny DB. Needs to handle the case where we have no data gracefully and queue verification.
- **Report generator** (`scripts/generate_report.py`) — currently hardcodes 6 roofing code blocks. Needs to become dynamic based on available code text data.
- **The `irc_code_text.json` file** — will grow significantly. May need to split into category files or move to DB storage.

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-03-06 | AI voice agent for jurisdiction verification | Scales to 200+ calls/day, creates verified dataset as competitive moat, 90-second calls with binary answers |
| 2026-03-06 | Google scrape before voice calls | Lower cost, faster for the 60-70% of jurisdictions that publish on their website |
| 2026-03-06 | Reject bad geocode results | Better to show an error than a professional-looking report with wrong data |
| 2026-03-06 | Frontend serves same report as CLI | One template to maintain, identical output, no drift between web and script |
| 2026-03-06 | Honest labeling over false confidence | Show "State Baseline — Verify With Local AHJ" when data isn't verified rather than presenting unverified data as fact |
