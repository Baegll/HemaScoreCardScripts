import re
from typing import Dict, List, Tuple
from bs4 import BeautifulSoup


class HemaScoreCardParser:
    """Parses HTML content from HemaScoreCard pages"""

    @staticmethod
    def extract_tournament_data(html_content: str) -> List[Tuple[str, str]]:
        """Extract tournament IDs and names from event page"""
        pattern = r"<a[^>]*onclick=['\"]javascript:document\.goToTournamentAlt(\d+)\.submit\(\);['\"][^>]*>\s*([^<]+?)\s*</a>"
        matches = re.findall(pattern, html_content, re.IGNORECASE | re.DOTALL)

        tournament_data = []
        seen = set()

        for tournament_id, event_name in matches:
            clean_event_name = re.sub(r'\s+', ' ', event_name.strip())
            if tournament_id not in seen:
                tournament_data.append((tournament_id, clean_event_name))
                seen.add(tournament_id)

        return tournament_data

    @staticmethod
    def extract_match_ids(html_content: str) -> List[str]:
        """Extract match IDs from tournament pool matches page"""
        pattern = r"javascript:document\.goToMatch(\d+)\.submit\(\);"
        matches = re.findall(pattern, html_content, re.IGNORECASE)
        return list(dict.fromkeys(matches))  # Remove duplicates while preserving order

    @staticmethod
    def extract_fighter_names(soup: BeautifulSoup) -> Tuple[str, str, str, str]:
        """Extract fighter names and schools from the match page"""
        fighter1_name = ''
        fighter2_name = ''
        fighter1_school = ''
        fighter2_school = ''

        try:
            # Look for the score box divs that contain fighter names
            score_boxes = soup.find_all('div', class_='fighter-score-box')

            for box in score_boxes:
                # Find the color indicator (RED/BLUE)
                color_text = box.find('b', string=re.compile(r'RED|BLUE'))
                if not color_text:
                    continue

                # Get the fighter name which is the next sibling span
                name_span = color_text.find_next('span')
                if not name_span:
                    continue

                name = name_span.get_text().strip()

                # Get the school name which is in a span within the next div
                school_div = name_span.find_next('div')
                school = ''
                if school_div:
                    school_span = school_div.find('span')
                    if school_span:
                        school = school_span.get_text().strip()

                # Assign to the correct fighter based on color
                if 'RED:' in color_text.get_text():
                    fighter1_name = name
                    fighter1_school = school
                elif 'BLUE:' in color_text.get_text():
                    fighter2_name = name
                    fighter2_school = school

        except Exception as e:
            print(f"Error extracting fighter names and schools: {e}")

        # Default to empty strings if no data found
        return fighter1_name or '', fighter2_name or '', fighter1_school or '', fighter2_school or ''

    @staticmethod
    def extract_exchange_data(div: BeautifulSoup, exchange_num: int) -> Dict:
        """Extract data from a single exchange div"""
        title = div.get('title', '').strip()
        parts = title.split(' ', 2)

        time = parts[0] if len(parts) > 0 and ':' in parts[0] else ''
        color = parts[1] if len(parts) > 1 else ''
        action_info = parts[2] if len(parts) > 2 else ''

        # Extract scores
        f1_score = ''
        f2_score = ''

        f1_cells = div.find_all(class_=re.compile(r'f1-BG'))
        f2_cells = div.find_all(class_=re.compile(r'f2-BG'))

        for cell in f1_cells:
            cell_text = cell.get_text().strip()
            if cell_text and cell_text not in ['', ' ']:
                f1_score = cell_text
                break

        for cell in f2_cells:
            cell_text = cell.get_text().strip()
            if cell_text and cell_text not in ['', ' ']:
                f2_score = cell_text
                break

        return {
            'exchange_number': str(exchange_num),
            'time': time,
            'color': color,
            'action': action_info,
            'fighter1_score': f1_score,
            'fighter2_score': f2_score,
            'raw_title': title
        }

    @staticmethod
    def extract_finals_bracket_data(html_content: str) -> List[Dict]:
        """Extract match IDs and levels from finals bracket"""
        matches = []
        soup = BeautifulSoup(html_content, 'html.parser')

        # First pass: count regular bracket tiers
        tiers = soup.find_all('div', class_='tier')
        regular_bracket_count = sum(1 for tier in tiers
                                if tier.find('h3', class_='center').text.strip() == 'Bracket')

        # Second pass: assign levels
        current_level = 0
        for tier in tiers:
            heading = tier.find('h3', class_='center').text.strip()

            if heading == 'Bracket':
                current_level += 1
                level = current_level
            elif 'Quarter-Finals' in heading:
                level = regular_bracket_count + 1
            elif 'Semi-Finals' in heading:
                level = regular_bracket_count + 2
            elif '3rd Place' in heading or '*rd Place' in heading:
                level = regular_bracket_count + 3
            elif '1st Place' in heading:
                level = regular_bracket_count + 4

            # Find all match buttons in this tier
            match_buttons = tier.find_all('button', {'name': 'goToMatch'})

            for button in match_buttons:
                match_id = button['value']
                matches.append({
                    'Match_ID': match_id,
                    'Match_Level': level
                })

        return matches

    def extract_match_data(self, html_content: str, match_level: int = 0) -> List[Dict]:
        """Extract all match data from match page"""
        match_data = []

        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            fighter1_name, fighter2_name, fighter1_school, fighter2_school = self.extract_fighter_names(soup)

            # Find all exchange divs
            exchange_divs = soup.find_all('div', {'title': re.compile(r'\d+:\d+')})

            for i, div in enumerate(exchange_divs, 1):
                try:
                    exchange_data = self.extract_exchange_data(div, i)
                    exchange_data.update({
                        'fighter1_name': fighter1_name,
                        'fighter2_name': fighter2_name,
                        'fighter1_school': fighter1_school,
                        'fighter2_school': fighter2_school,
                        'Match_Level': match_level
                    })
                    match_data.append(exchange_data)
                except Exception as e:
                    print(f"Error parsing exchange {i}: {e}")
                    continue

        except Exception as e:
            print(f"Error in extract_match_data: {e}")
        return match_data