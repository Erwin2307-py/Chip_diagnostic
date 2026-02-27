# KORREKTUR: Anzahl der versteckten Kontrollen

## Problem
Die Dokumentation (CLAUDE.md) gibt an, dass GSA-24v3 Arrays **~86,430 versteckte Kontrollen** haben.
Dies ist **FALSCH**!

## Tatsächliche Zahlen

### IDAT-Datei (physisch auf dem Chip):
- **Total Probes: ~710,000**

### GSA-24v3 Manifest (dokumentiert):
- **SNPs: 654,027**
- **Dokumentierte Controls: 23**
- **Total dokumentiert: 654,050**

### Berechnung der versteckten Probes:
```
710,000 (IDAT Total)
- 654,050 (Dokumentiert im Manifest)
-----------------------------------
= ~55,950 versteckte Probes
```

## Korrektur

**ALT (FALSCH):**
- ~86,430 versteckte Kontrollen

**NEU (KORREKT):**
- **~55,950 versteckte Kontrollen**
- Das sind etwa **7.9%** aller Probes auf dem Chip
- Nicht dokumentiert im offiziellen Manifest

## Kategorien (geschätzt, basierend auf ~55,950):
Wenn die Proportionen aus der ursprünglichen Schätzung stimmen:

| Kategorie | Geschätzte Anzahl |
|-----------|-------------------|
| Negative Controls | ~400 |
| Fingerprinting | ~300 |
| Sex determination | ~1,500 |
| Ancestry | ~2,000 |
| Blood phenotype | ~1,000 |
| Mitochondrial | ~800 |
| Technical QC | ~49,950 |
| **TOTAL** | **~55,950** |

## Auswirkungen

### Dateien die aktualisiert werden müssen:
1. ✗ **CLAUDE.md** - Zeilen 23, 214, 388, 487, 611
2. ✗ **gsa_hidden_controls_extractor.py** - Zeile 4, 16
3. ✗ **step18_advanced_reagent_detection.py** - Kommentare
4. ✗ **run_analysis_with_diagnostics.py** - Zeile 31

### Dokumentation in anderen Dateien:
- GSA_Hidden_Controls_Dokumentation/*.py
- Verschiedene .md Dateien

## Verifikation

Um die genaue Zahl zu ermitteln, müsste man:
1. IDAT-Datei mit mepylome/methylprep laden
2. Alle Probe-Adressen extrahieren
3. Mit Manifest-Adressen vergleichen
4. Differenz = versteckte Kontrollen

## Status: NICHT KORRIGIERT
Datum: 2026-01-26
