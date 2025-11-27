"""
OSINT Scraper Module

Dieses Paket enthaelt alle Scraper-Module fuer die Datenzugriffsschicht
des OSINT-Tools. Jeder Scraper implementiert die einheitliche Schnittstelle
der BaseScraper-Klasse.

Module:
- UsernameGenerator: Generiert potenzielle Benutzernamen aus Klarnamen
- InstagramScraper: Sucht nach Instagram-Profilen
- LinkedInScraper: Sucht nach LinkedIn-Profilen
- FacebookScraper: Sucht nach Facebook-Profilen
- TwitterScraper: Sucht nach Twitter/X-Profilen
- XingScraper: Sucht nach XING-Profilen
- EmailDiscoveryScraper: Sucht nach E-Mail-Adressen
- CompanyRegistryScraper: Sucht in Handelsregistern
"""

from .base import BaseScraper, DummyScraper, ScraperResult
from .username_generator import UsernameGenerator
from .instagram_scraper import InstagramScraper
from .linkedin_scraper import LinkedInScraper
from .facebook_scraper import FacebookScraper
from .twitter_scraper import TwitterScraper
from .xing_scraper import XingScraper
from .email_discovery_scraper import EmailDiscoveryScraper
from .company_registry_scraper import CompanyRegistryScraper

__all__ = [
    'BaseScraper',
    'DummyScraper',
    'ScraperResult',
    'UsernameGenerator',
    'InstagramScraper',
    'LinkedInScraper',
    'FacebookScraper',
    'TwitterScraper',
    'XingScraper',
    'EmailDiscoveryScraper',
    'CompanyRegistryScraper'
]
