import csv
import os
from collections import defaultdict
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass, field

GOLD_BONUS = 10
SILVER_BONUS = 5
BRONZE_BONUS = 2

@dataclass
class FighterStats:
    """Holds statistics for a single fighter"""
    name: str
    school: str = ""
    wins: int = 0
    losses: int = 0
    doubles: int = 0
    hand_snipes: int = 0
    points_scored: int = 0
    points_against: int = 0
    matches_played: Set[str] = field(default_factory=set)
    elimination_level: int = 0  # 0 = pools, higher = further in bracket
    tournament_placement: int = 0

class FighterStatsParser:
    """Parses fighter statistics from match data"""

    def __init__(self):
        self.fighter_stats = {}  # {tournament_id: {fighter_name: FighterStats}}
        self.tournament_sizes = {}  # {tournament_id: number_of_participants}

    def process_all_tournaments(self, event_number: str, tournament_data: List[Tuple[str, str]]):
        """Main entry point to process all tournament data"""
        print("\n" + "="*50)
        print("Processing Fighter Statistics")
        print("="*50)

        # Process each tournament
        for tournament_id, event_name in tournament_data:
            print(f"\nProcessing {event_name}...")
            self.process_tournament(event_number, tournament_id)

        # Calculate placements and iron points
        self.calculate_placements()

        # Generate output files
        self.generate_hand_snipes_report(tournament_data)
        self.generate_doubles_report(tournament_data)
        self.generate_iron_report(tournament_data)

        print("\n" + "="*50)
        print("Fighter Statistics Processing Complete!")
        print("="*50)

    def process_tournament(self, event_number: str, tournament_id: str):
        """Process all matches in a tournament"""
        if tournament_id not in self.fighter_stats:
            self.fighter_stats[tournament_id] = {}

        # Get list of match files
        matches_file = f'data/inputs/{event_number}-{tournament_id}-Matches.csv'
        if not os.path.exists(matches_file):
            print(f"  ⚠️ Matches file not found: {matches_file}")
            return

        # Read match list
        with open(matches_file, 'r', encoding='utf-8') as f:
            matches = list(csv.DictReader(f))

        # Process each match
        for match in matches:
            match_id = match['Match_ID']
            match_level = int(match.get('Match_Level', 0))

            match_data_file = (f'data/inputs/matches/{event_number}-'
                             f'{tournament_id}-{match_id}-MatchData.csv')

            if os.path.exists(match_data_file):
                self.process_match_file(match_data_file, tournament_id, match_id, match_level)

        # Count unique fighters in tournament
        self.tournament_sizes[tournament_id] = len(self.fighter_stats[tournament_id])
        print(f"  ✓ Processed {len(matches)} matches, {self.tournament_sizes[tournament_id]} fighters")

    def process_match_file(self, filepath: str, tournament_id: str, match_id: str, match_level: int):
        """Process a single match file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                exchanges = list(csv.DictReader(f))

            if not exchanges:
                return

            # Get fighter names from first exchange
            first_exchange = exchanges[0]
            fighter1_name = first_exchange.get('fighter1_name', '').strip()
            fighter2_name = first_exchange.get('fighter2_name', '').strip()
            fighter1_school = first_exchange.get('fighter1_school', '').strip()
            fighter2_school = first_exchange.get('fighter2_school', '').strip()

            if not fighter1_name or not fighter2_name:
                return

            # Initialize fighter stats if needed
            if fighter1_name not in self.fighter_stats[tournament_id]:
                self.fighter_stats[tournament_id][fighter1_name] = FighterStats(
                    name=fighter1_name,
                    school=fighter1_school
                )
            if fighter2_name not in self.fighter_stats[tournament_id]:
                self.fighter_stats[tournament_id][fighter2_name] = FighterStats(
                    name=fighter2_name,
                    school=fighter2_school
                )

            f1_stats = self.fighter_stats[tournament_id][fighter1_name]
            f2_stats = self.fighter_stats[tournament_id][fighter2_name]

            # Track that they played this match
            f1_stats.matches_played.add(match_id)
            f2_stats.matches_played.add(match_id)

            # Update elimination level
            f1_stats.elimination_level = max(f1_stats.elimination_level, match_level)
            f2_stats.elimination_level = max(f2_stats.elimination_level, match_level)

            # Process exchanges
            f1_total_points = 0
            f2_total_points = 0
            doubles_count = 0
            f1_hand_snipes = 0
            f2_hand_snipes = 0

            for exchange in exchanges:
                f1_score = exchange.get('fighter1_score', '').strip()
                f2_score = exchange.get('fighter2_score', '').strip()
                action = exchange.get('action', '').lower()
                color = exchange.get('color', '').upper()

                # Convert scores to integers
                try:
                    f1_points = int(f1_score) if f1_score and f1_score != '-' else 0
                    f2_points = int(f2_score) if f2_score and f2_score != '-' else 0
                except ValueError:
                    f1_points = 0
                    f2_points = 0

                f1_total_points += f1_points
                f2_total_points += f2_points

                # Check for doubles
                if f1_points > 0 and f2_points > 0:
                    doubles_count += 1

                # Check for hand snipes
                if 'hand' in action or 'arm' in action:
                    if color == 'RED' and f1_points > 0:
                        f1_hand_snipes += 1
                    elif color == 'BLUE' and f2_points > 0:
                        f2_hand_snipes += 1

            # Update stats
            f1_stats.points_scored += f1_total_points
            f1_stats.points_against += f2_total_points
            f2_stats.points_scored += f2_total_points
            f2_stats.points_against += f1_total_points

            # Determine winner (assuming first to 5 or highest score wins)
            if f1_total_points > f2_total_points:
                f1_stats.wins += 1
                f2_stats.losses += 1
            elif f2_total_points > f1_total_points:
                f2_stats.wins += 1
                f1_stats.losses += 1

            # Update doubles and hand snipes
            f1_stats.doubles += doubles_count
            f2_stats.doubles += doubles_count
            f1_stats.hand_snipes += f1_hand_snipes
            f2_stats.hand_snipes += f2_hand_snipes

        except Exception as e:
            print(f"  ⚠️ Error processing match file {filepath}: {e}")

    def calculate_placements(self):
        """Calculate tournament placements based on elimination level and tiebreakers"""
        for tournament_id, fighters in self.fighter_stats.items():
            # Group fighters by elimination level
            levels = defaultdict(list)
            for fighter_name, stats in fighters.items():
                levels[stats.elimination_level].append(stats)

            # Sort each level by tiebreakers
            placement = 1
            for level in sorted(levels.keys(), reverse=True):
                # Sort within level: fewer doubles, more wins, more points scored
                level_fighters = sorted(
                    levels[level],
                    key=lambda f: (-f.doubles, f.wins, f.points_scored),
                    reverse=True
                )

                for fighter in level_fighters:
                    fighter.tournament_placement = placement
                    placement += 1

    def calculate_iron_points(self, placement: int, total_fighters: int) -> int:
        """Calculate iron points for a given placement"""
        if placement == 1:  # Gold
            return total_fighters - 1 + GOLD_BONUS
        elif placement == 2:  # Silver
            return total_fighters - 2 + SILVER_BONUS
        elif placement == 3:  # Bronze
            return total_fighters - 3 + BRONZE_BONUS
        else:
            return max(0, total_fighters - placement)

    def generate_hand_snipes_report(self, tournament_data: List[Tuple[str, str]]):
        """Generate hand snipes CSV report"""
        os.makedirs('data/outputs/hands', exist_ok=True)

        # Collect all fighter names
        all_fighters = set()
        for tournament_id in self.fighter_stats:
            all_fighters.update(self.fighter_stats[tournament_id].keys())

        # Build report data
        report_data = []
        for fighter_name in sorted(all_fighters):
            row = {'Name': fighter_name}
            total = 0

            for tournament_id, event_name in tournament_data:
                if tournament_id in self.fighter_stats:
                    if fighter_name in self.fighter_stats[tournament_id]:
                        snipes = self.fighter_stats[tournament_id][fighter_name].hand_snipes
                        row[event_name[:30]] = snipes  # Truncate long event names
                        total += snipes
                    else:
                        row[event_name[:30]] = 0

            row['Total'] = total
            report_data.append(row)

        # Write CSV
        if report_data:
            fieldnames = ['Name'] + [event_name[:30] for _, event_name in tournament_data] + ['Total']
            with open('data/outputs/hands/hand_snipes_summary.csv', 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(report_data)
            print("  ✓ Hand snipes report saved to data/outputs/hands/hand_snipes_summary.csv")

    def generate_doubles_report(self, tournament_data: List[Tuple[str, str]]):
        """Generate doubles CSV report"""
        os.makedirs('data/outputs/doubles', exist_ok=True)

        # Collect all fighter names
        all_fighters = set()
        for tournament_id in self.fighter_stats:
            all_fighters.update(self.fighter_stats[tournament_id].keys())

        # Build report data
        report_data = []
        for fighter_name in sorted(all_fighters):
            row = {'Name': fighter_name}
            total = 0

            for tournament_id, event_name in tournament_data:
                if tournament_id in self.fighter_stats:
                    if fighter_name in self.fighter_stats[tournament_id]:
                        doubles = self.fighter_stats[tournament_id][fighter_name].doubles
                        row[event_name[:30]] = doubles
                        total += doubles
                    else:
                        row[event_name[:30]] = 0

            row['Total'] = total
            report_data.append(row)

        # Write CSV
        if report_data:
            fieldnames = ['Name'] + [event_name[:30] for _, event_name in tournament_data] + ['Total']
            with open('data/outputs/doubles/doubles_summary.csv', 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(report_data)
            print("  ✓ Doubles report saved to data/outputs/doubles/doubles_summary.csv")

    def generate_iron_report(self, tournament_data: List[Tuple[str, str]]):
        """Generate iron points CSV report"""
        os.makedirs('data/outputs/iron', exist_ok=True)

        # Collect all fighter names
        all_fighters = set()
        for tournament_id in self.fighter_stats:
            all_fighters.update(self.fighter_stats[tournament_id].keys())

        # Build report data
        report_data = []
        for fighter_name in sorted(all_fighters):
            row = {'Name': fighter_name}
            total = 0

            for tournament_id, event_name in tournament_data:
                if tournament_id in self.fighter_stats:
                    if fighter_name in self.fighter_stats[tournament_id]:
                        stats = self.fighter_stats[tournament_id][fighter_name]
                        total_fighters = self.tournament_sizes.get(tournament_id, 0)
                        iron_points = self.calculate_iron_points(
                            stats.tournament_placement,
                            total_fighters
                        )
                        row[event_name[:30]] = iron_points
                        total += iron_points
                    else:
                        row[event_name[:30]] = 0

            row['Total'] = total
            report_data.append(row)

        # Sort by total iron points (highest first)
        report_data.sort(key=lambda x: x['Total'], reverse=True)

        # Write CSV
        if report_data:
            fieldnames = ['Name'] + [event_name[:30] for _, event_name in tournament_data] + ['Total']
            with open('data/outputs/iron/iron_points_summary.csv', 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(report_data)
            print("  ✓ Iron points report saved to data/outputs/iron/iron_points_summary.csv")