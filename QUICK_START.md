# 🚀 Quick Start - NovoScreen01 Enhanced Dashboard

## 1️⃣ Komplette Analyse ausführen

```bash
python RUN_ANALYSIS_PYTHON.py
```

**Was passiert:**
- ✓ IDAT-Dateien laden (24 Samples)
- ✓ Manifest verarbeiten (712,629 SNPs)
- ✓ SNP-Analyse mit methylprep
- ✓ Advanced Shift Analysis (A/B/C/D)
- ✓ Enhanced Dashboard generieren
- ✓ Browser öffnet automatisch

**Dauer:** ~5-15 Minuten (abhängig von Hardware)

---

## 2️⃣ Dashboard öffnen

**Automatisch:** Öffnet sich nach Analyse

**Manuell:**
```bash
# Windows
start output_idat/dashboard_enhanced.html

# Linux/Mac
firefox output_idat/dashboard_enhanced.html
```

---

## 3️⃣ Dashboard verwenden

### 📊 Tab "Übersicht"
**Zweck:** Schneller Überblick
**Zeigt:** Shift-Kategorien (A/B/C/D), Genotyp-Verteilung

### 🔬 Tab "SNP Daten"
**Zweck:** Detaillierte Daten-Exploration
**Features:**
- ✅ Sample Multi-Select
- 🔍 Filter: Chr, Genotyp, Shift
- 🔎 Probe-ID Suche
- 📥 CSV Export

**Workflow:**
1. Samples auswählen (oder "Alle auswählen")
2. Filter setzen (Chr, Genotyp, Shift)
3. "Filter anwenden" klicken
4. Ergebnisse in Tabelle ansehen
5. Optional: CSV exportieren

### ✅ Tab "Sample QC"
**Zweck:** Sample-Qualität bewerten
**Zeigt:** Call Rate, LRR SD, BAF Drift, Quality Badge

**Interpretation:**
- 🟢 GOOD: Sample OK
- 🟡 WARNING: Grenzwertig
- 🔴 FAIL: Sample ausschließen

### 🎯 Tab "Klassifizierung"
**Zweck:** Shift-Ursachen identifizieren
**Zeigt:** A/B/C/D Kategorien, Primary Cause

**Kategorien:**
- **A_GLOBAL**: Scanner, Dye, Normalisierung → Alle Samples
- **B_BATCH**: Reagenzien, Temperatur → Batch-spezifisch
- **C_LOCUS**: Probe-Design, CNV → SNP-spezifisch
- **D_SAMPLE**: DNA-Qualität, WGA → Sample-spezifisch

### 📦 Tab "Batch-Effekte"
**Zweck:** Batch-Unterschiede finden
**Zeigt:** Delta BAF, p-values, Signifikanz

**Relevant wenn:**
- p-value < 0.05
- delta_baf > 0.05

### 🎨 Tab "Cluster-Analyse"
**Zweck:** Cluster-Verschiebung bewerten
**Zeigt:** Zentren (0/0.5/1), Shift-Scores

**Problem wenn:**
- Shift-Score > 0.10
- Cluster-Separation < 6

### 🧪 Tab "HWE & CNV"
**Zweck:** Technische Artefakte & CNVs finden

**HWE:**
- p-value < 0.001 → Strand/Allele-Problem

**CNV:**
- LRR-Mean ≠ 0 → Deletion/Duplikation
- AB-Split > 0.15 → gespaltene Cluster

---

## 4️⃣ Typische Workflows

### Workflow A: Sample-Qualität prüfen
```
1. Tab "Sample QC" öffnen
2. Alle "FAIL" Samples identifizieren
3. Sample-Namen notieren
4. → Diese Samples bei weiterer Analyse ausschließen
```

### Workflow B: Chromosom-spezifische Shifts exportieren
```
1. Tab "SNP Daten" öffnen
2. Chromosom-Filter: z.B. "6" auswählen
3. Shift-Filter: "Nur Shifts"
4. "Filter anwenden"
5. "CSV Export" → chr6_shifts.csv
```

### Workflow C: Batch-Effekte identifizieren
```
1. Tab "Batch-Effekte" öffnen
2. Tabelle durchsehen
3. Zeilen mit "Signifikant: Ja" Badge
4. Delta BAF > 0.05 priorisieren
5. → Batch-Correction durchführen
```

### Workflow D: CNV-Kandidaten finden
```
1. Tab "HWE & CNV" öffnen
2. Nach unten zu CNV-Tabelle scrollen
3. LRR-Mean Spalte prüfen (|value| > 0.2)
4. CNV-Likelihood "MODERATE" oder "HIGH"
5. → Separate CNV-Analyse durchführen
```

---

## 5️⃣ Troubleshooting

### ❌ "Dashboard zeigt keine Daten"
```bash
# Prüfen ob Daten existieren
dir output_idat\snp_analysis\snp_results.csv

# Falls nicht vorhanden: Analyse durchführen
python RUN_ANALYSIS_PYTHON.py
```

### ❌ "Python-Fehler beim Ausführen"
```bash
# Dependencies prüfen
pip install pandas numpy scipy scikit-learn methylprep

# Dann erneut versuchen
python RUN_ANALYSIS_PYTHON.py
```

### ❌ "Docker Out of Memory"
```bash
# Docker vermeiden, direkt Python nutzen
python RUN_ANALYSIS_PYTHON.py
```

### ❌ "Dashboard langsam"
- Weniger Samples auswählen
- Filter nutzen (Chr, nur Shifts)
- Nur relevante Tabs öffnen

---

## 6️⃣ Output-Dateien

Nach erfolgreicher Analyse:

```
output_idat/
├── dashboard_enhanced.html          ← HAUPTDATEI
├── snp_analysis/
│   ├── snp_results.csv             ← Alle SNP-Daten
│   └── shifted_snps.csv            ← Nur Shifts
├── advanced_shift_analysis/
│   ├── sample_qc.csv               ← Sample-Qualität
│   ├── shift_classification.csv    ← A/B/C/D Kategorien
│   ├── batch_effects.csv           ← Batch-ANOVA
│   ├── cluster_analysis.csv        ← Cluster-Zentren
│   ├── hwe_check.csv               ← HWE-Tests
│   ├── cnv_context.csv             ← CNV-Likelihood
│   └── comprehensive_report.txt    ← Text-Report
└── reports/
    └── final_report.txt            ← Gesamt-Zusammenfassung
```

---

## 7️⃣ Nächste Schritte

Nach Dashboard-Analyse:

1. **Problematische Samples → ausschließen**
   ```
   Tab "Sample QC" → FAIL/WARNING Samples notieren
   ```

2. **Batch-Effekte → korrigieren**
   ```
   Tab "Batch-Effekte" → Signifikante SNPs → Batch-Correction (ComBat)
   ```

3. **CNVs → separate Analyse**
   ```
   Tab "HWE & CNV" → CNV-Kandidaten → CNV-Tools (z.B. PennCNV)
   ```

4. **Probe-Probleme → blacklisten**
   ```
   Tab "Cluster-Analyse" → Shift-Score > 0.10 → SNP-Blacklist
   ```

5. **Globale Shifts → Normalisierung anpassen**
   ```
   Tab "Klassifizierung" → viele A_GLOBAL → neue Normalisierung
   ```

---

## 📚 Weitere Dokumentation

- **Vollständige Anleitung**: `FINALE_ANLEITUNG.md`
- **Dashboard-Details**: `DASHBOARD_FEATURES.md`
- **Enhanced Dashboard**: `ENHANCED_DASHBOARD_README.md`

---

## 🆘 Hilfe

Bei Problemen:
1. Dokumentation lesen (siehe oben)
2. Fehlermedlungen in Console prüfen
3. Log-Dateien ansehen

---

**Viel Erfolg! 🧬🚀**
