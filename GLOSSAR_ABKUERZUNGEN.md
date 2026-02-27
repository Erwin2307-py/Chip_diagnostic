# Glossar: Abkürzungen und Fachbegriffe

## Wichtigste Metriken - Schnellreferenz

| Metrik | Bedeutung | Guter Wert | Schlechter Wert | Wichtigkeit |
|--------|-----------|------------|-----------------|-------------|
| **Call Rate** | Erfolgsquote | >95% | <80% | ⭐⭐⭐⭐⭐ |
| **Std Beta** | Streuung | <0.10 | >0.20 | ⭐⭐⭐⭐⭐ |
| **Beta-Wert** | Genotyp-Basis | 0.0, 0.5, 1.0 | 0.2, 0.35, 0.65 | ⭐⭐⭐⭐⭐ |
| **Shift-Score** | Abweichung | <0.15 | >0.25 | ⭐⭐⭐⭐ |
| **No-Calls** | Fehlschläge | <5% | >20% | ⭐⭐⭐⭐ |

---

## Grundbegriffe

### SNP
**Vollständig:** Single Nucleotide Polymorphism
**Bedeutung:** Einzelnukleotid-Polymorphismus - eine Variation in einem einzelnen Basenpaar der DNA

**Erklärung:**
SNPs sind genetische Marker, die zur Identifizierung, Verwandtschaftsanalyse oder Krankheitsrisiko-Bestimmung verwendet werden. An einer bestimmten Position in der DNA kann bei verschiedenen Personen ein unterschiedliches Basenpaar vorkommen (z.B. A statt G).

**Warum wichtig:**
⭐⭐⭐⭐⭐ **ESSENTIELL** - SNPs sind die Grundlage der gesamten Analyse. Ohne SNPs keine Genotypisierung.

**Beispiel:**
Position auf Chromosom 5: Person A hat hier ein A, Person B hat ein G → SNP

---

### Beta-Wert
**Vollständig:** Methylierungsintensität / Methylation Beta Value
**Bedeutung:** Wert zwischen 0.0 und 1.0

**Erklärung:**
Der Beta-Wert gibt das Verhältnis von methylierten zu unmethylierten Signalen an. Er wird zur Genotyp-Bestimmung verwendet:
- **Beta < 0.3** → Genotyp AA (homozygot Allel A)
- **Beta 0.3 - 0.7** → Genotyp AB (heterozygot)
- **Beta > 0.7** → Genotyp BB (homozygot Allel B)

**Warum wichtig:**
⭐⭐⭐⭐⭐ **KRITISCH** - Der Beta-Wert ist die Basis für das Genotyp-Calling. Ohne korrekte Beta-Werte keine zuverlässigen Genotypen.

**Beispiel:**
- Beta = 0.05 → AA (klar homozygot)
- Beta = 0.50 → AB (ideal heterozygot)
- Beta = 0.95 → BB (klar homozygot)

---

### Call Rate
**Vollständig:** Genotyping Call Rate / Success Rate
**Bedeutung:** Erfolgsrate der Genotypisierung

**Erklärung:**
Prozentsatz der Proben, für die ein gültiger Genotyp bestimmt werden konnte.

**Berechnung:**
Call Rate = (Anzahl erfolgreiche Genotypen) / (Anzahl Gesamtproben) × 100%

**Warum wichtig:**
⭐⭐⭐⭐⭐ **WICHTIGSTES QC-KRITERIUM** - Zeigt die Qualität der Analyse. Niedrige Call Rate deutet auf technische Probleme, schlechte DNA-Qualität oder problematische SNPs hin.

**Beispiele:**
- 24/24 Proben = 100% Call Rate = ⭐⭐⭐⭐⭐ Perfekt
- 22/24 Proben = 91.7% Call Rate = ⭐⭐⭐⭐ Sehr gut
- 11/24 Proben = 45.8% Call Rate = ❌ KRITISCH - SNP ausschließen!

---

### Std Beta
**Vollständig:** Standard Deviation of Beta Values
**Bedeutung:** Standardabweichung der Beta-Werte

**Erklärung:**
Misst die Streuung der Beta-Werte über alle Proben hinweg. Ein niedriger Wert bedeutet, dass alle Proben mit dem gleichen Genotyp sehr ähnliche Beta-Werte haben (enge Cluster). Ein hoher Wert bedeutet große Streuung (weite, überlappende Cluster).

**Warum wichtig:**
⭐⭐⭐⭐⭐ **WICHTIG** - Zeigt die Clustering-Qualität. Schlechtes Clustering → unsichere Genotypen.

**Bewertung:**
- **<0.10:** ⭐⭐⭐⭐⭐ Sehr gut (sehr enge Cluster)
- **0.10-0.15:** ⭐⭐⭐⭐ Gut (normale Streuung)
- **0.15-0.20:** ⭐⭐⭐ Auffällig (erhöhte Streuung - prüfen!)
- **>0.20:** ❌ Kritisch (sehr hohe Streuung - ausschließen!)

---

### AA / AB / BB
**Vollständig:** Genotypen
**Bedeutung:** Die drei möglichen SNP-Genotypen

**Erklärung:**
- **AA:** Homozygot für Allel A (beide Chromosomen haben Allel A) → Beta < 0.3
- **AB:** Heterozygot (ein Chromosom hat A, das andere B) → Beta 0.3-0.7
- **BB:** Homozygot für Allel B (beide Chromosomen haben Allel B) → Beta > 0.7

**Warum wichtig:**
⭐⭐⭐⭐⭐ **ESSENTIELL** - Das ist das Ergebnis der Analyse! Genotypen beschreiben die genetische Variation.

**Beispiel:**
SNP rs1234567 bei 3 Personen:
- Person 1: AA (beide Elternteile gaben A weiter)
- Person 2: AB (ein Elternteil gab A, der andere B)
- Person 3: BB (beide Elternteile gaben B weiter)

---

### NC
**Vollständig:** No Call
**Bedeutung:** Keine Genotyp-Bestimmung möglich

**Erklärung:**
Tritt auf bei:
- Schlechter Signalqualität
- DNA-Degradierung
- Technischen Problemen (Scanner, Hybridisierung)
- Proben-Kontamination

**Warum wichtig:**
⭐⭐⭐⭐ **WICHTIG** - Viele No-Calls senken die Call Rate und sind ein Indikator für Probleme.

**Beispiel:**
22 Proben: AA, AB, BB erkannt
2 Proben: NC (no call)
→ Call Rate = 22/24 = 91.7%

---

### Shift / Shift-Score
**Vollständig:** Allelic Shift / Beta Value Deviation
**Bedeutung:** Abweichung von erwarteten Clustern

**Erklärung:**
Der Shift-Score misst die Abweichung des Beta-Werts von den idealen Clustern (0.0, 0.5, 1.0). Ein Shift >0.15 deutet auf:
- Allelisches Ungleichgewicht (allelic imbalance)
- Copy Number Variations (CNV)
- Loss of Heterozygosity (LOH)
- Technische Probleme

**Warum wichtig:**
⭐⭐⭐⭐ **WICHTIG** - Zeigt biologische oder technische Anomalien. Kann auf Krebs, CNVs oder technische Fehler hinweisen.

**Beispiele:**
- Beta = 0.05, Genotyp AA → Shift = 0.05 → ✓ Normal
- Beta = 0.23, Genotyp AA → Shift = 0.23 → ❌ SHIFT! (zu weit von 0.0)
- Beta = 0.65, Genotyp AB → Shift = 0.15 → ⚠ Grenzwertig

---

## Erweiterte Konzepte

### PCA
**Vollständig:** Principal Component Analysis
**Bedeutung:** Hauptkomponentenanalyse

**Erklärung:**
Statistische Methode zur Dimensionsreduktion. Reduziert komplexe SNP-Daten auf wenige Hauptkomponenten (PC1, PC2, PC3...), um Muster zu erkennen.

**Wofür wird PCA verwendet:**
1. **Ausreißer-Detektion:** Welche Proben verhalten sich anders als die restlichen?
2. **Batch-Effekte:** Wurden verschiedene Probengruppen unterschiedlich verarbeitet?
3. **Populationsstruktur:** Gruppierung nach ethnischer Herkunft
4. **Qualitätskontrolle:** Identifikation problematischer Proben

**Warum wichtig:**
⭐⭐⭐⭐ **NÜTZLICH** - Ermöglicht Qualitätskontrolle und Strukturanalyse bei großen Datensätzen.

**Beispiel-Output:**
```
PC1 erklärt 15.3% der Varianz
PC2 erklärt 8.7% der Varianz
Ausreißer: Probe 208491470155_R01C01 (4.2 SD von Mittelwert)
```

---

### BAF
**Vollständig:** B Allele Frequency
**Bedeutung:** Frequenz des B-Allels

**Erklärung:**
- BAF = 0.0 → nur Allel A vorhanden (Genotyp AA)
- BAF = 0.5 → A und B gleich häufig (Genotyp AB)
- BAF = 1.0 → nur Allel B vorhanden (Genotyp BB)

BAF entspricht im Wesentlichen dem Beta-Wert und wird für CNV-Detektion und LOH-Analyse verwendet.

**Warum wichtig:**
⭐⭐⭐⭐ **WICHTIG** - Alternative Darstellung des Beta-Werts, besonders nützlich für CNV-Analyse.

---

### LRR
**Vollständig:** Log R Ratio
**Bedeutung:** Logarithmisches Intensitätsverhältnis

**Erklärung:**
Logarithmisches Verhältnis der beobachteten zur erwarteten Gesamt-Signalintensität.

**Interpretation:**
- **LRR ≈ 0:** Normale Kopienzahl (2 Kopien)
- **LRR > 0:** Duplikation (3+ Kopien)
- **LRR < 0:** Deletion (0-1 Kopien)

**Warum wichtig:**
⭐⭐⭐⭐ **WICHTIG** - Zeigt Copy Number Variations (CNV). Wichtig für Tumor-Analysen und CNV-Detektion.

**Beispiel:**
- LRR = 0.0 → 2 Kopien (normal)
- LRR = 0.3 → 3 Kopien (Duplikation)
- LRR = -0.7 → 1 Kopie (Deletion)

---

### CNV
**Vollständig:** Copy Number Variation
**Bedeutung:** Kopienzahl-Variation

**Erklärung:**
Abschnitte der DNA, die in unterschiedlicher Anzahl vorliegen können:
- **Deletion:** Weniger als 2 Kopien (0, 1)
- **Normal:** 2 Kopien
- **Duplikation:** Mehr als 2 Kopien (3, 4, 5...)

CNVs können Shifts verursachen und sind bei Tumor-DNA besonders häufig.

**Warum wichtig:**
⭐⭐⭐ **RELEVANT** - Erklärt manche Shifts. Bei Tumor-Proben biologisch bedingt, nicht technisch!

**Beispiel:**
Bei Tumorproben: Chromosom 17 hat 3 Kopien statt 2 → alle SNPs auf Chr17 zeigen Shifts

---

### LOH
**Vollständig:** Loss of Heterozygosity
**Bedeutung:** Verlust der Heterozygotie

**Erklärung:**
Ein Allel geht verloren. Häufig bei Tumorproben durch chromosomale Aberrationen.

**Zeigt sich als:**
Verschiebung von AB-Genotypen zu AA oder BB

**Warum wichtig:**
⭐⭐⭐ **RELEVANT** - Wichtiges biologisches Phänomen bei Krebs. Erklärt Shifts in Tumorproben.

**Beispiel:**
- Normalgewebe: AB (heterozygot)
- Tumorgewebe: AA (LOH - B-Allel ging verloren)

---

### QC
**Vollständig:** Quality Control
**Bedeutung:** Qualitätskontrolle

**Erklärung:**
Systematische Überprüfung der Datenqualität durch:
- Call Rate-Prüfung (>95%?)
- Std Beta-Prüfung (<0.10?)
- Clustering-Qualität
- Ausreißer-Detektion (PCA)
- Batch-Effekt-Analyse

**Warum wichtig:**
⭐⭐⭐⭐⭐ **ESSENTIELL** - Ohne QC keine validen Ergebnisse! Garbage in = Garbage out.

---

### Severity
**Vollständig:** Severity Level / Schweregrad
**Bedeutung:** Qualitätseinstufung der SNPs

**4 Kategorien:**
1. **OK:** Call Rate ≥95% UND Std Beta <0.10
2. **AUFFÄLLIG:** Call Rate 80-95% ODER Std Beta 0.10-0.15
3. **WARNUNG:** Call Rate 50-80% ODER Std Beta 0.15-0.20
4. **KRITISCH:** Call Rate <50% ODER Std Beta >0.20

**Warum wichtig:**
⭐⭐⭐⭐⭐ **WICHTIG** - Ermöglicht schnelle Qualitätsbeurteilung auf einen Blick.

---

### Clustering
**Vollständig:** Genotype Cluster Formation
**Bedeutung:** Genotyp-Cluster-Bildung

**Erklärung:**
Gruppierung der Beta-Werte in drei Cluster:
- **AA-Cluster:** um 0.0
- **AB-Cluster:** um 0.5
- **BB-Cluster:** um 1.0

**Gutes Clustering:**
- Enge Gruppierung innerhalb der Cluster
- Klare Trennung zwischen den Clustern
- Geringe Streuung (Std Beta <0.10)

**Schlechtes Clustering:**
- Weite Streuung innerhalb der Cluster
- Überlappung zwischen Clustern
- Hohe Streuung (Std Beta >0.20)

**Warum wichtig:**
⭐⭐⭐⭐⭐ **WICHTIG** - Basis für zuverlässige Genotypisierung. Schlechtes Clustering → unsichere Genotypen.

---

### Monomorphic
**Vollständig:** Monomorphic SNP
**Bedeutung:** Monomorpher SNP

**Erklärung:**
SNP zeigt nur einen Genotyp in allen Proben (z.B. alle 24 Proben haben AA, kein AB/BB).

**Ist das ein Problem?**
❌ **NEIN!** Kein technisches Problem, sondern populationsspezifisch. In dieser Stichprobe/Population kommt nur das A-Allel vor.

**Warum wichtig:**
⭐⭐ **NORMAL** - Biologisches Phänomen. SNP ist trotzdem korrekt genotypisiert, aber nicht informativ für diese Stichprobe.

**Beispiel:**
Alle 24 Proben aus Europa haben Genotyp AA. In afrikanischen Populationen könnte AB/BB vorkommen.

---

### Homozygot
**Vollständig:** Homozygous Genotype
**Bedeutung:** Beide Allele gleich

**Erklärung:**
Beide Kopien des Gens sind identisch:
- **Homozygot AA:** Beide Chromosomen haben Allel A → Beta nahe 0.0
- **Homozygot BB:** Beide Chromosomen haben Allel B → Beta nahe 1.0

**Warum wichtig:**
⭐⭐⭐ **BIOLOGISCHER GRUNDBEGRIFF**

---

### Heterozygot
**Vollständig:** Heterozygous Genotype
**Bedeutung:** Allele unterschiedlich

**Erklärung:**
Die zwei Kopien des Gens sind verschieden:
- **Heterozygot AB:** Ein Chromosom hat A, das andere B → Beta um 0.5

**Warum wichtig:**
⭐⭐⭐ **BIOLOGISCHER GRUNDBEGRIFF**

---

### Allel
**Vollständig:** Allele / Gene Variant
**Bedeutung:** Genvariante

**Erklärung:**
Eine von mehreren möglichen Formen eines Gens an einer bestimmten Position. Bei SNPs gibt es zwei Allele:
- Allel A (oft Reference-Allel)
- Allel B (oft Alternative-Allel)

**Warum wichtig:**
⭐⭐⭐ **BIOLOGISCHER GRUNDBEGRIFF**

---

### Probe / Sample
**Vollständig:** DNA Sample / Specimen
**Bedeutung:** DNA-Probe

**Erklärung:**
Eine einzelne Patientenprobe:
- Blutprobe
- Gewebeprobe
- Speichelprobe

Typischerweise werden 24 Proben gleichzeitig auf einem Array analysiert.

**Warum wichtig:**
⭐⭐⭐ **GRUNDBEGRIFF**

---

### Array / Chip
**Vollständig:** Microarray / BeadChip
**Bedeutung:** SNP-Array-Chip

**Erklärung:**
Glasträger mit hunderttausenden SNP-Sonden. NovoScreen verwendet Illumina-Arrays mit ~700.000 SNP-Positionen.

Ermöglicht simultane Analyse von 700.000+ SNPs in 24 Proben.

**Warum wichtig:**
⭐⭐⭐⭐⭐ **TECHNOLOGIE-GRUNDLAGE** - Ohne Array keine hochdurchsatz-SNP-Analyse.

---

### IDAT-Datei
**Vollständig:** Intensity Data File
**Bedeutung:** Illumina-Rohdatenformat

**Erklärung:**
Enthält Fluoreszenz-Intensitäten für jeden SNP. Zwei Dateien pro Probe:
- `*_Grn.idat` (grüner Kanal)
- `*_Red.idat` (roter Kanal)

**Warum wichtig:**
⭐⭐⭐⭐⭐ **INPUT-FORMAT** - Das sind die Rohdaten, die analysiert werden.

**Beispiel:**
```
208491470155_R01C01_Grn.idat
208491470155_R01C01_Red.idat
```

---

### Manifest
**Vollständig:** Array Manifest / Probe Annotation File
**Bedeutung:** SNP-Annotations-Datei

**Erklärung:**
CSV-Datei mit Informationen zu jedem SNP:
- SNP-Name (z.B. rs1234567)
- Chromosom (1-22, X, Y)
- Position (MAPINFO)
- DNA-Sequenz
- Probe-Typ

**Warum wichtig:**
⭐⭐⭐⭐⭐ **ESSENTIELL** - Ohne Manifest können die Signale nicht den genetischen Positionen zugeordnet werden. Ohne Manifest keine Analyse!

**Beispiel:**
```
Name,Chr,MapInfo,IlmnStrand,SNP
rs1234567,5,112043718,TOP,[T/C]
```

---

### Batch-Effekt
**Vollständig:** Batch Effect / Systematic Technical Variation
**Bedeutung:** Systematische Unterschiede zwischen Gruppen

**Erklärung:**
Technische Variation zwischen verschiedenen Analysedurchläufen:
- Verschiedene Tage
- Verschiedene Arrays/Chips
- Verschiedene Reagenzien-Chargen
- Verschiedene Operatoren

Kann echte biologische Unterschiede überlagern oder vortäuschen!

**Warum wichtig:**
⭐⭐⭐⭐ **WICHTIG ZU ERKENNEN** - Batch-Effekte können Ergebnisse verfälschen. Müssen in der Analyse berücksichtigt werden.

**Beispiel:**
Proben von Chip 1 haben systematisch niedrigere Call Rates als Proben von Chip 2 → Batch-Effekt!

---

## Zusammenfassung: Was ist wirklich wichtig?

### Absolut essentiell (immer prüfen):
1. **Call Rate** (>95%)
2. **Std Beta** (<0.10)
3. **Severity** (wieviele SNPs sind OK?)

### Sehr wichtig (regelmäßig prüfen):
4. **Shift-Score** (<0.15)
5. **No-Call %** (<5%)
6. **Beta-Werte** (passen sie zu den Clustern?)

### Nützlich für Troubleshooting:
7. **PCA** (Ausreißer? Batch-Effekte?)
8. **CNV/LOH** (bei Tumor-Proben)
9. **Clustering-Qualität** (bei problematischen SNPs)
