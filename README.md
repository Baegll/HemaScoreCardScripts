# HEMA Scorecard Scripts

A collection of Python scrapers and analysis tools for [HEMA Scorecard](https://hemascorecard.com) and [HEMA Ratings](https://hemaratings.com) tournament data. Built to answer the question: **do scoring rulesets affect who wins in HEMA longsword?**

I used these scripts to scrape 837 events, 314,000+ exchanges, and 34,000+ matches from HEMA Scorecard, then cross-referenced fighter performance across different scoring systems. The results are written up in a [blog post](https://baegll.github.io/blog/hema-rulesets).

## What's in here

### Scrapers

**`score_card_extractor.py`** — The original single-event scraper. Give it a HEMA Scorecard event number and it pulls tournament lists, match IDs, and per-exchange data into CSVs. Also runs fighter stat analysis (iron points, doubles, hand snipes).

```bash
python3 score_card_extractor.py 711   # Donnybrook 2025
```

**`batch_scrape.py`** — Batch scraper that pulls every complete event on HEMA Scorecard. Handles different color schemes across events (RED/BLUE, BLACK/GOLD), robust bracket parsing, resume support, and tqdm progress bars. Imports its queue from `all_events_queue.py`.

```bash
python3 batch_scrape.py              # scrape all queued events
python3 batch_scrape.py 553 848      # scrape specific events
```

**`hemaratings_scraper.py`** — Scrapes fighter profiles from hemaratings.com. Extracts tournament history (events, dates, divisions, placements) for the top 100 longsword fighters. Caches already-scraped fighters so you can re-run without re-fetching.

```bash
python3 hemaratings_scraper.py
```

**`repair_names.py`** — Utility to backfill fighter names in match files that were scraped before the name extraction was fixed. Re-fetches just the match page to get names and rewrites the CSV.

```bash
python3 repair_names.py
```

### Analysis

**`tag_rulesets.py`** — Reads exchange data from all scraped events and infers the scoring ruleset for each tournament. Detects flat vs weighted scoring, full vs deductive afterblow, doubles penalty style, and doubles rate. Outputs `data/outputs/rulesets.csv`.

```bash
python3 tag_rulesets.py
```

### Supporting modules

| File | Purpose |
|------|---------|
| `clients/score_card_client.py` | HTTP client for hemascorecard.com |
| `parsers/score_card_parser.py` | HTML parser for scorecard pages |
| `parsers/fighter_stats_parser.py` | Per-fighter stat aggregation (iron points, doubles, hand snipes) |
| `handlers/csv_handler.py` | CSV read/write utilities |
| `handlers/data_manager_handler.py` | Data directory management |
| `handlers/progress_tracker_handler.py` | tqdm progress wrapper |
| `all_events_queue.py` | Auto-generated dict of all 837 complete events on Scorecard |

## Setup

```bash
pip3 install -r requirements.txt
```

Requires Python 3.8+.

## Data output structure

Scraped data lands in `data/data-{event_id}/`:

```
data/data-553/                          # SoCal Swordfight 2025
  inputs/
    Events_List.csv                     # tournament IDs + names
    553-2587-Matches.csv                # match IDs + bracket levels
    matches/
      553-2587-279230-MatchData.csv     # per-exchange data
  outputs/
    ...
```

Each match CSV contains per-exchange rows:

```
fighter1_name, fighter2_name, fighter1_school, fighter2_school,
exchange_number, time, color, action, fighter1_score, fighter2_score,
raw_title, Match_Level
```

The `action` field encodes the exchange type and point values: `clean [3|0], Head`, `afterblow [3|2], Torso`, `double [0|0]`, `noExchange [0|0]`, `winner [0|0]`.

After running `tag_rulesets.py`, `data/outputs/rulesets.csv` contains per-tournament ruleset tags:

```
event_id, tournament_id, tournament_name, scoring, point_map,
afterblow_mode, afterblow_deduction, doubles_penalty, doubles_rate,
total_exchanges, family
```

## Key findings

From the analysis of 314,000 exchanges across 621 longsword tournaments:

- **Rulesets don't pick winners.** 1,499 fighters who competed across multiple ruleset families showed no significant win rate difference (mean delta -1.2%, 95% CI overlaps zero, all effect sizes d < 0.07).
- **Afterblow rules don't reduce doubles, they replace them.** Full afterblow events have 5% doubles + 21% afterblows = 26% mutual exchanges. No-afterblow events have 13% doubles + 0% afterblows = 13% mutual exchanges.
- **Flat scoring produces 4-5x more close matches.** Under deductive afterblow, 82% of matches are blowouts. Under flat scoring, only 35%.

## How I used this

1. Ran `batch_scrape.py` overnight to pull all 837 events from HEMA Scorecard
2. Ran `repair_names.py` to fix fighter names in events that use non-standard color labels
3. Ran `tag_rulesets.py` to classify each tournament's ruleset family
4. Ran `hemaratings_scraper.py` to get the top 100 fighters' tournament histories for cross-referencing
5. Wrote analysis scripts (in the blog post research folder) to compare fighter performance and exchange patterns across ruleset families
6. Generated charts with matplotlib for the blog post

## Acknowledgments

- [HEMA Scorecard](https://hemascorecard.com) by Sean Franklin for making tournament data accessible
- [HEMA Ratings](https://hemaratings.com) for fighter rankings and tournament histories
