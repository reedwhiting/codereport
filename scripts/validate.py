"""
Validate our API against the 634 parsed OneClick Code reports.

Usage:
    python -m scripts.validate [--limit N] [--api-url http://localhost:8100]
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Optional

import httpx

DATA_DIR = Path(__file__).parent.parent / "data"


def normalize_jurisdiction(name: str) -> str:
    """Normalize jurisdiction name for comparison."""
    if not name:
        return ""
    name = name.upper().strip()
    # Remove prefixes like "CITY OF", "TOWN OF" for comparison
    for prefix in ["CITY OF ", "TOWN OF ", "VILLAGE OF ", "COUNTY OF "]:
        if name.startswith(prefix):
            name = name[len(prefix):]
    return name


def compare_bool(ours: Optional[bool], theirs: Optional[bool]) -> Optional[bool]:
    """Compare two booleans. Returns True if match, False if mismatch, None if can't compare."""
    if ours is None or theirs is None:
        return None
    return ours == theirs


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--api-url", default="http://localhost:8100")
    parser.add_argument("--delay", type=float, default=0.2, help="Delay between requests (seconds)")
    args = parser.parse_args()

    # Load parsed reports
    with open(DATA_DIR / "parsed_reports.json") as f:
        reports = json.load(f)

    # Filter to reports with valid addresses
    valid_reports = [r for r in reports if r.get("address") and r.get("jurisdiction_name")]
    # Skip known bad jurisdiction names
    valid_reports = [
        r for r in valid_reports
        if r["jurisdiction_name"] not in ("CHIEF BUILDING OFFICIAL", "UNAVAILABLE")
        and not r["jurisdiction_name"].startswith("of the property")
    ]

    print(f"Total reports: {len(reports)}")
    print(f"Valid for testing: {len(valid_reports)}")

    if args.limit:
        valid_reports = valid_reports[:args.limit]
        print(f"Testing first {args.limit}")

    # Track results
    results = {
        "tested": 0,
        "geocode_failed": 0,
        "jurisdiction_match": 0,
        "jurisdiction_mismatch": 0,
        "jurisdiction_state_fallback": 0,
        "irc_match": 0,
        "irc_mismatch": 0,
        "iecc_match": 0,
        "iecc_mismatch": 0,
        "ice_match": 0,
        "ice_mismatch": 0,
        "drip_match": 0,
        "drip_mismatch": 0,
        "valley_match": 0,
        "valley_mismatch": 0,
        "underlay_match": 0,
        "underlay_mismatch": 0,
        "cricket_match": 0,
        "cricket_mismatch": 0,
        "climate_match": 0,
        "climate_mismatch": 0,
    }
    mismatches = []

    client = httpx.Client(timeout=15.0)

    for i, report in enumerate(valid_reports):
        if (i + 1) % 25 == 0:
            print(f"  Testing {i + 1}/{len(valid_reports)}...")

        address = report["address"]
        results["tested"] += 1

        try:
            resp = client.post(
                f"{args.api_url}/api/v1/lookup",
                json={"address": address},
            )
            if resp.status_code != 200:
                results["geocode_failed"] += 1
                continue
            data = resp.json()
        except Exception as e:
            results["geocode_failed"] += 1
            continue

        j = data["jurisdiction"]
        ri = data["roofing_items"]
        en = data["energy"]
        meta = data["metadata"]

        mismatch_fields = []

        # Jurisdiction match
        our_jur = normalize_jurisdiction(j["name"])
        their_jur = normalize_jurisdiction(report.get("jurisdiction_name", ""))
        if "(State Baseline)" in j["name"]:
            results["jurisdiction_state_fallback"] += 1
        elif our_jur and their_jur and our_jur == their_jur:
            results["jurisdiction_match"] += 1
        elif our_jur and their_jur:
            # Try partial match (e.g., "PRESCOTT VALLEY" vs "PRESCOTT VALLEY")
            if their_jur in our_jur or our_jur in their_jur:
                results["jurisdiction_match"] += 1
            else:
                results["jurisdiction_mismatch"] += 1
                mismatch_fields.append(f"jur: ours={j['name']}, theirs={report['jurisdiction_name']}")

        # IRC edition
        if j.get("irc_edition") and report.get("irc_edition"):
            if j["irc_edition"] == report["irc_edition"]:
                results["irc_match"] += 1
            else:
                results["irc_mismatch"] += 1
                mismatch_fields.append(f"irc: ours={j['irc_edition']}, theirs={report['irc_edition']}")

        # IECC edition
        if j.get("iecc_edition") and report.get("iecc_edition"):
            if j["iecc_edition"] == report["iecc_edition"]:
                results["iecc_match"] += 1
            else:
                results["iecc_mismatch"] += 1
                mismatch_fields.append(f"iecc: ours={j['iecc_edition']}, theirs={report['iecc_edition']}")

        # Roofing items
        for slug, report_key in [
            ("ice_water_shield", "ice_water_shield"),
            ("drip_edge", "drip_edge"),
            ("valley_liner", "valley_liner"),
            ("underlayment", "underlayment"),
            ("chimney_cricket", "chimney_cricket"),
        ]:
            ours = ri[slug]["required"]
            theirs = report.get(report_key)
            short = slug.replace("_", "")[:7]
            match_key = f"{slug.split('_')[0]}_match" if slug != "chimney_cricket" else "cricket_match"
            mismatch_key = f"{slug.split('_')[0]}_mismatch" if slug != "chimney_cricket" else "cricket_mismatch"

            if slug == "ice_water_shield":
                match_key, mismatch_key = "ice_match", "ice_mismatch"
            elif slug == "drip_edge":
                match_key, mismatch_key = "drip_match", "drip_mismatch"
            elif slug == "valley_liner":
                match_key, mismatch_key = "valley_match", "valley_mismatch"
            elif slug == "underlayment":
                match_key, mismatch_key = "underlay_match", "underlay_mismatch"

            result = compare_bool(ours, theirs)
            if result is True:
                results[match_key] += 1
            elif result is False:
                results[mismatch_key] += 1
                mismatch_fields.append(f"{slug}: ours={ours}, theirs={theirs}")

        # Climate zone
        if en.get("climate_zone") is not None and report.get("climate_zone") is not None:
            if en["climate_zone"] == report["climate_zone"]:
                results["climate_match"] += 1
            else:
                results["climate_mismatch"] += 1
                mismatch_fields.append(f"climate: ours={en['climate_zone']}, theirs={report['climate_zone']}")

        if mismatch_fields:
            mismatches.append({
                "address": address,
                "filename": report["filename"],
                "fields": mismatch_fields,
            })

        time.sleep(args.delay)

    client.close()

    # Print results
    print(f"\n{'='*60}")
    print(f"VALIDATION RESULTS")
    print(f"{'='*60}")
    print(f"Tested: {results['tested']}")
    print(f"Geocode failures: {results['geocode_failed']}")
    print()

    def pct(match, mismatch):
        total = match + mismatch
        return f"{match}/{total} ({100*match/total:.1f}%)" if total > 0 else "N/A"

    print(f"Jurisdiction: {pct(results['jurisdiction_match'], results['jurisdiction_mismatch'])} "
          f"(+ {results['jurisdiction_state_fallback']} state fallbacks)")
    print(f"IRC Edition:  {pct(results['irc_match'], results['irc_mismatch'])}")
    print(f"IECC Edition: {pct(results['iecc_match'], results['iecc_mismatch'])}")
    print(f"Ice & Water:  {pct(results['ice_match'], results['ice_mismatch'])}")
    print(f"Drip Edge:    {pct(results['drip_match'], results['drip_mismatch'])}")
    print(f"Valley Liner: {pct(results['valley_match'], results['valley_mismatch'])}")
    print(f"Underlayment: {pct(results['underlay_match'], results['underlay_mismatch'])}")
    print(f"Chimney Crkt: {pct(results['cricket_match'], results['cricket_mismatch'])}")
    print(f"Climate Zone: {pct(results['climate_match'], results['climate_mismatch'])}")

    if mismatches:
        print(f"\n{'='*60}")
        print(f"MISMATCHES ({len(mismatches)} reports)")
        print(f"{'='*60}")
        for m in mismatches[:20]:
            print(f"\n  {m['filename']}: {m['address']}")
            for f in m["fields"]:
                print(f"    {f}")

    # Save full results
    output = {
        "summary": results,
        "mismatches": mismatches,
    }
    with open(DATA_DIR / "validation_results.json", "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nFull results saved to data/validation_results.json")


if __name__ == "__main__":
    main()
