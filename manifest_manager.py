#!/usr/bin/env python3
"""
Manifest Manager - Handles Illumina manifest downloads and caching
"""
import logging
import os
from pathlib import Path
import requests
from urllib.parse import urlparse

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)


class ManifestManager:
    """Download and cache Illumina array manifests"""

    # Official Illumina manifest URLs
    MANIFEST_URLS = {
        'EPIC': 'https://support.illumina.com/content/dam/illumina-support/documents/downloads/productfiles/methylationepic/infinium-methylationepic-v-1-0-b5-manifest-file-csv.zip',
        'EPICv2': 'https://support.illumina.com/content/dam/illumina-support/documents/downloads/productfiles/methylationepic/infinium-methylationepic-v2-0-manifest-file-csv.zip',
        '450K': 'https://support.illumina.com/content/dam/illumina-support/documents/downloads/productfiles/humanmethylation450/humanmethylation450-15017482-v1-2-manifest-file-csv.zip',
        '27K': 'https://support.illumina.com/content/dam/illumina-support/documents/downloads/productfiles/humanmethylation27/humanmethylation27_270596_v1-2_a-csv.zip'
    }

    def __init__(self, cache_dir='/data/manifests'):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True, parents=True)
        logger.info(f"Manifest cache directory: {self.cache_dir}")

    def download_manifest(self, array_type):
        """Download Illumina manifest if not cached"""
        if array_type not in self.MANIFEST_URLS:
            logger.error(f"Unknown array type: {array_type}")
            logger.info(f"Supported types: {', '.join(self.MANIFEST_URLS.keys())}")
            return None

        url = self.MANIFEST_URLS[array_type]
        filename = Path(urlparse(url).path).name
        cache_file = self.cache_dir / filename

        # Check cache
        if cache_file.exists():
            logger.info(f"✓ Manifest already cached: {cache_file}")
            return cache_file

        # Download
        logger.info(f"Downloading {array_type} manifest from Illumina...")
        logger.info(f"URL: {url}")

        try:
            response = requests.get(url, stream=True, timeout=300)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            logger.info(f"Downloading {total_size / (1024*1024):.1f} MB...")

            with open(cache_file, 'wb') as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        progress = (downloaded / total_size) * 100
                        if downloaded % (1024*1024) == 0:  # Log every MB
                            logger.info(f"  {progress:.1f}% complete")

            logger.info(f"✓ Downloaded successfully: {cache_file}")
            return cache_file

        except requests.RequestException as e:
            logger.error(f"Download failed: {e}")
            if cache_file.exists():
                cache_file.unlink()
            return None

    def ensure_manifest(self, array_type):
        """Ensure manifest is available (download if needed)"""
        return self.download_manifest(array_type)

    def list_cached_manifests(self):
        """List all cached manifests"""
        cached = list(self.cache_dir.glob('*.zip')) + list(self.cache_dir.glob('*.csv'))
        logger.info(f"\nCached manifests ({len(cached)}):")
        for f in cached:
            size_mb = f.stat().st_size / (1024*1024)
            logger.info(f"  - {f.name} ({size_mb:.1f} MB)")
        return cached


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Manifest Manager')
    parser.add_argument('--download', choices=['EPIC', 'EPICv2', '450K', '27K'],
                       help='Download specific manifest')
    parser.add_argument('--download-all', action='store_true',
                       help='Download all standard manifests')
    parser.add_argument('--list', action='store_true',
                       help='List cached manifests')
    parser.add_argument('--cache-dir', default='/data/manifests',
                       help='Manifest cache directory')

    args = parser.parse_args()

    manager = ManifestManager(cache_dir=args.cache_dir)

    if args.list:
        manager.list_cached_manifests()

    if args.download:
        manager.download_manifest(args.download)

    if args.download_all:
        logger.info("Downloading all standard Illumina manifests...")
        for array_type in manager.MANIFEST_URLS.keys():
            logger.info(f"\n{'='*70}")
            logger.info(f"Processing {array_type}...")
            logger.info(f"{'='*70}")
            manager.download_manifest(array_type)

        logger.info(f"\n{'='*70}")
        logger.info("DOWNLOAD COMPLETE")
        logger.info(f"{'='*70}")
        manager.list_cached_manifests()


if __name__ == '__main__':
    main()
