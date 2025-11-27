"""
Facebook Scraper Modul

Simuliert die Suche nach Facebook-Profilen.
"""

import random
import logging
from typing import Dict, List, Any
from .base import DummyScraper, ScraperResult

logger = logging.getLogger('Scraper.Facebook')


class FacebookScraper(DummyScraper):
    """
    Facebook Dummy Scraper

    Simuliert die Suche nach Facebook-Profilen.
    """

    def __init__(self):
        super().__init__('facebook', 'Facebook')
        # Facebook hat starke Datenschutz-Einstellungen
        self.success_rate = 0.45
        self.no_result_rate = 0.40

        # Input/Output Definition
        self._requires = ['vorname', 'nachname']
        self._provides = ['facebook_profile', 'social_profile']
        self._optional = ['wohnort', 'geburtsjahr']

    def _generate_mock_results(self, result: ScraperResult, input_data: Dict[str, Any]):
        """Generiert Facebook-spezifische Mock-Ergebnisse"""
        vorname = input_data.get('vorname', 'Max')
        nachname = input_data.get('nachname', 'Mustermann')
        wohnort = input_data.get('wohnort', '')
        context = input_data.get('_context', {})

        # Hole bekannte Daten fuer Cross-Referenzierung
        known_usernames = context.get('known_usernames', {})

        # Facebook-Profil
        profile_id = f"{vorname.lower()}.{nachname.lower()}.{random.randint(1, 99)}"

        # Ground Score + Modifikatoren
        confidence = 0.30  # Ground Score

        # +0.35 weil Name im Displaynamen
        confidence += 0.35

        # +0.20 wenn aehnlicher Username auf anderer Plattform verifiziert
        for known_user in known_usernames:
            if vorname.lower() in known_user.lower() and nachname.lower() in known_user.lower():
                if known_usernames[known_user] != 'facebook':
                    confidence += 0.20
                    break

        # +0.10 wenn Wohnort uebereinstimmt
        context_wohnort = context.get('wohnort', '').lower()
        if wohnort and context_wohnort and wohnort.lower() == context_wohnort:
            confidence += 0.10

        confidence = min(confidence + random.uniform(0, 0.05), 0.95)

        result.add_field(
            field_type='social_profile',
            value=f"facebook.com/{profile_id}",
            confidence=confidence,
            details={
                'platform': 'facebook',
                'profile_url': f"https://facebook.com/{profile_id}",
                'display_name': f"{vorname} {nachname}",
                'location': wohnort,
                'friends': f"{random.randint(50, 1000)}+",
                'is_private': random.random() < 0.6
            }
        )
