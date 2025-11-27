"""
Base-Klasse fuer alle Scraper-Module

Diese Klasse definiert die einheitliche Schnittstelle, die alle Scraper
implementieren muessen. Dies ermoeglicht die im README beschriebene
Erweiterbarkeit und das Plugin-Prinzip.
"""

import json
import time
import random
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

logger = logging.getLogger('Scraper')


class ScraperResult:
    """
    Standardisiertes Ergebnis-Objekt fuer alle Scraper

    Dieses einheitliche Format ermoeglicht die Aggregation und
    Verarbeitung durch die Logikschicht.
    """

    def __init__(self, scraper_name: str):
        self.scraper_name = scraper_name
        self.status = 'pending'  # pending, success, error, no_result
        self.fields_found = []
        self.error_message = ''
        self.timestamp = datetime.now().isoformat()
        self.execution_time = 0

    def add_field(self, field_type: str, value: str, confidence: float = 0.5, details: Dict = None):
        """
        Fuegt ein gefundenes Feld hinzu

        Args:
            field_type: Typ des Feldes (social_profile, email, username, company, etc.)
            value: Der gefundene Wert
            confidence: Konfidenz-Score (0.0 - 1.0)
            details: Zusaetzliche Details
        """
        self.fields_found.append({
            'type': field_type,
            'value': value,
            'confidence': confidence,
            'details': details or {}
        })

    def to_dict(self) -> Dict[str, Any]:
        """Konvertiert das Ergebnis zu einem Dictionary"""
        return {
            'scraper_name': self.scraper_name,
            'status': self.status,
            'fields_found': self.fields_found,
            'error_message': self.error_message,
            'timestamp': self.timestamp,
            'execution_time': self.execution_time
        }


class BaseScraper(ABC):
    """
    Abstrakte Basis-Klasse fuer alle Scraper

    Jeder Scraper muss diese Klasse erweitern und die search()-Methode
    implementieren. Dies stellt sicher, dass alle Scraper die gleiche
    Schnittstelle haben und problemlos ausgetauscht werden koennen.

    Plugin-System:
    Jeder Scraper definiert ueber requires() und provides() welche
    Datentypen er benoetigt und liefert. Die Logic Layer nutzt diese
    Informationen um automatisch einen optimalen Ausfuehrungsgraphen
    zu erstellen.

    Datentypen:
    - klarname: Vorname + Nachname
    - vorname, nachname: Einzelne Namensbestandteile
    - wohnort: Wohnort/Stadt
    - geburtsjahr: Geburtsjahr
    - usernames: Liste moeglicher Benutzernamen
    - email: E-Mail-Adresse
    - social_profile: Social-Media-Profil
    - company_name: Unternehmensname
    - linkedin_profile, instagram_profile, etc.: Plattformspezifische Profile
    """

    def __init__(self, name: str):
        """
        Initialisiert den Scraper

        Args:
            name: Eindeutiger Name des Scrapers
        """
        self.name = name
        self.logger = logging.getLogger(f'Scraper.{name}')

        # Konfiguration fuer Anti-Bot-Vermeidung
        self.min_delay = 1.0  # Minimale Verzoegerung zwischen Requests
        self.max_delay = 3.0  # Maximale Verzoegerung
        self.retry_count = 3  # Anzahl Wiederholungsversuche
        self.timeout = 30     # Timeout in Sekunden

    @abstractmethod
    def requires(self) -> List[str]:
        """
        Gibt die erforderlichen Input-Datentypen zurueck

        Returns:
            Liste der benoetigen Datentypen (z.B. ['vorname', 'nachname'])
        """
        pass

    @abstractmethod
    def provides(self) -> List[str]:
        """
        Gibt die Output-Datentypen zurueck die dieser Scraper liefert

        Returns:
            Liste der gelieferten Datentypen (z.B. ['usernames'])
        """
        pass

    def optional_inputs(self) -> List[str]:
        """
        Gibt optionale Input-Datentypen zurueck

        Returns:
            Liste optionaler Datentypen
        """
        return []

    @abstractmethod
    def search(self, input_data: Dict[str, Any]) -> ScraperResult:
        """
        Fuehrt die Suche durch

        Args:
            input_data: Eingabedaten fuer die Suche

        Returns:
            ScraperResult mit den gefundenen Daten
        """
        pass

    def get_required_fields(self) -> List[str]:
        """
        Gibt die erforderlichen Eingabefelder zurueck

        Returns:
            Liste der erforderlichen Felder
        """
        return []

    def get_optional_fields(self) -> List[str]:
        """
        Gibt die optionalen Eingabefelder zurueck

        Returns:
            Liste der optionalen Felder
        """
        return []

    def _simulate_delay(self):
        """Simuliert menschliches Verhalten durch zufaellige Verzoegerung"""
        delay = random.uniform(self.min_delay, self.max_delay)
        time.sleep(delay)

    def _save_input(self, case_folder: Path, input_data: Dict[str, Any]):
        """
        Speichert die Eingabedaten fuer Dokumentationszwecke

        Args:
            case_folder: Pfad zum Fall-Ordner
            input_data: Eingabedaten
        """
        scrapers_folder = case_folder / "scrapers"
        input_file = scrapers_folder / f"{self.name}_input.json"

        with open(input_file, 'w', encoding='utf-8') as f:
            json.dump({
                'scraper': self.name,
                'timestamp': datetime.now().isoformat(),
                'input': input_data
            }, f, indent=2, ensure_ascii=False)

    def _save_result(self, case_folder: Path, result: ScraperResult):
        """
        Speichert das Ergebnis im Fall-Ordner

        Args:
            case_folder: Pfad zum Fall-Ordner
            result: Das Scraper-Ergebnis
        """
        scrapers_folder = case_folder / "scrapers"
        result_file = scrapers_folder / f"{self.name}.json"

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, indent=2, ensure_ascii=False)

    def execute(self, input_data: Dict[str, Any], case_folder: Path) -> ScraperResult:
        """
        Fuehrt den Scraper aus und speichert die Ergebnisse

        Dies ist die Hauptmethode, die von der Logikschicht aufgerufen wird.

        Args:
            input_data: Eingabedaten
            case_folder: Pfad zum Fall-Ordner

        Returns:
            ScraperResult
        """
        self.logger.info(f"Starte {self.name} Scraper")
        start_time = time.time()

        # Speichere Input
        self._save_input(case_folder, input_data)

        result = ScraperResult(self.name)

        try:
            # Fuehre die eigentliche Suche durch
            result = self.search(input_data)
            result.execution_time = time.time() - start_time

            if result.status == 'success' and result.fields_found:
                self.logger.info(f"{self.name}: {len(result.fields_found)} Ergebnisse gefunden")
            elif result.status == 'no_result':
                self.logger.info(f"{self.name}: Keine Ergebnisse gefunden")
            else:
                self.logger.warning(f"{self.name}: Status {result.status}")

        except Exception as e:
            result.status = 'error'
            result.error_message = str(e)
            result.execution_time = time.time() - start_time
            self.logger.error(f"{self.name}: Fehler - {str(e)}")

        # Speichere Ergebnis
        self._save_result(case_folder, result)

        return result


class DummyScraper(BaseScraper):
    """
    Basis-Klasse fuer Dummy-Scraper

    Diese Scraper simulieren echte Scraping-Operationen mit konfigurierbaren
    Erfolgswahrscheinlichkeiten. Sie sind nuetzlich fuer:
    - Tests der Systemarchitektur
    - Demonstration der Orchestrierung
    - Entwicklung ohne echte API-Zugriffe
    """

    def __init__(self, name: str, platform: str):
        """
        Initialisiert den Dummy-Scraper

        Args:
            name: Name des Scrapers
            platform: Name der simulierten Plattform
        """
        super().__init__(name)
        self.platform = platform

        # Wahrscheinlichkeiten (wie im README beschrieben)
        self.success_rate = 0.60  # 60% erfolgreiche Anfragen
        self.no_result_rate = 0.30  # 30% keine Ergebnisse
        self.error_rate = 0.10  # 10% Fehler

        # Standard Input/Output (wird von Subklassen ueberschrieben)
        self._requires = ['vorname', 'nachname']
        self._provides = ['social_profile']
        self._optional = ['wohnort']

    def requires(self) -> List[str]:
        return self._requires

    def provides(self) -> List[str]:
        return self._provides

    def optional_inputs(self) -> List[str]:
        return self._optional

    def search(self, input_data: Dict[str, Any]) -> ScraperResult:
        """
        Simuliert eine Suche

        Args:
            input_data: Eingabedaten

        Returns:
            Simuliertes ScraperResult
        """
        result = ScraperResult(self.name)

        # Simuliere Verarbeitungszeit (1-5 Sekunden)
        delay = random.uniform(1.0, 5.0)
        time.sleep(delay)

        # Bestimme Ergebnis basierend auf Wahrscheinlichkeiten
        rand = random.random()

        if rand < self.success_rate:
            # Erfolg - generiere Mock-Daten
            result.status = 'success'
            self._generate_mock_results(result, input_data)

        elif rand < self.success_rate + self.no_result_rate:
            # Keine Ergebnisse
            result.status = 'no_result'
            self.logger.info(f"{self.name}: Person nicht auf {self.platform} gefunden")

        else:
            # Fehler
            result.status = 'error'
            errors = [
                f"Timeout beim Verbinden mit {self.platform}",
                f"Rate-Limiting durch {self.platform}",
                f"Anti-Bot-Erkennung auf {self.platform}",
                f"Unerwartete Seitenstruktur auf {self.platform}"
            ]
            result.error_message = random.choice(errors)

        return result

    def _generate_mock_results(self, result: ScraperResult, input_data: Dict[str, Any]):
        """
        Generiert realistische Mock-Ergebnisse

        Args:
            result: Das Ergebnis-Objekt
            input_data: Eingabedaten zur Generierung
        """
        # Diese Methode wird von den konkreten Dummy-Scrapern ueberschrieben
        pass
