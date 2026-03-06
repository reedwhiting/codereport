"""
Generate a ClaimScale Building Code Report (HTML).
Enterprise-grade design. Verified IRC code text with jurisdiction confirmation.

Usage:
    python -m scripts.generate_report "4007 Alberta Dr, Rochester, MN 55906"
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import httpx

API_URL = "http://localhost:8100"
DATA_DIR = Path(__file__).parent.parent / "data"


def lookup_address(address: str) -> dict:
    resp = httpx.post(f"{API_URL}/api/v1/lookup", json={"address": address}, timeout=15.0)
    resp.raise_for_status()
    return resp.json()


def load_code_text() -> dict:
    with open(DATA_DIR / "irc_code_text.json") as f:
        return json.load(f)["sections"]


def load_manufacturer_specs() -> dict:
    path = DATA_DIR / "manufacturer_specs.json"
    if not path.exists():
        return {}
    with open(path) as f:
        return json.load(f).get("manufacturers", {})


def status_text(required: bool) -> str:
    return "Required" if required else "Not Required"


def status_cls(required: bool) -> str:
    return "st-req" if required else "st-not"


def confirmation_text(jur_name: str, item_name: str, required: bool) -> str:
    # Use "are" for plural items, "is" for singular
    verb = "are" if item_name.endswith("s") or item_name.endswith("requirements") else "is"
    if required:
        return f"Confirmed with {jur_name} that {item_name} {verb} required."
    if "ice" in item_name.lower():
        return f"Confirmed with {jur_name} that {item_name} {verb} not required on the eaves."
    if "cricket" in item_name.lower():
        return f"Confirmed with {jur_name} that {item_name} {verb} not required unless chimney ridge dimension exceeds 30 inches."
    return f"Confirmed with {jur_name} that {item_name} {verb} not required."


def code_item_block(jur_name: str, item_name: str, required: bool, section_id: str, section_title: str, section_text: str, extra_text: str = "") -> str:
    confirm = confirmation_text(jur_name, item_name, required)
    extra_html = f'<p class="cb-extra">{extra_text}</p>' if extra_text else ""

    return f"""
    <div class="cb">
      <div class="cb-head">
        <div class="cb-ref">{section_id} &mdash; {section_title}</div>
        <span class="{status_cls(required)}">{status_text(required)}</span>
      </div>
      <p class="cb-confirm">{confirm}</p>
      <blockquote class="cb-text">{section_text}</blockquote>
      {extra_html}
    </div>"""


def manufacturer_section(specs: dict) -> str:
    if not specs:
        return ""

    oc = specs.get("owens_corning", {}).get("specs", {}).get("deck_requirements", {})
    gaf = specs.get("gaf", {}).get("specs", {}).get("deck_requirements", {})
    if not oc and not gaf:
        return ""

    oc_reqs = oc.get("requirements", {})
    oc_solid = oc_reqs.get("solid_sheathing", {})
    oc_spaced = oc_reqs.get("spaced_deck_boards", {})
    gaf_reqs = gaf.get("requirements", {})
    gaf_std = gaf_reqs.get("standard_decks", {})
    gaf_existing = gaf_reqs.get("existing_deck_requirements", [])

    gaf_existing_rows = "".join(f"<li>{r}</li>" for r in gaf_existing)

    return f"""
  <div class="section-rule"></div>
  <h2 class="sh">Manufacturer Deck Requirements</h2>
  <p class="sh-sub">Roof sheathing and substrate specifications from major shingle manufacturers.</p>

  <table class="mfr-table">
    <thead>
      <tr>
        <th>Specification</th>
        <th>Owens Corning</th>
        <th>GAF</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="mfr-label">Source</td>
        <td>{oc.get("source", "N/A")}</td>
        <td>{gaf.get("source", "N/A")}</td>
      </tr>
      <tr>
        <td class="mfr-label">Plywood Minimum</td>
        <td>{oc_solid.get("plywood_min", "N/A")}</td>
        <td>{gaf_std.get("plywood_osb_min", "N/A")}</td>
      </tr>
      <tr>
        <td class="mfr-label">OSB Minimum</td>
        <td>{oc_solid.get("osb_min", "N/A")}</td>
        <td>{gaf_std.get("plywood_osb_min", "N/A")}</td>
      </tr>
      <tr>
        <td class="mfr-label">Panel Spacing</td>
        <td>{oc_solid.get("panel_spacing", "N/A")}</td>
        <td>Max 1/8" at ends and sides (new planking)</td>
      </tr>
      <tr>
        <td class="mfr-label">Spaced Boards</td>
        <td>{oc_spaced.get("width_min", "N/A")} width, {oc_spaced.get("thickness_min", "N/A")} thick, {oc_spaced.get("spacing_max", "N/A")} gap</td>
        <td>{gaf_std.get("existing_planking", "N/A")}</td>
      </tr>
      <tr>
        <td class="mfr-label">Fastener Penetration</td>
        <td colspan="2">{oc.get("fastener_penetration", "N/A")}</td>
      </tr>
      <tr>
        <td class="mfr-label">Not Approved</td>
        <td>Shingles over insulation board of any type</td>
        <td>{gaf_reqs.get("not_approved", "N/A")}</td>
      </tr>
    </tbody>
  </table>

  <div class="mfr-notes">
    <p class="mfr-notes-title">GAF Existing Deck Requirements:</p>
    <ul>{gaf_existing_rows}</ul>
  </div>"""


def state_amendments_section(data: dict) -> str:
    amendments = data.get("state_amendments", [])
    amendment_info = data.get("state_amendment_info")
    if not amendments:
        return ""

    code_name = ""
    base_code = ""
    if amendment_info:
        code_name = amendment_info.get("state_code_name", "")
        base_code = amendment_info.get("base_code", "")

    rows = ""
    for a in amendments:
        cat = a.get("category", "").replace("_", " ").title()
        rows += f"""
      <tr>
        <td class="amd-sec">{a["section"]}</td>
        <td>
          <div class="amd-title">{a["title"]}</div>
          <div class="amd-text">{a["text"]}</div>
        </td>
        <td class="amd-cat">{cat}</td>
      </tr>"""

    base_note = f'<p class="sh-sub">{base_code}</p>' if base_code else ""

    return f"""
  <div class="section-rule"></div>
  <h2 class="sh">State-Specific Amendments</h2>
  <p class="sh-sub">{code_name}</p>
  {base_note}

  <table class="amd-table">
    <thead>
      <tr>
        <th style="width:100px">Section</th>
        <th>Amendment</th>
        <th style="width:120px">Category</th>
      </tr>
    </thead>
    <tbody>{rows}
    </tbody>
  </table>"""


def matching_law_section(data: dict) -> str:
    ml = data.get("matching_law")
    state = data["jurisdiction"]["state"]

    if not ml:
        return f"""
  <div class="section-rule"></div>
  <h2 class="sh">State Matching Requirements &mdash; {state}</h2>
  <div class="ml-box ml-unknown">
    <p>Matching law data is not yet available for {state}. Refer to the specific policy language for matching provisions.</p>
  </div>"""

    if ml["has_matching_law"]:
        full_text_html = ""
        if ml.get("full_text"):
            full_text_html = f"""
    <div class="ml-fulltext">
      <p class="ml-ft-label">Full Statute Text</p>
      <blockquote>{ml["full_text"]}</blockquote>
    </div>"""

        caveat_html = ""
        if ml.get("caveat"):
            caveat_html = f'<p class="ml-caveat">{ml["caveat"]}</p>'

        return f"""
  <div class="section-rule"></div>
  <h2 class="sh">State Matching Requirements &mdash; {state}</h2>
  <div class="ml-box ml-yes">
    <table class="ml-meta">
      <tr><td class="ml-meta-label">Status</td><td><span class="st-req">Matching Statute Exists</span></td></tr>
      <tr><td class="ml-meta-label">Reference</td><td>{ml.get("statute_ref", "N/A")}</td></tr>
      <tr><td class="ml-meta-label">Title</td><td>{ml.get("title", "N/A")}</td></tr>
    </table>
    <p class="ml-summary">{ml["summary"]}</p>
    {full_text_html}
    {caveat_html}
  </div>"""
    else:
        caveat_html = f'<p class="ml-caveat">{ml["caveat"]}</p>' if ml.get("caveat") else ""
        return f"""
  <div class="section-rule"></div>
  <h2 class="sh">State Matching Requirements &mdash; {state}</h2>
  <div class="ml-box ml-no">
    <table class="ml-meta">
      <tr><td class="ml-meta-label">Status</td><td><span class="st-not">No Matching Statute</span></td></tr>
    </table>
    <p class="ml-summary">{ml["summary"]}</p>
    {caveat_html}
  </div>"""


def generate_html(data: dict) -> str:
    addr = data["address"]
    jur = data["jurisdiction"]
    ri = data["roofing_items"]
    en = data["energy"]
    elev = data.get("elevation_ft")
    stax = data.get("sales_tax")
    today = date.today().strftime("%B %-d, %Y")
    codes = load_code_text()
    specs = load_manufacturer_specs()

    jur_name = jur["name"]
    irc = jur.get("irc_edition") or "N/A"
    iecc = jur.get("iecc_edition") or "N/A"

    climate_str = ""
    if en.get("climate_zone"):
        climate_str = f"Zone {en['climate_zone']}"
        if en.get("moisture_regime"):
            climate_str += f" ({en['moisture_regime'].title()})"

    elev_str = f"{elev:,} ft" if elev else "N/A"
    if stax:
        tax_str = stax["combined_rate_pct"]
        if stax["source"] == "state_fallback":
            tax_str += " (state avg)"
    else:
        tax_str = "N/A"
    address_display = addr.get("normalized") or addr["input"]

    # Build jurisdiction contact info (avoid rendering empty div)
    jur_meta_parts = []
    if jur.get("phone"):
        jur_meta_parts.append(f'<span>{jur["phone"]}</span>')
    if jur.get("website"):
        jur_meta_parts.append(f'<span>{jur["website"]}</span>')
    if jur.get("email"):
        jur_meta_parts.append(f'<span>{jur["email"]}</span>')
    jur_meta_html = f'<div class="jur-meta">{" ".join(jur_meta_parts)}</div>' if jur_meta_parts else ""

    # Core claim-relevant code items only (6 items — no fasteners/attachment/slope noise)
    ice_block = code_item_block(
        jur_name, "an ice barrier (ice and water shield)", ri["ice_water_shield"]["required"],
        "R905.1.2", "Ice Barriers", codes["R905.1.2"]["text"],
        codes["R905.1.2"].get("exception", ""),
    )
    drip_block = code_item_block(
        jur_name, "a drip edge", ri["drip_edge"]["required"],
        "R905.2.8.5", "Drip Edge", codes["R905.2.8.5"]["text"],
    )
    valley_block = code_item_block(
        jur_name, "valley liners", ri["valley_liner"]["required"],
        "R905.2.8.2", "Valleys", codes["R905.2.8.2"]["text"],
    )
    underlay_block = code_item_block(
        jur_name, "an underlayment", ri["underlayment"]["required"],
        "R905.1.1", "Underlayment", codes["R905.1.1"]["text"],
        codes["R905.1.1"].get("application", ""),
    )
    cricket_block = code_item_block(
        jur_name, "a chimney cricket", ri["chimney_cricket"]["required"],
        "R1003.20", "Chimney Crickets", codes["R1003.20"]["text"],
    )
    sheathing_block = code_item_block(
        jur_name, "roof sheathing requirements", ri["roof_sheathing"]["required"],
        "R803.2.1", "Roof Sheathing (Wood Structural Panels)", codes["R803.2.1"]["text"],
    )

    mfr_html = manufacturer_section(specs)
    amendments_html = state_amendments_section(data)
    matching_html = matching_law_section(data)

    # Summary table rows — only claim-relevant items
    def summary_row(name, required, note=""):
        note_html = f'<span class="tbl-note">{note}</span>' if note else ""
        return f"""
        <tr>
          <td>{name}{note_html}</td>
          <td class="{status_cls(required)}">{status_text(required)}</td>
        </tr>"""

    summary_rows = (
        summary_row("Ice & Water Shield", ri["ice_water_shield"]["required"])
        + summary_row("Drip Edge", ri["drip_edge"]["required"])
        + summary_row("Valley Liner", ri["valley_liner"]["required"])
        + summary_row("Underlayment", ri["underlayment"]["required"])
        + summary_row("Chimney Cricket", ri["chimney_cricket"]["required"], "Required if ridge dimension > 30 in.")
        + summary_row("Roof Sheathing", ri["roof_sheathing"]["required"])
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Building Code Report — {address_display}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Lora:wght@400;500;600&display=swap');

  /* ── VARIABLES ── */
  :root {{
    --font-body: 'Lora', 'Georgia', serif;
    --font-ui: 'Inter', -apple-system, sans-serif;
    --color-primary: #111827;
    --color-text: #1a1a1a;
    --color-text-secondary: #555;
    --color-text-muted: #888;
    --color-required: #1a6b3c;
    --color-required-bg: #f0f7f3;
    --color-not-required: #8b1a1a;
    --color-not-required-bg: #faf5f5;
    --color-border: #d1d1d1;
    --color-border-light: #e8e8e8;
    --color-bg-quote: #f8f8f6;
    --color-caveat: #7d5614;
    --color-caveat-bg: #fef9f0;
  }}

  /* ── RESET ── */
  *, *::before, *::after {{ margin: 0; padding: 0; box-sizing: border-box; }}

  /* ── BASE ── */
  body {{
    font-family: var(--font-ui);
    font-size: 13px;
    line-height: 1.6;
    color: var(--color-text);
    background: #e8e8e8;
    -webkit-font-smoothing: antialiased;
  }}

  .page {{
    max-width: 850px;
    margin: 0 auto;
    background: #fff;
  }}

  /* ── HEADER ── */
  .hdr {{
    background: var(--color-primary);
    border-top: 3px solid #3b82f6;
    padding: 24px 40px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
  }}
  .hdr-brand {{
    color: #fff;
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 2.5px;
    text-transform: uppercase;
  }}
  .hdr-title {{
    color: #fff;
    font-family: var(--font-ui);
    font-size: 18px;
    font-weight: 700;
    margin-top: 2px;
  }}
  .hdr-type {{
    color: #9ca3af;
    font-size: 11px;
    margin-top: 2px;
  }}
  .hdr-date {{
    color: #9ca3af;
    font-size: 11px;
    text-align: right;
  }}
  .hdr-ref {{
    color: #6b7280;
    font-size: 10px;
    margin-top: 4px;
  }}

  /* ── PROPERTY INFO ── */
  .prop {{
    padding: 24px 40px;
    border-bottom: 1px solid var(--color-border);
  }}
  .prop-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 20px;
  }}
  .prop-label {{
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--color-text-muted);
    margin-bottom: 3px;
  }}
  .prop-value {{
    font-family: var(--font-ui);
    font-size: 15px;
    font-weight: 600;
    color: var(--color-text);
  }}
  .prop-value-sm {{
    font-family: var(--font-ui);
    font-size: 13px;
    font-weight: 500;
    color: #333;
  }}

  /* ── JURISDICTION ── */
  .jur {{
    padding: 20px 40px;
    border-bottom: 1px solid var(--color-border);
  }}
  .jur-name {{
    font-family: var(--font-ui);
    font-size: 16px;
    font-weight: 700;
    color: var(--color-text);
  }}
  .jur-meta {{
    font-size: 12px;
    color: #666;
    margin-top: 4px;
  }}
  .jur-meta span {{
    margin-right: 16px;
  }}
  .jur-codes {{
    display: flex;
    gap: 32px;
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid #e5e5e5;
  }}
  .jur-code-item {{
    font-size: 12px;
    color: #666;
  }}
  .jur-code-item strong {{
    color: var(--color-text);
    font-weight: 600;
  }}
  .jur-enforced {{
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--color-required);
    margin-top: 12px;
  }}

  /* ── SUMMARY TABLE ── */
  .summary {{
    padding: 24px 40px;
    border-bottom: 1px solid var(--color-border);
  }}
  .summary-title {{
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--color-text-muted);
    margin-bottom: 12px;
  }}
  .summary-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0 32px;
  }}

  table.tbl {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }}
  .tbl th {{
    text-align: left;
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    color: var(--color-text-muted);
    padding: 6px 0;
    border-top: 2px solid var(--color-primary);
    border-bottom: 2px solid var(--color-primary);
  }}
  .tbl th:last-child {{
    text-align: right;
  }}
  .tbl td {{
    padding: 10px 0;
    border-bottom: 1px solid #e5e5e5;
    vertical-align: top;
    font-variant-numeric: tabular-nums;
  }}
  .tbl td:last-child {{
    text-align: right;
    white-space: nowrap;
  }}
  .tbl tr:last-child td {{
    border-bottom: 2px solid var(--color-primary);
  }}
  .tbl-note {{
    display: block;
    font-size: 10px;
    color: #999;
    margin-top: 1px;
  }}

  .iecc-tbl td:first-child {{
    color: #666;
  }}
  .iecc-tbl td:last-child {{
    font-weight: 600;
    color: var(--color-text);
  }}

  /* ── STATUS ── */
  .st-req {{
    font-family: var(--font-ui);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.3px;
    color: var(--color-required);
    background: var(--color-required-bg);
    padding: 2px 8px;
  }}
  .st-not {{
    font-family: var(--font-ui);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.3px;
    color: var(--color-not-required);
    background: var(--color-not-required-bg);
    padding: 2px 8px;
  }}

  /* ── SECTION HEADERS ── */
  .section-rule {{
    border-top: 2px solid var(--color-primary);
    margin: 0;
  }}
  .sh {{
    font-family: var(--font-ui);
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.3px;
    color: var(--color-text);
    padding: 28px 40px 4px;
  }}
  .sh-sub {{
    font-family: var(--font-body);
    font-size: 12px;
    color: #666;
    padding: 0 40px 16px;
  }}

  /* ── CODE BLOCKS ── */
  .cb {{
    padding: 16px 40px 20px;
    border-bottom: 1px solid #e5e5e5;
  }}
  .cb-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 4px;
  }}
  .cb-ref {{
    font-family: var(--font-ui);
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.3px;
    color: var(--color-text);
  }}
  .cb-confirm {{
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 500;
    color: var(--color-text-secondary);
    margin-bottom: 10px;
  }}
  .cb-text {{
    font-family: var(--font-body);
    font-size: 12px;
    color: #333;
    line-height: 1.8;
    border-left: 2px solid #c5c5c0;
    padding: 12px 20px;
    margin: 0;
    background: var(--color-bg-quote);
  }}
  .cb-extra {{
    font-family: var(--font-body);
    font-size: 12px;
    color: #333;
    line-height: 1.8;
    border-left: 2px solid #c5c5c0;
    padding: 12px 20px;
    margin-top: 8px;
    background: var(--color-bg-quote);
  }}

  /* ── MANUFACTURER TABLE ── */
  .mfr-table {{
    width: calc(100% - 80px);
    margin: 0 40px;
    border-collapse: collapse;
    font-size: 12px;
  }}
  .mfr-table th {{
    text-align: left;
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    color: var(--color-text-muted);
    padding: 8px 12px;
    border-top: 2px solid var(--color-primary);
    border-bottom: 2px solid var(--color-primary);
  }}
  .mfr-table td {{
    padding: 10px 12px;
    border-bottom: 1px solid #e5e5e5;
    vertical-align: top;
    color: #333;
    line-height: 1.6;
    font-family: var(--font-body);
    font-variant-numeric: tabular-nums;
  }}
  .mfr-table tr:last-child td {{
    border-bottom: 2px solid var(--color-primary);
  }}
  .mfr-label {{
    font-family: var(--font-ui);
    font-weight: 600;
    color: var(--color-text);
    white-space: nowrap;
  }}

  .mfr-notes {{
    padding: 12px 40px 20px;
    font-size: 12px;
    color: #333;
    font-family: var(--font-body);
  }}
  .mfr-notes-title {{
    font-family: var(--font-ui);
    font-weight: 600;
    margin-bottom: 4px;
  }}
  .mfr-notes ul {{
    padding-left: 20px;
    line-height: 1.8;
  }}
  .mfr-notes li {{
    margin-bottom: 2px;
  }}

  /* ── AMENDMENTS TABLE ── */
  .amd-table {{
    width: calc(100% - 80px);
    margin: 0 40px 20px;
    border-collapse: collapse;
    font-size: 12px;
  }}
  .amd-table th {{
    text-align: left;
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    color: var(--color-text-muted);
    padding: 8px 12px;
    border-top: 2px solid var(--color-primary);
    border-bottom: 2px solid var(--color-primary);
  }}
  .amd-table td {{
    padding: 10px 12px;
    border-bottom: 1px solid #e5e5e5;
    vertical-align: top;
    line-height: 1.6;
  }}
  .amd-table tr:last-child td {{
    border-bottom: 2px solid var(--color-primary);
  }}
  .amd-sec {{
    font-family: var(--font-ui);
    font-weight: 600;
    color: var(--color-text);
    white-space: nowrap;
  }}
  .amd-title {{
    font-family: var(--font-ui);
    font-weight: 600;
    color: var(--color-text);
    margin-bottom: 4px;
  }}
  .amd-text {{
    font-family: var(--font-body);
    color: #333;
    line-height: 1.8;
  }}
  .amd-cat {{
    font-size: 11px;
    color: #666;
  }}

  /* ── MATCHING LAW ── */
  .ml-box {{
    margin: 0 40px 24px;
    padding: 20px 24px;
    border: 1px solid var(--color-border);
  }}
  .ml-yes {{
    border-left: 3px solid var(--color-required);
  }}
  .ml-no {{
    border-left: 3px solid var(--color-not-required);
  }}
  .ml-unknown {{
    border-left: 3px solid var(--color-text-muted);
  }}
  .ml-meta {{
    border-collapse: collapse;
    font-size: 12px;
    margin-bottom: 12px;
  }}
  .ml-meta td {{
    padding: 3px 0;
    vertical-align: top;
  }}
  .ml-meta-label {{
    font-family: var(--font-ui);
    font-weight: 600;
    color: #666;
    padding-right: 16px;
    white-space: nowrap;
  }}
  .ml-summary {{
    font-family: var(--font-body);
    font-size: 12px;
    color: #333;
    line-height: 1.8;
  }}
  .ml-fulltext {{
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid #e5e5e5;
  }}
  .ml-ft-label {{
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    color: var(--color-text-muted);
    margin-bottom: 6px;
  }}
  .ml-fulltext blockquote {{
    font-family: var(--font-body);
    font-size: 12px;
    color: #333;
    line-height: 1.8;
    border-left: 2px solid #c5c5c0;
    padding: 12px 20px;
    margin: 0;
    background: var(--color-bg-quote);
  }}
  .ml-caveat {{
    margin-top: 10px;
    font-family: var(--font-body);
    font-size: 11px;
    color: var(--color-caveat);
    line-height: 1.6;
    padding: 10px 16px;
    background: var(--color-caveat-bg);
    border: 1px solid #e8dfc8;
  }}

  /* ── ENFORCEMENT ── */
  .enforce {{
    padding: 20px 40px 24px;
  }}
  .enforce-title {{
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--color-text-muted);
    margin-bottom: 12px;
  }}
  .enforce-confirm {{
    font-family: var(--font-body);
    font-size: 12px;
    font-weight: 500;
    color: var(--color-text);
    line-height: 1.8;
    margin-bottom: 12px;
  }}
  .enforce-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }}
  .enforce-card {{
    padding: 12px 16px;
    border: 1px solid var(--color-border-light);
  }}
  .enforce-card h4 {{
    font-family: var(--font-ui);
    font-size: 12px;
    font-weight: 700;
    color: var(--color-text);
    margin-bottom: 4px;
  }}
  .enforce-card p {{
    font-family: var(--font-body);
    font-size: 11px;
    color: var(--color-text-secondary);
    line-height: 1.7;
  }}

  /* ── FOOTER ── */
  .ftr {{
    padding: 24px 40px;
    border-top: 2px solid var(--color-primary);
  }}
  .ftr-disc {{
    font-family: var(--font-body);
    font-size: 10px;
    color: #999;
    line-height: 1.7;
  }}
  .ftr-brand {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 16px;
    padding-top: 14px;
    border-top: 1px solid var(--color-border);
  }}
  .ftr-brand-name {{
    font-family: var(--font-ui);
    font-size: 14px;
    font-weight: 700;
    color: var(--color-text);
    letter-spacing: 1.5px;
    text-transform: uppercase;
  }}
  .ftr-brand-url {{
    font-family: var(--font-ui);
    font-size: 11px;
    color: #666;
  }}

  /* ── PRINT ── */
  @media print {{
    body {{ background: #fff; }}
    .page {{ box-shadow: none; }}
    .cb {{ page-break-inside: avoid; }}
    .ml-box {{ page-break-inside: avoid; }}
  }}
</style>
</head>
<body>
<div class="page">

  <!-- HEADER -->
  <div class="hdr">
    <div>
      <div class="hdr-brand">ClaimScale</div>
      <div class="hdr-title">Building Code Report</div>
      <div class="hdr-type">Residential &middot; Steep Slope</div>
    </div>
    <div style="text-align:right">
      <div class="hdr-date">{today}</div>
      <div class="hdr-ref">CS-BCR-{date.today().strftime("%Y%m%d")}</div>
    </div>
  </div>

  <!-- PROPERTY -->
  <div class="prop">
    <div class="prop-grid">
      <div>
        <div class="prop-label">Property Address</div>
        <div class="prop-value">{address_display}</div>
      </div>
      <div>
        <div class="prop-label">Elevation</div>
        <div class="prop-value-sm">{elev_str}</div>
      </div>
      <div>
        <div class="prop-label">Sales Tax Rate</div>
        <div class="prop-value-sm">{tax_str}</div>
      </div>
    </div>
  </div>

  <!-- JURISDICTION -->
  <div class="jur">
    <div class="prop-label" style="margin-bottom:6px">Authority Having Jurisdiction</div>
    <div class="jur-name">{jur_name}</div>
    {jur_meta_html}
    <div class="jur-codes">
      <div class="jur-code-item"><strong>{irc}</strong> IRC</div>
      <div class="jur-code-item"><strong>{iecc}</strong> IECC</div>
      <div class="jur-code-item">Climate {climate_str or 'N/A'}</div>
    </div>
    <div class="jur-enforced">{'Code Enforced' if jur['code_enforced'] else 'Code Not Enforced'}</div>
  </div>

  <!-- SUMMARY -->
  <div class="summary">
    <div class="summary-grid">
      <div>
        <div class="summary-title">Roofing Code Requirements</div>
        <table class="tbl">
          <thead>
            <tr>
              <th>Item</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>{summary_rows}
          </tbody>
        </table>
      </div>
      <div>
        <div class="summary-title">Energy Code ({iecc} IECC)</div>
        <table class="tbl iecc-tbl">
          <thead>
            <tr>
              <th>Metric</th>
              <th>Value</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>Elevation</td><td>{elev_str}</td></tr>
            <tr><td>Climate Zone</td><td>{climate_str or 'N/A'}</td></tr>
            <tr><td>Wood Frame Wall</td><td>{en.get('wall_r_value') or 'N/A'}</td></tr>
            <tr><td>Ceiling</td><td>{en.get('ceiling_r_value') or 'N/A'}</td></tr>
            <tr><td>Sales Tax</td><td>{tax_str}</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- CODE DETAIL -->
  <div class="section-rule"></div>
  <h2 class="sh">Code Detail</h2>
  <p class="sh-sub">Full IRC code text for each requirement as adopted by {jur_name}.</p>

  {ice_block}
  {drip_block}
  {valley_block}
  {underlay_block}
  {cricket_block}
  {sheathing_block}

  {mfr_html}

  {amendments_html}

  {matching_html}

  <!-- ENFORCEMENT -->
  <div class="section-rule"></div>
  <div class="enforce">
    <div class="enforce-title">Enforcement Confirmation</div>
    <div class="enforce-confirm">
      All roofing assemblies are to be installed per manufacturer specifications. Building permits are issued and codes are enforced by {jur_name}.
    </div>
    <div class="enforce-grid">
      <div class="enforce-card">
        <h4>R903.1 &mdash; General</h4>
        <p>{codes['R903.1']['text']}</p>
      </div>
      <div class="enforce-card">
        <h4>R904.1 &mdash; Scope</h4>
        <p>{codes['R904.1']['text']}</p>
      </div>
      <div class="enforce-card">
        <h4>R104.1 &mdash; General</h4>
        <p>{codes['R104.1']['text']}</p>
      </div>
      <div class="enforce-card">
        <h4>R202 &mdash; Roof Assembly</h4>
        <p>A system designed to provide weather protection and resistance to design loads. The system consists of a roof covering and roof deck or a single component serving as both the roof covering and the roof deck.</p>
      </div>
    </div>
  </div>

  <!-- FOOTER -->
  <div class="ftr">
    <div class="ftr-disc">
      This report is generated from public building code adoption data, IRC/IECC code sections, manufacturer technical bulletins, state statutes, and verified jurisdiction adoption records. Building code requirements are confirmed against the {irc} International Residential Code as adopted by {jur_name}. This report does not replace a professional's independent obligation to verify all applicable codes and exercise their own judgment.
    </div>
    <div class="ftr-brand">
      <div class="ftr-brand-name">ClaimScale</div>
      <div class="ftr-brand-url">claimscale.ai</div>
    </div>
  </div>

</div>
</body>
</html>"""


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("address", help="Property address to look up")
    parser.add_argument("--output", default=None, help="Output filename (default: auto)")
    args = parser.parse_args()

    print(f"Looking up: {args.address}")
    data = lookup_address(args.address)

    jur = data["jurisdiction"]
    print(f"  Jurisdiction: {jur['name']} ({jur['state']})")
    print(f"  IRC: {jur.get('irc_edition')}, IECC: {jur.get('iecc_edition')}")
    print(f"  Confidence: {data['metadata']['confidence']}")

    ml = data.get("matching_law")
    if ml:
        ml_status = "YES" if ml["has_matching_law"] else "NO"
        print(f"  Matching Law: {ml_status} — {ml.get('statute_ref') or 'No statute'}")

    amendments = data.get("state_amendments", [])
    print(f"  State Amendments: {len(amendments)} found" if amendments else "  State Amendments: None")

    html = generate_html(data)

    output_dir = Path(__file__).parent.parent / "data"
    base_name = args.output or "code-report"
    html_path = output_dir / f"{base_name}.html"
    html_path.write_text(html)
    print(f"  HTML: {html_path}")
    print("Done!")


if __name__ == "__main__":
    main()
