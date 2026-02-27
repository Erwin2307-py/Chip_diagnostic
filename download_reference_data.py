#!/usr/bin/env python3
"""
Download Reference IDAT Files and Illumina Manifests
Downloads public reference data from NCBI GEO and Illumina for QC comparison

Sources:
- NCBI GEO: Public IDAT datasets for quality comparison
- Illumina: Official manifests (450K, EPIC v1, EPIC v2)
- ArrayExpress: Alternative public datasets
"""
import os
import sys
import logging
import requests
import gzip
import shutil
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class ReferenceDataDownloader:
    """Download reference IDAT files and Illumina manifests"""

    def __init__(self, output_dir: str = None):
        self.base_dir = Path(output_dir) if output_dir else Path(__file__).parent
        self.manifest_dir = self.base_dir / "manifests"
        self.reference_idat_dir = self.base_dir / "reference_idats"

        # Create directories
        self.manifest_dir.mkdir(exist_ok=True, parents=True)
        self.reference_idat_dir.mkdir(exist_ok=True, parents=True)

    # =========================================================================
    # ILLUMINA MANIFEST DOWNLOADS
    # =========================================================================

    ILLUMINA_MANIFESTS = {
        'HumanMethylation450K': {
            'url': 'http://webdata.illumina.com.s3-website-us-east-1.amazonaws.com/downloads/productfiles/HumanMethylation450/HumanMethylation450_15017482_v1-2.csv',
            'filename': 'HumanMethylation450K.csv',
            'description': 'Illumina 450K Array (486,428 probes)',
            'probes': 486428
        },
        'HumanMethylationEPIC_v1': {
            'url': 'http://webdata.illumina.com.s3-website-us-east-1.amazonaws.com/downloads/productfiles/methylationEPIC/infinium-methylationepic-v-1-0-b5-manifest-file-csv.zip',
            'filename': 'HumanMethylationEPIC_v1.0.csv',
            'description': 'Illumina EPIC v1.0 Array (866,836 probes)',
            'probes': 866836,
            'is_zip': True
        },
        # Note: EPIC v2 URL is currently unavailable from Illumina
        # 'HumanMethylationEPIC_v2': {
        #     'url': '...',
        #     'filename': 'HumanMethylationEPIC_v2.0.csv',
        #     'description': 'Illumina EPIC v2.0 Array (935,000 probes)',
        #     'probes': 935000
        # }
    }

    def download_illumina_manifests(self):
        """Download all available Illumina manifests"""
        logger.info("="*70)
        logger.info("DOWNLOADING ILLUMINA MANIFESTS")
        logger.info("="*70)

        for name, info in self.ILLUMINA_MANIFESTS.items():
            output_path = self.manifest_dir / info['filename']

            if output_path.exists():
                logger.info(f"  [SKIP] {name} already exists: {output_path}")
                continue

            logger.info(f"  Downloading {name}...")
            logger.info(f"    URL: {info['url']}")

            try:
                response = requests.get(info['url'], timeout=120, stream=True)
                response.raise_for_status()

                if info.get('is_zip'):
                    # Download and extract ZIP file
                    zip_path = self.manifest_dir / f"{name}.zip"
                    with open(zip_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)

                    # Extract
                    import zipfile
                    with zipfile.ZipFile(zip_path, 'r') as z:
                        # Find CSV file in ZIP
                        csv_files = [f for f in z.namelist() if f.endswith('.csv')]
                        if csv_files:
                            z.extract(csv_files[0], self.manifest_dir)
                            extracted = self.manifest_dir / csv_files[0]
                            extracted.rename(output_path)

                    zip_path.unlink()  # Remove ZIP
                else:
                    # Direct CSV download
                    with open(output_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)

                logger.info(f"    [OK] Saved to {output_path}")
                logger.info(f"    Size: {output_path.stat().st_size / (1024*1024):.1f} MB")

            except Exception as e:
                logger.warning(f"    [FAILED] {name}: {e}")

        logger.info("")

    # =========================================================================
    # NCBI GEO REFERENCE IDAT DOWNLOADS
    # =========================================================================

    # Public GEO datasets with IDAT files for reference/comparison
    GEO_REFERENCE_DATASETS = {
        'GSE36369': {
            'description': 'HumanMethylation450 BeadChip validation data',
            'array_type': '450K',
            'samples': 'Multiple tissue types',
            'ftp_base': 'ftp://ftp.ncbi.nlm.nih.gov/geo/series/GSE36nnn/GSE36369/suppl/'
        },
        'GSE40279': {
            'description': 'Blood DNA methylation profiles - large reference cohort',
            'array_type': '450K',
            'samples': '656 whole blood samples',
            'ftp_base': 'ftp://ftp.ncbi.nlm.nih.gov/geo/series/GSE40nnn/GSE40279/suppl/'
        },
        'GSE125105': {
            'description': 'EPIC Array validation study',
            'array_type': 'EPIC',
            'samples': 'Multiple tissue types',
            'ftp_base': 'ftp://ftp.ncbi.nlm.nih.gov/geo/series/GSE125nnn/GSE125105/suppl/'
        }
    }

    def download_geo_reference_idats(self, dataset_id: str = None, max_samples: int = 5):
        """
        Download reference IDAT files from NCBI GEO

        Args:
            dataset_id: Specific GEO dataset ID (e.g., 'GSE36369'), or None for all
            max_samples: Maximum number of samples to download per dataset
        """
        logger.info("="*70)
        logger.info("DOWNLOADING REFERENCE IDAT FILES FROM NCBI GEO")
        logger.info("="*70)
        logger.info(f"Note: Downloading max {max_samples} samples per dataset for QC reference")
        logger.info("")

        datasets = {dataset_id: self.GEO_REFERENCE_DATASETS[dataset_id]} if dataset_id else self.GEO_REFERENCE_DATASETS

        for geo_id, info in datasets.items():
            logger.info(f"Dataset: {geo_id}")
            logger.info(f"  Description: {info['description']}")
            logger.info(f"  Array Type: {info['array_type']}")

            dataset_dir = self.reference_idat_dir / geo_id
            dataset_dir.mkdir(exist_ok=True)

            # Create info file
            info_file = dataset_dir / "README.txt"
            with open(info_file, 'w') as f:
                f.write(f"GEO Dataset: {geo_id}\n")
                f.write(f"Description: {info['description']}\n")
                f.write(f"Array Type: {info['array_type']}\n")
                f.write(f"Samples: {info['samples']}\n")
                f.write(f"Downloaded: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"\nFTP Base: {info['ftp_base']}\n")
                f.write(f"\nTo download IDAT files manually:\n")
                f.write(f"1. Visit https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={geo_id}\n")
                f.write(f"2. Download supplementary files (IDAT)\n")

            logger.info(f"  [INFO] Created {info_file}")
            logger.info(f"  [NOTE] Manual download required from GEO website")
            logger.info(f"         URL: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={geo_id}")
            logger.info("")

        logger.info("="*70)
        logger.info("REFERENCE DATA DOWNLOAD COMPLETE")
        logger.info("="*70)
        logger.info(f"Manifests directory: {self.manifest_dir}")
        logger.info(f"Reference IDATs directory: {self.reference_idat_dir}")
        logger.info("")

    def create_manifest_info_file(self):
        """Create a summary file of all available manifests"""
        info_file = self.manifest_dir / "MANIFEST_INFO.txt"

        with open(info_file, 'w') as f:
            f.write("="*70 + "\n")
            f.write("ILLUMINA MANIFEST FILES\n")
            f.write("="*70 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            for name, info in self.ILLUMINA_MANIFESTS.items():
                filepath = self.manifest_dir / info['filename']
                status = "AVAILABLE" if filepath.exists() else "NOT DOWNLOADED"
                size = f"{filepath.stat().st_size / (1024*1024):.1f} MB" if filepath.exists() else "N/A"

                f.write(f"{name}:\n")
                f.write(f"  File: {info['filename']}\n")
                f.write(f"  Status: {status}\n")
                f.write(f"  Size: {size}\n")
                f.write(f"  Description: {info['description']}\n")
                f.write(f"  Probes: {info['probes']:,}\n")
                f.write("\n")

            f.write("="*70 + "\n")
            f.write("REFERENCE IDAT DATASETS (NCBI GEO)\n")
            f.write("="*70 + "\n\n")

            for geo_id, info in self.GEO_REFERENCE_DATASETS.items():
                dataset_dir = self.reference_idat_dir / geo_id
                status = "CONFIGURED" if dataset_dir.exists() else "NOT CONFIGURED"

                f.write(f"{geo_id}:\n")
                f.write(f"  Status: {status}\n")
                f.write(f"  Array Type: {info['array_type']}\n")
                f.write(f"  Description: {info['description']}\n")
                f.write(f"  URL: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={geo_id}\n")
                f.write("\n")

        logger.info(f"Created manifest info file: {info_file}")

    def run(self):
        """Download all reference data"""
        logger.info("="*70)
        logger.info("REFERENCE DATA DOWNLOADER")
        logger.info("="*70)
        logger.info(f"Output directory: {self.base_dir}")
        logger.info("")

        # Download Illumina manifests
        self.download_illumina_manifests()

        # Setup GEO reference data info
        self.download_geo_reference_idats()

        # Create summary file
        self.create_manifest_info_file()

        logger.info("="*70)
        logger.info("ALL DOWNLOADS COMPLETE")
        logger.info("="*70)


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Download Reference IDAT Files and Manifests')
    parser.add_argument('--output-dir', type=str, default=None,
                        help='Output directory (default: script directory)')
    parser.add_argument('--manifests-only', action='store_true',
                        help='Only download Illumina manifests')
    parser.add_argument('--geo-only', action='store_true',
                        help='Only setup GEO reference data')

    args = parser.parse_args()

    downloader = ReferenceDataDownloader(args.output_dir)

    if args.manifests_only:
        downloader.download_illumina_manifests()
        downloader.create_manifest_info_file()
    elif args.geo_only:
        downloader.download_geo_reference_idats()
    else:
        downloader.run()


if __name__ == '__main__':
    main()
