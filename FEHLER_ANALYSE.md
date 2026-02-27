# Fehler-Analyse der Diagnostics (Port 5003)

## Status: Analysis FAILED (85% Progress, Exit Code 1)

---

## FEHLER-ÜBERSICHT

### ✅ Schritt 1-5: Erfolgreich
- Manifest Preprocessing
- IDAT Extraction
- SNP Analysis
- Report Generation
- Shift Analysis

### ⚠️ Schritt 6/8: TEILWEISE ERFOLGREICH (Comprehensive Diagnostics)

**Status:** Completed mit massiven Warnings

**Probleme:**

1. **RuntimeWarning: Division durch Null (HWE Chi-Square Test)**
   - Datei: `comprehensive_snp_diagnostics.py:499-500`
   - Ursache: Hardy-Weinberg Equilibrium Test mit `e_ab = 0` oder `e_bb = 0`
   - Auswirkung: Hunderte Warnings, aber Analyse läuft weiter
   - Ergebnis: HWE violations (p<0.001): 61/500 ✅

2. **CNV Analysis Returned 0 Candidates**
   - CNV candidates identified: 0
   - Möglicherweise funktioniert die CNV-Detection nicht richtig
   - ODER: Keine CNVs in den Daten vorhanden

3. **Hohe Anzahl problematischer Probes**
   - Problematic probes: 179793/712629 (25.2%)
   - Locus-specific shifts: 179793 probes
   - Muss überprüft werden, ob das erwartbar ist

4. **Sample quality issues: 8 samples**
   - 8 von vermutlich 24 Samples haben Qualitätsprobleme
   - 33% der Samples problematisch

**Output:**
- ✅ diagnostic_report.json erstellt
- ✅ diagnostic_report.txt erstellt
- ✅ Diagnostics Complete

### ❌ Schritt 7/8: FEHLER (Shift Cause Analysis)

**Fehler:**
```
usage: shift_cause_analyzer.py [-h] --results RESULTS --output-dir OUTPUT_DIR
shift_cause_analyzer.py: error: the following arguments are required: --results
```

**Ursache:**
- `shift_cause_analyzer.py` wird aufgerufen ohne `--results` Parameter
- Pipeline Orchestrator übergibt die Parameter nicht korrekt

**Exit Code:** 2 (argparse error)

### ❌ Schritt 8/8: NICHT AUSGEFÜHRT

Wegen Fehler in Schritt 7 wurde Schritt 8 nicht mehr ausgeführt.

---

## DETAILLIERTE FEHLER

### Fehler 1: Division durch Null (HWE Test)

**Datei:** `comprehensive_snp_diagnostics.py`
**Zeilen:** 498-500

**Code:**
```python
chi2 = ((n_aa - e_aa)**2 / e_aa +
        (n_ab - e_ab)**2 / e_ab +
        (n_bb - e_bb)**2 / e_bb)
```

**Problem:**
- Wenn alle Proben den gleichen Genotyp haben (z.B. alle AA):
  - `e_ab = total * 2*p*q = 0` (weil q=0)
  - `e_bb = total * q**2 = 0` (weil q=0)
  - Division durch 0 → RuntimeWarning

**Häufigkeit:** ~25 Warnungen (für 500 getestete Probes)

**Fix:**
```python
# Skip if any expected count is too low
if e_aa < 5 or e_ab < 5 or e_bb < 5:
    continue

chi2 = ((n_aa - e_aa)**2 / e_aa +
        (n_ab - e_ab)**2 / e_ab +
        (n_bb - e_bb)**2 / e_bb)
```

**Priorität:** NIEDRIG (nur Warnings, Analyse läuft weiter)

---

### Fehler 2: CNV Analysis findet 0 Kandidaten

**Datei:** `comprehensive_snp_diagnostics.py`
**Zeile:** ~CNV context analysis

**Log:**
```
[6/8] CNV context analysis...
  Analyzing CNV context using shift patterns...
  CNV candidates identified: 0
```

**Mögliche Ursachen:**

1. **Keine CNVs in den Daten** (biologisch möglich)
2. **CNV-Detection-Logik zu strikt** (Thresholds zu hoch)
3. **Fehlende Daten** (keine Intensitätswerte verfügbar)
4. **Bug in der CNV-Detection**

**Zu prüfen:**
- `comprehensive_snp_diagnostics.py`: CNV detection code
- Benötigt die CNV-Detection zusätzliche Daten (Intensitäten)?
- Sind die Thresholds korrekt?

**Priorität:** MITTEL (CNV-Feature sollte funktionieren)

---

### Fehler 3: Fehlende --results Parameter (Schritt 7)

**Datei:** Pipeline Orchestrator (vermutlich `run_analysis_with_diagnostics.py`)
**Fehler:** `shift_cause_analyzer.py` wird falsch aufgerufen

**Erwarteter Aufruf:**
```python
subprocess.run([
    'python', '/analysis/shift_cause_analyzer.py',
    '--results', '/data/output/snp_results.csv',  # FEHLT!
    '--output-dir', '/data/output/shift_cause_analysis'
])
```

**Aktueller Aufruf:**
```python
subprocess.run([
    'python', '/analysis/shift_cause_analyzer.py',
    '--output-dir', '/data/output/shift_cause_analysis'
])
```

**Zu prüfen:**
- `run_analysis_with_diagnostics.py`: Schritt 7 Aufruf
- Oder: `pipeline_orchestrator.py` (falls verwendet)

**Priorität:** HOCH (Schritt 7 schlägt komplett fehl)

---

## ZUSAMMENFASSUNG DER FIXES

### Fix 1: Division durch Null (HWE Test)

**Datei:** `comprehensive_snp_diagnostics.py:495`

**VORHER:**
```python
# Expected counts under HWE
e_aa = total * p**2
e_ab = total * 2*p*q
e_bb = total * q**2

# Chi-square test
try:
    chi2 = ((n_aa - e_aa)**2 / e_aa +
            (n_ab - e_ab)**2 / e_ab +
            (n_bb - e_bb)**2 / e_bb)
```

**NACHHER:**
```python
# Expected counts under HWE
e_aa = total * p**2
e_ab = total * 2*p*q
e_bb = total * q**2

# Skip if any expected count is too low (< 5 is standard for chi-square)
if e_aa < 5 or e_ab < 5 or e_bb < 5:
    continue

# Chi-square test
try:
    chi2 = ((n_aa - e_aa)**2 / e_aa +
            (n_ab - e_ab)**2 / e_ab +
            (n_bb - e_bb)**2 / e_bb)
```

---

### Fix 2: CNV Analysis (Zu prüfen)

**Datei:** `comprehensive_snp_diagnostics.py` (CNV-Section)

**Zu prüfen:**
1. Welche Daten braucht die CNV-Detection?
2. Sind die Thresholds zu strikt?
3. Ist die Logik korrekt?

**Nach Code-Review entscheiden!**

---

### Fix 3: Shift Cause Analyzer Parameter

**Datei:** `run_analysis_with_diagnostics.py` ODER `pipeline_orchestrator.py`

**Suchen nach:**
```python
subprocess.run([
    'python', '/analysis/shift_cause_analyzer.py',
    '--output-dir', ...
])
```

**Ersetzen durch:**
```python
subprocess.run([
    'python', '/analysis/shift_cause_analyzer.py',
    '--results', '/data/output/snp_results.csv',  # Hinzufügen!
    '--output-dir', '/data/output/shift_cause_analysis'
], check=True)
```

**ODER:** Prüfen ob shift_cause_analyzer.py einen Default-Wert braucht:
```python
parser.add_argument('--results', required=True, help='...')
# Ändern zu:
parser.add_argument('--results', default='/data/output/snp_results.csv', help='...')
```

---

## NÄCHSTE SCHRITTE

1. ✅ **Fehler identifiziert**
2. ⏳ **Code-Review:**
   - `comprehensive_snp_diagnostics.py` (HWE + CNV)
   - `shift_cause_analyzer.py` (argparse)
   - `run_analysis_with_diagnostics.py` oder `pipeline_orchestrator.py` (Aufruf)
3. ⏳ **Fixes implementieren**
4. ⏳ **Testen**

---

## PRIORITÄTEN

1. **HOCH:** Fix 3 (Shift Cause Analyzer) - Analyse bricht ab
2. **MITTEL:** Fix 2 (CNV Analysis) - Feature sollte funktionieren
3. **NIEDRIG:** Fix 1 (HWE Warnings) - Nur Warnings, funktioniert aber

---

**Erstellt:** 2025-11-20 10:02
**Status:** Warte auf User-Bestätigung für Fixes
