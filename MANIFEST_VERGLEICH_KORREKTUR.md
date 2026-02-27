# KORREKTUR: "Versteckte Kontrollen" - Manifest-abhängig!

## Das Problem war ein Missverständnis!

Die Dokumentation behauptet, es gibt **~86,430 versteckte Kontrollen** auf GSA-24v3 Arrays.
Das stimmt **NUR**, wenn man das **Standard-GSA-Manifest** verwendet!

## Die Wahrheit: Es gibt 2 verschiedene Manifeste!

### 1. Standard Illumina GSA-24v3-0_A1.csv
```
SNPs:              654,027
Controls:               23
----------------------------
TOTAL:             654,050
```

### 2. NovoScreen Custom Manifest (NovoScreen01_20032937X376089_A2.csv)
```
Loci Count:        712,638  ← Im Manifest dokumentiert!
```

### 3. Physikalisch auf dem IDAT-Chip
```
Total Probes:      ~710,000
```

## Die Berechnung

| Manifest | Dokumentiert | IDAT Total | "Versteckt" |
|----------|-------------|------------|-------------|
| **Standard GSA** | 654,050 | 710,000 | **~55,950** |
| **NovoScreen Custom** | 712,638 | 710,000 | **~0** (alle dokumentiert!) |

## Was bedeutet das?

### Wenn Pipeline das STANDARD-GSA-Manifest verwendet:
- ✓ Es gibt ~55.950 versteckte/undokumentierte Probes
- ✓ Diese können für erweiterte QC-Analysen verwendet werden
- ✗ **NICHT** ~86,430 wie dokumentiert!

### Wenn Pipeline das NOVOSCREEN-Manifest verwendet:
- ✓ **ALLE** Probes sind im Manifest dokumentiert
- ✓ Keine "versteckten" Kontrollen
- ✓ Die 712,638 Loci im NovoScreen-Manifest decken fast alles ab

## Warum der Fehler in der Dokumentation?

Die Zahl **~86,430** kam vermutlich aus:
1. Falscher Annahme über die IDAT-Größe (~740k statt ~710k)
2. Nicht berücksichtigt, dass NovoScreen ein **Custom-Manifest** ist
3. Verwechslung zwischen Standard-GSA und NovoScreen-Manifest

## Was muss korrigiert werden?

### 1. CLAUDE.md muss klarstellen:
```
**GSA-24v3 "Versteckte Kontrollen" sind manifest-abhängig:**
- **Standard GSA Manifest**: ~55,950 undokumentierte Probes (~7.9%)
- **NovoScreen Custom Manifest**: ~0 undokumentierte Probes (fast alle dokumentiert)

Die Pipeline verwendet standardmäßig das NovoScreen-Manifest,
das bereits fast alle Probes dokumentiert.
```

### 2. Skripte aktualisieren:
- `gsa_hidden_controls_extractor.py` - Zeile 4: Falsche Zahl (~86,430)
- `step18_advanced_reagent_detection.py` - Kommentare korrigieren
- `run_analysis_with_diagnostics.py` - Zeile 31: Korrigieren

### 3. Logik in den Extraktoren:
Die Skripte sollten:
1. Prüfen, welches Manifest verwendet wird
2. Warnung ausgeben, wenn NovoScreen-Manifest verwendet wird
3. Korrekte Anzahl berechnen basierend auf dem verwendeten Manifest

## Verifizierung

```python
# NovoScreen Manifest
NovoScreen_Loci = 712,638

# IDAT Probes
IDAT_Total = 710,000

# Versteckte Probes mit NovoScreen
Hidden = IDAT_Total - NovoScreen_Loci
Hidden = 710,000 - 712,638 = -2,638  ← NEGATIV!

# Das bedeutet: NovoScreen-Manifest dokumentiert MEHR als im IDAT ist!
# (vermutlich theoretische Probes oder Probes von anderen Array-Versionen)
```

## Fazit

**Die "~86,430 versteckten Kontrollen" existieren NICHT!**

Korrekte Zahlen:
- **Mit Standard-GSA**: ~55,950 versteckte Probes
- **Mit NovoScreen**: ~0 versteckte Probes (alle dokumentiert)

Die Pipeline sollte:
1. Klarstellen, welches Manifest verwendet wird
2. Warnen, wenn "Hidden Controls Extraktion" mit NovoScreen-Manifest läuft
3. Dokumentation korrigieren

Datum: 2026-01-26
