#!/usr/bin/env python3
"""
Repair match files that have empty fighter names.
Re-fetches just the match page to get names, rewrites the CSV.

Usage: python3 repair_names.py
"""

import csv, glob, re, os, time
from bs4 import BeautifulSoup
from tqdm import tqdm
from clients.score_card_client import HemaScoreCardClient

DELAY = 0.05
client = HemaScoreCardClient()

MATCH_FIELDS = [
    "fighter1_name", "fighter2_name", "fighter1_school", "fighter2_school",
    "exchange_number", "time", "color", "action", "fighter1_score",
    "fighter2_score", "raw_title", "Match_Level",
]


def get_names(event_id, tournament_id, match_id):
    html = client.fetch_match_page(str(event_id), tournament_id, match_id)
    if not html:
        return None, None, None, None
    soup = BeautifulSoup(html, "html.parser")
    f1_name = f2_name = f1_school = f2_school = ""
    for i, box in enumerate(soup.find_all("div", class_="fighter-score-box")):
        b_tag = box.find("b")
        if not b_tag:
            continue
        name_span = b_tag.find_next("span")
        if not name_span:
            continue
        name = name_span.get_text(strip=True)
        school_div = name_span.find_next("div")
        school = ""
        if school_div:
            ss = school_div.find("span")
            if ss:
                school = ss.get_text(strip=True)
        if i == 0:
            f1_name, f1_school = name, school
        else:
            f2_name, f2_school = name, school
    return f1_name, f2_name, f1_school, f2_school


def repair_event(data_dir):
    eid_match = re.search(r"data-(\d+)", data_dir)
    if not eid_match:
        return
    eid = eid_match.group(1)
    match_dir = os.path.join(data_dir, "inputs", "matches")
    if not os.path.isdir(match_dir):
        return

    # Find all match files for this event
    mfiles = glob.glob(os.path.join(match_dir, f"{eid}-*-MatchData.csv"))
    if not mfiles:
        return

    # Check if first file needs repair
    with open(mfiles[0], encoding="utf-8") as f:
        row = next(csv.DictReader(f), None)
    if row and row.get("fighter1_name", "").strip():
        print(f"  e={eid}: names OK, skipping")
        return

    print(f"  e={eid}: repairing {len(mfiles)} files...")
    repaired = 0

    for mfile in tqdm(mfiles, desc=f"  e={eid}", leave=False):
        fname = os.path.basename(mfile)
        parts = fname.replace("-MatchData.csv", "").split("-")
        if len(parts) < 3:
            continue
        _, tid, mid = parts[0], parts[1], parts[2]

        # Read existing data
        with open(mfile, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            continue

        # Fetch names
        f1, f2, s1, s2 = get_names(eid, tid, mid)
        if not f1 and not f2:
            continue

        # Update rows
        for row in rows:
            row["fighter1_name"] = f1
            row["fighter2_name"] = f2
            row["fighter1_school"] = s1
            row["fighter2_school"] = s2

        # Rewrite
        with open(mfile, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, MATCH_FIELDS)
            w.writeheader()
            w.writerows(rows)

        repaired += 1
        time.sleep(DELAY)

    print(f"  e={eid}: repaired {repaired} files")


def main():
    for data_dir in sorted(glob.glob("data/data-*/") + glob.glob("data-*/")):
        repair_event(data_dir)


if __name__ == "__main__":
    main()
