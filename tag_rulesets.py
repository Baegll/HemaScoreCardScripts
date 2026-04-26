#!/usr/bin/env python3
"""
Ruleset tagger — infers scoring rules from HEMA Scorecard exchange data.

Usage: python3 tag_rulesets.py
Output: data/outputs/rulesets.csv

Reads all data-*/inputs/matches/ directories.
"""

import csv
import glob
import os
import re
from collections import Counter


def parse_action(action):
    """Extract (type, initial_pts, response_pts, target) from action string."""
    m = re.match(r"(clean|afterblow|double|noExchange|winner)\s*\[(\-?\d+)\|(\-?\d+)\](?:,\s*(.+))?", action)
    if not m:
        return None
    return m.group(1), int(m.group(2)), int(m.group(3)), (m.group(4) or "").strip()


def tag_tournament(match_files):
    """Analyze exchange data to infer ruleset for a tournament."""
    clean = Counter()   # (pts, target) → count
    ab = Counter()      # (initial, response) → count
    double = Counter()  # (p1, p2) → count
    total_exchanges = 0
    total_doubles = 0

    for f in match_files:
        try:
            with open(f, encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    action = row.get("action", "")
                    parsed = parse_action(action)
                    if not parsed:
                        continue
                    atype, p1, p2, target = parsed
                    total_exchanges += 1
                    if atype == "clean":
                        clean[(p1, target.lower())] += 1
                    elif atype == "afterblow":
                        ab[(p1, p2)] += 1
                    elif atype == "double":
                        double[(p1, p2)] += 1
                        total_doubles += 1
        except Exception:
            continue

    if total_exchanges == 0:
        return None

    # --- Scoring type ---
    # Get distinct clean point values (ignoring 0)
    clean_values = set(pts for (pts, _), c in clean.items() if pts > 0)

    if clean_values == {1}:
        scoring = "flat"
    elif len(clean_values) >= 2:
        scoring = "weighted"
    else:
        scoring = "unknown"

    # --- Point map ---
    # Group by target to find per-target point values
    target_pts = {}
    for (pts, target), count in clean.most_common():
        if pts > 0 and target and target not in target_pts:
            target_pts[target] = pts

    # --- Afterblow mode ---
    if not ab:
        afterblow_mode = "none"
        afterblow_deduction = 0
    else:
        # Check if response always equals initial (full) or is reduced (deductive)
        full_count = sum(c for (p1, p2), c in ab.items() if p1 == p2)
        deductive_count = sum(c for (p1, p2), c in ab.items() if p1 != p2)
        total_ab = sum(ab.values())

        if total_ab == 0:
            afterblow_mode = "none"
            afterblow_deduction = 0
        elif full_count > deductive_count:
            afterblow_mode = "full"
            afterblow_deduction = 0
        else:
            afterblow_mode = "deductive"
            # Calculate typical deduction
            deductions = [p1 - p2 for (p1, p2), c in ab.items()
                          if p1 > p2 for _ in range(c)]
            afterblow_deduction = round(sum(deductions) / len(deductions), 1) if deductions else 0

    # --- Doubles penalty ---
    if not double:
        doubles_penalty = "unknown"
    elif all(p1 == 0 and p2 == 0 for (p1, p2) in double):
        doubles_penalty = "zero"  # both get 0
    elif any(p1 < 0 or p2 < 0 for (p1, p2) in double):
        doubles_penalty = "negative"  # point deduction
    else:
        doubles_penalty = "other"

    doubles_rate = round(total_doubles / total_exchanges * 100, 1) if total_exchanges else 0

    # --- Build ruleset family label ---
    family = scoring
    if afterblow_mode != "none":
        family += f"+{afterblow_mode}_afterblow"
    if doubles_penalty == "negative":
        family += "+doubles_penalty"

    return {
        "scoring": scoring,
        "point_map": str(target_pts),
        "afterblow_mode": afterblow_mode,
        "afterblow_deduction": afterblow_deduction,
        "doubles_penalty": doubles_penalty,
        "doubles_rate": doubles_rate,
        "total_exchanges": total_exchanges,
        "family": family,
    }


def main():
    os.makedirs("data/outputs", exist_ok=True)
    results = []

    # Find all event data directories
    data_dirs = sorted(glob.glob("data-*/") + glob.glob("data/data-*/"))

    for ddir in data_dirs:
        event_id = re.search(r"data-(\d+)", ddir).group(1)
        events_csv = os.path.join(ddir, "inputs", "Events_List.csv")
        if not os.path.exists(events_csv):
            continue

        with open(events_csv) as f:
            tournaments = list(csv.DictReader(f))

        print(f"Event {event_id}: {len(tournaments)} tournaments")

        for t in tournaments:
            tid = t["Tournament_ID"]
            tname = t["Event_Name"]
            mfiles = glob.glob(os.path.join(ddir, "inputs", "matches",
                                            f"{event_id}-{tid}-*-MatchData.csv"))
            if not mfiles:
                continue

            tag = tag_tournament(mfiles)
            if not tag:
                continue

            row = {
                "event_id": event_id,
                "tournament_id": tid,
                "tournament_name": tname,
                **tag,
            }
            results.append(row)
            print(f"  {tname}: {tag['family']} ({tag['total_exchanges']} exchanges, "
                  f"{tag['doubles_rate']}% doubles)")

    outfile = "data/outputs/rulesets.csv"
    fields = [
        "event_id", "tournament_id", "tournament_name", "scoring",
        "point_map", "afterblow_mode", "afterblow_deduction",
        "doubles_penalty", "doubles_rate", "total_exchanges", "family",
    ]
    with open(outfile, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(results)

    print(f"\n✓ Tagged {len(results)} tournaments → {outfile}")

    # Summary
    families = Counter(r["family"] for r in results)
    print("\nRuleset families found:")
    for fam, count in families.most_common():
        print(f"  {fam}: {count} tournaments")


if __name__ == "__main__":
    main()
