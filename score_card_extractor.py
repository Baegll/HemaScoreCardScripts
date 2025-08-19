#!/usr/bin/env python3
"""
HemaScoreCard Tournament Extractor
Extracts tournament IDs from HemaScoreCard event pages and saves them to CSV.
Then fetches individual tournament pool matches data and saves match IDs.

Usage: python3 score_card_extractor.py [event_number]
"""

import csv
import os
import sys
import time

from typing import List, Tuple
from parsers.fighter_stats_parser import FighterStatsParser
from clients.score_card_client import HemaScoreCardClient
from handlers.csv_handler import CSVHandler
from handlers.progress_tracker_handler import ProgressTracker
from handlers.data_manager_handler import DataManager
from parsers.score_card_parser import HemaScoreCardParser

HOW_NICE_TO_BE_TO_THE_SERVER = 0.05  # seconds

class HemaScoreCardExtractor:
    """Main class coordinating the extraction process"""

    def __init__(self):
        self.client = HemaScoreCardClient()
        self.parser = HemaScoreCardParser()
        self.csv_handler = CSVHandler()
        self.data_manager = DataManager()

    def extract_tournaments(self, event_number: str) -> List[Tuple[str, str]]:
        """Extract tournament data from event page"""
        html_content = self.client.fetch_event_page(event_number)
        if not html_content:
            raise Exception("Failed to fetch event page")

        tournament_data = self.parser.extract_tournament_data(html_content)
        if not tournament_data:
            raise Exception("No tournament data found")

        # Save tournaments to CSV
        tournaments_csv = 'data/inputs/Events_List.csv'
        csv_data = [{'Tournament_ID': t_id, 'Event_Name': name}
                   for t_id, name in tournament_data]
        self.csv_handler.write_data(
            tournaments_csv,
            ['Tournament_ID', 'Event_Name'],
            csv_data
        )

        return tournament_data

    def extract_tournament_matches(self, event_number: str, tournament_data: List[Tuple[str, str]]):
        """Extract matches for each tournament"""
        progress = ProgressTracker(len(tournament_data), "Fetching tournaments")

        for tournament_id, event_name in tournament_data:
            # Fetch pool matches
            pool_html = self.client.fetch_tournament_page(event_number, tournament_id)
            finals_html = self.client.fetch_finals_bracket(event_number, tournament_id)

            matches = []

            # Process pool matches
            if pool_html:
                pool_match_ids = self.parser.extract_match_ids(pool_html)
                matches.extend([{'Match_ID': match_id, 'Match_Level': 0}
                            for match_id in pool_match_ids])

            # Process finals bracket matches
            if finals_html:
                bracket_matches = self.parser.extract_finals_bracket_data(finals_html)
                matches.extend(bracket_matches)

            if matches:
                filename = f'data/inputs/{event_number}-{tournament_id}-Matches.csv'
                success = self.csv_handler.write_data(
                    filename,
                    ['Match_ID', 'Match_Level'],
                    matches
                )

                progress.update(
                    success=success,
                    postfix={"matches": len(matches),
                            "status": "✓" if success else "✗"}
                )
            else:
                progress.update(
                    success=False,
                    postfix={"matches": 0, "status": "⚠️ no matches"}
                )

            time.sleep(HOW_NICE_TO_BE_TO_THE_SERVER)

        progress.close()

    def extract_match_data(self, event_number: str, tournament_data: List[Tuple[str, str]]):
        """Extract data from individual matches"""
        for tournament_id, event_name in tournament_data:
            matches_file = f'data/inputs/{event_number}-{tournament_id}-Matches.csv'

            if not os.path.exists(matches_file):
                print(f"⚠️  Matches file not found: {matches_file}")
                continue

            try:
                with open(matches_file, 'r', encoding='utf-8') as csvfile:
                    matches = list(csv.DictReader(csvfile))

                if not matches:
                    print(f"⚠️  No matches found in {matches_file}")
                    continue

                progress = ProgressTracker(
                    len(matches),
                    f"Processing matches for {event_name[:30]}..."
                )

                for match in matches:
                    match_id = match['Match_ID']
                    match_level = match.get('Match_Level', 0)

                    html_content = self.client.fetch_match_page(
                        event_number, tournament_id, match_id
                    )

                    if html_content:
                        match_data = self.parser.extract_match_data(html_content, match_level)

                        filename = (f'data/inputs/matches/{event_number}-'
                                f'{tournament_id}-{match_id}-MatchData.csv')

                        success = self.csv_handler.write_data(
                            filename,
                            self.csv_handler.MATCH_DATA_FIELDS,  # Updated field name
                            match_data
                        )

                        progress.update(
                            success=success,
                            postfix={
                                "exchanges": len(match_data),
                                "status": "✓" if success else "✗"
                            }
                        )
                    else:
                        progress.update(
                            success=False,
                            postfix={"status": "✗ fetch failed"}
                        )

                    time.sleep(HOW_NICE_TO_BE_TO_THE_SERVER)

                progress.close()

            except Exception as e:
                print(f"✗ Error processing matches for tournament {tournament_id}: {e}")
                continue

def main():
    """Main execution function"""
    extractor = HemaScoreCardExtractor()

    # Create necessary directories
    DataManager.create_data_directories()

    # Get event number
    event_number = (sys.argv[1].strip() if len(sys.argv) > 1
                   else DataManager.get_event_number())

    if not event_number.isdigit():
        print(f"Error: Event number '{event_number}' must be numeric")
        sys.exit(1)

    try:
        # Extract tournament data
        tournament_data = extractor.extract_tournaments(event_number)
        print(f"Event {event_number} tournament data saved to data/inputs/Events_List.csv")

        # Extract matches for each tournament
        extractor.extract_tournament_matches(event_number, tournament_data)

        # Process all matches and extract data
        extractor.extract_match_data(event_number, tournament_data)

        # Process fighter statistics
        print("\n" + "="*50)
        print("Starting Fighter Statistics Analysis...")
        print("="*50)

        stats_processor = FighterStatsParser()
        stats_processor.process_all_tournaments(event_number, tournament_data)

        print("\n" + "="*50)
        print("All processing complete!")
        print("="*50)
        print("\nOutput files generated:")
        print("  • data/outputs/hands/hand_snipes_summary.csv")
        print("  • data/outputs/doubles/doubles_summary.csv")
        print("  • data/outputs/iron/iron_points_summary.csv")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
