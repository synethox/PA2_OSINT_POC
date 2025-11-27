"""
Company Registry Scraper Modul

Simuliert die Suche in Handelsregistern und Unternehmensverzeichnissen.
"""

import random
import logging
from typing import Dict, List, Any
from .base import DummyScraper, ScraperResult

logger = logging.getLogger('Scraper.CompanyRegistry')


class CompanyRegistryScraper(DummyScraper):
    """
    Company Registry Dummy Scraper

    Simuliert die Suche in Handelsregistern und Unternehmensverzeichnissen.
    """

    def __init__(self):
        super().__init__('company_registry', 'Handelsregister')
        self.success_rate = 0.45

        # Input/Output Definition
        self._requires = ['nachname']
        self._provides = ['company_name', 'position', 'hrb_number']
        self._optional = ['vorname', 'wohnort', 'company_name']

    def _generate_mock_results(self, result: ScraperResult, input_data: Dict[str, Any]):
        """Generiert Handelsregister Mock-Ergebnisse"""
        vorname = input_data.get('vorname', 'Max')
        nachname = input_data.get('nachname', 'Mustermann')
        wohnort = input_data.get('wohnort', 'Koeln')

        # Unternehmensarten
        company_types = [
            ('GmbH', 'Geschaeftsfuehrer'),
            ('UG', 'Gesellschafter'),
            ('e.K.', 'Inhaber'),
            ('GbR', 'Gesellschafter'),
            ('AG', 'Vorstand')
        ]

        # Branchen
        industries = [
            'Beratung',
            'IT-Dienstleistungen',
            'Immobilien',
            'Handel',
            'Vermoegensverwaltung',
            'Marketing'
        ]

        # Generiere 1-2 Unternehmen
        num_companies = random.randint(1, 2)

        for i in range(num_companies):
            company_type, role = random.choice(company_types)
            industry = random.choice(industries)

            company_names = [
                f"{nachname} {industry} {company_type}",
                f"{vorname[0]}{nachname[0]} {industry} {company_type}",
                f"{nachname} & Partner {company_type}"
            ]

            company_name = random.choice(company_names)
            hrb_number = f"HRB {random.randint(10000, 99999)}"

            result.add_field(
                field_type='company',
                value=company_name,
                confidence=0.65 + random.uniform(0, 0.25),
                details={
                    'source': 'handelsregister',
                    'hrb_number': hrb_number,
                    'person_role': role,
                    'person_name': f"{vorname} {nachname}",
                    'location': wohnort,
                    'industry': industry,
                    'company_type': company_type,
                    'registered': f"{random.randint(2010, 2023)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
                }
            )
