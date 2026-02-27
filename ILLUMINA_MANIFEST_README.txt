================================================================================
ILLUMINA OFFICIAL MANIFEST - INSTALLATION INSTRUCTIONS
================================================================================

Um das offizielle Illumina-Manifest zu verwenden, müssen Sie es manuell
herunterladen und im Docker-Container bereitstellen.

SCHRITT 1: Manifest herunterladen
----------------------------------
Besuchen Sie die Illumina Support-Website:
https://support.illumina.com/

Suchen Sie nach dem Manifest für Ihr Array:
- BeadChip: Infinium MethylationEPIC v2.0
- Manifest-Datei: EPIC-8v2-0_A1.csv (oder entsprechend Ihres Arrays)

SCHRITT 2: Manifest platzieren
-------------------------------
Erstellen Sie einen Ordner für Illumina-Manifests:

Windows:
  C:\Users\[IhrName]\Desktop\genome_studio_docker\illumina_manifest\

Linux/Mac:
  ~/genome_studio_docker/illumina_manifest/

Kopieren Sie das heruntergeladene Manifest in diesen Ordner:
  EPIC-8v2-0_A1.csv  (oder andere Manifest-Datei)

SCHRITT 3: Docker-Befehl anpassen
----------------------------------
Beim Start des Docker-Containers muss das Illumina-Manifest-Verzeichnis
gemountet werden:

docker run --rm \
  -v "/pfad/zu/idats:/data/idats" \
  -v "/pfad/zu/output:/data/output" \
  -v "/pfad/zu/manifest:/data/manifest" \
  -v "/pfad/zu/illumina_manifest:/data/illumina_manifest" \  # <-- NEU
  -v "/pfad/zu/temp:/data/temp" \
  genome-studio-complete

SCHRITT 4: Web-Interface nutzen
--------------------------------
In der Web-Oberfläche können Sie dann zwischen zwei Optionen wählen:
☐ Eigenes Manifest verwenden (Standard)
☑ Illumina-Manifest verwenden

ALTERNATIVE ARRAY-TYPEN:
========================
Falls Sie ein anderes Array verwenden, passen Sie den Pfad in
run_analysis_with_diagnostics.py an:

Zeile 41:
  manifest_file = Path("/data/illumina_manifest/[IHR_MANIFEST].csv")

Beispiele:
- Infinium MethylationEPIC v1.0: EPIC-8v1-0_A1.csv
- Infinium HD: InfiniumOmni2-5-8v1-5_A1.csv
- Andere: Siehe Illumina Support

================================================================================
