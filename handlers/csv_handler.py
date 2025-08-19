import csv
from typing import List, Dict

class CSVHandler:
    """Handles CSV file operations"""

    MATCH_DATA_FIELDS = [
        'fighter1_name', 'fighter2_name',
        'fighter1_school', 'fighter2_school',
        'exchange_number', 'time', 'color', 'action',
        'fighter1_score', 'fighter2_score', 'raw_title',
        'Match_Level'
    ]

    @staticmethod
    def write_data(filename: str, fieldnames: List[str], data: List[Dict]) -> bool:
        """Write data to CSV file"""
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
            return True
        except Exception as e:
            print(f"Error writing to {filename}: {e}")
            return False