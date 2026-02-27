#!/usr/bin/env python3
"""
Verifiziert und korrigiert alle Werte im Word-Dokument
gegen die offiziellen Werte aus dem Code.
"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path
import re

# =============================================================================
# OFFIZIELLE WERTE AUS DEM CODE (step3_snp_analyzer_lowmem.py)
# =============================================================================
OFFICIAL_VALUES = {
    # Genotyp-Grenzen
    "THRESHOLD_AA_AB": 0.30,
    "THRESHOLD_AB_BB": 0.70,

    # Cluster-Zentren
    "CLUSTER_AA": 0.0,
    "CLUSTER_AB": 0.5,
    "CLUSTER_BB": 1.0,

    # NC Boundary
    "NC_BOUNDARY_TOLERANCE": 0.005,

    # Shift Detection
    "AA_SHIFT_THRESHOLD": 0.30,
    "BB_SHIFT_THRESHOLD": 0.70,
    "AB_SHIFT_LOW": 0.30,
    "AB_SHIFT_HIGH": 0.70,

    # Cluster Separation
    "CLUSTER_SEP_THRESHOLD": 0.35,

    # GenCall/GenTrain
    "GENCALL_THRESHOLD": 0.15,
    "GENTRAIN_THRESHOLD": 0.70,

    # Call Rate
    "CALL_RATE_FAIL": 0.90,  # 90%
    "CALL_RATE_WARN": 0.95,  # 95%
}

# Beta-Bereiche für Genotypen
GENOTYPE_RANGES = {
    "AA": "0.0 - 0.30",
    "AB": "0.30 - 0.70",
    "BB": "0.70 - 1.0",
}

def load_document(doc_path):
    """Lädt das Word-Dokument."""
    return Document(doc_path)

def check_paragraph(para_text):
    """Prüft einen Paragraphen auf inkonsistente Werte."""
    issues = []

    # Prüfe Call Rate Werte
    # Korrekt: 95% für Warning, 90% für Fail
    if re.search(r'call\s*rate', para_text.lower()):
        # Suche nach falschen Prozentsätzen
        if '98%' in para_text and 'excellent' not in para_text.lower():
            # 98% ist ok für "excellent" Kategorie
            pass
        if '85%' in para_text:
            issues.append(f"Gefunden: 85% - sollte 90% sein für FAIL")

    # Prüfe Shift Thresholds
    if 'shift' in para_text.lower():
        # Korrekt: 0.30 und 0.70
        if '0.25' in para_text or '0.75' in para_text:
            issues.append("Gefunden: 0.25/0.75 - sollte 0.30/0.70 sein")
        if '0.15' in para_text and 'gencall' not in para_text.lower():
            issues.append("Gefunden: 0.15 als Shift-Threshold - sollte 0.30 sein")

    # Prüfe Beta-Bereiche
    if 'beta' in para_text.lower() or 'genotype' in para_text.lower():
        # Falsche Bereiche
        if '0.0-0.25' in para_text or '0.0 - 0.25' in para_text:
            issues.append("Gefunden: 0.0-0.25 für AA - sollte 0.0-0.30 sein")
        if '0.75-1.0' in para_text or '0.75 - 1.0' in para_text:
            issues.append("Gefunden: 0.75-1.0 für BB - sollte 0.70-1.0 sein")

    return issues

def check_table_cell(cell_text):
    """Prüft eine Tabellenzelle auf inkonsistente Werte."""
    issues = []
    text_lower = cell_text.lower().strip()

    # Bekannte falsche Werte
    wrong_values = {
        '0.25': '0.30',
        '0.75': '0.70',
        '85%': '90%',
        '<0.85': '<0.90',
        '>0.85': '>0.90',
    }

    for wrong, correct in wrong_values.items():
        if wrong in cell_text:
            # Kontext prüfen
            if '0.25' in cell_text and 'theta' not in text_lower:
                continue
            issues.append(f"'{wrong}' sollte '{correct}' sein")

    return issues

def analyze_document(doc):
    """Analysiert das gesamte Dokument auf Inkonsistenzen."""
    print("="*70)
    print("DOKUMENTANALYSE - Suche nach inkonsistenten Werten")
    print("="*70)
    print()

    all_issues = []

    # Paragraphen prüfen
    print("Prüfe Paragraphen...")
    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        if text:
            issues = check_paragraph(text)
            if issues:
                all_issues.append({
                    'type': 'paragraph',
                    'index': i,
                    'text': text[:100] + '...' if len(text) > 100 else text,
                    'issues': issues
                })

    # Tabellen prüfen
    print("Prüfe Tabellen...")
    for t_idx, table in enumerate(doc.tables):
        for r_idx, row in enumerate(table.rows):
            for c_idx, cell in enumerate(row.cells):
                cell_text = cell.text.strip()
                if cell_text:
                    issues = check_table_cell(cell_text)
                    if issues:
                        all_issues.append({
                            'type': 'table',
                            'table_index': t_idx,
                            'row': r_idx,
                            'col': c_idx,
                            'text': cell_text,
                            'issues': issues
                        })

    return all_issues

def print_value_summary(doc):
    """Gibt eine Zusammenfassung aller gefundenen Werte aus."""
    print()
    print("="*70)
    print("GEFUNDENE WERTE IM DOKUMENT")
    print("="*70)

    # Sammle alle relevanten Werte
    found_values = {
        'call_rate_percentages': set(),
        'beta_thresholds': set(),
        'shift_thresholds': set(),
        'gencall_values': set(),
    }

    all_text = ""
    for para in doc.paragraphs:
        all_text += para.text + "\n"
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                all_text += cell.text + "\n"

    # Extrahiere Prozentsätze bei Call Rate
    call_rate_matches = re.findall(r'(\d{2,3})%', all_text)
    for match in call_rate_matches:
        val = int(match)
        if 80 <= val <= 100:
            found_values['call_rate_percentages'].add(val)

    # Extrahiere Dezimalwerte
    decimal_matches = re.findall(r'0\.\d{1,2}', all_text)
    for match in decimal_matches:
        val = float(match)
        if 0.1 <= val <= 0.9:
            found_values['beta_thresholds'].add(val)

    print("\nGefundene Call Rate Prozentsätze:", sorted(found_values['call_rate_percentages']))
    print("Gefundene Beta/Theta Thresholds:", sorted(found_values['beta_thresholds']))

    print()
    print("OFFIZIELLE WERTE (aus Code):")
    print("-" * 40)
    print(f"  Call Rate FAIL:    < {OFFICIAL_VALUES['CALL_RATE_FAIL']*100:.0f}%")
    print(f"  Call Rate WARNING: < {OFFICIAL_VALUES['CALL_RATE_WARN']*100:.0f}%")
    print(f"  AA Range:          0.0 - {OFFICIAL_VALUES['THRESHOLD_AA_AB']}")
    print(f"  AB Range:          {OFFICIAL_VALUES['THRESHOLD_AA_AB']} - {OFFICIAL_VALUES['THRESHOLD_AB_BB']}")
    print(f"  BB Range:          {OFFICIAL_VALUES['THRESHOLD_AB_BB']} - 1.0")
    print(f"  Shift AA:          > {OFFICIAL_VALUES['AA_SHIFT_THRESHOLD']}")
    print(f"  Shift BB:          < {OFFICIAL_VALUES['BB_SHIFT_THRESHOLD']}")
    print(f"  GenCall Threshold: {OFFICIAL_VALUES['GENCALL_THRESHOLD']}")

def verify_key_tables(doc):
    """Verifiziert die wichtigsten Tabellen."""
    print()
    print("="*70)
    print("VERIFIZIERUNG WICHTIGER TABELLEN")
    print("="*70)

    critical_checks = []

    for t_idx, table in enumerate(doc.tables):
        # Erste Zeile als Header
        if len(table.rows) > 0:
            header_text = " | ".join([cell.text.strip() for cell in table.rows[0].cells])

            # Genotyp-Tabelle (Beta-Bereiche)
            if 'beta' in header_text.lower() or 'genotype' in header_text.lower():
                print(f"\n[TABLE {t_idx+1}] Genotyp/Beta-Tabelle gefunden:")
                for row in table.rows:
                    row_text = " | ".join([cell.text.strip() for cell in row.cells])
                    print(f"  {sanitize_text(row_text)}")

                    # Prüfe auf korrekte Werte
                    if '0.3' in row_text or '0.30' in row_text:
                        if '0.0' in row_text and ('AA' in row_text or 'homozygot' in row_text.lower()):
                            critical_checks.append(("TABLE " + str(t_idx+1), "AA Range", "OK: 0.0-0.30"))
                    if '0.7' in row_text or '0.70' in row_text:
                        if '1.0' in row_text and ('BB' in row_text or 'homozygot' in row_text.lower()):
                            critical_checks.append(("TABLE " + str(t_idx+1), "BB Range", "OK: 0.70-1.0"))

            # Call Rate Tabelle
            if 'call' in header_text.lower() and 'rate' in header_text.lower():
                print(f"\n[TABLE {t_idx+1}] Call Rate Tabelle gefunden:")
                for row in table.rows:
                    row_text = " | ".join([cell.text.strip() for cell in row.cells])
                    print(f"  {sanitize_text(row_text)}")

                    # Prüfe Thresholds
                    if '95%' in row_text or '95' in row_text:
                        critical_checks.append(("TABLE " + str(t_idx+1), "95% Threshold", "VORHANDEN"))
                    if '90%' in row_text or '90' in row_text:
                        critical_checks.append(("TABLE " + str(t_idx+1), "90% Threshold", "VORHANDEN"))

            # Shift Tabelle
            if 'shift' in header_text.lower():
                print(f"\n[TABLE {t_idx+1}] Shift-Tabelle gefunden:")
                for row in table.rows:
                    row_text = " | ".join([cell.text.strip() for cell in row.cells])
                    print(f"  {sanitize_text(row_text)}")

    print()
    print("-" * 70)
    print("KRITISCHE PRÜFUNGEN:")
    for check in critical_checks:
        print(f"  {check[0]}: {check[1]} = {check[2]}")

    return critical_checks

def create_verification_report(doc, output_path):
    """Erstellt einen detaillierten Verifizierungsbericht."""

    # Analyse durchführen
    issues = analyze_document(doc)

    # Zusammenfassung ausgeben
    print_value_summary(doc)

    # Wichtige Tabellen verifizieren
    verify_key_tables(doc)

    # Ergebnis
    print()
    print("="*70)
    print("VERIFIZIERUNGSERGEBNIS")
    print("="*70)

    if issues:
        print(f"\n⚠️  {len(issues)} potentielle Inkonsistenzen gefunden:")
        for issue in issues:
            print(f"\n  [{issue['type'].upper()}]")
            if issue['type'] == 'paragraph':
                print(f"    Text: {issue['text']}")
            else:
                print(f"    Tabelle {issue['table_index']+1}, Zeile {issue['row']+1}, Spalte {issue['col']+1}")
                print(f"    Text: {issue['text']}")
            for i in issue['issues']:
                print(f"    → {i}")
    else:
        print("\n✅ Keine offensichtlichen Inkonsistenzen gefunden!")

    print()
    print("="*70)
    print("ZUSAMMENFASSUNG DER KORREKTEN WERTE")
    print("="*70)
    print("""
Die folgenden Werte sind die offiziellen, korrekten Werte:

GENOTYP-BEREICHE (Beta/Theta):
┌─────────────┬────────────────┬───────────────────────┐
│ Genotype    │ Beta Range     │ Bedeutung             │
├─────────────┼────────────────┼───────────────────────┤
│ AA (0/0)    │ 0.00 - 0.30    │ Homozygot Reference   │
│ AB (0/1)    │ 0.30 - 0.70    │ Heterozygot           │
│ BB (1/1)    │ 0.70 - 1.00    │ Homozygot Variant     │
│ NC (./.)    │ Grenzbereich   │ No Call               │
└─────────────┴────────────────┴───────────────────────┘

CALL RATE SCHWELLENWERTE:
┌─────────────┬────────────────┬───────────────────────┐
│ Status      │ Call Rate      │ Aktion                │
├─────────────┼────────────────┼───────────────────────┤
│ EXCELLENT   │ ≥ 98%          │ Sehr gute Qualität    │
│ PASS        │ ≥ 95%          │ Akzeptabel            │
│ WARNING     │ 90% - 95%      │ Überprüfung nötig     │
│ FAIL        │ < 90%          │ Sample ausschließen   │
└─────────────┴────────────────┴───────────────────────┘

SHIFT DETECTION THRESHOLDS:
┌─────────────┬────────────────┬───────────────────────┐
│ Genotype    │ Shifted wenn   │ Bedeutung             │
├─────────────┼────────────────┼───────────────────────┤
│ AA          │ Theta > 0.30   │ Cluster zu weit rechts│
│ BB          │ Theta < 0.70   │ Cluster zu weit links │
│ AB          │ < 0.30 or >0.70│ Außerhalb Mitte       │
└─────────────┴────────────────┴───────────────────────┘

WEITERE THRESHOLDS:
- GenCall Score: ≥ 0.15 für validen Call
- GenTrain Score: ≥ 0.70 für gute Cluster
- Cluster Separation: ≥ 0.35 für getrennte Cluster
- NC Boundary Tolerance: ±0.005 (0.5%)
""")

def sanitize_text(text):
    """Entfernt nicht-druckbare Unicode-Zeichen für Windows-Konsole."""
    # Ersetze Emojis und spezielle Unicode-Zeichen
    replacements = {
        '\u2705': '[OK]',      # Grünes Häkchen
        '\u274c': '[X]',       # Rotes X
        '\u26a0': '[!]',       # Warnung
        '\u2713': '[v]',       # Checkmark
        '\u2717': '[x]',       # X mark
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    # Entferne alle anderen nicht-ASCII Zeichen
    return ''.join(c if ord(c) < 128 else '?' for c in text)

def main():
    import sys
    import io

    # Setze UTF-8 Output
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    doc_path = Path(r"C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\genome_studio_docker\NOVOSCREEN_COMPLETE_GUIDE_ENGLISH_V2.docx")

    if not doc_path.exists():
        print(f"FEHLER: Dokument nicht gefunden: {doc_path}")
        return

    print(f"Lade Dokument: {doc_path.name}")
    doc = load_document(doc_path)

    print(f"Dokument geladen: {len(doc.paragraphs)} Paragraphen, {len(doc.tables)} Tabellen")

    # Verifizierungsbericht erstellen
    create_verification_report(doc, doc_path.parent / "verification_report.txt")

if __name__ == "__main__":
    main()
