# Session Notes - 30. Dezember 2025

## Zusammenfassung

Heute wurden kritische Korrekturen am Internal Controls Dashboard vorgenommen. Die internen Kontrollen wurden zuvor nicht korrekt analysiert und angezeigt.

---

## Problem

**Internal Controls wurden nicht im Dashboard angezeigt**

Die Methode `_get_control_type_data()` in `step13_comprehensive_dashboard.py` suchte nach Keys mit `HIDDEN_` Prefix, aber `step12_internal_control_extractor.py` speichert die Kontrolldaten mit den **tatsächlichen Illumina-Kontrolltypen**.

---

## Durchgeführte Änderungen

### 1. `step13_comprehensive_dashboard.py`

#### Änderung 1: `_get_control_type_data()` komplett überarbeitet (Zeilen 1302-1465)

**Vorher:**
```python
result = {
    "HIGH_INTENSITY": {},
    "MEDIUM_INTENSITY": {},
    "LOW_INTENSITY": {},
    "BACKGROUND": {},
    "GREEN_CHANNEL": {},
    "RED_CHANNEL": {}
}
# ... suchte nach HIDDEN_xxx Keys
```

**Nachher:**
```python
result = {
    "STAINING": {},
    "EXTENSION": {},
    "HYBRIDIZATION": {},
    "TARGET_REMOVAL": {},
    "BISULFITE_CONVERSION": {},
    "SPECIFICITY": {},
    "NON_POLYMORPHIC": {},
    "NEGATIVE": {},
    "RESTORATION": {},
    "NORMALIZATION": {},
    "GREEN_CHANNEL": {},
    "RED_CHANNEL": {}
}
```

Die Methode verwendet jetzt:
1. **Primär:** `controls_by_type` aus step12 (aggregierte Daten pro Kontrolltyp)
2. **Fallback:** `control_analysis` wenn `controls_by_type` nicht verfügbar

#### Änderung 2: Control-Typ-Buttons aktualisiert (Zeilen 901-906)

**Vorher:**
```python
control_types = [
    'HIGH_INTENSITY', 'MEDIUM_INTENSITY', 'LOW_INTENSITY',
    'BACKGROUND', 'GREEN_CHANNEL', 'RED_CHANNEL'
]
```

**Nachher:**
```python
control_types = [
    'STAINING', 'EXTENSION', 'HYBRIDIZATION', 'TARGET_REMOVAL',
    'BISULFITE_CONVERSION', 'SPECIFICITY', 'NON_POLYMORPHIC',
    'NEGATIVE', 'RESTORATION', 'NORMALIZATION',
    'GREEN_CHANNEL', 'RED_CHANNEL'
]
```

#### Änderung 3: Threshold-Referenz aktualisiert (Zeilen 1257-1273)

Neue Schwellenwerte für alle Illumina-Kontrolltypen:
- STAINING (DNP/Biotin): > 8,000 (High), < 1,000 (Bgnd)
- EXTENSION (A/T/C/G): > 5,000
- HYBRIDIZATION: > 8,000 (High), > 3,000 (Med), > 500 (Low)
- TARGET REMOVAL: > 2,000
- BISULFITE CONVERSION: > 5,000
- SPECIFICITY: > 5,000
- NON-POLYMORPHIC: > 5,000
- NEGATIVE (Background): < 500 (low is good)
- RESTORATION: > 3,000
- NORMALIZATION: > 5,000

---

## Illumina Control Typen (Referenz)

Die folgenden Kontrolltypen werden von `step12_internal_control_extractor.py` aus den IDAT-Dateien extrahiert:

| Kontrolltyp | Beschreibung | Erwartete Intensität |
|-------------|--------------|---------------------|
| STAINING | DNP (Red), Biotin (Green) | High > 8000, Bgnd < 1000 |
| EXTENSION | A, T (Red), C, G (Green) | > 5000 |
| HYBRIDIZATION | High/Medium/Low | Variabel |
| TARGET REMOVAL | Target removal efficiency | > 2000 |
| BISULFITE CONVERSION I/II | Conversion efficiency | > 5000 |
| SPECIFICITY I/II | Assay specificity | > 5000 |
| NON-POLYMORPHIC | NP(A), NP(T), NP(C), NP(G) | > 5000 |
| NEGATIVE | Background controls | < 500 |
| RESTORATION | Restoration step | > 3000 |
| NORM_A/T/C/G | Normalization controls | > 5000 |

---

## Datenfluss

```
step12_internal_control_extractor.py
    |
    +-- internal_control_analysis.json
    |       |
    |       +-- controls_by_type: { "STAINING": {...}, "EXTENSION": {...}, ... }
    |       +-- control_analysis: { "STAINING_DNP_20K": {...}, ... }
    |       +-- qc_summary: { green_channel_mean, red_channel_mean, ... }
    |
    v
step13_comprehensive_dashboard.py
    |
    +-- _get_control_type_data()  <-- KORRIGIERT
    |
    +-- internal_controls_dashboard.html
```

---

## Nächste Schritte (für morgen)

1. **Testlauf durchführen** - Analyse mit echten IDAT-Dateien starten
2. **Dashboard prüfen** - Verifizieren, dass alle Kontrolltypen korrekt angezeigt werden
3. **QC-Schwellenwerte validieren** - Sind die Schwellenwerte für NovoScreen-Chips passend?
4. **Optional: Radar-Chart hinzufügen** - Visualisierung aller Kontrolltypen in einem Diagramm

---

## Backup-Info

- **Backup-Verzeichnis:** `Backup_snp_anlysis_V19.30.12.2025`
- **Vorheriges Backup:** `Backup_snp_anlysis_V18.29.12.2025`
- **Geänderte Datei:** `genome_studio_docker/step13_comprehensive_dashboard.py`

---

## Webapp starten

```bash
cd "C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\genome_studio_docker"
python webapp.py
```

**URL:** http://localhost:5013
**Login:** novogenia / Novo?1415!
