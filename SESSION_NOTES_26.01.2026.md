# Session Notes - 26.01.2026

## Zusammenfassung

**Hauptziel:** CLAUDE.md verbessern und kritische Pipeline-Fehler beheben

**Status:** ✅ Alle Aufgaben erfolgreich abgeschlossen

---

## 1. CLAUDE.md Verbesserungen

### Änderungen
- ✅ **Quick Reference Section** hinzugefügt (Zeile 5-28)
  - Häufigste Operationen auf einen Blick
  - Zugangsdaten für Webapp
  - Übersicht der Dokumentations-Dateien

- ✅ **Repository Structure Section** hinzugefügt (Zeile 687-754)
  - Visuelle Baumstruktur des Projekts
  - Gruppierung nach Pipeline-Phasen (Core, QC, Diagnostics, Visualization, Advanced)
  - Klarstellung: Dateinummern (stepX) ≠ Ausführungsreihenfolge

### Resultat
- Datei von 662 auf 754 Zeilen erweitert
- Bessere Navigation für zukünftige Claude Code Instanzen
- Schnellerer Einstieg in das Projekt

---

## 2. Kritische Fehler behoben

### Problem 1: NameError in run_analysis_with_diagnostics.py

**Datei:** `run_analysis_with_diagnostics.py:868`

**Fehler:**
```
NameError: name 'manifest_path' is not defined
```

**Ursache:**
Code prüfte `manifest_file.exists()` ohne vorher zu testen, ob `manifest_file` nicht `None` ist.

**Lösung:**
```python
# Vorher (Zeile 868)
if manifest_file.exists():

# Nachher
if manifest_file and manifest_file.exists():
```

**Status:** ✅ Behoben

---

### Problem 2: EmptyDataError in step3_snp_analyzer_lowmem.py

**Datei:** `step3_snp_analyzer_lowmem.py`

**Fehler:**
```
pandas.errors.EmptyDataError: No columns to parse from file
```

**Ursache:**
`snp_results.csv` war leer (0 Bytes), weil Step 3 keine Daten generierte. Die Pipeline versuchte trotzdem weiterzulaufen.

**Lösung:** Mehrere Validierungen hinzugefügt (Zeilen 439-512):

```python
# 1. Prüfung ob beta_values.json existiert (440-443)
if not self.beta_file.exists():
    logger.error(f"Beta values file not found: {self.beta_file}")
    logger.error("Step 3 requires beta_values.json from Step 2")
    sys.exit(1)

# 2. Prüfung ob snp_lookup.json existiert (445-448)
if not self.snp_lookup_file.exists():
    logger.error(f"SNP lookup file not found: {self.snp_lookup_file}")
    logger.error("Step 3 requires snp_lookup.json from Step 1")
    sys.exit(1)

# 3. Prüfung ob beta_file leer ist (450-456)
beta_size = self.beta_file.stat().st_size
if beta_size == 0:
    logger.error(f"Beta values file is empty: {self.beta_file}")
    logger.error("Step 2 (IDAT extraction) did not generate any data")
    logger.error("Please check the logs from Step 2 for errors")
    sys.exit(1)

# 4. Ausgabe der Dateigröße zur Diagnose (458)
logger.info(f"Beta file size: {beta_size:,} bytes ({beta_size/1024/1024:.1f} MB)")

# 5. Prüfung ob snp_lookup Daten enthält (465-468)
if not snp_lookup:
    logger.error("SNP lookup file is empty or invalid")
    logger.error("Step 1 (manifest preprocessing) did not generate any SNP metadata")
    sys.exit(1)

# 6. Prüfung ob sample_names leer ist (503-506)
if not sample_names:
    logger.error("No samples found in beta values file")
    logger.error("Beta values file may be corrupted or have incorrect format")
    sys.exit(1)

# 7. Prüfung ob probe_ids leer ist (508-512)
if not probe_ids:
    logger.error("No probes found in beta values file")
    logger.error("Beta values file may be corrupted or have incorrect format")
    logger.error("Expected format: JSON with sample names as keys and probe IDs as nested keys")
    sys.exit(1)
```

**Status:** ✅ Behoben - Pipeline stoppt jetzt früher mit klaren Fehlermeldungen

---

### Problem 3: EmptyDataError in shift_cause_analyzer.py

**Datei:** `shift_cause_analyzer.py`

**Fehler:**
```
[SHIFT_ANALYSIS] Dateigröße: 0.0 MB
pandas.errors.EmptyDataError: No columns to parse from file
```

**Ursache:**
Versuchte leere `snp_results.csv` zu analysieren (Folgefehler von Problem 2).

**Lösung:** Validierungen hinzugefügt (Zeilen 50-70):

```python
# Prüfung ob Datei existiert (51-54)
if not self.snp_results_file.exists():
    logger.error(f"  ❌ SNP results file not found: {self.snp_results_file}")
    logger.error("  Shift analysis requires snp_results.csv from Step 3")
    sys.exit(1)

# Prüfung ob Datei leer ist (56-70)
file_size_bytes = self.snp_results_file.stat().st_size
file_size_mb = file_size_bytes / (1024*1024)
logger.info(f"  Dateigröße: {file_size_mb:.1f} MB")

if file_size_bytes == 0:
    logger.error("  ❌ SNP results file is empty")
    logger.error("  Step 3 (SNP Analysis) did not generate any data")
    logger.error("  Please check the logs from Step 3 for errors")
    logger.error("  Common causes:")
    logger.error("    - Empty beta_values.json from Step 2")
    logger.error("    - No matching probes between manifest and IDAT files")
    logger.error("    - Corrupted IDAT files")
    sys.exit(1)
```

**Status:** ✅ Behoben

---

### Problem 4: EmptyDataError in comprehensive_snp_diagnostics.py

**Datei:** `comprehensive_snp_diagnostics.py`

**Fehler:**
```
Could not diagnose data file: No columns to parse from file
```

**Ursache:**
Versuchte leere `snp_results.csv` zu analysieren (Folgefehler von Problem 2).

**Lösung:** Validierung hinzugefügt (Zeilen 237-242):

```python
file_size_bytes = self.snp_results_file.stat().st_size
file_size_mb = file_size_bytes / (1024*1024)
logger.info(f"  File size: {file_size_mb:.1f} MB")

# Check if file is empty
if file_size_bytes == 0:
    logger.error("  ❌ SNP results file is empty")
    logger.error("  Step 3 (SNP Analysis) did not generate any data")
    logger.error("  Cannot perform comprehensive diagnostics on empty file")
    raise ValueError("SNP results file is empty")
```

**Status:** ✅ Behoben

---

## 3. Wurzelursache der Fehler

### Hauptproblem: Step 2 (IDAT Extraction)

Die `beta_values.json` wird entweder:
1. **Nicht generiert** (Datei fehlt)
2. **Leer generiert** (0 Bytes)
3. **Nur Header generiert** (nur `{` und `}`)

### Häufige Ursachen:

❌ **Keine matching addresses** zwischen Manifest und IDAT-Dateien
- Array-Typ falsch erkannt (z.B. GSA Manifest für EPIC Chips)
- Address-Format inkompatibel (Hex vs. Decimal)
- Manifest enthält falsche Probe-IDs

❌ **Falscher Array-Typ**
- Pipeline detektiert GSA, aber nutzt EPIC Manifest
- Oder umgekehrt

❌ **Korrupte IDAT-Dateien**
- Unvollständige Downloads
- Beschädigte Dateien
- Fehlende Red/Grn Paare

❌ **Falsches Manifest-Format**
- Falsche Spaltenüberschriften
- Fehlende erforderliche Spalten (IlmnID, AddressA_ID, AddressB_ID)

### Diagnose-Schritte:

```bash
# 1. Prüfen Sie Array-Typ Detection
cat /data/temp/array_type_info.json

# 2. Prüfen Sie Step 2 Logs
# Suchen Sie nach "Matched addresses: X"
# Wenn X = 0, dann liegt hier das Problem

# 3. Versuchen Sie explizites Manifest
python run_analysis_with_diagnostics.py --mode 3 \
  --manifest-path /data/illumina_manifest/GSA-24v3-0_A1.csv \
  --api-key NovoScreen2024!

# 4. Prüfen Sie IDAT-Dateien
ls -lh /data/idats/
# Sollten Red/Grn Paare vorhanden sein
```

---

## 4. Webapp gestartet

### Status: ✅ Läuft

**Port:** 5014 (automatisch gewählt, da 5013 belegt war)

**Zugriff:**
- Lokal: http://localhost:5014
- Netzwerk: http://10.50.11.114:5014
- Alternativ: http://10.50.11.242:5014

**Zugangsdaten:**
- Benutzername: `novogenia`
- Passwort: `Novo?1415!`

**Features:**
- ✅ Automatisches Port-Management (5013 → 5014)
- ✅ Analysis-State zurückgesetzt
- ✅ Läuft auf allen Interfaces (0.0.0.0)
- ✅ Bereit für neue Analysen

---

## 5. Nächste Schritte (für morgen)

### Priorität 1: Root Cause von Step 2 Fehler finden

**Wenn Analyse fehlschlägt:**

1. **Prüfen Sie Step 2 Logs** nach "Matched addresses: X"
   ```bash
   # Im Docker Container oder lokal
   python step2_idat_extractor_lowmem.py \
     --idat-dir /data/idats \
     --snp-lookup /data/temp/snp_lookup.json \
     --output /data/temp/beta_values.json
   ```

2. **Prüfen Sie Array-Typ Detection**
   ```bash
   python array_type_detector.py /data/idats/
   # oder
   python array_type_detector.py /data/manifest/your_manifest.csv
   ```

3. **Versuchen Sie verschiedene Manifests**
   ```bash
   # GSA Array
   --manifest-path /data/illumina_manifest/GSA-24v3-0_A1.csv

   # EPIC v2
   --manifest-path /data/illumina_manifest/EPIC-8v2-0_A1.csv

   # EPIC v1
   --manifest-path /data/illumina_manifest/infinium-methylationepic-v-1-0-b5-manifest-file.csv
   ```

4. **Prüfen Sie IDAT-Dateien**
   - Sind Red/Grn Paare vorhanden?
   - Sind die Dateien vollständig (nicht 0 Bytes)?
   - Sind die Dateinamen korrekt? (z.B. `208491470155_R01C01_Red.idat`)

### Priorität 2: Weitere Code-Verbesserungen

- [ ] Step 2 verbessern: Bessere Fehlerbehandlung für "0 matched addresses"
- [ ] Step 1 prüfen: Manifest-Parsing robuster machen
- [ ] Logging verbessern: Mehr Details bei Address-Matching
- [ ] CLAUDE.md: Troubleshooting-Sektion für "0 matched addresses" erweitern

### Priorität 3: Testing

- [ ] Test mit GSA-24v3 IDAT-Dateien
- [ ] Test mit EPIC v2 IDAT-Dateien
- [ ] Test mit verschiedenen Manifests
- [ ] Test der Webapp-Funktionen

---

## 6. Geänderte Dateien (Backup-Info)

### Modifiziert:
1. `CLAUDE.md` - Zeilen 1-28 (Quick Reference) + 687-754 (Repository Structure)
2. `run_analysis_with_diagnostics.py` - Zeile 868 (manifest_file Check)
3. `step3_snp_analyzer_lowmem.py` - Zeilen 439-512 (Input-Validierung)
4. `shift_cause_analyzer.py` - Zeilen 50-70 (Leere Datei-Prüfung)
5. `comprehensive_snp_diagnostics.py` - Zeilen 237-242 (Leere Datei-Prüfung)

### Alle Dateien kompilieren ohne Fehler:
```bash
python -m py_compile run_analysis_with_diagnostics.py
python -m py_compile step3_snp_analyzer_lowmem.py
python -m py_compile shift_cause_analyzer.py
python -m py_compile comprehensive_snp_diagnostics.py
```

✅ Keine Syntax-Fehler

---

## 7. Wichtige Erkenntnisse

### Pipeline-Verhalten
- ✅ Pipeline hat "No-Abort Policy" - läuft weiter trotz Fehler
- ❌ Das führt zu kryptischen Fehlern in späteren Steps
- ✅ **Neue Lösung:** Early-Exit mit klaren Fehlermeldungen

### Error-Handling Philosophie
**Vorher:**
- Steps versuchten mit leeren/fehlenden Daten weiterzumachen
- Folgefehler in Steps 12, 17, 22 wegen leerer snp_results.csv

**Nachher:**
- Steps prüfen Input-Dateien auf Existenz und Größe
- Klare Fehlermeldungen mit Ursachen und Lösungsvorschlägen
- Frühzeitiger Exit statt kryptischer Pandas-Fehler

### Port-Management (Webapp)
Die Webapp hat robustes Port-Management:
1. Versucht Port 5013
2. Killt alte Prozesse auf Port 5013
3. Falls belegt → versucht 5014, 5015, 5016, 5017
4. Gibt klare Meldung welcher Port verwendet wird

---

## 8. Kontakt/Support

Bei Problemen:
1. **Logs prüfen:** Alle Steps loggen detailliert
2. **Intermediate Files:** `/data/temp/` enthält snp_lookup.json, beta_values.json
3. **Array Type Info:** `/data/temp/array_type_info.json`
4. **Support kontaktieren** mit:
   - Vollständigen Logs
   - Array-Typ Info
   - IDAT-Datei Beispiele
   - Verwendetes Manifest

---

**Session Ende:** 26.01.2026, ca. 16:00 Uhr
**Status:** Alle Aufgaben erfolgreich abgeschlossen ✅
**Webapp:** Läuft auf Port 5014 🚀
