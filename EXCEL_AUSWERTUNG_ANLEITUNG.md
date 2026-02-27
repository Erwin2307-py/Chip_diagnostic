# Excel-Qualitätsbericht Auswertung - Praktische Anleitung

## Inhaltsverzeichnis

1. [Schnelleinstieg](#schnelleinstieg)
2. [Die 4 Excel-Sheets verstehen](#die-4-excel-sheets-verstehen)
3. [Schritt-für-Schritt Auswertung](#schritt-für-schritt-auswertung)
4. [Beispiele mit echten Werten](#beispiele-mit-echten-werten)
5. [Startwerte und Interpretation](#startwerte-und-interpretation)
6. [Häufige Szenarien](#häufige-szenarien)

---

## Schnelleinstieg

### Was ist der Excel-Qualitätsbericht?

Nach jeder Analyse erstellt das System automatisch einen Excel-Report (`SNP_Quality_Report.xlsx`), der Ihnen sofort zeigt:

- ✅ Welche SNPs zuverlässig sind
- ⚠️ Welche SNPs Probleme haben
- 🔴 Welche SNPs ausgeschlossen werden sollten
- 📊 Warum ein SNP problematisch ist

### Die 3 wichtigsten Schritte

1. **Excel-Datei öffnen**: `output_idat/SNP_Quality_Report.xlsx`
2. **Sheet 1 anschauen**: "Problematische SNPs" - hier stehen die SNPs mit Problemen
3. **KRITISCHE SNPs ausschließen**: Alle SNPs mit Severity = "KRITISCH" nicht verwenden!

---

## Die 4 Excel-Sheets verstehen

### Sheet 1: Problematische SNPs (🔴 WICHTIGSTE SHEET!)

**Was steht drin?**
- Nur SNPs mit Qualitätsproblemen
- Sortiert nach Schweregrad (KRITISCH → WARNUNG → AUFFÄLLIG)
- Detaillierte Problembeschreibung

**Typischer Inhalt:**

| severity | snp_name | chr | call_rate | n_samples | std_beta | is_monomorphic | n_NC | problem_type |
|----------|----------|-----|-----------|-----------|----------|----------------|------|--------------|
| KRITISCH | rs1234567 | 5 | 0.458 | 11/24 | 0.234 | False | 13 | Sehr niedrige Call Rate (45.8%); Hohe Varianz (std=0.234) |
| KRITISCH | rs7654321 | 12 | 0.375 | 9/24 | 0.187 | False | 15 | Sehr niedrige Call Rate (37.5%); Hohe Varianz (std=0.187) |
| WARNUNG | rs2468135 | 7 | 0.750 | 18/24 | 0.156 | False | 6 | Niedrige Call Rate (75.0%); Hohe Varianz (std=0.156) |
| AUFFÄLLIG | rs5824691 | 3 | 0.917 | 22/24 | 0.112 | True | 2 | Mäßige Call Rate (91.7%); Monomorph |

**Spalten-Erklärung:**

- **severity**: Schweregrad (KRITISCH/WARNUNG/AUFFÄLLIG)
- **snp_name**: SNP-Bezeichnung (z.B. rs1234567)
- **chr**: Chromosom (1-22, X, Y)
- **call_rate**: Prozentsatz der Samples mit gültigem Genotyp (z.B. 0.458 = 45.8%)
- **n_samples**: Anzahl/Gesamt (z.B. 11/24 = 11 von 24 Samples)
- **std_beta**: Standardabweichung der Beta-Werte (Qualitätsindikator)
- **is_monomorphic**: Alle Samples haben denselben Genotyp (True/False)
- **n_NC**: Anzahl No-Calls (NC = kein Genotyp bestimmbar)
- **problem_type**: Detaillierte Beschreibung des Problems

**Was tun?**

1. **Bei KRITISCH**: SNP AUSSCHLIESSEN! Nicht verwendbar.
2. **Bei WARNUNG**: Genau prüfen, eventuell ausschließen
3. **Bei AUFFÄLLIG**: Akzeptabel, aber Vorsicht

---

### Sheet 2: Alle SNPs

**Was steht drin?**
- ALLE analysierten SNPs (auch die ohne Probleme)
- Gleiche Spalten wie Sheet 1
- Nützlich für eigene Analysen und Filter

**Verwendung:**

```
Beispiel: Sie wollen die 10 besten SNPs finden
1. Nach "severity" sortieren → OK SNPs stehen oben
2. Nach "call_rate" sortieren (absteigend) → Beste Call Rate zuerst
3. Die obersten 10 Zeilen sind Ihre Top-SNPs
```

**Beispiel-Filter in Excel:**

```
Spalte "severity" = OK
UND
Spalte "call_rate" >= 0.95
→ Ergebnis: Alle SNPs mit perfekter Qualität
```

---

### Sheet 3: Zusammenfassung

**Was steht drin?**
- Übersichtsstatistiken über alle SNPs
- Anzahl kritischer/warnender/auffälliger SNPs
- Durchschnittliche Call Rate
- Varianz-Statistiken

**Beispiel-Inhalt:**

```
Metrik                                  Wert
============================================
Gesamt analysierte SNPs                 59

SCHWEREGRAD
Kritische SNPs                          2 (3.4%)
Warnungen                               2 (3.4%)
Auffällig                               1 (1.7%)
OK                                      54 (91.5%)

CALL RATE
Durchschnittliche Call Rate             97.2%
Median Call Rate                        100.0%
SNPs mit Call Rate < 95%                5
SNPs mit Call Rate < 80%                4
SNPs mit Call Rate < 50%                2

VARIANZ
Durchschnittliche Std                   0.0523
Median Std                              0.0401
SNPs mit Std > 0.10                     5
SNPs mit Std > 0.15                     3
SNPs mit Std > 0.20                     2

SONSTIGES
Monomorphe SNPs                         1
SNPs mit Shifts                         3
```

**Interpretation:**

✅ **GUTES Ergebnis:**
- OK-SNPs: > 90%
- Kritische SNPs: < 5%
- Durchschnittliche Call Rate: > 95%
- Durchschnittliche Std: < 0.08

⚠️ **GRENZWERTIGES Ergebnis:**
- OK-SNPs: 70-90%
- Kritische SNPs: 5-10%
- Durchschnittliche Call Rate: 85-95%
- Durchschnittliche Std: 0.08-0.12

🔴 **SCHLECHTES Ergebnis:**
- OK-SNPs: < 70%
- Kritische SNPs: > 10%
- Durchschnittliche Call Rate: < 85%
- Durchschnittliche Std: > 0.12

---

### Sheet 4: Problem-Kategorien

**Was steht drin?**
- Häufigkeit verschiedener Problemtypen
- Hilft bei der Ursachenforschung

**Beispiel-Inhalt:**

| Problem-Typ                           | Anzahl |
|---------------------------------------|--------|
| Sehr niedrige Call Rate (<50%)        | 2      |
| Niedrige Call Rate (50-80%)           | 2      |
| Mäßige Call Rate (80-95%)             | 1      |
| Hohe Varianz (>0.15)                  | 3      |
| Sehr hohe Varianz (>0.20)             | 2      |
| Monomorph - keine Variation           | 1      |

**Interpretation:**

- **Viele "Call Rate"-Probleme** → Array-Qualität prüfen, DNA-Menge erhöhen
- **Viele "Varianz"-Probleme** → Hybridisierungs-Bedingungen optimieren
- **Viele "Monomorph"** → Falsche Population? Inzucht? Biologisch relevant?

---

## Schritt-für-Schritt Auswertung

### Schritt 1: Datei öffnen

```
Pfad: C:\Users\...\genome_studio_docker\output_idat\SNP_Quality_Report.xlsx
```

1. Excel oder LibreOffice öffnen
2. Datei öffnen
3. Sie sehen 4 Tabs am unteren Rand

### Schritt 2: Sheet 3 (Zusammenfassung) für Überblick

**Ziel:** Schneller Gesamtüberblick

**Was prüfen?**

1. **Gesamt analysierte SNPs**: Entspricht der Erwartung? (z.B. 59 bei NovoScreen)
2. **OK-SNPs Prozentsatz**: Sollte > 90% sein
3. **Kritische SNPs**: Sollte < 5% sein (< 3 SNPs bei 59 gesamt)
4. **Durchschnittliche Call Rate**: Sollte > 95% sein

**Beispiel-Bewertung:**

```
SZENARIO A (GUT):
- Gesamt: 59 SNPs
- OK: 54 (91.5%)
- Kritisch: 2 (3.4%)
- Avg Call Rate: 97.2%
→ ✅ HERVORRAGEND! Daten sind verwendbar.

SZENARIO B (GRENZWERTIG):
- Gesamt: 59 SNPs
- OK: 48 (81.4%)
- Kritisch: 6 (10.2%)
- Avg Call Rate: 88.5%
→ ⚠️ Akzeptabel, aber kritische SNPs ausschließen.

SZENARIO C (SCHLECHT):
- Gesamt: 59 SNPs
- OK: 32 (54.2%)
- Kritisch: 15 (25.4%)
- Avg Call Rate: 68.3%
→ 🔴 PROBLEM! Modus 3 (Diagnostik) laufen lassen!
```

### Schritt 3: Sheet 1 (Problematische SNPs) - Detailanalyse

**Ziel:** Problematische SNPs identifizieren und verstehen

**Was tun?**

1. Öffnen Sie Sheet 1
2. Die SNPs sind bereits nach Severity sortiert (KRITISCH zuerst)
3. Für jeden SNP:
   - Lesen Sie die Spalte "problem_type"
   - Entscheiden Sie: Ausschließen oder behalten?

**Entscheidungsmatrix:**

| Severity | Call Rate | Std Beta | Entscheidung | Begründung |
|----------|-----------|----------|--------------|------------|
| KRITISCH | < 50% | Egal | **AUSSCHLIESSEN** | Zu wenig Daten |
| KRITISCH | Egal | > 0.20 | **AUSSCHLIESSEN** | Zu inkonsistent |
| WARNUNG | 50-80% | 0.15-0.20 | **Prüfen** | Grenzwertig |
| WARNUNG | > 80% | 0.15-0.20 | **Behalten** | Akzeptabel bei wichtigen SNPs |
| AUFFÄLLIG | > 80% | < 0.15 | **Behalten** | Kein kritisches Problem |

### Schritt 4: SNPs ausschließen

**Methode 1: In Excel (einfach)**

1. Öffnen Sie `snp_results.csv` in Excel
2. Filtern Sie Spalte "snp_name"
3. Löschen Sie die Zeilen mit kritischen SNPs

**Methode 2: Liste erstellen (empfohlen)**

1. Erstellen Sie eine Datei `exclude_snps.txt`:
   ```
   rs1234567
   rs7654321
   ```

2. Verwenden Sie diese Liste in Ihrer Downstream-Analyse

**Beispiel in R:**

```r
# SNPs laden
snp_data <- read.csv("snp_results.csv")

# Ausschluss-Liste
exclude <- c("rs1234567", "rs7654321")

# Filtern
clean_data <- snp_data[!snp_data$snp_name %in% exclude, ]

# Anzahl vorher/nachher
cat("Vorher:", nrow(snp_data), "SNPs\n")
cat("Nachher:", nrow(clean_data), "SNPs\n")
```

### Schritt 5: Dokumentation

**WICHTIG:** Dokumentieren Sie Ihre Entscheidungen!

Erstellen Sie eine Datei `QC_Report.txt`:

```
SNP-Qualitätskontrolle
======================
Datum: 2024-11-18
Analyst: Ihr Name
Projekt: NovoScreen Analyse #123

Gesamt analysierte SNPs: 59
Ausgeschlossene SNPs: 2

AUSGESCHLOSSENE SNPs:
- rs1234567 (KRITISCH): Call Rate 45.8%, Std 0.234
  Grund: Sehr niedrige Call Rate und hohe Varianz

- rs7654321 (KRITISCH): Call Rate 37.5%, Std 0.187
  Grund: Sehr niedrige Call Rate

Verwendbare SNPs für Analyse: 57

Qualität: HERVORRAGEND (96.6% verwendbare SNPs)
```

---

## Beispiele mit echten Werten

### Beispiel 1: Perfekte Analyse

**Ausgangssituation:**
- 24 Samples
- 59 SNPs
- Gute DNA-Qualität
- Frische Arrays

**Excel Sheet 3 (Zusammenfassung):**

```
Gesamt analysierte SNPs: 59

SCHWEREGRAD:
  Kritische SNPs: 0 (0.0%)
  Warnungen: 0 (0.0%)
  Auffällig: 2 (3.4%)
  OK: 57 (96.6%)

CALL RATE:
  Durchschnittliche Call Rate: 99.1%
  Median Call Rate: 100.0%
  SNPs mit Call Rate < 95%: 2
  SNPs mit Call Rate < 80%: 0

VARIANZ:
  Durchschnittliche Std: 0.0423
  Median Std: 0.0398
  SNPs mit Std > 0.10: 2
```

**Excel Sheet 1 (Problematische SNPs):**

| severity | snp_name | call_rate | std_beta | problem_type |
|----------|----------|-----------|----------|--------------|
| AUFFÄLLIG | rs1111111 | 0.917 | 0.108 | Mäßige Call Rate (91.7%); Erhöhte Varianz (std=0.108) |
| AUFFÄLLIG | rs2222222 | 0.917 | 0.112 | Mäßige Call Rate (91.7%); Monomorph |

**Interpretation:**

✅ **HERVORRAGEND!**

- 96.6% der SNPs sind perfekt (OK)
- Durchschnittliche Call Rate von 99.1% ist exzellent
- Nur 2 SNPs sind auffällig (nicht kritisch!)
- Beide auffälligen SNPs sind trotzdem verwendbar

**Empfehlung:**
- Alle 59 SNPs können verwendet werden
- Optional: rs2222222 weglassen wenn monomorphe SNPs unerwünscht

**Bereinigtes Ergebnis:** 59 SNPs (oder 58 ohne Monomorphe)

---

### Beispiel 2: Typische Routine-Analyse

**Ausgangssituation:**
- 24 Samples
- 59 SNPs
- Normale DNA-Qualität
- Standard-Hybridisierung

**Excel Sheet 3 (Zusammenfassung):**

```
Gesamt analysierte SNPs: 59

SCHWEREGRAD:
  Kritische SNPs: 2 (3.4%)
  Warnungen: 2 (3.4%)
  Auffällig: 1 (1.7%)
  OK: 54 (91.5%)

CALL RATE:
  Durchschnittliche Call Rate: 97.2%
  Median Call Rate: 100.0%
  SNPs mit Call Rate < 95%: 5
  SNPs mit Call Rate < 80%: 4
  SNPs mit Call Rate < 50%: 2

VARIANZ:
  Durchschnittliche Std: 0.0523
  Median Std: 0.0401
  SNPs mit Std > 0.10: 5
  SNPs mit Std > 0.15: 3
  SNPs mit Std > 0.20: 2
```

**Excel Sheet 1 (Problematische SNPs):**

| severity | snp_name | chr | call_rate | n_samples | std_beta | problem_type |
|----------|----------|-----|-----------|-----------|----------|--------------|
| KRITISCH | rs1234567 | 5 | 0.458 | 11/24 | 0.234 | Sehr niedrige Call Rate (45.8%); Hohe Varianz (std=0.234) |
| KRITISCH | rs7654321 | 12 | 0.375 | 9/24 | 0.187 | Sehr niedrige Call Rate (37.5%); Hohe Varianz (std=0.187) |
| WARNUNG | rs2468135 | 7 | 0.750 | 18/24 | 0.156 | Niedrige Call Rate (75.0%); Hohe Varianz (std=0.156) |
| WARNUNG | rs3691472 | 10 | 0.792 | 19/24 | 0.167 | Niedrige Call Rate (79.2%); Hohe Varianz (std=0.167) |
| AUFFÄLLIG | rs5824691 | 3 | 0.917 | 22/24 | 0.112 | Mäßige Call Rate (91.7%); Monomorph - keine Variation |

**Interpretation:**

✅ **GUT - Typisches Ergebnis**

- 91.5% der SNPs sind OK → Sehr gut!
- 2 SNPs (3.4%) sind kritisch → Im Rahmen, ausschließen
- Durchschnittliche Call Rate 97.2% → Exzellent

**Detailanalyse der problematischen SNPs:**

**rs1234567 (KRITISCH):**
- Call Rate: 45.8% (nur 11 von 24 Samples)
- Standardabweichung: 0.234 (sehr hoch)
- 13 Samples haben No-Call
→ **AUSSCHLIESSEN**: Funktioniert nicht zuverlässig

**rs7654321 (KRITISCH):**
- Call Rate: 37.5% (nur 9 von 24 Samples)
- Standardabweichung: 0.187 (sehr hoch)
- 15 Samples haben No-Call
→ **AUSSCHLIESSEN**: Funktioniert nicht zuverlässig

**rs2468135 (WARNUNG):**
- Call Rate: 75.0% (18 von 24 Samples)
- Standardabweichung: 0.156 (erhöht)
- 6 Samples haben No-Call
→ **ENTSCHEIDUNG:** Für wichtige SNPs behalten, sonst ausschließen

**rs3691472 (WARNUNG):**
- Call Rate: 79.2% (19 von 24 Samples)
- Standardabweichung: 0.167 (erhöht)
- 5 Samples haben No-Call
→ **ENTSCHEIDUNG:** Für wichtige SNPs behalten, sonst ausschließen

**rs5824691 (AUFFÄLLIG):**
- Call Rate: 91.7% (22 von 24 Samples)
- Monomorph: Alle Samples haben denselben Genotyp
→ **BEHALTEN**: Bei Case-Control-Studien unbrauchbar, sonst OK

**Empfehlung:**

**Konservativ (hohe Qualität):**
```
AUSSCHLIESSEN: rs1234567, rs7654321, rs2468135, rs3691472
BEHALTEN: 55 SNPs
```

**Moderat (ausgewogen):**
```
AUSSCHLIESSEN: rs1234567, rs7654321
BEHALTEN: 57 SNPs (inkl. 2 Warnungen für wichtige Marker)
```

**Liberal (maximale SNP-Anzahl):**
```
AUSSCHLIESSEN: rs1234567, rs7654321
BEHALTEN: 57 SNPs
VORSICHT: Warnungen dokumentieren
```

**Bereinigtes Ergebnis:** 55-57 SNPs je nach Anforderung

---

### Beispiel 3: Problematische Analyse (Troubleshooting nötig)

**Ausgangssituation:**
- 24 Samples
- 59 SNPs
- Alte DNA oder degradiert
- Probleme bei Hybridisierung

**Excel Sheet 3 (Zusammenfassung):**

```
Gesamt analysierte SNPs: 59

SCHWEREGRAD:
  Kritische SNPs: 15 (25.4%)
  Warnungen: 8 (13.6%)
  Auffällig: 4 (6.8%)
  OK: 32 (54.2%)

CALL RATE:
  Durchschnittliche Call Rate: 78.3%
  Median Call Rate: 83.5%
  SNPs mit Call Rate < 95%: 27
  SNPs mit Call Rate < 80%: 20
  SNPs mit Call Rate < 50%: 8

VARIANZ:
  Durchschnittliche Std: 0.1234
  Median Std: 0.1087
  SNPs mit Std > 0.10: 23
  SNPs mit Std > 0.15: 15
  SNPs mit Std > 0.20: 8
```

**Interpretation:**

🔴 **KRITISCHES PROBLEM!**

- Nur 54.2% der SNPs sind OK → VIEL ZU NIEDRIG!
- 25.4% kritische SNPs → VIEL ZU HOCH!
- Durchschnittliche Call Rate 78.3% → ZU NIEDRIG!
- 8 SNPs mit Call Rate < 50% → Massive Ausfälle!

**Sofortmaßnahmen:**

1. **STOPP:** Keine Downstream-Analyse mit diesen Daten!

2. **Diagnose durchführen:** Modus 3 laufen lassen

   ```bash
   docker run --rm \
     -v "C:\...\208491470155:/data/idats" \
     -v "C:\...\output_idat:/data/output" \
     genome-studio-complete \
     python /analysis/run_analysis_with_diagnostics.py --mode 3
   ```

3. **Diagnostik-Report prüfen:**
   - Öffnen Sie: `output_idat/diagnostics/diagnostic_report.txt`
   - Suchen Sie nach Fehlerklassifikation (Typ A/B/C/D)

**Mögliche Ursachen:**

| Symptom | Wahrscheinliche Ursache | Lösung |
|---------|------------------------|--------|
| 25% kritische SNPs | DNA-Qualität | DNA-QC, eventuell neu isolieren |
| Niedrige Call Rate | Zu wenig DNA | DNA-Konzentration erhöhen |
| Hohe Varianz | Hybridisierung | Protokoll optimieren |
| Viele No-Calls | Array-Qualität | Neue Array-Charge |

**Empfehlung:**

1. **Diagnostik-Report analysieren** (Modus 3)
2. **Bei >50% Typ-A-Fehlern:** Samples neu hybridisieren
3. **Bei >50% Typ-B-Fehlern:** Threshold-Parameter anpassen
4. **Bei >50% Typ-C-Fehlern:** Biologisch - eventuell normal (z.B. Tumorproben)

**NICHT EMPFOHLEN:** Mit diesen Daten weiterarbeiten!

---

## Startwerte und Interpretation

### Genotyp-Calling Thresholds

Das System verwendet folgende Standard-Thresholds:

```
Beta < 0.3        → Genotyp AA (Homozygot Allel A)
Beta 0.3 - 0.7    → Genotyp AB (Heterozygot)
Beta > 0.7        → Genotyp BB (Homozygot Allel B)
Beta außerhalb    → No-Call (NC)
```

**Beispiel-Werte:**

| Sample | Beta-Wert | Genotyp | Erklärung |
|--------|-----------|---------|-----------|
| Patient_001 | 0.05 | AA | Klar AA (weit < 0.3) |
| Patient_002 | 0.28 | AA | Grenzwertig AA (knapp < 0.3) |
| Patient_003 | 0.32 | AB | Grenzwertig AB (knapp > 0.3) |
| Patient_004 | 0.50 | AB | Klar AB (Mitte) |
| Patient_005 | 0.68 | AB | Grenzwertig AB (knapp < 0.7) |
| Patient_006 | 0.72 | BB | Grenzwertig BB (knapp > 0.7) |
| Patient_007 | 0.95 | BB | Klar BB (weit > 0.7) |
| Patient_008 | 1.15 | NC | Ungültig (> 1.0) |

**Was ist "normal"?**

Für einen GUTEN SNP erwarten Sie:

```
AA-Cluster: Beta ~0.0-0.1    (z.B. 0.05, 0.08, 0.12)
AB-Cluster: Beta ~0.4-0.6    (z.B. 0.48, 0.52, 0.55)
BB-Cluster: Beta ~0.9-1.0    (z.B. 0.92, 0.95, 0.98)

Standardabweichung innerhalb eines Clusters: < 0.05
```

**Beispiel eines GUTEN SNPs (rs1000000):**

```
24 Samples analysiert:
- 8x AA: Beta-Werte 0.05, 0.08, 0.06, 0.09, 0.07, 0.05, 0.08, 0.06
  → Mittelwert: 0.068, Std: 0.015
- 10x AB: Beta-Werte 0.48, 0.52, 0.50, 0.49, 0.51, 0.53, 0.48, 0.50, 0.51, 0.49
  → Mittelwert: 0.501, Std: 0.017
- 6x BB: Beta-Werte 0.92, 0.95, 0.93, 0.96, 0.94, 0.95
  → Mittelwert: 0.942, Std: 0.014

Gesamt-Statistiken:
- n_samples: 24/24 (100% Call Rate) ✓
- n_AA: 8, n_AB: 10, n_BB: 6
- mean_beta: 0.497
- std_beta: 0.368 (hoch wegen 3 Cluster - NORMAL!)
- has_shift: 0 (keine Shifts)

→ PERFEKTER SNP!
```

**Beispiel eines SCHLECHTEN SNPs (rs9999999):**

```
24 Samples analysiert:
- 3x AA: Beta-Werte 0.12, 0.28, 0.15
  → Mittelwert: 0.183, Std: 0.086 (zu hoch!)
- 5x AB: Beta-Werte 0.35, 0.62, 0.41, 0.58, 0.39
  → Mittelwert: 0.470, Std: 0.116 (zu hoch!)
- 4x BB: Beta-Werte 0.73, 0.89, 0.78, 0.85
  → Mittelwert: 0.812, Std: 0.069 (zu hoch!)
- 12x NC: Keine gültigen Werte

Gesamt-Statistiken:
- n_samples: 12/24 (50% Call Rate) ✗
- n_AA: 3, n_AB: 5, n_BB: 4, n_NC: 12
- mean_beta: 0.498
- std_beta: 0.256 (ZU HOCH!)
- has_shift: 1 (Shifts erkannt)

→ KRITISCHER SNP - AUSSCHLIESSEN!
```

### Qualitäts-Schwellenwerte

**Call Rate:**

| Wert | Bewertung | Bedeutung |
|------|-----------|-----------|
| 100% (24/24) | ⭐⭐⭐⭐⭐ Perfekt | Alle Samples haben Genotyp |
| 96-99% (23/24) | ⭐⭐⭐⭐ Sehr gut | 1 No-Call akzeptabel |
| 92-95% (22/24) | ⭐⭐⭐ Gut | 2 No-Calls akzeptabel |
| 80-91% (19-21/24) | ⭐⭐ Grenzwertig | 3-5 No-Calls - prüfen |
| 50-79% (12-18/24) | ⭐ Schlecht | Zu viele No-Calls - WARNUNG |
| < 50% (< 12/24) | ❌ Kritisch | AUSSCHLIESSEN |

**Standardabweichung (Std Beta):**

| Wert | Bewertung | Bedeutung |
|------|-----------|-----------|
| < 0.05 | ⭐⭐⭐⭐⭐ Perfekt | Sehr konsistente Werte |
| 0.05-0.08 | ⭐⭐⭐⭐ Sehr gut | Geringe Streuung |
| 0.08-0.10 | ⭐⭐⭐ Gut | Akzeptable Streuung |
| 0.10-0.15 | ⭐⭐ Grenzwertig | Erhöhte Streuung - prüfen |
| 0.15-0.20 | ⭐ Schlecht | Hohe Streuung - WARNUNG |
| > 0.20 | ❌ Kritisch | AUSSCHLIESSEN |

**WICHTIG:** Bei SNPs mit 3 Genotypen (AA/AB/BB) ist eine hohe Gesamt-Std (0.3-0.4) NORMAL, weil die 3 Cluster weit auseinander liegen. Entscheidend ist die Std INNERHALB der Cluster!

### Shift-Score verstehen

**Was ist ein Shift?**

Ein Shift liegt vor, wenn Beta-Werte nicht zu den erwarteten Clustern (0.0, 0.5, 1.0) passen.

**Shift-Detektion:**

```python
# Methode 1: Hohe Varianz
if std_beta > 0.15:
    has_shift = 1
    shift_score = std_beta

# Methode 2: Distanz von Clustern
distances = [abs(mean_beta - 0.0), abs(mean_beta - 0.5), abs(mean_beta - 1.0)]
min_distance = min(distances)
if min_distance > 0.2:
    has_shift = 1
    shift_score = max(shift_score, min_distance)
```

**Shift-Score Interpretation:**

| Score | Bewertung | Bedeutung |
|-------|-----------|-----------|
| 0.00-0.10 | ✓ OK | Keine Shifts, Werte passen zu Clustern |
| 0.10-0.15 | ⚠ Leicht | Geringe Abweichung, noch akzeptabel |
| 0.15-0.25 | ⚠⚠ Mittel | Shift erkannt, prüfen |
| > 0.25 | ❌ Stark | Starker Shift, mögliche CNV/LOH |

**Beispiel für Shift:**

```
NORMALER SNP (kein Shift):
Samples mit AA: Beta-Werte nahe 0.0 (z.B. 0.05, 0.08)
Samples mit AB: Beta-Werte nahe 0.5 (z.B. 0.48, 0.52)
Samples mit BB: Beta-Werte nahe 1.0 (z.B. 0.92, 0.95)
→ shift_score: 0.02, has_shift: 0

SNP MIT SHIFT:
Alle Samples: Beta-Werte um 0.35 (z.B. 0.32, 0.38, 0.41)
→ Nicht bei 0.0, 0.5 oder 1.0!
→ Minimale Distanz zu Clustern: 0.15 (zu weit!)
→ shift_score: 0.15, has_shift: 1
→ Mögliche Ursache: Kopienzahl-Variation (CNV)
```

---

## Häufige Szenarien

### Szenario 1: "Ich habe 2 kritische SNPs - was nun?"

**Situation:**
```
Gesamt: 59 SNPs
Kritisch: 2 SNPs
OK: 57 SNPs (96.6%)
```

**Lösung:**

1. Sheet 1 öffnen → Die 2 kritischen SNPs notieren
2. In `snp_results.csv` diese 2 SNPs löschen/filtern
3. Mit 57 SNPs weiterarbeiten
4. In Publikation erwähnen: "57 von 59 SNPs passed QC (96.6%)"

**Beispiel-Code (R):**

```r
# Daten laden
data <- read.csv("snp_results.csv")

# Kritische SNPs
bad_snps <- c("rs1234567", "rs7654321")

# Filtern
clean <- data[!data$snp_name %in% bad_snps, ]

# Speichern
write.csv(clean, "snp_results_filtered.csv", row.names=FALSE)
```

---

### Szenario 2: "Alle SNPs sind monomorph - ist das ein Problem?"

**Situation:**
```
Sheet 1: 59 SNPs mit "Monomorph - keine Variation"
Alle Samples haben denselben Genotyp (z.B. alle AA)
```

**Mögliche Ursachen:**

1. **Biologisch korrekt:**
   - Inzucht-Population (z.B. Maus-Inzuchtstamm)
   - Fixiertes Allel in dieser Population
   - Kleine, isolierte Population

2. **Technisches Problem:**
   - Falsche Samples (alle vom gleichen Individuum?)
   - Array-Fehler

3. **Falsche SNP-Auswahl:**
   - SNPs nicht polymorph in dieser Population

**Lösung:**

1. **Prüfen:** Sind die Samples korrekt?
   ```
   - Verschiedene Individuen?
   - Korrekte Probenbezeichnungen?
   - Sample-Sheet nochmal prüfen
   ```

2. **Erwartung:** Sollten diese SNPs in Ihrer Population polymorph sein?
   ```
   - Literatur prüfen: MAF (Minor Allele Frequency) für Ihre Population
   - Bei MAF < 0.05 ist Monomorphismus möglich
   ```

3. **Entscheidung:**
   - Bei Case-Control-Studie: Monomorphe SNPs sind UNBRAUCHBAR (keine Assoziation möglich)
   - Bei anderen Analysen: Akzeptabel, aber nicht informativ

---

### Szenario 3: "Sehr niedrige durchschnittliche Call Rate (< 80%)"

**Situation:**
```
Excel Sheet 3:
- Durchschnittliche Call Rate: 68.3%
- 15 kritische SNPs (25.4%)
- SNPs mit Call Rate < 50%: 8
```

**NICHT weiterarbeiten!** Ursachenforschung:

**Schritt 1: Modus 3 (Diagnostik) laufen lassen**

```bash
docker run --rm \
  -v "C:\...\208491470155:/data/idats" \
  -v "C:\...\output_idat:/data/output" \
  -v "C:\...\ManifestFile:/data/manifest" \
  -v "C:\...\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py --mode 3
```

**Schritt 2: Diagnostik-Report analysieren**

```
Öffnen: output_idat/diagnostics/diagnostic_report.txt

FEHLERKLASSIFIKATION:
  Typ A (Technisch):     156 Fehler (65.0%)
  Typ B (Threshold):      12 Fehler (5.0%)
  Typ C (Biologisch):     15 Fehler (6.3%)
  Typ D (Unklar):         57 Fehler (23.7%)

HAUPTPROBLEM: Niedrige Signalintensität bei 18 von 24 Samples
```

**Interpretation:**

- **65% Typ-A-Fehler** = TECHNISCHES PROBLEM!
- **Niedrige Signalintensität** = Zu wenig DNA oder schlechte Qualität

**Schritt 3: Lösungen**

| Ursache | Symptom | Lösung |
|---------|---------|--------|
| Zu wenig DNA | Typ A > 50%, niedrige Intensität | DNA-Konzentration erhöhen (min. 250 ng) |
| DNA degradiert | Typ A > 50%, Varianz hoch | Frische DNA isolieren |
| Falsche Hybridisierung | Typ A > 30%, inkonsistent | Protokoll optimieren, neu hybridisieren |
| Array-Charge defekt | Typ A, alle Samples betroffen | Neue Array-Charge verwenden |
| Threshold falsch | Typ B > 30% | Parameter in Code anpassen |

**Empfehlung:** Samples NEU HYBRIDISIEREN mit optimierten Bedingungen!

---

### Szenario 4: "Ich habe Tumorproben - viele Shifts sind OK, oder?"

**Situation:**
```
Modus 2 durchgeführt
shift_summary.json:
  "total_shifts": 12 (20.3%)
  "probes_with_shifts": 12

Excel zeigt viele WARNUNGen wegen Shifts
```

**Interpretation:**

Bei **Tumorproben sind Shifts ERWARTET** aufgrund von:

1. **Kopienzahl-Veränderungen (CNV):**
   - Duplikationen: Beta-Werte zwischen Clustern
   - Deletionen: Fehlende Heterozygotie

2. **Loss of Heterozygosity (LOH):**
   - Heterozygote Keimbahn → Homozygot im Tumor
   - Beta-Shift von ~0.5 zu ~0.0 oder ~1.0

3. **Allelic Imbalance:**
   - Ungleiche Allel-Expression
   - Beta-Shift in AB-Region

**Was tun?**

1. **NICHT ausschließen** - Shifts sind biologisch relevant!

2. **Analysieren** - Welche Chromosomen sind betroffen?

```
Öffnen Sie snp_results.csv in Excel:
1. Filtern: has_shift = 1
2. Sortieren: nach chr (Chromosom)
3. Prüfen: Liegen mehrere Shifts auf einem Chr?
```

**Beispiel-Analyse:**

| SNP | Chr | Shift Score | Interpretation |
|-----|-----|-------------|----------------|
| rs111 | 7 | 0.234 | } |
| rs222 | 7 | 0.189 | } Cluster auf Chr 7 → CNV! |
| rs333 | 7 | 0.212 | } |
| rs444 | 12 | 0.156 | Isoliert → Rauschen |
| rs555 | 12 | 0.145 | Isoliert → Rauschen |

**Interpretation:**
→ **3 SNPs auf Chr 7 mit Shifts = Starker Hinweis auf CNV auf Chromosom 7!**

**Empfehlung für Tumorproben:**

- Modus 2 oder 3 verwenden (Shift-Analyse)
- Shifts NICHT ausschließen, sondern UNTERSUCHEN
- Regionale Muster suchen (mehrere SNPs auf einem Chr)
- Eventuell CNV-Calling-Software verwenden (z.B. PennCNV)

---

## Zusammenfassung

### Die 5 wichtigsten Schritte

1. ✅ **Excel-Report öffnen** (`SNP_Quality_Report.xlsx`)

2. ✅ **Sheet 3 prüfen** (Zusammenfassung)
   - > 90% OK-SNPs? ✓
   - < 5% kritische SNPs? ✓
   - Avg Call Rate > 95%? ✓

3. ✅ **Sheet 1 durchgehen** (Problematische SNPs)
   - Alle KRITISCHEN SNPs notieren
   - Entscheidung für WARNUNGen treffen

4. ✅ **SNPs ausschließen**
   - `snp_results.csv` öffnen
   - Kritische SNPs entfernen/filtern

5. ✅ **Dokumentieren**
   - Welche SNPs ausgeschlossen?
   - Warum ausgeschlossen?
   - Wie viele SNPs final verwendet?

### Die wichtigsten Schwellenwerte

| Metrik | Gut | Grenzwertig | Schlecht |
|--------|-----|-------------|----------|
| **OK-SNPs** | > 90% | 70-90% | < 70% |
| **Kritische SNPs** | < 5% | 5-10% | > 10% |
| **Avg Call Rate** | > 95% | 85-95% | < 85% |
| **Avg Std Beta** | < 0.08 | 0.08-0.12 | > 0.12 |

### Wenn Qualität schlecht ist

🔴 **Bei > 20% kritischen SNPs:**

1. Modus 3 (Diagnostik) laufen lassen
2. Diagnostik-Report analysieren
3. Ursache identifizieren (Typ A/B/C/D)
4. Geeignete Maßnahme ergreifen
5. Eventuell: Neu hybridisieren

### Hilfe und Support

Bei Problemen: Siehe Hauptanleitung Kapitel 9 (Fehlerbehebung)

**Version 2.0 | November 2024**

---

**Ende der Excel-Auswertungsanleitung**
