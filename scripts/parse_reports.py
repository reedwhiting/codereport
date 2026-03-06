"""
Parse OneClick Code PDF reports into structured JSON for validation.

Usage:
    python -m scripts.parse_reports [--limit N] [--output data/parsed_reports.json]
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Optional

import pdfplumber

REPORTS_DIR = (
    "/Users/reedwhiting/Downloads/"
    "Basecamp-export-TumbleReed AI-08- 1-2025/"
    "claim-club-supplement-32146386/"
    "all-files-images-pdfs-spreadsheets-etc"
)


def find_code_reports(directory: str) -> list:
    d = Path(directory)
    seen = set()
    unique = []
    for pattern in ["*codereport*", "*CODEREPORT*"]:
        for r in sorted(d.glob(pattern), key=lambda p: p.name.lower()):
            if r.name.lower() not in seen:
                seen.add(r.name.lower())
                unique.append(r)
    return unique


def extract_text(pdf_path: Path) -> str:
    try:
        with pdfplumber.open(pdf_path) as pdf:
            if not pdf.pages:
                return ""
            return pdf.pages[0].extract_text() or ""
    except Exception as e:
        return f"ERROR: {e}"


def find_pattern(text: str, pattern: str, group: int = 1, flags: int = re.IGNORECASE) -> Optional[str]:
    m = re.search(pattern, text, flags)
    return m.group(group).strip() if m else None


def parse_yes_no(text: str, field_pattern: str) -> Optional[bool]:
    """Find YES/NO value for a field. Tries the field name followed by YES or NO."""
    # Pattern: field name then YES/NO on same line or separated by whitespace
    m = re.search(rf"{field_pattern}\s+(YES|NO)\b", text, re.IGNORECASE)
    if m:
        return m.group(1).upper() == "YES"
    return None


def detect_format(text: str) -> str:
    """Detect old vs new OneClick Code format."""
    upper = text.upper()
    if "BUILDING PERMIT ISSUED BY" in upper:
        return "old"
    if "CODE REP ORT" in upper:  # old format with word wrap
        return "old"
    return "new"


def parse_address_new(text: str) -> Optional[str]:
    """Parse address from new format.

    The address is interleaved with report metadata in the text extraction.
    Strategy: find lines that look like address parts (street number, city/state/zip)
    and stitch them together.
    """
    lines = text.split("\n")
    addr_parts = []
    skip_patterns = re.compile(
        r"^(BUILDING CODE REPORT|RESIDENTIAL|STEEP SLOPE|PROPERTY ADDRESS|"
        r"REPORT\s*#|DATE CREATED|CLAIM\s*#|PROJECT DATE|DATA VERIFIED|"
        r"ELEVATION|AUTHORITY|SALES|CODE|INSTALL|ENFORCED|WWW\.|"
        r"WHO WE ARE|OUR VISION|OUR MISSION|CHIEF|ESTIMATED|HOME SIZE|"
        r"DATE BUILT|FLOORS|2\d{3}\s+I[RE]CC|ICE|DRIP|VALLEY|UNDERLAY|CHIMNEY|"
        r"CEILING|CLIMATE|WOOD|PROPERTY\s+IS|DRONE|FAA|RESTRICTED|"
        r"UNLESS|DETAILS|PROPERTY$)",
        re.IGNORECASE,
    )

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if skip_patterns.match(line):
            continue
        # Skip dates
        if re.match(r"^\d{2}/\d{2}/\d{4}", line):
            continue
        # Skip pure numbers, percentages, emails, websites
        if re.match(r"^[\d.,%$\s]+$", line):
            continue
        if "@" in line or re.match(r"^WWW\.", line, re.IGNORECASE):
            continue
        if re.match(r"^\d{3}[.\-]\d{3}[.\-]\d{4}", line):
            continue
        if re.match(r"^[\w.-]+\.(GOV|NET|COM)", line, re.IGNORECASE):
            continue
        # Skip N/A
        if line.strip() == "N/A":
            continue

        # Street address: starts with a number
        if re.match(r"^\d+\s+\w", line) and not re.match(r"^\d{4}\s*$", line):
            addr_parts.append(line)
            # If this line also has a ZIP, we're done
            if re.search(r"\d{5}", line):
                break
            continue

        # City/State/ZIP continuation
        if addr_parts and re.search(r"[A-Z]{2}\s+\d{5}", line):
            addr_parts.append(line)
            break

        # City name continuation (e.g., "Valley AZ 86314" or "Show Low, AZ 85901")
        if addr_parts and re.match(r"^[A-Z]", line) and len(line) < 40:
            addr_parts.append(line)
            if re.search(r"\d{5}", line):
                break
            continue

    if addr_parts:
        addr = " ".join(addr_parts)
        # Clean up any trailing non-address text
        addr = re.sub(r"\s+(ELEVATION|SALES|CODE|AUTHORITY).*$", "", addr, flags=re.IGNORECASE)
        return addr
    return None


def parse_address_old(text: str) -> Optional[str]:
    """Parse address from old format."""
    lines = text.split("\n")
    # Strategy: find lines after "PROPERTY ADDRESS" that look like street addresses
    found_prop = False
    addr_parts = []
    for line in lines:
        line = line.strip()
        if "PROPERTY ADDRESS" in line.upper():
            found_prop = True
            # Address might be on the same line
            rest = re.sub(r"PROPERTY\s+ADDRESS\s*", "", line, flags=re.IGNORECASE).strip()
            rest = re.sub(r"SALES\s+TAX\s*$", "", rest, flags=re.IGNORECASE).strip()
            if rest and re.search(r"\d+\s+\w", rest):
                addr_parts.append(rest)
                if re.search(r"\d{5}", rest):
                    break
            continue
        if found_prop and not addr_parts:
            # First non-empty line after PROPERTY ADDRESS
            if re.match(r"\d+\s+\w", line):
                addr_parts.append(line)
                if re.search(r"\d{5}", line):
                    break
                continue
        if addr_parts:
            # Continuation line with state/zip
            if re.search(r"[A-Z]{2}[\s,]+\d{5}", line):
                # Extract just the address portion
                m = re.match(r"(.+?\d{5})", line)
                if m:
                    addr_parts.append(m.group(1).strip())
                break
            elif re.match(r"^[A-Z]", line) and len(line) < 50 and not re.match(r"^(Code|Install|DRIP|VALLEY)", line, re.IGNORECASE):
                addr_parts.append(line)
                continue
            else:
                break

    if addr_parts:
        addr = " ".join(addr_parts)
        # Clean percentage/tax from end
        addr = re.sub(r"\s+\d+\.\d+%.*$", "", addr)
        return addr

    # Fallback: look for line with street number + state + zip
    for line in lines:
        line = line.strip()
        if re.search(r"\d+\s+\w.*[A-Z]{2}[\s,]+\d{5}", line):
            m = re.match(r"(.+?\d{5})", line)
            return m.group(1) if m else line
    return None


def parse_jurisdiction_new(text: str) -> Optional[str]:
    """New format: jurisdiction name appears after AUTHORITY HAVING JURISDICTION block.

    Layout is typically:
        AUTHORITY HAVING JURISDICTION [SALES TAX]
        928.532.4000                  [6.35%]
        SHOWLOWAZ.GOV                [or percentage]
        CITY OF SHOW LOW              <-- this is what we want
        bcollins@showlowaz.gov
    """
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if "AUTHORITY HAVING JURISDICTION" in line.upper():
            # Scan next ~6 lines for the jurisdiction name
            for j in range(i + 1, min(i + 7, len(lines))):
                candidate = lines[j].strip()
                if not candidate:
                    continue
                # Skip phone numbers (start with digits and have dots/dashes)
                if re.match(r"^\d{3}[.\-]", candidate):
                    continue
                # Skip percentages
                if re.match(r"^[\d.]+%", candidate):
                    continue
                # Skip websites (.GOV, .NET, .COM, WWW.)
                if re.match(r"^(WWW\.|HTTP)", candidate, re.IGNORECASE):
                    continue
                if re.match(r"^[\w.-]+\.(GOV|NET|COM|ORG)\b", candidate, re.IGNORECASE):
                    continue
                # Skip emails
                if "@" in candidate:
                    continue
                # Skip labels
                if re.match(r"^(SALES|TAX|CODE|INSTALL|ENFORCED)", candidate, re.IGNORECASE):
                    continue
                # Skip pure numbers
                if re.match(r"^[\d.,\s%$]+$", candidate):
                    continue
                # This should be the jurisdiction name — must have letters
                if len(candidate) > 3 and re.search(r"[A-Za-z]{3,}", candidate):
                    # Clean up — remove trailing numbers/codes
                    candidate = re.sub(r"\s+\d{3}[.\-]\d{3}[.\-]\d{4}.*$", "", candidate)
                    return candidate
    return None


def parse_jurisdiction_old(text: str) -> Optional[str]:
    """Old format: jurisdiction name appears right after 'BUILDING PERMIT ISSUED BY'."""
    m = re.search(r"BUILDING\s+PERMIT\s+ISSUED\s+BY\s*\n(.+?)(?:\n|$)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None


def parse_report(pdf_path: Path) -> dict:
    text = extract_text(pdf_path)
    errors = []

    if text.startswith("ERROR:"):
        return {"filename": pdf_path.name, "parse_errors": [text]}

    fmt = detect_format(text)
    result = {"filename": pdf_path.name, "format": fmt}

    # Report number
    result["report_number"] = find_pattern(text, r"REPORT\s*#\s*:?\s*(\d+)")

    # Address
    if fmt == "old":
        result["address"] = parse_address_old(text)
        result["jurisdiction_name"] = parse_jurisdiction_old(text)
    else:
        result["address"] = parse_address_new(text)
        result["jurisdiction_name"] = parse_jurisdiction_new(text)

    # State code from address
    addr = result.get("address") or ""
    m = re.search(r"\b([A-Z]{2})\s+\d{5}", addr)
    result["state_code"] = m.group(1) if m else None

    # If no state from address, try from text
    if not result["state_code"]:
        m = re.search(r"\b([A-Z]{2})\s+\d{5}", text)
        result["state_code"] = m.group(1) if m else None

    # IRC edition
    result["irc_edition"] = find_pattern(text, r"(\d{4})\s*IRC")

    # IECC edition
    result["iecc_edition"] = find_pattern(text, r"(\d{4})\s*IECC")

    # Code enforced
    m = re.search(r"CODE\s*\n?\s*ENFORCED\s*\n?\s*(YES|NO)", text, re.IGNORECASE)
    if not m:
        m = re.search(r"Code\s+Enforced\??\s*\n?\s*(YES|NO)?", text, re.IGNORECASE)
    result["code_enforced"] = m.group(1).upper() == "YES" if m and m.group(1) else None

    # Roofing items
    result["ice_water_shield"] = parse_yes_no(text, r"ICE\s*[&]\s*WATER\s+SHIELD\s+ON\s+EAVES")
    result["drip_edge"] = parse_yes_no(text, r"DRIP\s+EDGE")
    result["valley_liner"] = parse_yes_no(text, r"VALLEY\s+LINER")
    result["underlayment"] = parse_yes_no(text, r"UNDERLAYMENT")
    result["chimney_cricket"] = parse_yes_no(text, r"CHIMNEY\s+CRICKET")

    # Climate zone
    m = re.search(r"(?:CLIMATE\s+)?ZONE\s+(\d)\s*/?\s*(DRY|MOIST|MARINE)?", text, re.IGNORECASE)
    if not m:
        # Old format: "4\nDRY" or "4 DRY" after CLIMATE ZONE
        m = re.search(r"CLIMATE\s+ZONE\s+(?:HAIL\s+EXPOSURE\s*\n)?(\d)\s*\n?\s*(DRY|MOIST|MARINE)?", text, re.IGNORECASE)
    if m:
        result["climate_zone"] = int(m.group(1))
        result["moisture_regime"] = m.group(2).capitalize() if m.group(2) else None
    else:
        result["climate_zone"] = None
        result["moisture_regime"] = None

    # Elevation — look for a number before FT that's reasonable (100-15000)
    m = re.search(r"ELEVATION\s*\n?\s*([\d,]+)\s*\n?\s*FT", text, re.IGNORECASE)
    if not m:
        # Old format: standalone number + FT
        m = re.search(r"([\d,]+)\s*\n?\s*FT\s*\n?\s*(DRY|MOIST|MARINE)", text, re.IGNORECASE)
    if m:
        val = int(m.group(1).replace(",", ""))
        result["elevation_ft"] = val if 50 < val < 20000 else None
    else:
        result["elevation_ft"] = None

    # R-values
    m = re.search(r"WOOD\s+FRAME\s+WALL\s*\n?\s*(R-[\w\d\s+\-/orORCI.]+)", text, re.IGNORECASE)
    if not m:
        m = re.search(r"WOOD\s+FRAME\s+WALL(R-[\w\d\s+\-/orORCI.]+)", text, re.IGNORECASE)
    result["wall_r_value"] = m.group(1).strip() if m else None

    m = re.search(r"CEILING\s+(R-\d+)", text, re.IGNORECASE)
    result["ceiling_r_value"] = m.group(1).strip() if m else None

    # Sales tax
    result["sales_tax"] = find_pattern(text, r"(?:SALES\s+TAX\s*\n?\s*)?([\d.]+%)")

    # Phone — 3-digit area code
    result["phone"] = find_pattern(text, r"(\d{3}[.\-]\d{3}[.\-]\d{4})")

    # Website
    m = re.search(r"(WWW\.[\w.\-]+\.\w+|[\w.\-]+\.GOV)", text, re.IGNORECASE)
    result["website"] = m.group(1) if m else None

    # Email
    result["email"] = find_pattern(text, r"([\w.\-]+@[\w.\-]+\.\w+)")

    # Building official
    m = re.search(r"(?:CHIEF\s+)?BUILDING\s+OFFICIAL\s*\n?\s*([A-Z][a-zA-Z]+\s+[A-Z][a-zA-Z]+)", text)
    result["building_official"] = m.group(1) if m else None

    # Property details
    m = re.search(r"(?:ESTIMATED\s+VALUE|VALUE)\s*\$?\s*([\d,]+)", text, re.IGNORECASE)
    result["estimated_value"] = m.group(1) if m else None

    m = re.search(r"HOME\s+SIZE\s*\n?\s*([\d,]+)\s*SF", text, re.IGNORECASE)
    result["home_size_sf"] = m.group(1) if m else None

    m = re.search(r"DATE\s+BUILT\s*\n?\s*(\d{4})", text, re.IGNORECASE)
    result["date_built"] = m.group(1) if m else None

    m = re.search(r"FLOORS\s*\n?\s*(\d+)", text, re.IGNORECASE)
    result["floors"] = m.group(1) if m else None

    result["parse_errors"] = errors if errors else None
    return result


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--output", default="data/parsed_reports.json")
    parser.add_argument("--reports-dir", default=REPORTS_DIR)
    args = parser.parse_args()

    reports = find_code_reports(args.reports_dir)
    print(f"Found {len(reports)} code report PDFs")

    if args.limit:
        reports = reports[:args.limit]
        print(f"Processing first {args.limit}")

    results = []
    errors_count = 0
    for i, pdf_path in enumerate(reports):
        if (i + 1) % 50 == 0:
            print(f"  Processing {i + 1}/{len(reports)}...")
        r = parse_report(pdf_path)
        results.append(r)
        if r.get("parse_errors"):
            errors_count += 1

    # Summary
    print(f"\nParsed {len(results)} reports")
    print(f"  With errors: {errors_count}")
    print(f"  Format breakdown: new={sum(1 for r in results if r.get('format')=='new')}, old={sum(1 for r in results if r.get('format')=='old')}")

    has_address = sum(1 for r in results if r.get("address"))
    has_jurisdiction = sum(1 for r in results if r.get("jurisdiction_name"))
    has_irc = sum(1 for r in results if r.get("irc_edition"))
    has_ice = sum(1 for r in results if r.get("ice_water_shield") is not None)
    has_state = sum(1 for r in results if r.get("state_code"))
    has_climate = sum(1 for r in results if r.get("climate_zone"))
    print(f"  Has address: {has_address}")
    print(f"  Has state: {has_state}")
    print(f"  Has jurisdiction: {has_jurisdiction}")
    print(f"  Has IRC edition: {has_irc}")
    print(f"  Has ice/water shield: {has_ice}")
    print(f"  Has climate zone: {has_climate}")

    # Unique jurisdictions
    jurisdictions = set()
    for r in results:
        if r.get("jurisdiction_name"):
            jurisdictions.add(r["jurisdiction_name"])
    print(f"  Unique jurisdictions: {len(jurisdictions)}")
    for j in sorted(jurisdictions):
        count = sum(1 for r in results if r.get("jurisdiction_name") == j)
        state = next((r.get("state_code", "?") for r in results if r.get("jurisdiction_name") == j), "?")
        irc = next((r.get("irc_edition", "?") for r in results if r.get("jurisdiction_name") == j), "?")
        print(f"    {j} ({state}, IRC {irc}): {count} reports")

    # Unique states
    states = set(r.get("state_code") for r in results if r.get("state_code"))
    print(f"  Unique states: {len(states)}: {sorted(states)}")

    # Save
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved to {output_path}")


if __name__ == "__main__":
    main()
