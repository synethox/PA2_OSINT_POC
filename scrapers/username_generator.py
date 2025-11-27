"""
Username Generator Modul

Dieses Modul generiert potenzielle Benutzernamen basierend auf Klarnamen.
Es ist ein Beispiel fuer ein Hilfsmodul, das keine direkten Scraping-Operationen
durchfuehrt, sondern die Suchfaehigkeiten des Systems erweitert.

Wie im README beschrieben:
- Einfache Kombinationen: maxmustermann, max.mustermann, max_mustermann
- Mit Initialen: m.mustermann, mmustermann, max.m
- Mit Zahlen: maxmustermann1, maxmustermann1990
- Verkuerzt: maxmuster, m.muster
- Kreativ: mastermax, muster.man
"""

import logging
from typing import Dict, List, Any
from datetime import datetime
from .base import BaseScraper, ScraperResult

logger = logging.getLogger('Scraper.UsernameGenerator')


class UsernameGenerator(BaseScraper):
    """
    Generiert potenzielle Benutzernamen aus Klarnamen

    Dieses Modul demonstriert die Erweiterbarkeit der Architektur:
    - Es wurde nachtraeglich hinzugefuegt
    - Es implementiert dieselbe Standard-Schnittstelle
    - Seine Ergebnisse werden nahtlos von anderen Modulen verarbeitet
    """

    def __init__(self):
        super().__init__('username_generator')

        # Haeufige Muster fuer Benutzernamen
        self.common_separators = ['', '.', '_', '-']
        self.common_suffixes = ['', '1', '123', '01', '007']

    def requires(self) -> List[str]:
        """Benoetigt Vorname und Nachname"""
        return ['vorname', 'nachname']

    def provides(self) -> List[str]:
        """Liefert moegliche Benutzernamen"""
        return ['usernames']

    def optional_inputs(self) -> List[str]:
        """Optionale Eingaben fuer bessere Ergebnisse"""
        return ['geburtsjahr', 'wohnort', 'known_usernames']

    def search(self, input_data: Dict[str, Any]) -> ScraperResult:
        """
        Generiert Benutzernamen-Varianten

        Args:
            input_data: Muss 'vorname' und 'nachname' enthalten

        Returns:
            ScraperResult mit generierten Benutzernamen
        """
        result = ScraperResult(self.name)

        # Extrahiere Namen
        vorname = input_data.get('vorname', '').lower().strip()
        nachname = input_data.get('nachname', '').lower().strip()
        geburtsjahr = input_data.get('geburtsjahr', '')

        if not vorname or not nachname:
            result.status = 'error'
            result.error_message = 'Vorname und Nachname sind erforderlich'
            return result

        # Hole Kontext fuer bekannte Usernames
        context = input_data.get('_context', {})
        known_usernames = context.get('known_usernames', {})

        # Fuege bekannte/verifizierte Usernames mit hoechster Prioritaet hinzu
        added_usernames = set()
        for username, platform in known_usernames.items():
            result.add_field(
                field_type='username',
                value=username,
                confidence=0.95,  # Sehr hohe Konfidenz - bereits verifiziert
                details={
                    'pattern': 'verified_cross_platform',
                    'verified_on': platform,
                    'generated_for': f"{vorname} {nachname}"
                }
            )
            added_usernames.add(username)
            self.logger.info(f"Bekannter Username hinzugefuegt: {username} (von {platform})")

        # Generiere Benutzernamen
        usernames = self._generate_usernames(vorname, nachname, geburtsjahr)

        # Fuege alle generierten Benutzernamen als Ergebnisse hinzu
        for username, confidence, pattern in usernames:
            # Ueberspringe wenn bereits als bekannter Username hinzugefuegt
            if username in added_usernames:
                continue

            result.add_field(
                field_type='username',
                value=username,
                confidence=confidence,
                details={
                    'pattern': pattern,
                    'generated_for': f"{vorname} {nachname}"
                }
            )

        result.status = 'success'
        total_usernames = len(usernames) + len(known_usernames)
        self.logger.info(f"Generiert: {total_usernames} Benutzernamen-Varianten ({len(known_usernames)} bekannt)")

        return result

    def _generate_usernames(self, vorname: str, nachname: str, geburtsjahr: str = '') -> List[tuple]:
        """
        Generiert verschiedene Benutzernamen-Muster

        Args:
            vorname: Vorname (lowercase)
            nachname: Nachname (lowercase)
            geburtsjahr: Optionales Geburtsjahr

        Returns:
            Liste von Tupeln: (username, confidence, pattern)
        """
        usernames = []

        # Initialen
        v_initial = vorname[0] if vorname else ''
        n_initial = nachname[0] if nachname else ''

        # Jahr-Suffixe
        year_suffixes = ['']
        if geburtsjahr:
            year_suffixes.extend([
                geburtsjahr[-2:],  # Letzte 2 Ziffern
                geburtsjahr  # Ganzes Jahr
            ])

        # === Hohe Konfidenz (0.8-0.9) - Sehr gaengige Muster ===

        # vorname.nachname (sehr haeufig)
        usernames.append((f"{vorname}.{nachname}", 0.9, "vorname.nachname"))
        usernames.append((f"{vorname}_{nachname}", 0.85, "vorname_nachname"))
        usernames.append((f"{vorname}{nachname}", 0.85, "vornamenachname"))

        # === Mittlere Konfidenz (0.6-0.8) - Gaengige Muster ===

        # Mit Initialen
        usernames.append((f"{v_initial}.{nachname}", 0.75, "initial.nachname"))
        usernames.append((f"{v_initial}{nachname}", 0.7, "initialnachname"))
        usernames.append((f"{vorname}.{n_initial}", 0.65, "vorname.initial"))

        # Verkuerzte Versionen
        if len(nachname) > 4:
            short_nachname = nachname[:5]
            usernames.append((f"{vorname}{short_nachname}", 0.7, "vorname+kurznachname"))
            usernames.append((f"{v_initial}.{short_nachname}", 0.65, "initial.kurznachname"))

        # Umgekehrt
        usernames.append((f"{nachname}.{vorname}", 0.65, "nachname.vorname"))
        usernames.append((f"{nachname}{vorname}", 0.6, "nachnamevorname"))

        # === Niedrigere Konfidenz (0.4-0.6) - Weniger gaengig ===

        # Mit Zahlen
        for suffix in self.common_suffixes:
            if suffix:
                usernames.append((f"{vorname}{nachname}{suffix}", 0.55, f"vornamenachname+{suffix}"))
                usernames.append((f"{vorname}.{nachname}{suffix}", 0.5, f"vorname.nachname+{suffix}"))

        # Mit Geburtsjahr
        if geburtsjahr:
            usernames.append((f"{vorname}{nachname}{geburtsjahr[-2:]}", 0.7, "vornamenachname+jahr2"))
            usernames.append((f"{vorname}.{nachname}{geburtsjahr[-2:]}", 0.65, "vorname.nachname+jahr2"))
            usernames.append((f"{vorname}{geburtsjahr[-2:]}", 0.5, "vorname+jahr2"))

        # Kreative Varianten
        usernames.append((f"{nachname[::-1]}{vorname[0]}", 0.3, "reversed_pattern"))

        # Doppelte Initialen
        usernames.append((f"{v_initial}{n_initial}", 0.4, "initialen"))
        usernames.append((f"{v_initial}.{n_initial}", 0.4, "initialen_punkt"))

        # Entferne Duplikate und sortiere nach Konfidenz
        seen = set()
        unique_usernames = []
        for username, conf, pattern in usernames:
            if username not in seen and len(username) >= 3:
                seen.add(username)
                unique_usernames.append((username, conf, pattern))

        # Sortiere nach Konfidenz (hoechste zuerst)
        unique_usernames.sort(key=lambda x: x[1], reverse=True)

        return unique_usernames

    def generate_for_platforms(self, vorname: str, nachname: str, platforms: List[str]) -> Dict[str, List[str]]:
        """
        Generiert plattformspezifische Benutzernamen

        Manche Plattformen haben spezielle Einschraenkungen:
        - Twitter: max 15 Zeichen
        - Instagram: max 30 Zeichen, nur a-z, 0-9, ., _

        Args:
            vorname: Vorname
            nachname: Nachname
            platforms: Liste der Plattformen

        Returns:
            Dictionary mit Plattform -> Benutzernamen
        """
        base_usernames = self._generate_usernames(vorname.lower(), nachname.lower())
        result = {}

        for platform in platforms:
            platform_usernames = []

            for username, conf, pattern in base_usernames:
                # Plattformspezifische Anpassungen
                if platform == 'twitter' and len(username) > 15:
                    continue
                if platform == 'instagram' and len(username) > 30:
                    continue

                # Entferne ungueltige Zeichen
                clean_username = ''.join(c for c in username if c.isalnum() or c in '._-')

                if clean_username:
                    platform_usernames.append(clean_username)

            result[platform] = platform_usernames[:20]  # Max 20 pro Plattform

        return result
