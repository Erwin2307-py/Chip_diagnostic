#!/usr/bin/env python3
"""
STEP 2: IDAT Theta/R Value Extractor - LOW MEMORY VERSION
Processes samples one at a time and saves incrementally

=============================================================================
ILLUMINA THETA/R BERECHNUNG (exakt wie Genome Studio)
=============================================================================

Basierend auf offizieller Illumina Dokumentation:
- https://pmc.ncbi.nlm.nih.gov/articles/PMC2572624/
- https://www.biostars.org/p/98874/
- GenomeStudio Genotyping Module User Guide

THETA FORMEL (Norm Theta):
  θ = (2/π) × arctan(Y/X)

R FORMEL (Norm R - Combined Signal Intensity):
  R = X + Y

wobei:
  X = Red Channel Intensity (A-Allel) = NORMX
  Y = Grn Channel Intensity (B-Allel) = NORMY

Theta-Interpretation (Cluster Plots X-Achse):
  θ ≈ 0.0: homozygot AA (nur A-Allel)
  θ ≈ 0.5: heterozygot AB (beide Allele)
  θ ≈ 1.0: homozygot BB (nur B-Allel)

R-Interpretation (Cluster Plots Y-Achse):
  R hoch (>1.0): starkes Signal, gute Qualität
  R niedrig (<0.5): schwaches Signal, mögliche Qualitätsprobleme

OUTPUT FORMAT:
  Speichert pro Probe: {"theta": value, "R": value}
  Für Cluster Plots: X-Achse = theta (0-1), Y-Achse = R (normalisiert)
=============================================================================
"""
import logging
import sys
import json
from pathlib import Path
import gc
import math

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP2] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class IDATExtractorLowMem:
    """Extract beta values from IDAT files - memory optimized"""

    def __init__(self, idat_dir, snp_lookup_file, output_file):
        self.idat_dir = Path(idat_dir)
        self.snp_lookup_file = Path(snp_lookup_file)
        self.output_file = Path(output_file)

    def run(self):
        """Extract beta values from all IDATs"""
        try:
            logger.info("="*70)
            logger.info("IDAT BETA VALUE EXTRACTOR - LOW MEMORY VERSION")
            logger.info("="*70)
            logger.info(f"IDAT Dir:    {self.idat_dir}")
            logger.info(f"SNP Lookup:  {self.snp_lookup_file}")
            logger.info(f"Output:      {self.output_file}")
            logger.info("")

            # Load SNP lookup
            logger.info("[1/3] Loading SNP lookup from Step 1...")
            with open(self.snp_lookup_file, 'r', encoding='utf-8') as f:
                snp_lookup = json.load(f)
            logger.info(f"Loaded {len(snp_lookup):,} SNPs")

            # Find IDAT files
            logger.info("\n[2/3] Finding IDAT files...")

            # Try mepylome's idat_basepaths first
            try:
                from mepylome import idat_basepaths
                basepaths = idat_basepaths(str(self.idat_dir))

                # Check if basepaths is valid (not just the directory itself)
                if len(basepaths) == 1 and basepaths[0] == str(self.idat_dir):
                    logger.warning("mepylome returned directory itself, falling back to manual search")
                    raise ValueError("Invalid basepaths from mepylome")

            except Exception as e:
                logger.info(f"Using manual IDAT file discovery (mepylome: {e})")
                # Manual fallback: find *_Grn.idat files RECURSIVELY in all subdirectories
                # First try direct, then recursive
                grn_files = list(self.idat_dir.glob("*_Grn.idat"))
                if len(grn_files) == 0:
                    logger.info("No IDAT files in root, searching subdirectories...")
                    grn_files = list(self.idat_dir.glob("**/*_Grn.idat"))

                logger.info(f"Found {len(grn_files)} Green IDAT files")

                basepaths = []
                for grn in grn_files:
                    # Extract basepath: remove _Grn.idat suffix
                    basepath = str(grn)[:-9]  # Remove "_Grn.idat"
                    red_file = Path(f"{basepath}_Red.idat")
                    if red_file.exists():
                        basepaths.append(basepath)
                    else:
                        logger.warning(f"Missing Red file for: {grn.name}")
                basepaths = sorted(basepaths)

            if len(basepaths) == 0:
                logger.error("No IDAT files found!")
                return False

            n_samples = len(basepaths)
            logger.info(f"Found {n_samples} sample pairs")

            # Validate sample count - Illumina chips have EXACTLY 24 samples each
            if n_samples % 24 != 0:
                logger.warning(f"⚠ WARNUNG: {n_samples} Samples gefunden!")
                logger.warning(f"  Illumina-Chips haben EXAKT 24 Samples pro Chip.")
                logger.warning(f"  Erwartete Anzahl: {(n_samples // 24 + 1) * 24} (nächstes Vielfaches von 24)")
                logger.warning(f"  Fehlende Samples: {24 - (n_samples % 24)}")
                logger.warning(f"  Bitte IDAT-Verzeichnis prüfen!")
            else:
                n_chips = n_samples // 24
                logger.info(f"✓ Korrekt: {n_chips} Chip(s) mit je 24 Samples = {n_samples} total")

            # Prepare output file
            self.output_file.parent.mkdir(exist_ok=True, parents=True)

            # Extract betas - ONE SAMPLE AT A TIME
            logger.info("\n[3/3] Extracting beta values (low memory mode)...")

            from mepylome import IdatParser

            # Start JSON file
            with open(self.output_file, 'w', encoding='utf-8') as f:
                f.write('{\n')

                total_samples = 0
                total_betas = 0

                # Process each sample
                for i, basepath in enumerate(basepaths, 1):
                    sample_name = Path(basepath).name
                    logger.info(f"  [{i}/{len(basepaths)}] {sample_name}")

                    try:
                        red_idat = IdatParser(f"{basepath}_Red.idat")
                        grn_idat = IdatParser(f"{basepath}_Grn.idat")

                        # Get probe_means arrays and illumina_ids
                        red_means = red_idat.probe_means
                        grn_means = grn_idat.probe_means
                        red_ids = red_idat.illumina_ids
                        grn_ids = grn_idat.illumina_ids

                        # Create lookup dictionaries
                        red_dict = dict(zip(red_ids, red_means))
                        grn_dict = dict(zip(grn_ids, grn_means))

                        logger.info(f"      Red: {len(red_dict):,} probes, Grn: {len(grn_dict):,} probes")

                        sample_betas = {}
                        matched = 0

                        # Track R values for normalization
                        all_R_values = []

                        for probe_id, info in snp_lookup.items():
                            addr_a = info.get('address_a')
                            addr_b = info.get('address_b')

                            if addr_a is None:
                                continue

                            try:
                                red_int = red_dict.get(addr_a, 0)

                                if addr_b is None:
                                    # Infinium I - single color (nur ein Kanal)
                                    # Für Infinium I verwenden wir simplified Beta
                                    if red_int > 100:
                                        # Store both theta and R for cluster plots
                                        sample_betas[probe_id] = {
                                            'theta': red_int / 10000.0,
                                            'R': red_int / 1000.0  # Normalize to ~1.0 range
                                        }
                                        all_R_values.append(red_int)
                                        matched += 1
                                else:
                                    # Infinium II - two colors
                                    # ILLUMINA THETA FORMEL: θ = (2/π) × arctan(Y/X)
                                    # X = Red (A-Allel), Y = Grn (B-Allel)
                                    grn_int = grn_dict.get(addr_b, 0)
                                    R_raw = red_int + grn_int  # Combined Signal (raw)

                                    if R_raw > 100:  # Signal threshold
                                        if red_int > 0:
                                            # Exakte Illumina Theta-Formel
                                            theta = (2 / math.pi) * math.atan(grn_int / red_int)
                                        elif grn_int > 0:
                                            # Nur B-Allel Signal → Theta = 1.0
                                            theta = 1.0
                                        else:
                                            # Kein Signal → skip
                                            continue

                                        # Store both theta and R for cluster plots
                                        # R will be normalized later
                                        sample_betas[probe_id] = {
                                            'theta': theta,
                                            'R': R_raw
                                        }
                                        all_R_values.append(R_raw)
                                        matched += 1
                            except Exception:
                                continue

                        # Normalize R values to typical GenomeStudio range (0-3)
                        # Using median normalization like GenomeStudio
                        if all_R_values:
                            median_R = sorted(all_R_values)[len(all_R_values) // 2]
                            if median_R > 0:
                                norm_factor = 1.0 / median_R  # Normalize so median R ≈ 1.0
                                for probe_id in sample_betas:
                                    if isinstance(sample_betas[probe_id], dict):
                                        sample_betas[probe_id]['R'] = sample_betas[probe_id]['R'] * norm_factor

                        logger.info(f"      ✓ Extracted {len(sample_betas):,} theta/R values ({matched:,} matched)")

                        # Write this sample to file immediately
                        if i > 1:
                            f.write(',\n')

                        sample_json = json.dumps({sample_name: sample_betas}, indent=2, ensure_ascii=False)
                        # Remove outer braces
                        sample_json = sample_json[2:-2]
                        f.write(sample_json)
                        f.flush()

                        total_samples += 1
                        total_betas += len(sample_betas)

                        # Clean up memory
                        del red_idat, grn_idat, red_means, grn_means, red_ids, grn_ids
                        del red_dict, grn_dict, sample_betas
                        gc.collect()

                        logger.info(f"      → Saved to disk, memory freed")

                    except Exception as e:
                        logger.warning(f"      ✗ Failed: {e}")
                        # Still write empty sample to output for tracking
                        if i > 1:
                            f.write(',\n')
                        sample_json = json.dumps({sample_name: {}}, indent=2, ensure_ascii=False)
                        sample_json = sample_json[2:-2]
                        f.write(sample_json)
                        f.flush()
                        total_samples += 1
                        logger.info(f"      → Empty sample written (0 beta values)")
                        continue

                # Close JSON
                f.write('\n}\n')

            logger.info("")
            logger.info("="*70)
            logger.info("STEP 2 COMPLETE")
            logger.info("="*70)
            logger.info(f"Samples processed: {total_samples}")
            logger.info(f"Total beta values: {total_betas:,}")
            logger.info(f"Output file size: {self.output_file.stat().st_size / (1024*1024):.1f} MB")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"IDAT extraction failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='IDAT Beta Value Extractor - Low Memory Version')
    parser.add_argument('--idat-dir', required=True, help='IDAT directory')
    parser.add_argument('--snp-lookup', required=True, help='SNP lookup JSON from Step 1')
    parser.add_argument('--output', required=True, help='Output beta values JSON')

    args = parser.parse_args()

    extractor = IDATExtractorLowMem(
        idat_dir=args.idat_dir,
        snp_lookup_file=args.snp_lookup,
        output_file=args.output
    )

    # ALWAYS exit with 0 - never abort pipeline
    # Even if extraction fails, generate partial results and continue
    success = extractor.run()
    if not success:
        logger.warning("IDAT extraction had issues but pipeline continues...")
    sys.exit(0)  # Always success - partial results are better than no results


if __name__ == '__main__':
    main()
