# UpCodes Scraping Plan — ClaimScale Building Code Library

## Overview

Use Claude Code on Chrome to pull verified IRC code text from UpCodes for all claim-relevant sections. Pull across 4 IRC editions (2015, 2018, 2021, 2024) and note any wording differences between editions.

**Output format:** For each section, save the exact code text into our `data/irc_code_text.json` structure with provenance metadata.

---

## UpCodes URL Pattern

Base URL: `https://up.codes/viewer/{state}/irc-{year}/chapter/{chapter}/{section-slug}`

Example URLs:
- `https://up.codes/viewer/general/irc-2021/chapter/9/roof-assemblies`
- `https://up.codes/viewer/general/irc-2021/chapter/7/wall-covering`
- `https://up.codes/viewer/general/irc-2018/chapter/9/roof-assemblies`

For state-specific versions:
- `https://up.codes/viewer/florida/irc-2021/chapter/9/roof-assemblies`
- `https://up.codes/viewer/texas/irc-2021/chapter/9/roof-assemblies`

Direct section links (use search):
- `https://up.codes/s/water-resistive-barrier`
- `https://up.codes/s/minimum-vent-area`
- `https://up.codes/s/sidewall-flashing`

---

## Sections to Pull

### TIER 1 — Must Have (Pull First)

These show up in 80%+ of exterior insurance claims.

#### Chapter 9 — Roofing (Verify existing + add missing)

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R905.2.8 | Flashing (General) | `up.codes/s/flashing-asphalt-shingles` | Umbrella flashing section |
| R905.2.8.1 | Base/Step Flashing | `up.codes/s/base-flashing` | Step flashing at roof-to-wall |
| R905.2.8.3 | Sidewall Flashing | `up.codes/s/sidewall-flashing` | **Kick-out flashing requirement** — high supplement value |
| R905.2.8.4 | Other Flashing | `up.codes/s/other-flashing` | Headwall, chimney, penetrations |
| R908.1 | General Re-roofing | `up.codes/s/reroofing` | Re-roofing must comply with current code |
| R908.3 | Recovering vs Replacement | `up.codes/s/recovering-versus-replacement` | When tear-off is required |
| R908.3.1.1 | Roof Recover Not Permitted | search "recover not permitted" | Two layers = mandatory tear-off |

**Verify existing sections against UpCodes text:**

| Section | Title | Status |
|---------|-------|--------|
| R905.1.2 | Ice Barriers | Verify text matches |
| R905.1.1 | Underlayment | Verify text matches |
| R905.2.8.5 | Drip Edge | Verify text matches |
| R905.2.8.2 | Valleys | Verify text matches |
| R1003.20 | Chimney Cricket | Verify text matches |
| R803.2.1 | Roof Sheathing | Verify text matches |

#### Chapter 7 — Wall Covering / Siding

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R703.1 | General (Exterior Walls) | `up.codes/s/exterior-covering` | Umbrella for all siding |
| R703.1.1 | Water Resistance | `up.codes/s/water-resistance` | WRB + flashing = mandatory |
| R703.2 | Water-Resistive Barrier | `up.codes/s/water-resistive-barrier` | **#1 siding supplement section** — housewrap is code-required |
| R703.4 | Flashing (Wall) | `up.codes/s/flashing-wall-covering` | Wall flashing at penetrations/transitions |
| R703.4.1 | Pan Flashing at Windows/Doors | `up.codes/s/pan-flashing-of-windows-and-doors` | **Pan flashing codified 2012** — major code upgrade item |
| R703.10 | Fiber-Cement Siding | `up.codes/s/fiber-cement-siding` | HardiePlank specs |
| R703.11 | Vinyl Siding | `up.codes/s/vinyl-siding` | Most common siding in claims |

#### Chapter 8 — Ventilation

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R806.1 | Ventilation Required | `up.codes/s/ventilation-required` | Foundation requirement |
| R806.2 | Minimum Vent Area | `up.codes/s/minimum-vent-area` | **1/150 ratio** — biggest vent supplement fight |
| R806.3 | Vent and Insulation Clearance | `up.codes/s/vent-and-insulation-clearance` | 1-inch clearance, baffles |
| R806.4 | Installation and Weather Protection | `up.codes/s/installation-and-weather-protection` | Vent screen requirements |
| R806.5 | Unvented Attic Assemblies | `up.codes/s/unvented-attic-assemblies` | Spray foam specs |

#### Re-roofing / Permits

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R105.1 | Permits Required | `up.codes/s/required-permits` | Permit costs are recoverable |
| R105.2 | Work Exempt from Permit | `up.codes/s/work-exempt-from-permit` | Re-roofing is NOT exempt |

#### Energy / Insulation

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| N1102.1.3 | Insulation R-Values | search "insulation and fenestration criteria" | R-value table by climate zone |

---

### TIER 2 — High Value (Pull Second)

Common in supplement disputes.

#### Siding (Additional)

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R703.3 | Thickness and Attachments | search "wall covering thickness" | Minimum material specs |
| R703.3.1 | Soffit Installation | search "soffit installation" | Common wind damage item |
| R703.5 | Wood Siding | search "wood siding" | |
| R703.7 | Stucco | `up.codes/s/exterior-plaster` | Expensive claims, climate-specific WRB |
| R703.8 | Masonry Veneer | `up.codes/s/anchored-masonry-veneer` | Brick/stone claims |
| R703.9 | EIFS | `up.codes/s/exterior-insulation-finish-systems` | High-dollar damage claims |
| R703.12 | Adhered Masonry Veneer | search "adhered masonry veneer" | Manufactured stone |

#### Windows / Doors

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R612.1 / R613.1 | Windows General | search "windows general" | MFG instructions = code |
| R613.2 | Performance Requirements | search "fenestration performance" | Wind-rated window requirements |
| R308.4 | Safety Glazing | `up.codes/s/hazardous-locations` | Tempered glass upgrade |
| R310.1 | Egress Windows | `up.codes/s/emergency-escape` | Egress = expensive upgrade |
| R301.2.1.2 | Impact-Rated Glazing | search "protection of openings" | Coastal impact window requirement |
| R308.6 | Skylights | `up.codes/s/skylights-sloped-glazing` | Skylight replacement specs |

#### Moisture / Vapor

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R702.7 | Vapor Retarders | `up.codes/s/vapor-retarders` | Code upgrade in older homes |

#### Fire / Safety

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R302.1 | Exterior Wall Fire Resistance | `up.codes/s/exterior-walls-fire` | Near property lines |
| R902.1 | Roof Fire Classification | `up.codes/s/roofing-fire-classification` | Class A/B/C requirements |

#### Wind / Design Loads

| Section | Title | UpCodes Search | Notes |
|---------|-------|----------------|-------|
| R301.2 | Climatic Design Criteria | search "climatic design criteria" | Master table — wind, snow, seismic |
| R301.2.1 | Wind Design Criteria | search "wind design criteria" | Wind speed zones |

---

### TIER 3 — Completeness (Pull If Time Allows)

Alternative roof covering types — pull the key requirements for each.

| Section | Title | Notes |
|---------|-------|-------|
| R905.3 | Clay/Concrete Tile | Expensive claims |
| R905.4 | Metal Roof Shingles | Different from panels |
| R905.5 | Roll Roofing | Low-slope porches |
| R905.6 | Slate | Extremely expensive claims |
| R905.7 | Wood Shingles | Cedar roof claims |
| R905.8 | Wood Shakes | Different from shingles |
| R905.10 | Metal Roof Panels | Standing seam, growing market |
| R905.11 | Modified Bitumen | Low-slope residential |

---

## IRC Editions to Pull

Pull each section from these 4 editions (these are the ones actively adopted by jurisdictions):

1. **2015 IRC** — Still adopted in TX, some rural areas
2. **2018 IRC** — Most widely adopted currently
3. **2021 IRC** — Adopted by ~20 states, growing
4. **2024 IRC** — Newest, being adopted now

**For most sections**, the text is identical or nearly identical across editions. Note any differences.

UpCodes edition URLs:
- `up.codes/viewer/general/irc-2015/chapter/9/...`
- `up.codes/viewer/general/irc-2018/chapter/9/...`
- `up.codes/viewer/general/irc-2021/chapter/9/...`
- `up.codes/viewer/general/irc-2024/chapter/9/...`

---

## State Amendment Pulls

While in UpCodes, also pull state-specific versions for:

1. **Florida** — `up.codes/viewer/florida/irc-2021/...`
   - Focus: Wind resistance, hurricane clips, enhanced drip edge, HVHZ requirements
2. **Texas** — `up.codes/viewer/texas/irc-2015/...`
   - Focus: Windstorm county requirements, underlayment enhancements
3. **Colorado** — `up.codes/viewer/colorado/irc-2021/...`
   - Focus: Any roof/siding amendments
4. **North Carolina** — If available
5. **Louisiana** — If available (hurricane state)

---

## Output Format

Save each section into this JSON structure:

```json
{
  "R703.2": {
    "title": "Water-Resistive Barrier",
    "text": "[exact code text from UpCodes]",
    "editions": {
      "2015": "[text if different]",
      "2018": "[text if different]",
      "2021": "[text if different]",
      "2024": "[text if different]"
    },
    "verified_source": "UpCodes IRC 2021",
    "verified_date": "2026-03-XX",
    "claim_category": "siding",
    "claim_relevance": "WRB replacement is code-required when siding is removed"
  }
}
```

If text is identical across editions, just use the `text` field and note `"editions_checked": ["2015", "2018", "2021", "2024"]`.

---

## Workflow

1. Log into UpCodes with Reed's account
2. Start with Tier 1 Chapter 9 (roofing) — verify existing, add missing
3. Move to Tier 1 Chapter 7 (siding/walls) — all new
4. Tier 1 Chapter 8 (ventilation) — all new
5. Tier 1 remaining (permits, insulation)
6. Tier 2 sections
7. State amendments (FL, TX, CO)
8. Tier 3 if time allows
9. Save everything to `data/irc_code_text.json` (expanded)
10. Create `data/irc_siding_codes.json` and `data/irc_window_codes.json` if we want separate files per category

**Estimated scope:** ~55 sections x 4 editions = ~220 lookups. Most will be identical across editions, so realistically ~55 unique text pulls + spot-checking edition differences.
