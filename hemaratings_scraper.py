#!/usr/bin/env python3
"""
HEMA Ratings Fighter Profile Scraper — Top 100
Extracts tournament histories from hemaratings.com fighter profiles.

Usage: python3 hemaratings_scraper.py
Output: data/outputs/fighter_histories.csv
"""

import csv
import os
import re
import time
import requests
from bs4 import BeautifulSoup

DELAY = 1.0

# Top 100 Mixed & Men's Steel Longsword (April 2026)
FIGHTERS = {
    711: "Stephen Cheney",
    1060: "Miro Lahtela",
    3263: "Antoni Olbrychski",
    10631: "Benjamin Aycrigg",
    1764: "Kristian Guivarra",
    2090: "Zdeněk Brýdl",
    1847: "Sergey Vasiliev",
    8030: "Ville Välimäki",
    4823: "Mikołaj Kołodziej",
    1831: "Zachary Showalter",
    5511: "Jeremy Pace",
    11165: "Bohdan Donchenko",
    6294: "Emil Kivelä",
    1379: "Yannick De smet",
    1543: "Maarten van der Auwera",
    8358: "Felipe Mangusto",
    1781: "Daniel Pope",
    14313: "Gavin Page",
    244: "Håvard Lund Eidheim",
    11462: "Mathias Schneider",
    1770: "Jim Campbell",
    171: "Mark Wilkie",
    1688: "Joris Jacobs",
    9052: "Chandler Brown",
    10945: "Branden Zipplinger",
    1329: "Anton Kohutovič",
    3330: "Gabriel Riou",
    1768: "Daniel Green",
    1849: "Petr Vasiliev",
    5569: "Derek Ray",
    9854: "Samuel Ryals",
    10323: "Fabio Lottero",
    1844: "Dmitriy Usoltsev",
    1048: "Federico Dall'Olio",
    11598: "David Ito",
    11443: "Justin Reimer",
    7298: "Václav Sokol",
    1564: "Mikko Lehto",
    156: "Daniel Lopez Varela",
    12051: "Henry Reynolds",
    14752: "Rocco Ares Jones",
    27: "Arto Fama",
    1477: "Adrián Majzel",
    13540: "Christopher Soohoo",
    9486: "Philipp Lechner",
    8930: "Miroslav Medvid",
    5501: "Derek Nash",
    5302: "Jakub Dobi",
    10364: "Joakim Börtin",
    394: "Marshall Strong",
    16413: "Hugo Chiaradia",
    15152: "Christoph Lee",
    12102: "Kieran Garrity",
    5849: "Christos Metaxotos",
    11158: "Ondřej Malina",
    6325: "Jonathan Paulino",
    8781: "QiDong Ding",
    172: "Max van den Ekart",
    1778: "Alex Roberson",
    9995: "Max Zimet",
    1573: "Henric Jansen",
    6081: "Christopher Preyer",
    5318: "Alexander Olsson",
    13406: "Eetu Sipilä",
    2097: "Filip Višňovský",
    3276: "Jonas Bürgi",
    7052: "Denis Dallari",
    4898: "Szymon Ożóg",
    2001: "Joseph Colistro",
    9290: "Michael Stack",
    6763: "Mart van den Burg",
    12982: "Sander Dijk",
    1773: "Mark Holgate",
    6721: "Bradley Smith",
    13263: "Lennon Zamora Torealba",
    4833: "Ziemowit Podwysocki",
    9250: "Alex Williamson",
    9450: "Cosmas Cieplak-Mayr von Baldegg",
    8110: "Matthew Biondo",
    9642: "Yannic Müller",
    2805: "Matthieu Mosset-Coelho Teixeira",
    11613: "Nick Reynolds",
    14908: "Nicolás Maruri",
    10559: "Bence Gelencsér",
    5323: "Joakim Hammarslätt",
    8267: "Eric Crain",
    2123: "András Csaba Horváth",
    9767: "Maciej Bulicz",
    9569: "Jieyu Wu",
    407: "Nathan Grepares",
    11708: "Arnaud Marchand",
    17372: "SuYang He",
    11276: "Xuanran Qi",
    2009: "Mitchell Allen",
    5: "Kristian Ruokonen",
    70: "Michel Rensen",
    10255: "Jeffrey Will",
    9: "Jesper Christiansen",
    6806: "Tanner Martin",
    4634: "Alexander Brindley",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

STAGE_RANK = {
    "gold medal match": 10, "final": 10, "finals (gold match)": 10,
    "gold match": 10,
    "bronze medal match": 8, "bronze match": 8,
    "semifinals": 7, "semi": 7,
    "quarterfinals": 6, "quarters": 6,
    "top 8": 5.5, "winners bracket - top 4": 7,
    "winners bracket - top 8": 5.5,
    "eighth-finals": 5, "table of 16": 5, "top 16": 5,
    "table of 32": 4, "top 32": 4, "top 20": 4,
    "elimination round 2": 3, "elimination round 1": 2,
}


def fetch(fighter_id):
    url = f"https://hemaratings.com/fighters/details/{fighter_id}/"
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def parse_profile(html, fighter_id, fighter_name):
    soup = BeautifulSoup(html, "html.parser")
    rows = []

    for div_accordion in soup.find_all("div", class_="panel-group",
                                        id=re.compile(r"accordion_results_")):
        div_heading = div_accordion.find("span", class_="event-title")
        division = ""
        if div_heading:
            division = re.sub(r"\s*-\s*\d+ fights?$", "",
                              div_heading.get_text(strip=True))

        if "Non-rated" in (div_heading.get_text(strip=True) if div_heading else ""):
            rows.extend(parse_non_rated(div_accordion, fighter_id, fighter_name))
            continue

        for evt_accordion in div_accordion.find_all(
                "div", class_="panel-group",
                id=re.compile(r"accordion_tournament_")):

            acc_id = evt_accordion.get("id", "")
            m = re.search(r"accordion_tournament_\d+_(\d+)", acc_id)
            hr_event_id = m.group(1) if m else ""

            evt_title_span = evt_accordion.find("span", class_="event-title")
            event_date = ""
            event_name = ""
            if evt_title_span:
                title_text = evt_title_span.get_text(strip=True)
                dm = re.match(r"([A-Z][a-z]+ \d{4})\s*-\s*(.+)", title_text)
                if dm:
                    event_date = dm.group(1)
                    event_name = dm.group(2)
                else:
                    event_name = title_text

            evt_link = evt_accordion.find("a", href=re.compile(r"/events/details/"))
            if evt_link and not event_name:
                event_name = evt_link.get_text(strip=True)
            if evt_link and not hr_event_id:
                lm = re.search(r"/events/details/(\d+)/", evt_link["href"])
                if lm:
                    hr_event_id = lm.group(1)

            table = evt_accordion.find("table")
            fights = []
            if table:
                for tr in table.find_all("tr"):
                    tds = tr.find_all("td")
                    if len(tds) >= 4:
                        stage = tds[1].get_text(strip=True)
                        outcome = tds[3].get_text(strip=True)
                        fights.append({"stage": stage, "outcome": outcome})

            if fights:
                rows.append(summarize(fighter_id, fighter_name, division,
                                      event_date, event_name, hr_event_id,
                                      fights))

    return rows


def parse_non_rated(accordion, fighter_id, fighter_name):
    rows = []
    table = accordion.find("table")
    if not table:
        return rows

    events = {}
    for tr in table.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) < 5:
            continue
        division = tds[0].get_text(strip=True)
        event_text = tds[1].get_text(strip=True)
        stage = tds[2].get_text(strip=True)
        outcome = tds[4].get_text(strip=True)

        em = re.match(r"(.+?)\s*\((\w+ \d{4})\)", event_text)
        ev_name = em.group(1) if em else event_text
        ev_date = em.group(2) if em else ""

        link = tds[1].find("a")
        ev_id = ""
        if link:
            lm = re.search(r"/events/details/(\d+)/", link.get("href", ""))
            if lm:
                ev_id = lm.group(1)

        key = (ev_name, ev_date, division)
        if key not in events:
            events[key] = {"event_id": ev_id, "fights": []}
        events[key]["fights"].append({"stage": stage, "outcome": outcome})

    for (ev_name, ev_date, division), data in events.items():
        rows.append(summarize(fighter_id, fighter_name, division,
                              ev_date, ev_name, data["event_id"],
                              data["fights"]))
    return rows


def summarize(fighter_id, fighter_name, division, date, event_name,
              event_id, fights):
    wins = sum(1 for f in fights if f["outcome"] == "WIN")
    losses = sum(1 for f in fights if f["outcome"] == "LOSS")
    draws = sum(1 for f in fights if f["outcome"] in ("DRAW", "DOUBLE LOSS"))
    total = len(fights)

    best_stage = ""
    best_rank = -1
    for f in fights:
        s = f["stage"].lower().strip()
        for key, rank in STAGE_RANK.items():
            if key in s and rank > best_rank:
                best_rank = rank
                best_stage = f["stage"]

    placement = ""
    if best_rank >= 0:
        won_best = any(f["outcome"] == "WIN" and f["stage"] == best_stage
                       for f in fights)
        if best_rank >= 10:
            placement = "1st" if won_best else "2nd"
        elif best_rank >= 8:
            placement = "3rd" if won_best else "4th"
        elif best_rank >= 7:
            placement = "top 4"
        elif best_rank >= 5:
            placement = "top 8"
        elif best_rank >= 4:
            placement = "top 16"

    return {
        "fighter_id": fighter_id,
        "fighter_name": fighter_name,
        "division": division or "",
        "event_date": date or "",
        "event_name": event_name or "",
        "hr_event_id": event_id or "",
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "total_fights": total,
        "best_stage": best_stage,
        "placement": placement,
    }


def main():
    os.makedirs("data/outputs", exist_ok=True)

    # Load existing data to skip already-scraped fighters
    outfile = "data/outputs/fighter_histories.csv"
    existing = {}
    if os.path.exists(outfile):
        with open(outfile, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                existing.setdefault(int(row["fighter_id"]), []).append(row)

    all_rows = []
    to_scrape = []
    for fid, fname in FIGHTERS.items():
        if fid in existing:
            all_rows.extend(existing[fid])
            print(f"Cached {fname} ({len(existing[fid])} events)")
        else:
            to_scrape.append((fid, fname))

    print(f"\n{len(existing)} cached, {len(to_scrape)} to scrape\n")

    for i, (fighter_id, fighter_name) in enumerate(to_scrape):
        print(f"[{i+1}/{len(to_scrape)}] Scraping {fighter_name} (ID {fighter_id})...")
        try:
            html = fetch(fighter_id)
            rows = parse_profile(html, fighter_id, fighter_name)
            all_rows.extend(rows)
            print(f"  ✓ {len(rows)} events found")
        except Exception as e:
            print(f"  ✗ Error: {e}")
        time.sleep(DELAY)

    fields = [
        "fighter_id", "fighter_name", "division", "event_date",
        "event_name", "hr_event_id", "wins", "losses", "draws",
        "total_fights", "best_stage", "placement",
    ]
    with open(outfile, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"\n✓ Wrote {len(all_rows)} event records to {outfile}")

    longsword = [r for r in all_rows if "longsword" in r["division"].lower()]
    fighters_with_data = set(r["fighter_name"] for r in all_rows)
    print(f"  {len(fighters_with_data)} fighters")
    print(f"  {len(longsword)} longsword entries")


if __name__ == "__main__":
    main()
