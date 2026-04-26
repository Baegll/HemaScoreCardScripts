#!/usr/bin/env python3
"""
Batch HEMA Scorecard scraper for the rulesets blog post.
Robust bracket parsing, tqdm progress, resume support.

Usage: python3 batch_scrape.py [event_id ...]
       python3 batch_scrape.py              # scrapes ALL complete events
"""

import csv
import os
import re
import sys
import time
from bs4 import BeautifulSoup
from tqdm import tqdm
from clients.score_card_client import HemaScoreCardClient

DELAY = 0.05
DATA_ROOT = "data"

# Import the full queue of all 837 complete events
from all_events_queue import QUEUE

client = HemaScoreCardClient()


def get_tournaments(event_id):
    html = client.fetch_event_page(str(event_id))
    if not html:
        return []
    pattern = r"goToTournamentAlt(\d+)\.submit\(\).*?>\s*([^<]+?)\s*</a>"
    matches = re.findall(pattern, html, re.DOTALL)
    seen = set()
    result = []
    for tid, name in matches:
        if tid not in seen:
            result.append((tid, re.sub(r'\s+', ' ', name.strip())))
            seen.add(tid)
    return result


def get_matches(event_id, tournament_id):
    matches = []
    pool_html = client.fetch_tournament_page(str(event_id), tournament_id)
    if pool_html:
        pool_ids = re.findall(r"goToMatch(\d+)\.submit\(\)", pool_html)
        for mid in dict.fromkeys(pool_ids):
            matches.append((mid, 0))
    time.sleep(DELAY)
    finals_html = client.fetch_finals_bracket(str(event_id), tournament_id)
    if finals_html:
        soup = BeautifulSoup(finals_html, "html.parser")
        for i, tier in enumerate(soup.find_all("div", class_="tier")):
            h3 = tier.find("h3")
            heading = h3.get_text(strip=True) if h3 else ""
            level = i + 1
            if "semi" in heading.lower(): level = 100
            elif "quarter" in heading.lower(): level = 99
            elif "3rd" in heading.lower() or "bronze" in heading.lower(): level = 101
            elif "1st" in heading.lower() or "gold" in heading.lower() or "final" in heading.lower(): level = 102
            for btn in tier.find_all("button", {"name": "goToMatch"}):
                mid = btn.get("value", "")
                if mid:
                    matches.append((mid, level))
    return matches


def get_match_data(event_id, tournament_id, match_id, match_level):
    html = client.fetch_match_page(str(event_id), tournament_id, match_id)
    if not html:
        return []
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
    rows = []
    for i, div in enumerate(soup.find_all("div", {"title": re.compile(r"\d+:\d+")}), 1):
        title = div.get("title", "").strip()
        parts = title.split(" ", 2)
        t = parts[0] if len(parts) > 0 else ""
        color = parts[1] if len(parts) > 1 else ""
        action = parts[2] if len(parts) > 2 else ""
        f1_score = f2_score = ""
        for cell in div.find_all(class_=re.compile(r"f1-BG")):
            txt = cell.get_text(strip=True)
            if txt:
                f1_score = txt
                break
        for cell in div.find_all(class_=re.compile(r"f2-BG")):
            txt = cell.get_text(strip=True)
            if txt:
                f2_score = txt
                break
        rows.append({
            "fighter1_name": f1_name, "fighter2_name": f2_name,
            "fighter1_school": f1_school, "fighter2_school": f2_school,
            "exchange_number": i, "time": t, "color": color,
            "action": action, "fighter1_score": f1_score,
            "fighter2_score": f2_score, "raw_title": title,
            "Match_Level": match_level,
        })
    return rows


MATCH_FIELDS = [
    "fighter1_name", "fighter2_name", "fighter1_school", "fighter2_school",
    "exchange_number", "time", "color", "action", "fighter1_score",
    "fighter2_score", "raw_title", "Match_Level",
]


def scrape_event(event_id):
    edir = os.path.join(DATA_ROOT, f"data-{event_id}")
    idir = os.path.join(edir, "inputs")
    mdir = os.path.join(idir, "matches")
    os.makedirs(mdir, exist_ok=True)

    events_csv = os.path.join(idir, "Events_List.csv")
    tournaments = None

    if os.path.exists(events_csv):
        with open(events_csv) as f:
            existing = list(csv.DictReader(f))
        if existing:
            tournaments = [(r["Tournament_ID"], r["Event_Name"]) for r in existing]

    if not tournaments:
        tournaments = get_tournaments(event_id)
        if not tournaments:
            print(f"  ✗ No tournaments found")
            return False
        with open(events_csv, "w", newline="") as f:
            w = csv.DictWriter(f, ["Tournament_ID", "Event_Name"])
            w.writeheader()
            for tid, name in tournaments:
                w.writerow({"Tournament_ID": tid, "Event_Name": name})

    # First pass: collect all matches per tournament
    all_tm = []
    for tid, tname in tqdm(tournaments, desc="  Listing", leave=False):
        mlist_path = os.path.join(idir, f"{event_id}-{tid}-Matches.csv")
        if os.path.exists(mlist_path):
            with open(mlist_path) as f:
                matches = [(r["Match_ID"], int(r["Match_Level"])) for r in csv.DictReader(f)]
        else:
            matches = get_matches(event_id, tid)
            time.sleep(DELAY)
            with open(mlist_path, "w", newline="") as f:
                w = csv.DictWriter(f, ["Match_ID", "Match_Level"])
                w.writeheader()
                for mid, level in matches:
                    w.writerow({"Match_ID": mid, "Match_Level": level})
        all_tm.append((tid, tname, matches))

    total = sum(len(m) for _, _, m in all_tm)
    scraped = skipped = 0

    with tqdm(total=total, desc=f"  Matches", unit="m") as pbar:
        for tid, tname, matches in all_tm:
            for mid, level in matches:
                mdata_path = os.path.join(mdir, f"{event_id}-{tid}-{mid}-MatchData.csv")
                if os.path.exists(mdata_path):
                    skipped += 1
                    pbar.update(1)
                    continue
                exchanges = get_match_data(event_id, tid, mid, level)
                if exchanges:
                    with open(mdata_path, "w", newline="", encoding="utf-8") as f:
                        w = csv.DictWriter(f, MATCH_FIELDS)
                        w.writeheader()
                        w.writerows(exchanges)
                scraped += 1
                pbar.update(1)
                time.sleep(DELAY)

    print(f"  ✓ {len(tournaments)} tournaments, {total} matches ({scraped} new, {skipped} cached)")
    return True


def main():
    if len(sys.argv) > 1:
        event_ids = [int(x) for x in sys.argv[1:]]
    else:
        event_ids = list(QUEUE.keys())

    for eid in event_ids:
        name = QUEUE.get(eid, f"Event {eid}")
        print(f"\n[e={eid}] {name}")
        try:
            scrape_event(eid)
        except Exception as e:
            print(f"  ✗ Error: {e}")


if __name__ == "__main__":
    main()
