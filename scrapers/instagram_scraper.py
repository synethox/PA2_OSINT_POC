"""
Instagram Scraper Modul - Echte Implementation

Dieser Scraper verwendet Selenium um Instagram-Profile zu analysieren und
Informationen zu extrahieren:
- Anzeigename (Klarname)
- Biographie
- Follower/Following/Posts Zahlen
- Mentions (@username) in der Bio
- Hashtags in der Bio
- URLs in der Bio
- Mögliche Firmennamen

HINWEIS: Instagram hat strenge Anti-Scraping-Maßnahmen. Dieser Scraper
ist für autorisierte OSINT-Recherchen im Rahmen behördlicher Ermittlungen
konzipiert.
"""

import re
import random
import time
import logging
from typing import Dict, List, Any, Optional
from .base import BaseScraper, ScraperResult

logger = logging.getLogger('Scraper.Instagram')

# Optionale Imports für echtes Scraping
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    logger.warning("Selenium nicht installiert. Instagram Scraper läuft im Simulationsmodus.")


class InstagramScraper(BaseScraper):
    """
    Instagram Scraper

    Extrahiert Profilinformationen von Instagram-Profilen:
    - Klarname aus dem Displaynamen
    - Bio-Text mit Analyse auf Mentions, Hashtags, URLs
    - Verbindungen zu anderen Profilen
    - Mögliche Unternehmensverbindungen
    """

    def __init__(self):
        super().__init__('instagram')
        self.platform = 'Instagram'

        # Konfiguration
        self.headless = True
        self.timeout = 15
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]

    def requires(self) -> List[str]:
        """Benötigt Benutzernamen zum Suchen"""
        return ['usernames']

    def provides(self) -> List[str]:
        """Liefert verschiedene Datentypen"""
        return [
            'instagram_profile',
            'social_profile',
            'klarname',
            'mentioned_usernames',
            'company_name',
            'website_url'
        ]

    def optional_inputs(self) -> List[str]:
        """Optionale Eingaben für Konfidenz-Berechnung"""
        return ['vorname', 'nachname']

    def search(self, input_data: Dict[str, Any]) -> ScraperResult:
        """
        Sucht nach Instagram-Profilen und extrahiert Informationen

        Args:
            input_data: Muss 'usernames' Liste enthalten

        Returns:
            ScraperResult mit gefundenen Profilen und extrahierten Daten
        """
        result = ScraperResult(self.name)

        usernames = input_data.get('usernames', [])
        vorname = input_data.get('vorname', '')
        nachname = input_data.get('nachname', '')
        context = input_data.get('_context', {})

        if not usernames:
            result.status = 'error'
            result.error_message = 'Keine Benutzernamen zum Suchen angegeben'
            return result

        if not SELENIUM_AVAILABLE:
            # Fallback auf Simulation wenn Selenium nicht verfügbar
            return self._simulate_search(input_data)

        # Echte Suche mit Selenium
        driver = None
        try:
            driver = self._create_driver()

            for username in usernames[:10]:  # Max 10 Usernames pro Durchlauf
                try:
                    profile_data = self._scrape_profile(driver, username)

                    if profile_data:
                        # Hauptprofil hinzufügen
                        confidence = self._calculate_confidence(
                            profile_data, vorname, nachname, context, username
                        )

                        result.add_field(
                            field_type='social_profile',
                            value=f"instagram.com/{username}",
                            confidence=confidence,
                            details={
                                'platform': 'instagram',
                                'profile_url': f"https://instagram.com/{username}",
                                'username': username,
                                'display_name': profile_data.get('display_name', ''),
                                'bio': profile_data.get('bio', ''),
                                'followers': profile_data.get('followers', 0),
                                'following': profile_data.get('following', 0),
                                'posts': profile_data.get('posts', 0),
                                'is_private': profile_data.get('is_private', False),
                                'is_verified': profile_data.get('is_verified', False)
                            }
                        )

                        # Klarname extrahieren
                        if profile_data.get('display_name'):
                            result.add_field(
                                field_type='klarname',
                                value=profile_data['display_name'],
                                confidence=confidence * 0.8,
                                details={
                                    'source': f'instagram/{username}',
                                    'extracted_from': 'display_name'
                                }
                            )

                        # Mentions aus Bio extrahieren
                        for mention in profile_data.get('mentions', []):
                            result.add_field(
                                field_type='mentioned_usernames',
                                value=mention,
                                confidence=0.7,
                                details={
                                    'source': f'instagram/{username}',
                                    'context': 'bio_mention'
                                }
                            )

                        # URLs aus Bio
                        for url in profile_data.get('urls', []):
                            result.add_field(
                                field_type='website_url',
                                value=url,
                                confidence=0.8,
                                details={
                                    'source': f'instagram/{username}'
                                }
                            )

                        # Mögliche Firmennamen
                        known_companies = context.get('known_companies', set())
                        for company in profile_data.get('possible_companies', []):
                            # Höhere Konfidenz wenn Unternehmen bereits bekannt
                            company_confidence = 0.50
                            is_known = company.lower().strip() in known_companies
                            if is_known:
                                company_confidence = 0.80  # Bekanntes Unternehmen

                            result.add_field(
                                field_type='company_name',
                                value=company,
                                confidence=company_confidence,
                                details={
                                    'source': f'instagram/{username}',
                                    'extracted_from': 'bio',
                                    'is_known_company': is_known
                                }
                            )

                    # Pause zwischen Profilen
                    time.sleep(random.uniform(2, 5))

                except Exception as e:
                    self.logger.warning(f"Fehler bei Profil {username}: {str(e)}")
                    continue

            if result.fields_found:
                result.status = 'success'
            else:
                result.status = 'no_result'

        except Exception as e:
            result.status = 'error'
            result.error_message = str(e)
            self.logger.error(f"Instagram Scraper Fehler: {str(e)}")

        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass

        return result

    def _create_driver(self):
        """Erstellt einen konfigurierten Chrome WebDriver"""
        options = Options()

        if self.headless:
            options.add_argument('--headless=new')

        # Anti-Detection Maßnahmen
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument(f'--user-agent={random.choice(self.user_agents)}')

        # Experimentelle Optionen für bessere Tarnung
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)

        driver = webdriver.Chrome(options=options)

        # WebDriver-Erkennung umgehen
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            '''
        })

        return driver

    def _scrape_profile(self, driver, username: str) -> Optional[Dict[str, Any]]:
        """
        Scrapt ein einzelnes Instagram-Profil

        Args:
            driver: Selenium WebDriver
            username: Instagram-Benutzername

        Returns:
            Dictionary mit Profildaten oder None
        """
        profile_url = f"https://www.instagram.com/{username}/"

        try:
            driver.get(profile_url)

            # Warte auf Seitenladung
            WebDriverWait(driver, self.timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "header"))
            )

            # Kurze Pause für vollständiges Laden
            time.sleep(2)

            # Prüfe ob Profil existiert
            if "Page Not Found" in driver.title or "nicht gefunden" in driver.page_source.lower():
                self.logger.info(f"Profil {username} nicht gefunden")
                return None

            # Prüfe auf Login-Wand
            if "Login" in driver.title or "login" in driver.current_url:
                self.logger.warning("Instagram Login-Wand erkannt")

            profile_data = {
                'username': username,
                'display_name': '',
                'bio': '',
                'followers': 0,
                'following': 0,
                'posts': 0,
                'is_private': False,
                'is_verified': False,
                'mentions': [],
                'hashtags': [],
                'urls': [],
                'possible_companies': []
            }

            # Extrahiere Displayname
            try:
                name_selectors = [
                    "header section span",
                    "header h2",
                    "[data-testid='user-name']",
                    "header span[dir='auto']"
                ]

                for selector in name_selectors:
                    try:
                        elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in elements:
                            text = elem.text.strip()
                            if text and text != username and not text.startswith('@'):
                                profile_data['display_name'] = text
                                break
                        if profile_data['display_name']:
                            break
                    except:
                        continue

            except Exception as e:
                self.logger.debug(f"Konnte Displayname nicht extrahieren: {e}")

            # Extrahiere Bio
            try:
                bio_selectors = [
                    "header section div span",
                    "header section h1",
                    "[data-testid='user-bio']",
                    "header section > div > span"
                ]

                for selector in bio_selectors:
                    try:
                        elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in elements:
                            text = elem.text.strip()
                            if text and len(text) > 10 and not text.replace(',', '').replace('.', '').isdigit():
                                if text != profile_data['display_name']:
                                    profile_data['bio'] = text
                                    break
                        if profile_data['bio']:
                            break
                    except:
                        continue

            except Exception as e:
                self.logger.debug(f"Konnte Bio nicht extrahieren: {e}")

            # Extrahiere Statistiken
            try:
                stats = driver.find_elements(By.CSS_SELECTOR, "header section ul li")
                if len(stats) >= 3:
                    profile_data['posts'] = self._parse_number(stats[0].text)
                    profile_data['followers'] = self._parse_number(stats[1].text)
                    profile_data['following'] = self._parse_number(stats[2].text)
            except Exception as e:
                self.logger.debug(f"Konnte Statistiken nicht extrahieren: {e}")

            # Prüfe auf privates Profil
            try:
                page_source = driver.page_source.lower()
                profile_data['is_private'] = 'privates konto' in page_source or 'private account' in page_source
            except:
                pass

            # Prüfe auf Verifizierung
            try:
                verified_badge = driver.find_elements(By.CSS_SELECTOR, "[aria-label='Verified']")
                profile_data['is_verified'] = len(verified_badge) > 0
            except:
                pass

            # Analysiere Bio-Text
            if profile_data['bio']:
                bio_analysis = self._analyze_bio(profile_data['bio'])
                profile_data['mentions'] = bio_analysis['mentions']
                profile_data['hashtags'] = bio_analysis['hashtags']
                profile_data['urls'] = bio_analysis['urls']
                profile_data['possible_companies'] = bio_analysis['companies']

            return profile_data

        except TimeoutException:
            self.logger.warning(f"Timeout beim Laden von {username}")
            return None
        except Exception as e:
            self.logger.error(f"Fehler beim Scrapen von {username}: {str(e)}")
            return None

    def _parse_number(self, text: str) -> int:
        """Parst Instagram-Zahlenformate (z.B. '1,5K', '2M')"""
        try:
            text = text.lower().strip()
            match = re.search(r'([\d,.]+)\s*([kmb])?', text)
            if match:
                number = float(match.group(1).replace(',', '.').replace(' ', ''))
                multiplier = match.group(2)
                if multiplier == 'k':
                    number *= 1000
                elif multiplier == 'm':
                    number *= 1000000
                elif multiplier == 'b':
                    number *= 1000000000
                return int(number)
        except:
            pass
        return 0

    def _analyze_bio(self, bio: str) -> Dict[str, List[str]]:
        """
        Analysiert den Bio-Text auf relevante Informationen

        Args:
            bio: Der Bio-Text

        Returns:
            Dictionary mit extrahierten Informationen
        """
        result = {
            'mentions': [],
            'hashtags': [],
            'urls': [],
            'companies': []
        }

        # Mentions (@username)
        mentions = re.findall(r'@([A-Za-z0-9_.]+)', bio)
        result['mentions'] = list(set(mentions))

        # Hashtags
        hashtags = re.findall(r'#([A-Za-z0-9_]+)', bio)
        result['hashtags'] = list(set(hashtags))

        # URLs
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        urls = re.findall(url_pattern, bio)
        urls += re.findall(r'(?:www\.)?[a-zA-Z0-9][a-zA-Z0-9-]*\.[a-zA-Z]{2,}(?:/[^\s]*)?', bio)
        result['urls'] = list(set(urls))

        # Mögliche Firmennamen erkennen
        companies = []
        company_patterns = [
            r'(?:bei|at|@)\s+([A-Z][A-Za-z0-9\s&]+(?:GmbH|AG|UG|e\.K\.|Inc|LLC|Ltd))',
            r'([A-Z][A-Za-z0-9\s&]+(?:GmbH|AG|UG|e\.K\.|Inc|LLC|Ltd))',
            r'(?:CEO|Founder|Owner|Inhaber|Geschäftsführer)\s+(?:of|von|bei|@)?\s*([A-Z][A-Za-z0-9\s&]+)',
            r'([A-Z][A-Za-z]+\s+(?:Consulting|Solutions|Services|Agency|Studio|Media|Design|Tech))'
        ]

        for pattern in company_patterns:
            matches = re.findall(pattern, bio)
            companies.extend(matches)

        companies = [c.strip() for c in companies if len(c.strip()) > 2]
        result['companies'] = list(set(companies))

        return result

    def _calculate_confidence(self, profile_data: Dict, vorname: str, nachname: str,
                               context: Dict[str, Any] = None, username: str = '') -> float:
        """
        Berechnet Konfidenz mit Ground-Score + Modifikatoren

        Ground Score: 0.3 (Basis-Wahrscheinlichkeit dass Profil zur Person gehoert)

        Modifikatoren:
        - +0.35: Vor- und Nachname im Displaynamen
        - +0.20: Nur Nachname im Displaynamen
        - +0.10: Nur Vorname im Displaynamen
        - +0.15: Name in Bio gefunden
        - +0.20: Username auf anderer Plattform verifiziert (Cross-Platform)
        - +0.15: Bekanntes Unternehmen verlinkt
        - +0.10: Gleiche Stadt/Ort

        Args:
            profile_data: Extrahierte Profildaten
            vorname: Gesuchter Vorname
            nachname: Gesuchter Nachname
            context: Kontext mit bekannten Daten fuer Cross-Referenzierung
            username: Der Username dieses Profils

        Returns:
            Konfidenz zwischen 0.0 und 0.95
        """
        # Ground Score - Basis-Wahrscheinlichkeit
        confidence = 0.30

        if context is None:
            context = {}

        display_name = profile_data.get('display_name', '').lower()
        bio = profile_data.get('bio', '').lower()

        vorname_lower = vorname.lower().strip() if vorname else ''
        nachname_lower = nachname.lower().strip() if nachname else ''

        # === Modifikator: Namensabgleich im Displaynamen ===
        if vorname_lower and nachname_lower:
            if vorname_lower in display_name and nachname_lower in display_name:
                confidence += 0.35  # Beide Namen -> starkes Signal
                self.logger.debug(f"Name-Match: +0.35 (Vor- und Nachname in '{display_name}')")
            elif nachname_lower in display_name:
                confidence += 0.20  # Nachname allein
                self.logger.debug(f"Name-Match: +0.20 (Nachname in '{display_name}')")
            elif vorname_lower in display_name:
                confidence += 0.10  # Vorname allein
                self.logger.debug(f"Name-Match: +0.10 (Vorname in '{display_name}')")

        # === Modifikator: Name in Bio ===
        if vorname_lower and nachname_lower:
            if vorname_lower in bio and nachname_lower in bio:
                confidence += 0.15
                self.logger.debug(f"Bio-Match: +0.15 (Name in Bio)")
            elif nachname_lower in bio:
                confidence += 0.08
                self.logger.debug(f"Bio-Match: +0.08 (Nachname in Bio)")

        # === Modifikator: Cross-Platform Verifizierung ===
        known_usernames = context.get('known_usernames', {})
        if username and username in known_usernames:
            verified_platform = known_usernames[username]
            if verified_platform != 'instagram':
                confidence += 0.20
                self.logger.debug(f"Cross-Platform: +0.20 (verifiziert auf {verified_platform})")

        # === Modifikator: Bekanntes Unternehmen verlinkt ===
        known_companies = context.get('known_companies', set())
        found_companies = profile_data.get('possible_companies', [])

        for company in found_companies:
            company_lower = company.lower().strip()
            if company_lower in known_companies:
                confidence += 0.15
                self.logger.debug(f"Company-Match: +0.15 ('{company}' ist bekannt)")
                break  # Nur einmal zaehlen

        # === Modifikator: Ort-Abgleich (falls in Bio erwaehnt) ===
        wohnort = context.get('wohnort', '').lower()
        if wohnort and wohnort in bio:
            confidence += 0.10
            self.logger.debug(f"Ort-Match: +0.10 ('{wohnort}' in Bio)")

        # Begrenzen auf max 0.95
        final_confidence = min(confidence, 0.95)

        self.logger.info(
            f"Confidence fuer {username}: {final_confidence:.2f} "
            f"(Ground: 0.30, Modifikatoren: +{(final_confidence-0.30):.2f})"
        )

        return final_confidence

    def _simulate_search(self, input_data: Dict[str, Any]) -> ScraperResult:
        """
        Fallback-Simulation wenn Selenium nicht verfügbar ist
        """
        result = ScraperResult(self.name)

        usernames = input_data.get('usernames', [])
        vorname = input_data.get('vorname', '')
        nachname = input_data.get('nachname', '')

        time.sleep(random.uniform(2.0, 5.0))

        if random.random() < 0.6:
            for username in usernames[:3]:
                if random.random() < 0.4:
                    display_name = f"{vorname} {nachname}".title() if vorname and nachname else username

                    result.add_field(
                        field_type='social_profile',
                        value=f"instagram.com/{username}",
                        confidence=0.6 + random.uniform(0, 0.3),
                        details={
                            'platform': 'instagram',
                            'profile_url': f"https://instagram.com/{username}",
                            'username': username,
                            'display_name': display_name,
                            'bio': 'Simulierte Bio | Selenium nicht installiert',
                            'followers': random.randint(100, 5000),
                            'following': random.randint(100, 1000),
                            'posts': random.randint(10, 200),
                            'is_private': random.random() < 0.4,
                            'is_verified': False,
                            'simulation': True
                        }
                    )

            if result.fields_found:
                result.status = 'success'
            else:
                result.status = 'no_result'
        else:
            result.status = 'no_result'

        return result
