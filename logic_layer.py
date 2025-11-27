"""
Logic Layer - Dynamische Orchestrierung mit Queue-System

Dieses Modul implementiert die zentrale Orchestrierungslogik mit einem
dynamischen Queue-System. Scraper werden automatisch basierend auf ihren
Input/Output-Definitionen orchestriert.

Funktionsweise:
1. Initialer Datenpool wird aus Eingabedaten erstellt
2. System prueft welche Scraper ausfuehrbar sind (Inputs erfuellt)
3. Ausfuehrbare Scraper werden parallel gestartet
4. Neue Outputs werden zum Datenpool hinzugefuegt
5. Prozess wiederholt sich bis keine neuen Scraper mehr ausfuehrbar sind

Dies ermoeglicht echte Erweiterbarkeit:
- Neue Scraper werden automatisch integriert
- Keine Aenderung der Kernlogik erforderlich
- Scraper koennen Outputs anderer Scraper als Input nutzen
"""

import json
import logging
import concurrent.futures
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple
import time
from collections import defaultdict

logger = logging.getLogger('LogicLayer')


class DataPool:
    """
    Verwaltet den Datenpool fuer die Scraper-Orchestrierung

    Der Datenpool speichert alle verfuegbaren Daten und ermoeglicht
    das dynamische Hinzufuegen neuer Informationen.

    Unterscheidet zwischen:
    - initial: Vom Benutzer eingegebene Daten (hohe Vertrauenswuerdigkeit)
    - discovered: Von Scrapern gefundene Daten
    - known_username: Auf einer Plattform verifizierte Usernames
    """

    def __init__(self):
        self.data: Dict[str, List[Any]] = defaultdict(list)
        self.sources: Dict[str, List[str]] = defaultdict(list)
        self.initial_data: Set[str] = set()  # Trackt initiale Werte
        self.known_usernames: Dict[str, str] = {}  # username -> platform wo verifiziert
        self.known_companies: Set[str] = set()  # Bekannte Unternehmen

    def add(self, data_type: str, value: Any, source: str = 'initial'):
        """
        Fuegt einen Wert zum Datenpool hinzu

        Args:
            data_type: Typ der Daten (z.B. 'vorname', 'usernames')
            value: Der Wert
            source: Quelle der Daten (z.B. 'username_generator')
        """
        # Verhindere Duplikate
        if value not in self.data[data_type]:
            self.data[data_type].append(value)
            self.sources[data_type].append(source)

            # Tracke initiale Daten
            if source == 'initial':
                self.initial_data.add(f"{data_type}:{value}")

    def add_list(self, data_type: str, values: List[Any], source: str = 'initial'):
        """Fuegt mehrere Werte hinzu"""
        for value in values:
            self.add(data_type, value, source)

    def add_known_username(self, username: str, platform: str):
        """
        Markiert einen Username als auf einer Plattform verifiziert

        Args:
            username: Der Username
            platform: Plattform wo verifiziert (z.B. 'instagram', 'xing')
        """
        if username not in self.known_usernames:
            self.known_usernames[username] = platform
        # Fuege auch zu usernames hinzu wenn nicht vorhanden
        if username not in self.data.get('usernames', []):
            self.add('usernames', username, f'verified_{platform}')

    def add_known_company(self, company: str):
        """Markiert ein Unternehmen als bekannt"""
        self.known_companies.add(company.lower().strip())

    def is_initial(self, data_type: str, value: Any) -> bool:
        """Prueft ob ein Wert initial (vom Benutzer) ist"""
        return f"{data_type}:{value}" in self.initial_data

    def is_known_username(self, username: str) -> bool:
        """Prueft ob ein Username auf einer Plattform verifiziert wurde"""
        return username in self.known_usernames

    def get_username_platform(self, username: str) -> str:
        """Gibt die Plattform zurueck auf der ein Username verifiziert wurde"""
        return self.known_usernames.get(username, '')

    def is_known_company(self, company: str) -> bool:
        """Prueft ob ein Unternehmen bekannt ist"""
        return company.lower().strip() in self.known_companies

    def has(self, data_type: str) -> bool:
        """Prueft ob ein Datentyp verfuegbar ist"""
        return data_type in self.data and len(self.data[data_type]) > 0

    def get(self, data_type: str) -> List[Any]:
        """Gibt alle Werte eines Typs zurueck"""
        return self.data.get(data_type, [])

    def get_first(self, data_type: str) -> Any:
        """Gibt den ersten Wert eines Typs zurueck"""
        values = self.get(data_type)
        return values[0] if values else None

    def get_available_types(self) -> Set[str]:
        """Gibt alle verfuegbaren Datentypen zurueck"""
        return set(k for k, v in self.data.items() if v)

    def to_dict(self) -> Dict[str, Any]:
        """Exportiert den Datenpool als Dictionary"""
        return {
            'data': dict(self.data),
            'known_usernames': self.known_usernames,
            'known_companies': list(self.known_companies)
        }

    def get_context(self) -> Dict[str, Any]:
        """
        Gibt Kontext-Informationen fuer Confidence-Berechnung zurueck

        Returns:
            Dictionary mit bekannten Daten fuer Cross-Referenzierung
        """
        return {
            'vorname': self.get_first('vorname') or '',
            'nachname': self.get_first('nachname') or '',
            'known_usernames': self.known_usernames,
            'known_companies': list(self.known_companies),  # Set zu Liste fuer JSON
            'initial_emails': [v for v in self.get('email') if self.is_initial('email', v)],
            'wohnort': self.get_first('wohnort') or ''
        }


class LogicLayer:
    """
    Dynamische Orchestrierungsschicht mit Queue-System

    Koordiniert Scraper automatisch basierend auf deren Input/Output-Definitionen.
    Neue Scraper werden nahtlos integriert ohne die Kernlogik zu aendern.
    """

    def __init__(self, scrapers: Dict[str, Any]):
        """
        Initialisiert den Logic Layer

        Args:
            scrapers: Dictionary der verfuegbaren Scraper-Module
        """
        self.scrapers = scrapers
        self.logger = logging.getLogger('LogicLayer')

        # Analysiere Scraper-Abhaengigkeiten
        self._analyze_scrapers()

    def _analyze_scrapers(self):
        """Analysiert alle Scraper und ihre Input/Output-Definitionen"""
        self.logger.info("Analysiere Scraper-Abhaengigkeiten:")

        for name, scraper in self.scrapers.items():
            requires = scraper.requires()
            provides = scraper.provides()
            optional = scraper.optional_inputs()

            self.logger.info(f"  {name}:")
            self.logger.info(f"    Requires: {requires}")
            self.logger.info(f"    Provides: {provides}")
            self.logger.info(f"    Optional: {optional}")

    def execute_logic_tree(self, case_type: str, initial_data: Dict[str, Any],
                          case_folder: Path) -> Dict[str, Any]:
        """
        Executes den dynamischen Logikbaum aus

        Das System C.E.U.S:
        1. Creates initialen Datenpool aus Eingabedaten
        2. Executes iterativ alle ausfuehrbaren Scraper aus
        3. Uses neue Outputs als Inputs fuer weitere Scraper
        4. Stoppt wenn keine neuen Scraper mehr ausfuehrbar sind

        Args:
            case_type: 'person' oder 'business'
            initial_data: Eingabedaten aus dem Formular
            case_folder: Pfad zum Fall-Ordner

        Returns:
            Aggregierte Ergebnisse aller Scraper
        """
        results = {}
        builder_log = case_folder / "builder_log.txt"

        # Initialisiere Datenpool
        data_pool = self._initialize_data_pool(initial_data, case_type)

        self._log_to_file(builder_log, "=== Dynamischer Logic Layer gestartet ===")
        self._log_to_file(builder_log, f"Fall-Typ: {case_type}")
        self._log_to_file(builder_log, f"\nInitialer Datenpool:")
        for dtype in data_pool.get_available_types():
            values = data_pool.get(dtype)
            self._log_to_file(builder_log, f"  {dtype}: {len(values)} Werte")

        # Track welche Scraper schon ausgefuehrt wurden
        executed_scrapers: Set[str] = set()
        iteration = 0
        max_iterations = 10  # Sicherheit gegen Endlosschleifen

        while iteration < max_iterations:
            iteration += 1
            self._log_to_file(builder_log, f"\n=== Iteration {iteration} ===")

            # Finde ausfuehrbare Scraper
            executable = self._find_executable_scrapers(data_pool, executed_scrapers)

            if not executable:
                self._log_to_file(builder_log, "Keine weiteren Scraper ausfuehrbar.")
                break

            self._log_to_file(builder_log, f"Ausfuehrbare Scraper: {[s for s, _ in executable]}")

            # Fuehre Scraper parallel aus
            iteration_results = self._execute_scrapers_parallel(
                executable, data_pool, case_folder, builder_log
            )

            # Verarbeite Ergebnisse und aktualisiere Datenpool
            for scraper_name, result in iteration_results.items():
                results[scraper_name] = result
                executed_scrapers.add(scraper_name)

                # Extrahiere neue Daten aus Ergebnissen
                if result.get('status') == 'success':
                    new_data = self._extract_output_data(scraper_name, result, data_pool)
                    for dtype, values in new_data.items():
                        data_pool.add_list(dtype, values, scraper_name)
                        if values:
                            self._log_to_file(builder_log,
                                f"  Neuer {dtype}: {len(values)} Werte von {scraper_name}")

        self._log_to_file(builder_log, f"\n=== Verarbeitung abgeschlossen ===")
        self._log_to_file(builder_log, f"Iterationen: {iteration}")
        self._log_to_file(builder_log, f"Ausgefuehrte Scraper: {len(executed_scrapers)}")

        # Speichere finalen Datenpool
        pool_file = case_folder / "data_pool.json"
        with open(pool_file, 'w', encoding='utf-8') as f:
            json.dump(data_pool.to_dict(), f, indent=2, ensure_ascii=False, default=str)

        return results

    def _initialize_data_pool(self, initial_data: Dict[str, Any], case_type: str) -> DataPool:
        """
        Erstellt den initialen Datenpool aus den Eingabedaten

        Args:
            initial_data: Formulardaten
            case_type: 'person' oder 'business'

        Returns:
            Initialisierter DataPool
        """
        pool = DataPool()

        if case_type == 'person':
            # Persoenliche Daten
            pers = initial_data.get('persoenliche_daten', {})
            if pers.get('vorname'):
                pool.add('vorname', pers['vorname'])
            if pers.get('nachname'):
                pool.add('nachname', pers['nachname'])
            if pers.get('wohnort'):
                pool.add('wohnort', pers['wohnort'])
            if pers.get('geburtsjahr'):
                pool.add('geburtsjahr', pers['geburtsjahr'])

            # Bekannte E-Mails
            kontakt = initial_data.get('kontaktdaten', {})
            for email in kontakt.get('emails', []):
                if email:
                    pool.add('email', email)

            # Bekannte Social Media
            for profile in initial_data.get('social_media', []):
                platform = profile.get('platform', '').lower()
                username = profile.get('username', '')
                if username:
                    pool.add('usernames', username)
                    pool.add(f'{platform}_username', username)

        else:  # business
            company = initial_data.get('company_info', {})
            if company.get('name'):
                pool.add('company_name', company['name'])
            if company.get('location'):
                pool.add('wohnort', company['location'])
            if company.get('website'):
                pool.add('domain', company['website'].replace('https://', '').replace('http://', '').split('/')[0])

            # Inhaber als Personen
            for owner in initial_data.get('owners', []):
                name = owner.get('name', '')
                if name:
                    parts = name.split()
                    if len(parts) >= 2:
                        pool.add('vorname', parts[0])
                        pool.add('nachname', parts[-1])

        return pool

    def _find_executable_scrapers(self, data_pool: DataPool,
                                  executed: Set[str]) -> List[Tuple[str, Any]]:
        """
        Findet alle Scraper deren Inputs erfuellt sind

        Args:
            data_pool: Aktueller Datenpool
            executed: Bereits ausgefuehrte Scraper

        Returns:
            Liste von (scraper_name, scraper) Tupeln
        """
        executable = []
        available_types = data_pool.get_available_types()

        for name, scraper in self.scrapers.items():
            # Skip wenn schon ausgefuehrt
            if name in executed:
                continue

            # Pruefe ob alle erforderlichen Inputs verfuegbar sind
            required = set(scraper.requires())
            if required.issubset(available_types):
                executable.append((name, scraper))

        return executable

    def _execute_scrapers_parallel(self, scrapers: List[Tuple[str, Any]],
                                   data_pool: DataPool, case_folder: Path,
                                   builder_log: Path) -> Dict[str, Any]:
        """
        Fuehrt mehrere Scraper parallel aus

        Args:
            scrapers: Liste von (name, scraper) Tupeln
            data_pool: Aktueller Datenpool
            case_folder: Fall-Ordner
            builder_log: Log-Datei

        Returns:
            Ergebnisse aller Scraper
        """
        results = {}

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = {}

            for name, scraper in scrapers:
                # Baue Input-Daten fuer diesen Scraper
                input_data = self._build_scraper_input(scraper, data_pool)

                # Starte Scraper
                future = executor.submit(scraper.execute, input_data, case_folder)
                futures[future] = name

            # Sammle Ergebnisse
            for future in concurrent.futures.as_completed(futures):
                scraper_name = futures[future]
                try:
                    result = future.result()
                    results[scraper_name] = result.to_dict()

                    status = result.status
                    fields = len(result.fields_found)
                    self._log_to_file(builder_log,
                        f"  {scraper_name}: {status} ({fields} Felder)")

                except Exception as e:
                    self._log_to_file(builder_log,
                        f"  {scraper_name}: FEHLER - {str(e)}")
                    results[scraper_name] = {
                        'scraper_name': scraper_name,
                        'status': 'error',
                        'error_message': str(e),
                        'fields_found': []
                    }

        return results

    def _build_scraper_input(self, scraper, data_pool: DataPool) -> Dict[str, Any]:
        """
        Baut die Input-Daten fuer einen Scraper aus dem Datenpool

        Args:
            scraper: Der Scraper
            data_pool: Aktueller Datenpool

        Returns:
            Input-Dictionary fuer den Scraper
        """
        input_data = {}

        # Erforderliche Felder
        for dtype in scraper.requires():
            values = data_pool.get(dtype)
            if dtype == 'usernames':
                # usernames als Liste
                input_data[dtype] = values
            else:
                # Andere Felder als einzelner Wert
                input_data[dtype] = values[0] if values else ''

        # Optionale Felder
        for dtype in scraper.optional_inputs():
            values = data_pool.get(dtype)
            if values:
                if dtype == 'usernames':
                    input_data[dtype] = values
                else:
                    input_data[dtype] = values[0]

        # Fuege Kontext fuer Confidence-Berechnung hinzu
        input_data['_context'] = data_pool.get_context()

        return input_data

    def _extract_output_data(self, scraper_name: str,
                             result: Dict[str, Any],
                             data_pool: DataPool) -> Dict[str, List[Any]]:
        """
        Extrahiert Output-Daten aus Scraper-Ergebnissen

        Args:
            scraper_name: Name des Scrapers
            result: Scraper-Ergebnis
            data_pool: DataPool fuer Tracking von known_usernames/companies

        Returns:
            Dictionary mit Datentyp -> Liste von Werten
        """
        output_data = defaultdict(list)

        for field in result.get('fields_found', []):
            field_type = field.get('type', '')
            value = field.get('value', '')

            if not value:
                continue

            # Mappe field_type auf Datentypen
            if field_type == 'username':
                output_data['usernames'].append(value)

            elif field_type == 'email':
                output_data['email'].append(value)

            elif field_type == 'social_profile':
                output_data['social_profile'].append(value)
                # Extrahiere Username aus Profil-URL und markiere als verifiziert
                if '/' in value:
                    username = value.split('/')[-1]
                    if username:
                        output_data['usernames'].append(username)
                        # Bestimme Plattform aus URL oder Scraper-Name
                        details = field.get('details', {})
                        platform = details.get('platform', scraper_name.replace('_scraper', ''))
                        # Markiere Username als auf dieser Plattform verifiziert
                        data_pool.add_known_username(username, platform)

            elif field_type == 'company':
                output_data['company_name'].append(value)
                # Markiere Unternehmen als bekannt
                data_pool.add_known_company(value)
                # Extrahiere Details wenn vorhanden
                details = field.get('details', {})
                if details.get('location'):
                    output_data['wohnort'].append(details['location'])

            # Plattform-spezifische Profile (instagram_profile, linkedin_profile, etc.)
            if field_type.endswith('_profile') and field_type != 'social_profile':
                platform = field_type.replace('_profile', '')
                # Extrahiere Username und markiere als verifiziert
                if '/' in value:
                    username = value.split('/')[-1]
                    if username:
                        data_pool.add_known_username(username, platform)
                        output_data['usernames'].append(username)

            # Plattform-spezifische Profile aus details
            details = field.get('details', {})
            platform = details.get('platform', '')
            if platform:
                output_data[f'{platform}_profile'].append(value)

        return output_data

    def _log_to_file(self, log_file: Path, message: str):
        """Schreibt eine Nachricht in das Builder-Log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {message}\n")
        self.logger.info(message)


class QueryHandler:
    """
    Query Handler - Zentrale Koordinationseinheit

    Nimmt eingehende Suchanfragen entgegen, validiert sie und leitet sie
    an die entsprechenden Scraper-Module weiter.
    """

    def __init__(self, scrapers: Dict[str, Any]):
        self.scrapers = scrapers
        self.logger = logging.getLogger('QueryHandler')

    def validate_request(self, request_type: str, data: Dict[str, Any]) -> tuple:
        """Validiert eine Suchanfrage"""
        if request_type == 'person':
            pers_daten = data.get('persoenliche_daten', {})
            if not pers_daten.get('vorname') or not pers_daten.get('nachname'):
                return False, "Vorname und Nachname sind erforderlich"

        elif request_type == 'business':
            company_info = data.get('company_info', {})
            if not company_info.get('name'):
                return False, "Unternehmensname ist erforderlich"

        else:
            return False, f"Unbekannter Request-Typ: {request_type}"

        return True, ""

    def get_available_scrapers(self) -> List[Dict[str, Any]]:
        """Gibt Informationen ueber alle verfuegbaren Scraper zurueck"""
        scraper_info = []
        for name, scraper in self.scrapers.items():
            scraper_info.append({
                'name': name,
                'requires': scraper.requires(),
                'provides': scraper.provides(),
                'optional': scraper.optional_inputs()
            })
        return scraper_info

    def get_scraper_graph(self) -> Dict[str, Any]:
        """
        Erstellt einen Abhaengigkeitsgraphen aller Scraper

        Nuetzlich fuer Visualisierung und Debugging.

        Returns:
            Graph-Struktur mit Knoten und Kanten
        """
        nodes = []
        edges = []

        for name, scraper in self.scrapers.items():
            nodes.append({
                'id': name,
                'requires': scraper.requires(),
                'provides': scraper.provides()
            })

            # Finde Abhaengigkeiten
            for req in scraper.requires():
                # Welche Scraper liefern diesen Input?
                for other_name, other_scraper in self.scrapers.items():
                    if other_name != name and req in other_scraper.provides():
                        edges.append({
                            'from': other_name,
                            'to': name,
                            'data_type': req
                        })

        return {'nodes': nodes, 'edges': edges}
