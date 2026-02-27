# 📊 Enhanced Dashboard - Benutzerhandbuch

## Übersicht

Das erweiterte Dashboard (`dashboard_enhanced.html`) ist eine umfassende, interaktive Web-Oberfläche zur Analyse von SNP-Shift-Daten aus der NovoScreen01 Pipeline.

## 🚀 Schnellstart

```bash
# Dashboard generieren (wenn Analyse bereits durchgeführt)
python generate_enhanced_dashboard.py --results-dir output_idat

# Oder: Komplette Analyse + Dashboard
python RUN_ANALYSIS_PYTHON.py

# Oder: Nur Dashboard neu generieren
RUN_DASHBOARD_ONLY.bat
```

Dashboard öffnet sich automatisch im Browser: `output_idat/dashboard_enhanced.html`

## 🎯 Features

### 1. Summary Cards (oben)
- **Total SNPs**: Anzahl aller analysierten SNPs
- **Samples**: Anzahl der IDAT-Samples
- **Shifted SNPs**: Anzahl der SNPs mit Shifts
- **Shift Rate**: Prozentsatz der Shifts

### 2. Tab-Navigation

#### 📊 Tab "Übersicht"
**Was wird angezeigt:**
- Shift-Klassifizierung (A/B/C/D) mit Counts
- Genotyp-Verteilung (AA, AB, BB, NC)
- Interpretations-Hilfe für Kategorien

**Verwendung:**
- Schneller Überblick über Shift-Ursachen
- Identifikation der Haupt-Problemkategorie

---

#### 🔬 Tab "SNP Daten"
**Was wird angezeigt:**
- Alle SNP-Calls mit Beta, Genotyp, Shift-Status
- Erste 1000 SNPs initial geladen (Performance)

**Interaktive Filter:**

1. **Sample-Auswahl** (Multi-Select)
   - Checkboxen für alle Samples
   - "Alle auswählen" Toggle
   - Individuelle Sample-Selektion

2. **Chromosom-Filter**
   - Dropdown mit allen Chromosomen
   - "Alle Chromosomen" Option

3. **Genotyp-Filter**
   - AA, AB, BB, NC
   - "Alle Genotypen" Option

4. **Shift-Filter**
   - Alle anzeigen
   - Nur Shifts (has_shift = True)
   - Keine Shifts (has_shift = False)

5. **Probe-ID Suche**
   - Echtzeit-Filter
   - Sucht in Probe-ID Spalte
   - Groß-/Kleinschreibung ignoriert

**Aktionen:**
- **Filter anwenden**: Tabelle neu laden mit Filtern
- **Zurücksetzen**: Alle Filter löschen
- **CSV Export**: Gefilterte Daten als CSV herunterladen

**Pagination:**
- 50 Zeilen pro Seite
- Navigation: Zurück / Weiter
- Anzeige: "Seite X von Y (Z Ergebnisse)"

**Tabellen-Spalten:**
- Probe ID
- Sample
- Chromosom
- Position
- Genotype (Badge)
- Beta (4 Dezimalstellen)
- Shift (Ja/Nein Badge)
- Shift Score (4 Dezimalstellen)

---

#### ✅ Tab "Sample QC"
**Was wird angezeigt:**
- Quality Control Metriken für jeden Sample
- Call Rate, LRR SD, BAF Drift
- Quality Badge (GOOD/WARNING/FAIL)
- Issues-Spalte mit erkannten Problemen

**Verwendung:**
- Samples mit niedriger Qualität identifizieren
- Call Rate < 95% → DNA-Qualität prüfen
- LRR SD > 0.35 → Degradation/WGA-Artefakte
- BAF Drift > 0.15 → Normalisierung fehlgeschlagen

**Suche:**
- Echtzeit-Filter nach Sample-Name

**Tabellen-Spalten:**
- Sample
- Call Rate (%)
- LRR SD
- BAF Drift
- Quality (Badge: grün/gelb/rot)
- Issues

---

#### 🎯 Tab "Klassifizierung"
**Was wird angezeigt:**
- A/B/C/D Kategorien pro SNP/Sample
- Primary Cause (Haupt-Ursache)
- Shift-Scores

**Kategorien:**
- **A_GLOBAL**: Globale Effekte (Dye, Scanner, Prozess)
- **B_BATCH**: Batch-spezifisch (Reagenzien, Temperatur)
- **C_LOCUS**: Locus-spezifisch (Probe, CNV, Strand)
- **D_SAMPLE**: Sample-spezifisch (Qualität, WGA)

**Verwendung:**
- Ursachen-Kategorisierung pro Shift
- Primary Cause für Priorisierung
- Filter nach spezifischen Kategorien

**Suche:**
- Nach Probe-ID oder Sample

**Tabellen-Spalten:**
- Probe ID
- Sample
- Kategorien (A/B/C/D)
- Shift Score
- Primary Cause

---

#### 📦 Tab "Batch-Effekte"
**Was wird angezeigt:**
- ANOVA-Ergebnisse pro SNP
- Delta BAF zwischen Batches
- p-values, F-statistics
- Levene-Test für Varianz-Homogenität

**Verwendung:**
- Batch-spezifische Shifts identifizieren
- Filter: p-value < 0.05 AND delta_baf > 0.05
- Signifikante Batch-Effekte priorisieren

**Interpretations-Hilfe:**
- Info-Box mit Erklärung
- Schwellenwerte dokumentiert

**Suche:**
- Nach Probe-ID

**Tabellen-Spalten:**
- Probe ID
- Delta BAF (max - min zwischen Batches)
- p-value (ANOVA)
- F-statistic
- Levene p-value (Varianz-Test)
- Signifikant (Badge: Ja/Nein)

---

#### 🎨 Tab "Cluster-Analyse"
**Was wird angezeigt:**
- Cluster-Zentren pro SNP/Sample
- Shift-Scores (Abweichung von 0/0.5/1)
- Cluster-Separation Metric

**Erwartete Zentren:**
- Center 0: 0.0 (AA Genotyp)
- Center 1: 0.5 (AB Genotyp)
- Center 2: 1.0 (BB Genotyp)

**Verwendung:**
- Verschobene Cluster identifizieren
- Shift-Score > 0.10 → Problem
- Cluster-Separation < 6 → schwache Trennung

**Interpretations-Hilfe:**
- Info-Box mit Schwellenwerten
- Erklärung der Metriken

**Suche:**
- Nach Probe-ID oder Sample

**Tabellen-Spalten:**
- Probe ID
- Sample
- Center 0 (AA)
- Center 1 (AB)
- Center 2 (BB)
- Shift Score
- Cluster Separation

---

#### 🧪 Tab "HWE & CNV"
**Zwei Unter-Abschnitte:**

##### Hardy-Weinberg Equilibrium Check
**Was wird angezeigt:**
- Chi²-Statistics
- HWE p-values
- Genotyp-Counts (AA, AB, BB)
- Deviation Badge

**Verwendung:**
- p-value < 0.001 → HWE-Deviation
- Deutet auf Strand-/Allele-Mapping-Fehler
- Besonders bei palindromischen SNPs (A/T, C/G)

**Suche:**
- Nach Probe-ID

**Tabellen-Spalten:**
- Probe ID
- Chi² Statistic
- HWE p-value
- AA Count
- AB Count
- BB Count
- Deviation (Badge: Ja/Nein)

##### Copy Number Variation Context
**Was wird angezeigt:**
- LRR-Mean (Log R Ratio)
- LRR-Variance
- AB-Split (gespaltene Heterozygoten)
- CNV-Likelihood

**Verwendung:**
- LRR-Mean deutlich ≠ 0 → Deletion/Duplikation
- AB-Split > 0.15 → gespaltene AB-Cluster
- CNV-Likelihood: LOW/MODERATE/HIGH

**Suche:**
- Nach Probe-ID

**Tabellen-Spalten:**
- Probe ID
- LRR Mean
- LRR Variance
- AB Split
- CNV Likelihood

---

## 🔧 Workflow-Beispiele

### Beispiel 1: Sample-Qualität prüfen
1. Tab "Sample QC" öffnen
2. Suche-Box nutzen für spezifischen Sample
3. Quality Badge prüfen:
   - **GOOD** (grün): OK
   - **WARNING** (gelb): Grenzwertig
   - **FAIL** (rot): Ausschließen
4. Issues-Spalte lesen für Details

### Beispiel 2: Batch-Effekte finden
1. Tab "Batch-Effekte" öffnen
2. Tabelle nach p-value sortieren
3. Zeilen mit "Signifikant: Ja" identifizieren
4. Delta BAF prüfen (> 0.05 relevant)
5. Probe-IDs notieren für weitere Analyse

### Beispiel 3: CNV-verdächtige SNPs finden
1. Tab "HWE & CNV" öffnen
2. Nach unten zu CNV-Tabelle scrollen
3. Nach LRR-Mean sortieren
4. Werte deutlich ≠ 0 sind CNV-Kandidaten
5. AB-Split > 0.15 zusätzlicher Indikator
6. CNV-Likelihood prüfen (MODERATE/HIGH)

### Beispiel 4: Spezifische Chromosom-Analyse
1. Tab "SNP Daten" öffnen
2. Chromosom-Filter: z.B. "Chr 6" auswählen
3. Shift-Filter: "Nur Shifts"
4. "Filter anwenden" klicken
5. Ergebnis-Tabelle zeigt nur Chr 6 Shifts
6. "CSV Export" für weitere Analyse

### Beispiel 5: Multi-Sample Vergleich
1. Tab "SNP Daten" öffnen
2. Sample-Auswahl: "Alle auswählen" deaktivieren
3. Nur gewünschte Samples aktivieren (z.B. 2-3)
4. Shift-Filter: "Nur Shifts"
5. "Filter anwenden"
6. Vergleich der Shift-Patterns zwischen Samples

---

## 💡 Tipps & Tricks

### Performance
- Initial nur 1000 SNPs geladen
- Filter reduzieren Datenmenge
- Pagination für große Datensets
- CSV-Export für externe Analyse

### Navigation
- Tabs speichern keine Filter-Zustände
- Bei Tab-Wechsel werden Daten neu geladen
- Zurück-Button im Browser funktioniert nicht
- Seite neu laden für Reset

### Export
- CSV-Export exportiert sichtbare Tabelle
- Gefilterte Daten werden exportiert
- Pagination wird ignoriert (alle Ergebnisse)
- UTF-8 Encoding für Umlaute

### Suche
- Echtzeit-Filter (keine Enter-Taste nötig)
- Groß-/Kleinschreibung wird ignoriert
- Sucht nur in sichtbaren Spalten
- Kombinierbar mit anderen Filtern

---

## 🐛 Troubleshooting

### Dashboard zeigt "Keine Daten"
**Lösung:**
```bash
# Prüfen ob SNP-Results existieren
dir output_idat\snp_analysis\snp_results.csv

# Falls nicht vorhanden: Analyse durchführen
python RUN_ANALYSIS_PYTHON.py
```

### Tab lädt nicht
- Seite neu laden (F5)
- Browser-Cache leeren (Ctrl+Shift+R)
- JavaScript aktiviert?

### CSV-Export funktioniert nicht
- Pop-up-Blocker deaktivieren
- Browser erlaubt Downloads?
- Genug Speicherplatz?

### Langsame Performance
- Weniger Samples auswählen
- Chromosom-Filter nutzen
- Nur Shifts anzeigen

---

## 📊 Datenquellen

Das Dashboard lädt Daten aus:
```
output_idat/
├── snp_analysis/
│   └── snp_results.csv          # Haupt-Datenquelle
├── advanced_shift_analysis/
│   ├── sample_qc.csv            # Sample QC Tab
│   ├── batch_pca.csv            # (nicht im Dashboard)
│   ├── cluster_analysis.csv     # Cluster-Analyse Tab
│   ├── batch_effects.csv        # Batch-Effekte Tab
│   ├── hwe_check.csv            # HWE & CNV Tab
│   ├── cnv_context.csv          # HWE & CNV Tab
│   ├── shift_classification.csv # Klassifizierung Tab
│   └── comprehensive_report.json # Übersicht-Statistiken
```

---

## 🔒 Sicherheit & Datenschutz

- **Lokal**: Dashboard läuft komplett im Browser
- **Keine Server**: Keine Daten werden hochgeladen
- **Offline**: Funktioniert ohne Internet
- **Privat**: Alle Daten bleiben auf Ihrem Rechner

---

## 📝 Technische Details

**Technologie:**
- Single-Page HTML-Datei
- Embedded JavaScript (keine externe Libraries)
- CSS3 für Styling
- Responsive Design (Flexbox, Grid)

**Browser-Kompatibilität:**
- Chrome 90+
- Firefox 88+
- Edge 90+
- Safari 14+

**Datengröße:**
- Initial Load: ~1000 SNPs (Performance)
- Full Dataset: In Memory (kann groß werden)
- Empfohlen: < 1 Million Zeilen

---

## 🚀 Nächste Schritte

Nach Dashboard-Analyse:

1. **Problematische Samples identifiziert?**
   → Sample QC → Ausschließen oder wiederholen

2. **Batch-Effekte gefunden?**
   → Batch-Correction implementieren (z.B. ComBat)

3. **Locus-spezifische Shifts?**
   → SNPs mit Probe-Problemen blacklisten

4. **CNVs detektiert?**
   → Separate CNV-Analyse durchführen

5. **Globale Shifts?**
   → Normalisierung anpassen, Scanner prüfen

---

Viel Erfolg mit der Analyse! 🎉
