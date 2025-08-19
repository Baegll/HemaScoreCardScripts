import requests
from typing import Optional

class HemaScoreCardClient:
    """Handles HTTP requests to HemaScoreCard"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.base_url = "https://www.hemascorecard.com"

    def fetch(self, url: str, timeout: int = 30) -> Optional[str]:
        """Generic method to fetch URL content"""
        try:
            response = requests.get(url, headers=self.headers, timeout=timeout)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None

    def fetch_event_page(self, event_number: str) -> Optional[str]:
        """Fetch event summary page"""
        url = f"{self.base_url}/infoSummary.php?e={event_number}&t=0&m=0#"
        return self.fetch(url)

    def fetch_tournament_page(self, event_number: str, tournament_id: str) -> Optional[str]:
        """Fetch tournament pool matches page"""
        url = f"{self.base_url}/poolMatches.php?e={event_number}&t={tournament_id}&m=0#"
        return self.fetch(url)

    def fetch_match_page(self, event_number: str, tournament_id: str, match_id: str) -> Optional[str]:
        """Fetch individual match page"""
        url = f"{self.base_url}/scoreMatch.php?e={event_number}&t={tournament_id}&m={match_id}#"
        return self.fetch(url)

    def fetch_finals_bracket(self, event_number: str, tournament_id: str) -> Optional[str]:
        """Fetch finals bracket page"""
        url = f"{self.base_url}/finalsBracket.php?e={event_number}&t={tournament_id}&m=0#"
        return self.fetch(url)