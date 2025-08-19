import os
import sys

class DataManager:
    """Manages data directory creation and file operations"""

    @staticmethod
    def create_data_directories():
        """Create necessary data directories"""
        directories = [
        'data',
        'data/inputs',
        'data/inputs/matches',
        'data/outputs',
        'data/outputs/hands',
        'data/outputs/doubles',
        'data/outputs/iron'
    ]
        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory)
                print(f"Created directory: {directory}")

    @staticmethod
    def get_event_number() -> str:
        """Get event number from user input"""
        while True:
            try:
                event_num = input("Enter the event number (e.g., 711 for Donnybrook 2025): ").strip()
                if event_num.isdigit():
                    return event_num
                print("Please enter a valid number.")
            except KeyboardInterrupt:
                print("\nExiting...")
                sys.exit(0)