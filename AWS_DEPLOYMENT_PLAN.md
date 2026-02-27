# NovoScreen AWS Deployment Plan

## Übersicht

Deployment des NovoScreen SNP-Analyse Systems auf AWS mit:
- Docker Hub für Image-Distribution
- S3 für Daten und Manifeste
- Optional: EC2/ECS für Cloud-Analyse

---

## Option 1: Docker Hub + S3 (Empfohlen)

### Architektur
```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Docker Hub     │     │    AWS S3       │     │   User PC       │
│  (Image)        │────▶│  (IDAT Data)    │────▶│  (Analyse)      │
│  novoscreen/    │     │  novoscreen-    │     │  docker pull    │
│  snp-analysis   │     │  data-bucket    │     │  + run          │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

### Komponenten

1. **Docker Hub Repository**
   - Image: `novogenia/novoscreen-snp-analysis:latest`
   - Enthält: Pipeline, Manifeste, Dependencies
   - Größe: ~2-3 GB

2. **AWS S3 Bucket**
   - Bucket: `novoscreen-data-{region}`
   - Struktur:
     ```
     s3://novoscreen-data-eu-central-1/
     ├── manifests/
     │   ├── NovoScreen01_20032937X376089_A2.csv
     │   ├── HumanMethylation450K.csv
     │   └── HumanMethylationEPIC_v1.0.csv
     ├── sample-data/
     │   └── test-chip/
     └── results/
         └── {timestamp}/
     ```

### Deployment Steps

#### 1. Docker Hub Setup
```bash
# Login to Docker Hub
docker login

# Tag image for Docker Hub
docker tag genome-studio-complete novogenia/novoscreen-snp-analysis:latest
docker tag genome-studio-complete novogenia/novoscreen-snp-analysis:v3.0

# Push to Docker Hub
docker push novogenia/novoscreen-snp-analysis:latest
docker push novogenia/novoscreen-snp-analysis:v3.0
```

#### 2. AWS S3 Setup
```bash
# Create S3 bucket
aws s3 mb s3://novoscreen-data-eu-central-1

# Upload manifests
aws s3 cp ManifestFile/ s3://novoscreen-data-eu-central-1/manifests/ --recursive

# Set bucket policy for authenticated access
aws s3api put-bucket-policy --bucket novoscreen-data-eu-central-1 --policy file://bucket-policy.json
```

#### 3. User Download Script
```bash
# Pull Docker image
docker pull novogenia/novoscreen-snp-analysis:latest

# Download manifests from S3
aws s3 sync s3://novoscreen-data-eu-central-1/manifests/ ./manifests/

# Run analysis
docker run -v ./idats:/data/idats -v ./output:/data/output novogenia/novoscreen-snp-analysis
```

---

## Option 2: AWS ECS/Fargate (Cloud-native)

### Architektur
```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  AWS ECR        │     │   AWS ECS       │     │    AWS S3       │
│  (Image)        │────▶│   (Fargate)     │────▶│   (In/Output)   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                              │
                              ▼
                        ┌─────────────────┐
                        │  AWS Lambda     │
                        │  (Trigger)      │
                        └─────────────────┘
```

### Vorteile
- Keine lokale Installation nötig
- Skalierbar für viele Chips
- Pay-per-use

### Nachteile
- Höhere Kosten
- Komplexere Setup
- Daten müssen zu AWS hochgeladen werden

---

## Empfohlene Lösung: Hybrid

### Phase 1: Docker Hub + S3 (Sofort)
1. Push Docker Image zu Docker Hub
2. Upload Manifeste zu S3
3. Erstelle Download/Setup Script für User

### Phase 2: Optional ECS (Später)
- Für Cloud-basierte Analyse
- API für automatische Verarbeitung

---

## Dateien für Deployment

### 1. docker-compose.aws.yml
```yaml
version: '3.8'
services:
  novoscreen:
    image: novogenia/novoscreen-snp-analysis:latest
    volumes:
      - ./idats:/data/idats
      - ./output:/data/output
      - ./manifests:/data/manifest
    environment:
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
    ports:
      - "5015:5015"
```

### 2. setup_from_aws.py
- Lädt Image von Docker Hub
- Synchronisiert Manifeste von S3
- Startet Webapp

### 3. bucket-policy.json
- IAM Policy für S3 Zugriff

---

## Geschätzte Kosten (AWS)

| Service | Nutzung | Kosten/Monat |
|---------|---------|--------------|
| S3 | 10 GB Manifeste | ~$0.25 |
| S3 Transfer | 50 GB/Monat | ~$4.50 |
| ECR (optional) | 5 GB Image | ~$0.50 |
| ECS Fargate (optional) | 10h/Monat | ~$15.00 |

**Total (Basis):** ~$5/Monat
**Total (mit ECS):** ~$20/Monat

---

## Nächste Schritte

1. [ ] Docker Hub Account/Org erstellen (novogenia)
2. [ ] Docker Image taggen und pushen
3. [ ] AWS S3 Bucket erstellen
4. [ ] Manifeste hochladen
5. [ ] Setup Scripts erstellen
6. [ ] Dokumentation aktualisieren
7. [ ] Test-Download von anderem PC

---

## Benötigte Credentials

- **Docker Hub:**
  - Username: ___________
  - Repository: novogenia/novoscreen-snp-analysis

- **AWS:**
  - Access Key ID: ___________
  - Secret Access Key: ___________
  - Region: eu-central-1 (Frankfurt)

---

## Sicherheitshinweise

1. Keine sensiblen Daten im Docker Image
2. S3 Bucket mit Authentifizierung
3. IAM Rollen für minimale Berechtigungen
4. Regelmäßige Image-Updates für Security Patches
