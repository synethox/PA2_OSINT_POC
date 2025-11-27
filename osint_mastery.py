"""
OSINT Mastery - Hauptmodul (Praessentationsschicht / Backend)

Dieses Modul bildet die zentrale Koordinationseinheit des OSINT-Tools.
Es implementiert die beschriebene Drei-Schichten-Architektur:
- Praessentationsschicht: Flask Web Interface (app.py)
- Logikschicht: Query Handler, Aggregator (dieses Modul bzw. logical_layer.py)
- Datenzugriffsschicht: Scraper Module (scrapers/)
"""

import os
import json
import asyncio
import threading
from datetime import datetime
from pathlib import Path
from enum import Enum
from typing import Dict, List, Any, Optional
import concurrent.futures
import time
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('OSINTMastery')


class CaseStatus(Enum):
    """Status eines Falls"""
    PENDING = 'pending'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    ERROR = 'error'


class OSINTMastery:
    """
    Hauptklasse des OSINT-Tools - Mastery System

    Diese Klasse koordiniert:
    - Fallverwaltung (Anlegen von Ordnern in osint_data/)
    - Orchestrierung der Scraper-Module
    - Aggregation der Ergebnisse
    - Status-Management
    """

    def __init__(self, data_dir: str = "osint_data"):
        """
        Initialisiert das Mastery System

        Args:
            data_dir: Verzeichnis fuer die Fall-Daten
        """
        self.data_dir = Path(data_dir)
        self.persons_dir = self.data_dir / "persons"
        self.businesses_dir = self.data_dir / "businesses"

        # Erstelle Verzeichnisse
        self.persons_dir.mkdir(parents=True, exist_ok=True)
        self.businesses_dir.mkdir(parents=True, exist_ok=True)

        # Importiere Scraper-Module
        self._load_scrapers()

        logger.info(f"OSINT Mastery initialisiert. Daten-Verzeichnis: {self.data_dir}")

    def _load_scrapers(self):
        """Laedt alle verfuegbaren Scraper-Module"""
        from scrapers import (
            UsernameGenerator,
            InstagramScraper,
            LinkedInScraper,
            FacebookScraper,
            TwitterScraper,
            XingScraper,
            EmailDiscoveryScraper,
            CompanyRegistryScraper
        )

        # Scraper-Registry
        self.scrapers = {
            'username_generator': UsernameGenerator(),
            'instagram': InstagramScraper(),
            'linkedin': LinkedInScraper(),
            'facebook': FacebookScraper(),
            'twitter': TwitterScraper(),
            'xing': XingScraper(),
            'email_discovery': EmailDiscoveryScraper(),
            'company_registry': CompanyRegistryScraper()
        }

        logger.info(f"Geladene Scraper: {list(self.scrapers.keys())}")

    def process_new_case(self, case_id: str, case_type: str, data: Dict[str, Any]):
        """
        Verarbeitet einen neuen Fall

        Args:
            case_id: Eindeutige Fall-ID
            case_type: 'person' oder 'business'
            data: Fall-Daten aus dem Formular
        """
        logger.info(f"Verarbeite neuen Fall: {case_id} (Typ: {case_type})")

        # Erstelle Fall-Ordner
        if case_type == 'person':
            case_folder = self.persons_dir / case_id
        else:
            case_folder = self.businesses_dir / case_id

        case_folder.mkdir(parents=True, exist_ok=True)
        scrapers_folder = case_folder / "scrapers"
        scrapers_folder.mkdir(exist_ok=True)

        # Speichere Initialdaten
        case_data = {
            'case_id': case_id,
            'case_type': case_type,
            'created_at': datetime.now().isoformat(),
            'data': data
        }

        with open(case_folder / "case_data.json", 'w', encoding='utf-8') as f:
            json.dump(case_data, f, indent=2, ensure_ascii=False)

        # Setze Status auf "In Bearbeitung"
        self._update_status(case_folder, CaseStatus.IN_PROGRESS, "Starte Scraping-Module...")

        # Starte die Logic Layer
        try:
            from logic_layer import LogicLayer
            logic = LogicLayer(self.scrapers)

            # Builder Log initialisieren
            builder_log_file = case_folder / "builder_log.txt"
            with open(builder_log_file, 'w', encoding='utf-8') as f:
                f.write(f"=== OSINT Mastery Builder Log ===\n")
                f.write(f"Fall-ID: {case_id}\n")
                f.write(f"Typ: {case_type}\n")
                f.write(f"Gestartet: {datetime.now().isoformat()}\n")
                f.write(f"=" * 40 + "\n\n")

            # Fuehre Logikbaum aus
            results = logic.execute_logic_tree(
                case_type=case_type,
                initial_data=data,
                case_folder=case_folder
            )

            # Aggregiere Ergebnisse
            aggregated = self._aggregate_results(results, case_type)

            # Speichere Final Report
            final_report = {
                'case_id': case_id,
                'case_type': case_type,
                'completed_at': datetime.now().isoformat(),
                'total_scrapers_run': len(results),
                'successful_scrapers': sum(1 for r in results.values() if r.get('status') == 'success'),
                'failed_scrapers': sum(1 for r in results.values() if r.get('status') == 'error'),
                'aggregated_data': aggregated,
                'raw_results': results
            }

            with open(case_folder / "final_report.json", 'w', encoding='utf-8') as f:
                json.dump(final_report, f, indent=2, ensure_ascii=False)

            # Builder Log abschliessen
            with open(builder_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n=== Verarbeitung abgeschlossen ===\n")
                f.write(f"Beendet: {datetime.now().isoformat()}\n")
                f.write(f"Erfolgreiche Scraper: {final_report['successful_scrapers']}/{final_report['total_scrapers_run']}\n")

            # Status auf "Abgeschlossen"
            self._update_status(
                case_folder,
                CaseStatus.COMPLETED,
                f"Verarbeitung abgeschlossen. {final_report['successful_scrapers']} von {final_report['total_scrapers_run']} Scrapern erfolgreich."
            )

            logger.info(f"Fall {case_id} erfolgreich verarbeitet")

        except Exception as e:
            logger.error(f"Fehler bei Fall {case_id}: {str(e)}")
            self._update_status(case_folder, CaseStatus.ERROR, f"Fehler: {str(e)}")

            # Log Error
            with open(case_folder / "builder_log.txt", 'a', encoding='utf-8') as f:
                f.write(f"\n!!! FEHLER !!!\n{str(e)}\n")

    def _update_status(self, case_folder: Path, status: CaseStatus, message: str = ""):
        """
        Aktualisiert den Status eines Falls

        Args:
            case_folder: Pfad zum Fall-Ordner
            status: Neuer Status
            message: Optionale Statusnachricht
        """
        status_data = {
            'status': status.value,
            'message': message,
            'updated_at': datetime.now().isoformat()
        }

        with open(case_folder / "status.json", 'w', encoding='utf-8') as f:
            json.dump(status_data, f, indent=2, ensure_ascii=False)

    def _aggregate_results(self, results: Dict[str, Any], case_type: str) -> Dict[str, Any]:
        """
        Aggregiert die Ergebnisse aller Scraper

        Args:
            results: Rohe Scraper-Ergebnisse
            case_type: 'person' oder 'business'

        Returns:
            Aggregierte Daten
        """
        aggregated = {
            'social_media_profiles': [],
            'email_addresses': [],
            'usernames': [],
            'company_connections': [],
            'additional_info': []
        }

        # Sammle alle gefundenen Daten
        for scraper_name, result in results.items():
            if result.get('status') != 'success':
                continue

            fields = result.get('fields_found', [])

            for field in fields:
                field_type = field.get('type', '')
                field_value = field.get('value', '')
                field_confidence = field.get('confidence', 0.5)

                entry = {
                    'value': field_value,
                    'source': scraper_name,
                    'confidence': field_confidence,
                    'details': field.get('details', {})
                }

                if field_type == 'social_profile':
                    aggregated['social_media_profiles'].append(entry)
                elif field_type == 'email':
                    aggregated['email_addresses'].append(entry)
                elif field_type == 'username':
                    aggregated['usernames'].append(entry)
                elif field_type == 'company':
                    aggregated['company_connections'].append(entry)
                else:
                    aggregated['additional_info'].append(entry)

        # Entferne Duplikate basierend auf Wert
        for key in aggregated:
            seen = set()
            unique = []
            for item in aggregated[key]:
                if item['value'] not in seen:
                    seen.add(item['value'])
                    unique.append(item)
            aggregated[key] = unique

        # Sortiere nach Confidence
        for key in aggregated:
            aggregated[key].sort(key=lambda x: x['confidence'], reverse=True)

        return aggregated

    def get_case_status(self, case_id: str, case_type: str) -> Dict[str, Any]:
        """
        Ruft den aktuellen Status eines Falls ab

        Args:
            case_id: Fall-ID
            case_type: 'person' oder 'business'

        Returns:
            Status-Dictionary
        """
        if case_type == 'person':
            case_folder = self.persons_dir / case_id
        else:
            case_folder = self.businesses_dir / case_id

        status_file = case_folder / "status.json"

        if status_file.exists():
            with open(status_file, 'r', encoding='utf-8') as f:
                return json.load(f)

        return {'status': 'unknown', 'message': 'Status nicht gefunden'}
