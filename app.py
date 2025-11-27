"""
Flask App - Integration mit OSINT Mastery System
"""

from flask import Flask, render_template, request, redirect, url_for, jsonify
import json
import os
import threading
from datetime import datetime
from pathlib import Path

# Import Mastery System
import sys
sys.path.insert(0, os.path.dirname(__file__))
from osint_mastery import OSINTMastery, CaseStatus

app = Flask(__name__)

# Initialisiere Mastery
mastery = OSINTMastery()

# ============= ROUTES =============

@app.route('/')
def menu():
    return render_template('menu.html')

@app.route('/new/person')
def new_person():
    return render_template('person_form.html')

@app.route('/new/business')
def new_business():
    return render_template('business_form.html')

@app.route('/submit/person', methods=['POST'])
def submit_person():
    """Verarbeitet neuen Personen-Fall"""
    # Extract emails
    emails = []
    i = 1
    while True:
        email = request.form.get(f'email_{i}')
        if email is None:
            break
        if email:
            emails.append(email)
        i += 1

    # Extract social media profiles
    social_media = []
    i = 1
    while True:
        platform = request.form.get(f'social_platform_{i}')
        if platform is None:
            break
        username = request.form.get(f'social_username_{i}')
        if platform and username:
            social_media.append({
                'platform': platform,
                'username': username
            })
        i += 1

    data = {
        'type': 'person',
        'timestamp': datetime.now().isoformat(),
        'persoenliche_daten': {
            'vorname': request.form.get('vorname'),
            'nachname': request.form.get('nachname'),
            'wohnort': request.form.get('wohnort'),
            'geburtsjahr': request.form.get('geburtsjahr')
        },
        'kontaktdaten': {
            'emails': emails
        },
        'social_media': social_media
    }
    
    # Erstelle Case-ID
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    vorname = request.form.get('vorname', 'unbekannt')
    nachname = request.form.get('nachname', 'unbekannt')
    case_id = f"{timestamp}_person_{vorname}_{nachname}"
    
    # Starte Mastery asynchron
    def process_case():
        mastery.process_new_case(case_id, 'person', data)
    
    threading.Thread(target=process_case, daemon=True).start()
    
    return render_template('thank_you.html', case_id=case_id, case_type='person')

@app.route('/submit/business', methods=['POST'])
def submit_business():
    """Verarbeitet neuen Unternehmens-Fall"""
    # Extract owners
    owners = []
    i = 1
    while True:
        name = request.form.get(f'owner_name_{i}')
        if name is None:
            break
        if name:
            owners.append({
                'name': name,
                'role': request.form.get(f'owner_role_{i}', '')
            })
        i += 1
    
    # Extract social media profiles
    social_media = {}
    for platform in ['linkedin', 'xing', 'facebook', 'instagram', 'twitter']:
        value = request.form.get(f'social_{platform}')
        if value:
            social_media[platform] = value

    data = {
        'type': 'business',
        'timestamp': datetime.now().isoformat(),
        'company_info': {
            'name': request.form.get('company_name'),
            'legal_form': request.form.get('legal_form'),
            'industry': request.form.get('industry'),
            'location': request.form.get('location'),
            'website': request.form.get('website'),
            'description': request.form.get('description')
        },
        'social_media': social_media,
        'owners': owners
    }
    
    # Erstelle Case-ID
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    company_name = request.form.get('company_name', 'unbekannt').replace(' ', '_')
    case_id = f"{timestamp}_business_{company_name}"
    
    # Starte Mastery asynchron
    def process_case():
        mastery.process_new_case(case_id, 'business', data)
    
    threading.Thread(target=process_case, daemon=True).start()
    
    return render_template('thank_you.html', case_id=case_id, case_type='business')

@app.route('/cases')
def cases():
    """Zeigt alle Fälle"""
    all_cases = []
    person_cases = []
    business_cases = []
    
    # Lade Personen-Fälle
    persons_dir = Path("osint_data/persons")
    if persons_dir.exists():
        for case_folder in persons_dir.iterdir():
            if case_folder.is_dir():
                try:
                    # Lade case_data.json
                    case_data_file = case_folder / "case_data.json"
                    with open(case_data_file, 'r', encoding='utf-8') as f:
                        case_data = json.load(f)
                    
                    # Lade status.json
                    status_file = case_folder / "status.json"
                    status_data = {'status': 'unknown'}
                    if status_file.exists():
                        with open(status_file, 'r', encoding='utf-8') as f:
                            status_data = json.load(f)
                    
                    # Status-Text
                    status_map = {
                        'pending': 'Ausstehend',
                        'in_progress': 'In Bearbeitung',
                        'completed': 'Abgeschlossen',
                        'error': 'Fehler',
                        'unknown': 'Unbekannt'
                    }
                    
                    data = case_data['data']
                    pers_daten = data.get('persoenliche_daten', {})
                    
                    # Erste E-Mail
                    emails = data.get('kontaktdaten', {}).get('emails', [])
                    email_display = emails[0] if emails else '-'
                    
                    case = {
                        'type': 'person',
                        'type_label': 'Person',
                        'case_id': case_folder.name,
                        'timestamp': case_data.get('created_at', 'Unbekannt'),
                        'display_name': f"{pers_daten.get('vorname', '')} {pers_daten.get('nachname', '')}",
                        'wohnort': pers_daten.get('wohnort', '-'),
                        'email': email_display,
                        'status': status_data.get('status', 'unknown'),
                        'status_text': status_map.get(status_data.get('status'), 'Unbekannt')
                    }
                    person_cases.append(case)
                    all_cases.append(case)
                except Exception as e:
                    print(f"Error loading person case {case_folder.name}: {e}")
    
    # Lade Business-Fälle
    business_dir = Path("osint_data/businesses")
    if business_dir.exists():
        for case_folder in business_dir.iterdir():
            if case_folder.is_dir():
                try:
                    # Lade case_data.json
                    case_data_file = case_folder / "case_data.json"
                    with open(case_data_file, 'r', encoding='utf-8') as f:
                        case_data = json.load(f)
                    
                    # Lade status.json
                    status_file = case_folder / "status.json"
                    status_data = {'status': 'unknown'}
                    if status_file.exists():
                        with open(status_file, 'r', encoding='utf-8') as f:
                            status_data = json.load(f)
                    
                    # Status-Text
                    status_map = {
                        'pending': 'Ausstehend',
                        'in_progress': 'In Bearbeitung',
                        'completed': 'Abgeschlossen',
                        'error': 'Fehler',
                        'unknown': 'Unbekannt'
                    }
                    
                    data = case_data['data']
                    company_info = data.get('company_info', {})
                    
                    case = {
                        'type': 'business',
                        'type_label': 'Unternehmen',
                        'case_id': case_folder.name,
                        'timestamp': case_data.get('created_at', 'Unbekannt'),
                        'display_name': company_info.get('name', 'Unbekannt'),
                        'legal_form': company_info.get('legal_form', '-'),
                        'location': company_info.get('location', '-'),
                        'status': status_data.get('status', 'unknown'),
                        'status_text': status_map.get(status_data.get('status'), 'Unbekannt')
                    }
                    business_cases.append(case)
                    all_cases.append(case)
                except Exception as e:
                    print(f"Error loading business case {case_folder.name}: {e}")
    
    # Sortiere nach Timestamp
    all_cases.sort(key=lambda x: x['timestamp'], reverse=True)
    person_cases.sort(key=lambda x: x['timestamp'], reverse=True)
    business_cases.sort(key=lambda x: x['timestamp'], reverse=True)
    
    return render_template('cases.html',
                         all_cases=all_cases,
                         person_cases=person_cases,
                         business_cases=business_cases)

@app.route('/case/<case_type>/<case_id>')
def case_detail(case_type, case_id):
    """Zeigt Fall-Details"""
    if case_type == 'person':
        case_folder = Path("osint_data/persons") / case_id
    elif case_type == 'business':
        case_folder = Path("osint_data/businesses") / case_id
    else:
        return "Invalid case type", 404
    
    if not case_folder.exists():
        return "Case not found", 404
    
    try:
        # Lade case_data.json
        case_data_file = case_folder / "case_data.json"
        with open(case_data_file, 'r', encoding='utf-8') as f:
            case_data = json.load(f)
        
        # Lade status.json
        status_file = case_folder / "status.json"
        status_data = {'status': 'unknown', 'message': ''}
        if status_file.exists():
            with open(status_file, 'r', encoding='utf-8') as f:
                status_data = json.load(f)
        
        # Lade Scraper-Ergebnisse
        scrapers_dir = case_folder / "scrapers"
        scraper_results = []
        if scrapers_dir.exists():
            for result_file in scrapers_dir.glob("*.json"):
                if '_input' not in result_file.name:
                    with open(result_file, 'r', encoding='utf-8') as f:
                        result = json.load(f)
                        scraper_results.append({
                            'name': result_file.stem,
                            'status': result.get('status', 'unknown'),
                            'fields_found': result.get('fields_found', []),
                            'timestamp': result.get('timestamp', '')
                        })
        
        # Prüfe ob Final Report existiert
        final_report_file = case_folder / "final_report.json"
        final_report = None
        if final_report_file.exists():
            with open(final_report_file, 'r', encoding='utf-8') as f:
                final_report = json.load(f)
        
        # Builder Log
        builder_log = ""
        builder_log_file = case_folder / "builder_log.txt"
        if builder_log_file.exists():
            with open(builder_log_file, 'r', encoding='utf-8') as f:
                builder_log = f.read()
        
        # Status-Text
        status_map = {
            'pending': 'Ausstehend',
            'in_progress': 'In Bearbeitung',
            'completed': 'Abgeschlossen',
            'error': 'Fehler',
            'unknown': 'Unbekannt'
        }
        
        return render_template('case_detail.html',
                             case_type=case_type,
                             case_id=case_id,
                             case_data=case_data,
                             data=case_data.get('data', {}),
                             status=status_data.get('status'),
                             status_text=status_map.get(status_data.get('status'), 'Unbekannt'),
                             status_message=status_data.get('message', ''),
                             scraper_results=scraper_results,
                             final_report=final_report,
                             builder_log=builder_log)
    except Exception as e:
        return f"Error loading case: {e}", 500

@app.route('/api/case/<case_type>/<case_id>/status')
def api_case_status(case_type, case_id):
    """API Endpoint für Fall-Status (für Live-Updates)"""
    if case_type == 'person':
        case_folder = Path("osint_data/persons") / case_id
    elif case_type == 'business':
        case_folder = Path("osint_data/businesses") / case_id
    else:
        return jsonify({'error': 'Invalid case type'}), 404
    
    if not case_folder.exists():
        return jsonify({'error': 'Case not found'}), 404
    
    status_file = case_folder / "status.json"
    if status_file.exists():
        with open(status_file, 'r', encoding='utf-8') as f:
            status_data = json.load(f)
        return jsonify(status_data)
    
    return jsonify({'status': 'unknown'})

@app.route('/delete/<case_type>/<case_id>', methods=['POST'])
def delete_case(case_type, case_id):
    """Löscht einen Fall"""
    import shutil
    
    try:
        if case_type == 'person':
            case_folder = Path("osint_data/persons") / case_id
        elif case_type == 'business':
            case_folder = Path("osint_data/businesses") / case_id
        else:
            return jsonify({'success': False, 'error': 'Invalid case type'}), 400
        
        if not case_folder.exists():
            return jsonify({'success': False, 'error': 'Case not found'}), 404
        
        # Lösche Ordner
        shutil.rmtree(case_folder)
        
        return jsonify({'success': True, 'message': 'Case deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 50)
    print("OSINT Tool Server gestartet")
    print("=" * 50)
    print("Mastery System: Aktiv")
    print("Personen-Daten: osint_data/persons")
    print("Unternehmens-Daten: osint_data/businesses")
    print("Öffne im Browser: http://127.0.0.1:5000")
    print("Beenden mit: Strg+C")
    print("=" * 50)
    app.run(debug=True, host='127.0.0.1', port=5000)