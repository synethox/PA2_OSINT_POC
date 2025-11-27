# Proof of Concept

## Übersicht
Der Fahnderknecht ist ein web-basiertes Proof-of-Concept-Tool zur automatisierten Informationsbeschaffung aus öffentlich zugänglichen Quellen (Open Source Intelligence). Die Anwendung wurde im Rahmen einer akademischen Projektarbeit entwickelt und demonstriert verschiedene OSINT-Techniken und Web-Scraping-Methoden.

## Struktur
```
├── app.py
├── logic_layer.py
├── osint_mastery.py
├── scrapers/
│   ├── __init__.py
│   ├── base.py
│   ├── instagram_scraper.py
│   ├── facebook_scraper.py
│   ├── linkedin_scraper.py
│   ├── twitter_scraper.py
│   ├── xing_scraper.py
│   ├── company_registry_scraper.py
│   ├── email_discovery_scraper.py
│   └── username_generator.py
├── templates/                      
│   ├── base.html
│   ├── menu.html
│   ├── person_form.html
│   ├── business_form.html
│   ├── cases.html
│   ├── case_detail.html
│   └── thank_you.html
└── static/
    └── css/
        └── style.css
```

## Technologien
- Python 3.x
- Flask (Web-Framework)
- HTML/CSS
- Verschiedene Python-Bibliotheken für Web-Scraping

## Hinweise
Dieses Projekt wurde zu Bildungs- und Demonstrationszwecken erstellt. Die Nutzung von Web-Scraping-Tools unterliegt rechtlichen und ethischen Einschränkungen. Bitte beachten Sie die Nutzungsbedingungen der jeweiligen Plattformen und geltende Datenschutzbestimmungen.

## Akademischer Kontext
Dieses Repository enthält den vollständigen Quellcode zur zugehörigen Projektarbeit, die separat eingereicht wurde.
