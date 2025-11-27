"""
XING Scraper Modul

Simuliert die Suche nach XING-Profilen (DACH-Raum).
"""

import random
import logging
from typing import Dict, List, Any
from .base import DummyScraper, ScraperResult

logger = logging.getLogger('Scraper.XING')


class XingScraper(DummyScraper):
    """
    XING Dummy Scraper

    Simuliert die Suche nach XING-Profilen (DACH-Raum).
    """

    def __init__(self):
        super().__init__('xing', 'XING')
        # XING ist im DACH-Raum verbreitet
        self.success_rate = 0.55

        # Input/Output Definition
        self._requires = ['vorname', 'nachname']
        self._provides = ['xing_profile', 'social_profile', 'position']
        self._optional = ['wohnort', 'position']

    def _generate_mock_results(self, result: ScraperResult, input_data: Dict[str, Any]):
        """Generiert XING-spezifische Mock-Ergebnisse"""
        vorname = input_data.get('vorname', 'Max')
        nachname = input_data.get('nachname', 'Mustermann')
        context = input_data.get('_context', {})

        # Hole bekannte Daten fuer Cross-Referenzierung
        known_usernames = context.get('known_usernames', {})

        positions = [
            'Geschaeftsfuehrer',
            'Selbststaendiger Berater',
            'Freiberufler',
            'Inhaber',
            'Projektmanager',
            'Vertriebsleiter'
        ]

        username = f"{vorname}_{nachname}".replace(' ', '_')

        # Ground Score + Modifikatoren
        confidence = 0.30  # Ground Score

        # +0.35 weil Name im Displaynamen (XING zeigt immer echten Namen)
        confidence += 0.35

        # +0.20 wenn aehnlicher Username auf anderer Plattform verifiziert
        for known_user in known_usernames:
            if vorname.lower() in known_user.lower() and nachname.lower() in known_user.lower():
                if known_usernames[known_user] != 'xing':
                    confidence += 0.20
                    break

        confidence = min(confidence + random.uniform(0, 0.1), 0.95)

        result.add_field(
            field_type='social_profile',
            value=f"xing.com/profile/{username}",
            confidence=confidence,
            details={
                'platform': 'xing',
                'profile_url': f"https://xing.com/profile/{username}",
                'display_name': f"{vorname} {nachname}",
                'position': random.choice(positions),
                'location': input_data.get('wohnort', 'Deutschland'),
                'contacts': random.randint(30, 500)
            }
        )
