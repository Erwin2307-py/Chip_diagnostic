# Pre-Hybridization Error Detection - Konzept
## DNA-Aufreinigung & Mouthwash Kit Fehler-Erkennung

**Status:** KONZEPT - Noch nicht implementiert
**Datum:** 23.01.2026
**Ziel:** Fehler VOR der ersten Hybridisierung erkennen

---

## Problem-Definition

Fehler in der DNA-Präparation (BEVOR die Proben auf den Chip kommen):
1. **Fehlerhafte Aufreinigungsplatten**: Defekte Membranen, Kontamination
2. **Mouthwash-Kit Probleme**: Puffer pH falsch, abgelaufene Reagenzien
3. **DNA-Qualität**: Degradation, zu niedrige Konzentration
4. **Inhibitoren**: PCR-Inhibitoren aus Mundspülung nicht entfernt

Diese Fehler passieren BEVOR die DNA auf den BeadChip kommt!

---

## Erkennungs-Strategie

### 1. Gesamt-Intensitäts-Analyse (R-Wert)

**Prinzip:** Fehlerhafte DNA-Präparation → generell niedrige Signale

```python
R = Red_Intensity + Green_Intensity  # Gesamtsignal pro Probe

Thresholds:
- R_mean < 3000: KRITISCH - DNA-Problem vermutet
- R_mean < 5000: WARNUNG - Suboptimale DNA-Qualität
- R_median / R_mean < 0.7: Ausreißer-Problem (einzelne Wells)
```

**Interpretation:**
- Alle Proben niedrig → Platten/Kit-Problem
- Einzelne Proben niedrig → Pipettier-/Well-Problem
- Hohe Varianz → Ungleichmäßige Aufreinigung

### 2. Bisulfite Conversion Controls

**Prinzip:** Gute DNA überlebt Bisulfit-Behandlung besser

```python
BS_Controls = ['Bisulfite Conversion I', 'Bisulfite Conversion II']

Checks:
- BS_ratio = Converted / Unconverted
- BS_ratio < 1.0: DNA degradiert vor Chip
- BS_efficiency < 85%: DNA-Qualität schlecht
```

**Ursachen bei niedrigen Werten:**
- DNA bereits fragmentiert (schlechte Aufreinigung)
- Inhibitoren aus Mouthwash nicht entfernt
- Puffer-pH falsch (DNA-Schädigung)

### 3. Non-Polymorphic (NP) Controls

**Prinzip:** NP-Kontrollen sollten IMMER funktionieren (keine genetische Variation)

```python
NP_Controls = ['NP(A)', 'NP(T)', 'NP(C)', 'NP(G)']

Expected: Alle 4 sollten HIGH signal haben

If NP_signal < 2000:
    → DNA-Problem (nicht genug Template)
    → Aufreinigung hat DNA verloren
    → Inhibitoren blockieren Hybridisierung
```

### 4. Staining Controls OHNE Reagenz-Bias

**Prinzip:** Unterschied zwischen intrinsischer DNA-Qualität und Reagenz-Fehlern

```python
# Biotin/DNP Staining - wenn BEIDE niedrig:
if Biotin_Low AND DNP_Low:
    if ATM_pipetted AND SML_pipetted:
        → Problem ist DNA-Qualität (nicht Reagenz)
        → DNA-Aufreinigung war fehlerhaft
```

### 5. Negativ-Kontrollen Muster-Analyse

**Prinzip:** ~600 Negativ-Kontrollen zeigen Hintergrund-Qualität

```python
Negative_baseline = mean(600_negative_controls)

If Negative_baseline > 800:
    → Hoher Hintergrund
    → Mögliche Ursachen:
        - Unspezifische Bindung (Salz-Reste)
        - Unvollständige Wasch-Schritte
        - Kontaminierte Puffer

If coefficient_of_variation(negatives) > 0.5:
    → Ungleichmäßige Waschung
    → Platten-Effekt (einzelne Wells schlecht)
```

### 6. Target Removal Controls

**Prinzip:** Sollten LOW sein - wenn HIGH: DNA nicht richtig fragmentiert

```python
Target_Removal_Controls = ['Target Removal 1', 'Target Removal 2']

If Target_Removal > 2000:
    if FMS_reagent_OK:
        → DNA war schon vor FMS nicht richtig vorbereitet
        → Fragmentierung in DNA-Prep fehlgeschlagen
```

---

## Platten-Spezifische Fehler-Muster

### Pattern 1: Komplette Platte niedrig
```
Alle 96 Wells: R_mean < 5000
→ DIAGNOSE: Fehlerhafte Aufreinigungsplatte
→ URSACHE: Membran defekt, falsche Zentrifugation
```

### Pattern 2: Spalten-Muster (z.B. Spalte 1, 3, 5 niedrig)
```
Bestimmte Spalten: niedrige Signale
→ DIAGNOSE: Multi-Channel-Pipette Problem
→ URSACHE: Mouthwash-Kit Zugabe ungleichmäßig
```

### Pattern 3: Reihen-Muster (z.B. Reihe A, H niedrig)
```
Rand-Reihen: niedrige Signale
→ DIAGNOSE: Evaporations-Effekt
→ URSACHE: Platte nicht versiegelt, DNA getrocknet
```

### Pattern 4: Well-Position Gradienten
```
Wells A1-A12: hohe Signale
Wells H1-H12: niedrige Signale
→ DIAGNOSE: Zentrifugations-Gradient
→ URSACHE: Platte nicht waagerecht zentrifugiert
```

---

## Mouthwash-Kit spezifische Indikatoren

### Indikator 1: pH-Problem (zu sauer/basisch)
```python
if BS_Conversion < 80% AND NP_Controls_OK:
    → Puffer-pH falsch
    → DNA wurde während Lagerung geschädigt
```

### Indikator 2: Inhibitoren nicht entfernt
```python
if Extension_Controls_LOW AND DNA_Concentration_OK:
    → PCR-Inhibitoren vorhanden
    → Aufreinigung unvollständig
    → Phenol/Ethanol-Reste
```

### Indikator 3: Protease-Aktivität
```python
if SpecificityControls_Mismatch > threshold:
    → Unspezifische Bindung
    → Proteine nicht vollständig entfernt
    → Protease in Mouthwash-Kit inaktiv
```

---

## Vorgeschlagene Implementierung

### Neue Datei: `step25_pre_hybridization_qc.py`

```python
class PreHybridizationQC:
    """
    Erkennt DNA-Qualitäts- und Aufreinigungsprobleme
    VOR der Hybridisierung
    """

    def __init__(self):
        self.r_value_threshold = 5000
        self.bs_conversion_threshold = 85
        self.np_signal_threshold = 2000
        self.negative_baseline_threshold = 800

    def analyze_dna_quality(self, intensities):
        """Gesamt-DNA-Qualität aus Intensitäten"""
        pass

    def detect_plate_effects(self, sample_positions):
        """Erkennt plattenweite Fehler"""
        pass

    def analyze_purification_efficiency(self, controls):
        """Aufreinigungseffizienz aus NP und BS Controls"""
        pass

    def detect_inhibitors(self, extension_controls, np_controls):
        """Inhibitor-Nachweis aus Kontrollen"""
        pass

    def classify_pre_hyb_error(self, results):
        """
        Klassifiziert Fehler-Typ:
        - PLATE_DEFECT: Aufreinigungsplatte defekt
        - BUFFER_pH: Puffer-Problem
        - INHIBITORS: PCR-Inhibitoren vorhanden
        - DEGRADATION: DNA degradiert
        - EVAPORATION: DNA getrocknet
        """
        pass
```

---

## Output-Format

### JSON Struktur
```json
{
  "analysis_type": "pre_hybridization_qc",
  "timestamp": "2026-01-23 20:30:00",
  "overall_dna_quality": {
    "mean_r_value": 6234,
    "median_r_value": 6100,
    "r_value_status": "PASS",
    "poor_quality_samples": 3,
    "poor_quality_percentage": 3.1
  },
  "bisulfite_conversion": {
    "mean_efficiency": 92.3,
    "status": "PASS",
    "low_efficiency_samples": []
  },
  "non_polymorphic_controls": {
    "mean_signal": 5432,
    "status": "PASS",
    "failed_controls": []
  },
  "negative_baseline": {
    "mean": 234,
    "p99": 567,
    "status": "PASS"
  },
  "plate_effects_detected": false,
  "detected_issues": [],
  "classification": {
    "type": "NONE",
    "confidence": 0.0,
    "description": "No pre-hybridization issues detected"
  },
  "recommendations": []
}
```

### Text Report
```
═══════════════════════════════════════════════════════════
PRE-HYBRIDIZATION QC REPORT
═══════════════════════════════════════════════════════════

DNA QUALITY ASSESSMENT:
  Mean R-value: 6234 [PASS]
  Median R-value: 6100
  Poor quality samples: 3 / 96 (3.1%)

BISULFITE CONVERSION:
  Mean efficiency: 92.3% [PASS]
  Threshold: >85%
  Failed samples: 0

NON-POLYMORPHIC CONTROLS:
  Mean signal: 5432 [PASS]
  All 4 NP controls functioning

NEGATIVE BASELINE:
  Mean: 234 [PASS]
  99th percentile: 567
  No excessive background

PLATE EFFECTS:
  ✓ No systematic plate patterns detected
  ✓ No row/column effects
  ✓ No well-position gradients

═══════════════════════════════════════════════════════════
CONCLUSION: No pre-hybridization issues detected
All samples passed DNA quality checks
═══════════════════════════════════════════════════════════
```

---

## Integrations-Punkte

### Pipeline Integration (später)
```python
# In run_analysis_with_diagnostics.py - Step 25 (nach Step 24)

if args.mode == 3:
    logger.info("")
    logger.info("="*70)
    logger.info(f"STEP 25/{total_steps}: PRE-HYBRIDIZATION QC")
    logger.info("="*70)
    logger.info("Analyzing DNA quality and purification issues...")

    pre_hyb_output = output_dir / "pre_hybridization_qc"
    pre_hyb_output.mkdir(exist_ok=True, parents=True)

    success, rc = run_step([
        sys.executable,
        "/analysis/step25_pre_hybridization_qc.py",
        "--idat-dir", str(idat_dir),
        "--internal-controls", str(internal_controls_dir / 'internal_control_analysis.json'),
        "--output-dir", str(pre_hyb_output)
    ], "Pre-Hybridization QC", critical=False)
```

### Dashboard Integration
- Neuer Tab: "DNA Quality & Pre-Hyb QC"
- Visualisierung: Heatmap der R-Werte pro Well-Position
- Alarm bei plattenweiten Mustern

---

## Vorteile dieser Logik

1. **Früh-Erkennung**: Probleme VOR dem Chip identifizieren
2. **Root-Cause**: Unterscheidung DNA-Problem vs Reagenz-Problem
3. **Kostenersparnis**: Fehlerhafte Proben nicht weiter prozessieren
4. **Platten-Tracking**: Charge-Probleme bei Aufreinigungsplatten
5. **Protokoll-Optimierung**: Systematische Schwächen erkennen

---

## Nächste Schritte (bei Implementierung)

1. ✅ Konzept erstellt
2. ⏳ `step25_pre_hybridization_qc.py` implementieren
3. ⏳ In Pipeline integrieren (Mode 3, Step 25)
4. ⏳ Dashboard-Tab hinzufügen
5. ⏳ Mit echten Daten testen (bekannte fehlerhafte Platten)
6. ⏳ Thresholds validieren und kalibrieren

---

## Offene Fragen

- **Sample Sheet benötigt?** Um Platten-Position zu kennen?
- **Referenz-Werte?** Illumina hat Default-Thresholds, aber GSA-spezifisch?
- **Historische Daten?** Vergleich mit früheren Läufen derselben Platte?
