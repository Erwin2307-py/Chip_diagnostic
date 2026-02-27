═══════════════════════════════════════════════════════════════════════════════
GSA HIDDEN CONTROLS - DOKUMENTATIONS-ORDNER
═══════════════════════════════════════════════════════════════════════════════

Erstellt: 26.01.2026
Projekt: NovoScreen SNP Analysis Pipeline
Zweck: Zentrale Sammlung aller Dokumentationen zu GSA-24v3 Hidden Controls

═══════════════════════════════════════════════════════════════════════════════
📁 ORDNER-INHALT
═══════════════════════════════════════════════════════════════════════════════

Dieser Ordner enthält:
✓ Quellen-Dokumentation (Reverse Engineering)
✓ Offizielle Illumina-Ressourcen (Links & Downloads)
✓ Implementierungs-Code
✓ Konzept-Dokumentation
✓ Diese Index-Datei

Location: ./GSA_Hidden_Controls_Dokumentation/

═══════════════════════════════════════════════════════════════════════════════
📄 DATEIEN IN DIESEM ORDNER
═══════════════════════════════════════════════════════════════════════════════

1. README_ORDNER_INDEX.txt
   ------------------------
   ► DIESE DATEI - Übersicht über alle Dokumente
   Status: Index/Übersicht
   Zielgruppe: Alle Benutzer (Start hier!)


2. GSA_HIDDEN_CONTROLS_QUELLEN.txt
   --------------------------------
   ► HAUPTDOKUMENTATION - Wie wurden Hidden Controls entdeckt?

   Inhalt:
   - Anzahl der Hidden Controls (~86,430)
   - Herkunft (Reverse Engineering)
   - Abruf-Methode (IDAT-Analyse)
   - Kategorisierung (8 Kategorien)
   - Verwendung in Pipeline (Steps 23-25)
   - Limitationen & Unsicherheiten
   - Praktische Beispiele mit Code
   - Quick Reference

   Zielgruppe: Wissenschaftler, Entwickler
   Umfang: ~480 Zeilen
   Sprache: Deutsch


3. OFFIZIELLE_ILLUMINA_RESSOURCEN.txt
   -----------------------------------
   ► ILLUMINA DOKUMENTATIONEN - Wo finde ich offizielle Infos?

   Inhalt:
   - Illumina Data Sheets (Download-Links)
   - User Guides (Benutzerhandbücher)
   - Manifest-Dateien (GSA-24v3-0_A1.csv)
   - Control Probe Spezifikationen
   - IDAT File Format (Third-Party Tools)
   - GenomeStudio Software
   - Wissenschaftliche Publikationen
   - Download-Anleitungen
   - Wichtig: Erklärt, dass Hidden Controls NICHT dokumentiert sind!

   Zielgruppe: Alle Benutzer
   Umfang: ~400 Zeilen
   Sprache: Deutsch


4. gsa_hidden_controls_extractor.py
   ---------------------------------
   ► IMPLEMENTIERUNG - Python-Script zur Extraktion

   Funktion:
   - Lädt Manifest-Adressen
   - Extrahiert IDAT-Adressen (mepylome)
   - Berechnet Differenz → Hidden Controls
   - Kategorisiert in 8 Gruppen
   - Speichert JSON-Output

   Verwendung:
   ```bash
   python gsa_hidden_controls_extractor.py \
     --idat-dir ./idats \
     --manifest ./GSA-24v3-0_A1.csv \
     --output-dir ./output/hidden_controls
   ```

   Output:
   - gsa_hidden_controls.json (Kategorien)
   - gsa_hidden_intensities.json (Raw Data)

   Zielgruppe: Entwickler
   Umfang: 324 Zeilen Python
   Sprache: Code (EN), Kommentare (EN)


5. step18_advanced_reagent_detection.py
   ---------------------------------------
   ► VERWENDUNG - Reagenz-QC mit Hidden Controls

   Funktion:
   - Verwendet ~600 Negative Controls als Baseline
   - Erkennt fehlende Reagenzien (NOT PIPETTED)
   - Erkennt doppelt pipettierte Reagenzien
   - Überwacht 16 kritische Reagenzien:
     FMS, PM1, ATM, SML, EML, LX1/LX2, NaOH, MA1/MA2/MSM,
     PB1/PB2, RA1, XC3/XC4

   Verwendung in Pipeline: Step 24

   Output:
   - advanced_reagent_detection.json
   - advanced_reagent_detection.txt

   Zielgruppe: Entwickler, Lab-Techniker
   Umfang: 509 Zeilen Python
   Sprache: Code (EN), Kommentare (EN)


6. step25_pre_hybridization_qc.py
   --------------------------------
   ► VERWENDUNG - DNA-Qualitäts-Analyse

   Funktion:
   - Analysiert R-Werte (Total Intensity) für DNA-Qualität
   - Verwendet Hidden Controls für Baselines
   - Erkennt DNA-Degradation
   - Erkennt Aufreinigungsprobleme
   - Unterscheidet DNA-Fehler von Reagenz-Fehlern

   Verwendung in Pipeline: Step 25

   Output:
   - pre_hybridization_qc.json
   - pre_hybridization_qc_report.txt

   Zielgruppe: Entwickler, Lab-Techniker
   Umfang: ~450 Zeilen Python
   Sprache: Code (EN), Kommentare (EN)


7. PRE_HYBRIDIZATION_DETECTION_CONCEPT.md
   ----------------------------------------
   ► KONZEPT - DNA-Qualitäts-Erkennung BEFORE Hybridization

   Inhalt:
   - Problem-Definition (Mouthwash Kit, Aufreinigung)
   - Erkennungs-Strategien (R-Werte, Bisulfite, NP Controls)
   - Platten-Effekte (Muster-Analyse)
   - Mouthwash-spezifische Indikatoren
   - Implementierungs-Vorschläge
   - Output-Formate (JSON, Text)
   - Integration in Pipeline

   Status: Implementiert in step25_pre_hybridization_qc.py

   Zielgruppe: Wissenschaftler, Entwickler
   Umfang: 364 Zeilen Markdown
   Sprache: Deutsch

═══════════════════════════════════════════════════════════════════════════════
🔍 WO FINDE ICH WAS?
═══════════════════════════════════════════════════════════════════════════════

FRAGE: Wie wurden Hidden Controls entdeckt?
→ Siehe: GSA_HIDDEN_CONTROLS_QUELLEN.txt, Abschnitt 2

FRAGE: Wo kann ich offizielle Illumina-Dokumente downloaden?
→ Siehe: OFFIZIELLE_ILLUMINA_RESSOURCEN.txt, Abschnitt 4 & 6

FRAGE: Wie extrahiere ich Hidden Controls aus meinen IDAT-Dateien?
→ Siehe: gsa_hidden_controls_extractor.py (Code)
→ Siehe: GSA_HIDDEN_CONTROLS_QUELLEN.txt, Abschnitt 3

FRAGE: Wie verwende ich Hidden Controls für Reagenz-QC?
→ Siehe: step18_advanced_reagent_detection.py
→ Siehe: GSA_HIDDEN_CONTROLS_QUELLEN.txt, Abschnitt 4

FRAGE: Welche Tools brauche ich?
→ Siehe: OFFIZIELLE_ILLUMINA_RESSOURCEN.txt, Abschnitt 3 (mepylome)

FRAGE: Sind Hidden Controls offiziell dokumentiert?
→ NEIN! Siehe beide Haupt-Dokumente (mehrfach erwähnt)

FRAGE: Wie zitiere ich diese Arbeit?
→ Siehe unten: "Zitierung"

═══════════════════════════════════════════════════════════════════════════════
📊 VERWENDUNG IN DER PIPELINE
═══════════════════════════════════════════════════════════════════════════════

Die Hidden Controls werden in der NovoScreen Pipeline verwendet:

STEP 23: Hidden Controls Extraction
   Script: gsa_hidden_controls_extractor.py
   Output: hidden_controls/gsa_hidden_controls.json
   Funktion: Extrahiert ~86,430 Hidden Controls aus IDAT

STEP 24: Advanced Reagent Detection
   Script: step18_advanced_reagent_detection.py
   Input: Hidden Controls JSON (Step 23)
   Output: advanced_reagent_detection/
   Funktion: Verwendet ~600 Negative Controls für Reagenz-QC

STEP 25: Pre-Hybridization QC
   Script: step25_pre_hybridization_qc.py
   Input: Hidden Controls JSON (Step 23)
   Output: pre_hybridization_qc/
   Funktion: DNA-Qualität BEFORE Chip-Hybridization

Pipeline-Modus: --mode 3 (25-Step Full Diagnostics)

Orchestrator: run_analysis_with_diagnostics.py

═══════════════════════════════════════════════════════════════════════════════
🛠️ BENÖTIGTE SOFTWARE
═══════════════════════════════════════════════════════════════════════════════

Um die Hidden Controls selbst zu analysieren:

ERFORDERLICH:
- Python 3.11+
- mepylome Library: pip install mepylome
- numpy: pip install numpy==1.24.3
- pandas: pip install pandas==2.0.3

OPTIONAL:
- methylprep: pip install methylprep (Alternative zu mepylome)
- Docker: Für vollständige Pipeline

Siehe: ../Dockerfile für komplette Dependency-Liste

═══════════════════════════════════════════════════════════════════════════════
📚 EXTERNE RESSOURCEN
═══════════════════════════════════════════════════════════════════════════════

ILLUMINA OFFICIAL:
- Website: https://www.illumina.com/
- Support: https://support.illumina.com/
- Array Downloads: https://support.illumina.com/array/downloads.html

THIRD-PARTY TOOLS:
- mepylome GitHub: https://github.com/brj0/mepylome
- methylprep GitHub: https://github.com/FoxoTech/methylprep
- BeadArrayFiles: https://github.com/Illumina/BeadArrayFiles

WISSENSCHAFTLICHE LITERATUR:
- PubMed: https://pubmed.ncbi.nlm.nih.gov/
  Suche: "Global Screening Array Illumina"

═══════════════════════════════════════════════════════════════════════════════
⚠️ WICHTIGE HINWEISE
═══════════════════════════════════════════════════════════════════════════════

1. KEINE OFFIZIELLE DOKUMENTATION
   Die 86,430 Hidden Controls sind NICHT in offizieller Illumina-Dokumentation
   beschrieben. Sie wurden durch Reverse Engineering entdeckt.

2. HEURISTISCHE KATEGORISIERUNG
   Die 8 Kategorien (Negative, Fingerprinting, Sex, etc.) basieren auf
   statistischen Mustern, NICHT auf offizieller Illumina-Spezifikation.

3. ARRAY-SPEZIFISCH
   Diese Logik gilt für GSA-24v3. EPIC und 450K Arrays haben andere Hidden Controls.

4. NICHT ILLUMINA-VALIDIERT
   Die Interpretation der Hidden Controls ist NICHT durch Illumina validiert.
   Verwendung auf eigene Verantwortung für Forschungszwecke.

5. VERSION-ABHÄNGIGKEIT
   Bei GSA-Manifest-Updates können sich Zahlen ändern.

═══════════════════════════════════════════════════════════════════════════════
📖 ZITIERUNG
═══════════════════════════════════════════════════════════════════════════════

Wenn Sie diese Arbeit verwenden oder zitieren möchten:

Projekt: NovoScreen SNP Analysis Pipeline
Feature: GSA-24v3 Hidden Controls Discovery
Method: Reverse Engineering via IDAT-Manifest Differential Analysis
Tool: mepylome Library (IdatParser)
Date: Januar 2026

Suggested Citation:
"Hidden control probes (~86,430) were identified in GSA-24v3 IDAT files
through differential analysis (IDAT addresses minus documented manifest
probes) using the mepylome library. Probes were categorized based on
intensity patterns into 8 functional groups."

Code Repository: genome_studio_docker/gsa_hidden_controls_extractor.py

═══════════════════════════════════════════════════════════════════════════════
📧 KONTAKT & SUPPORT
═══════════════════════════════════════════════════════════════════════════════

Für Fragen zur Implementierung:
- Siehe: ../CLAUDE.md (Projekt-Dokumentation)
- Code: ../gsa_hidden_controls_extractor.py

Für Fragen zu Illumina-Produkten:
- Illumina Support: techsupport@illumina.com
- Support Portal: https://support.illumina.com/

Für wissenschaftliche Fragen:
- Konsultieren Sie die Literatur (PubMed, Google Scholar)
- Community: Bioinformatics Stack Exchange

═══════════════════════════════════════════════════════════════════════════════
🔄 UPDATES & VERSIONSHISTORIE
═══════════════════════════════════════════════════════════════════════════════

Version 1.0 (26.01.2026):
- Initiale Erstellung des Dokumentations-Ordners
- GSA_HIDDEN_CONTROLS_QUELLEN.txt
- OFFIZIELLE_ILLUMINA_RESSOURCEN.txt
- Code-Kopien (Extractor, Step18, Step25)
- Konzept-Dokumentation
- Dieser Index

Zukünftige Updates:
- Validierung mit mehr GSA-24v3 Datensätzen
- Vergleich mit anderen Array-Versionen (GSA v1, v2)
- Erweiterte Kategorisierungs-Algorithmen

═══════════════════════════════════════════════════════════════════════════════
✅ SCHNELLSTART
═══════════════════════════════════════════════════════════════════════════════

Für neue Benutzer - empfohlene Lesereihenfolge:

1. START: Dieser Index (README_ORDNER_INDEX.txt)
   → Übersicht verschaffen

2. QUELLEN: GSA_HIDDEN_CONTROLS_QUELLEN.txt
   → Verstehen, wie Hidden Controls entdeckt wurden

3. ILLUMINA: OFFIZIELLE_ILLUMINA_RESSOURCEN.txt
   → Offizielle Dokumentation downloaden

4. PRAXIS: gsa_hidden_controls_extractor.py
   → Code ansehen und ausprobieren

5. VERWENDUNG: step18_advanced_reagent_detection.py
   → Sehen, wie Hidden Controls verwendet werden

═══════════════════════════════════════════════════════════════════════════════
ENDE DER INDEX-DATEI
═══════════════════════════════════════════════════════════════════════════════

Letzte Aktualisierung: 26.01.2026
Ordner: ./GSA_Hidden_Controls_Dokumentation/
Projekt: NovoScreen SNP Analysis - genome_studio_docker

📁 Diesen Ordner teilen oder archivieren:
   Alle Dateien in diesem Ordner sind selbst-dokumentierend und können
   als Einheit weitergegeben werden.
