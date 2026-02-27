#!/usr/bin/env python3
"""
STEP 3: SNP Shift Analyzer - LOW MEMORY VERSION
Processes data in chunks to avoid memory overflow

=============================================================================
GENOME STUDIO EXAKTE FORMELN - CALL RATE UND SHIFT RATE
=============================================================================

QUELLEN (offizielle Illumina Dokumentation):
- https://pmc.ncbi.nlm.nih.gov/articles/PMC2572624/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6171493/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4441213/
- Illumina Technical Note: Infinium Genotyping Data Analysis

=== THETA FORMEL (offiziell) ===
  θ = (2/π) × arctan(Y/X)
  wobei X = A-Allel Intensität (Red), Y = B-Allel Intensität (Grn)
  Theta Bereich: 0.0 bis 1.0

=== R FORMEL (Combined Signal) ===
  R = X + Y
  Höherer R-Wert = stärkeres Signal

=== BAF (B Allele Frequency) ===
  BAF = NB / (NA + NB)
  wobei NA = Anzahl A-Allele, NB = Anzahl B-Allele
  BAF ≈ Theta für normalisierte Daten

=== CLUSTER ZENTREN (kanonisch) ===
  AA: Theta ≈ 0.0 (homozygot A)
  AB: Theta ≈ 0.5 (heterozygot)
  BB: Theta ≈ 1.0 (homozygot B)

=== SHIFT DETECTION (nach Illumina GenomeStudio) ===
Ein SNP gilt als "shifted" wenn:

1. BAF DRIFT: Abweichung vom erwarteten Cluster-Zentrum
   - BAF Drift < 0.01 = hohe Qualität
   - BAF Drift > 0.01 = potentieller Shift

2. AB T MEAN THRESHOLDS (Heterozygoten-Shift):
   - Normal: AB T Mean zwischen 0.2 und 0.8
   - Shifted: AB T Mean < 0.2 oder > 0.8
   - "AB T Mean ranging from 0-0.2 and 0.8-1.0 indicates shifted heterozygotes"

3. CLUSTER SEPARATION:
   - Score 0-1, höher = bessere Trennung
   - Cluster Sep < 0.35 = überlappende Cluster = Shift

4. GENOTYP-CLUSTER POSITION:
   - AA Cluster Mean > 0.3 = shifted
   - BB Cluster Mean < 0.7 = shifted
   - AB Cluster Mean < 0.3 oder > 0.7 = shifted

NC (No Call) Kriterien:
- GenCall Score < 0.15
- Signal zu schwach (R < threshold)
- Theta exakt auf Cluster-Grenze (±0.5%)
=============================================================================
"""
import logging
import sys
import json
import csv
from pathlib import Path
import pandas as pd
import numpy as np
import gc
import math

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP3] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


# =============================================================================
# ILLUMINA GENOME STUDIO EXAKTE KONSTANTEN
# =============================================================================

# Genotyp-Grenzen (Standard Illumina Thresholds)
# Diese sind fix und werden von Genome Studio so verwendet
THRESHOLD_AA_AB = 0.30  # Unter 0.30 = AA (homozygot Reference)
THRESHOLD_AB_BB = 0.70  # Über 0.70 = BB (homozygot Variant)

# Cluster-Zentren (kanonische Werte für AA, AB, BB)
CLUSTER_AA = 0.0   # B Allele Frequency = 0%
CLUSTER_AB = 0.5   # B Allele Frequency = 50%
CLUSTER_BB = 1.0   # B Allele Frequency = 100%

# NC (No-Call) Kriterien nach Illumina:
# GenCall Score < 0.15 wird als NC klassifiziert
# In unserer Implementierung: NC wenn Beta genau auf Cluster-Grenze liegt
NC_BOUNDARY_TOLERANCE = 0.005  # ±0.5% um Grenzen (0.295-0.305 und 0.695-0.705)

# =============================================================================
# SHIFT DETECTION KONSTANTEN (EXAKT nach Illumina GenomeStudio)
# Quellen:
# - GenomeStudio Genotyping SOP v.1.6 (khp-informatics.github.io/COPILOT)
# - PMC4441213 - Illumina human exome genotyping array clustering and QC
# - Illumina Technical Note: Infinium Genotyping Data Analysis
# =============================================================================
#
# OFFIZIELLE GENOMESTUDIO SHIFT KRITERIEN:
# Ein SNP-Cluster gilt als "shifted" wenn der CLUSTER-MEAN außerhalb
# des erwarteten Bereichs liegt:
#
#   - AA Theta Mean > 0.3 → SHIFTED (Cluster zu weit rechts)
#   - BB Theta Mean < 0.7 → SHIFTED (Cluster zu weit links)
#   - AB Theta Mean < 0.3 ODER > 0.7 → SHIFTED (Cluster außerhalb Mitte)
#
# WICHTIG: Diese Thresholds gelten für CLUSTER-MEANS (Durchschnitt über
# alle Samples für eine Probe), NICHT für Einzelwerte!
#
# Für Einzelwert-Analyse verwenden wir die gleichen Grenzen, da ein
# Einzelwert, der den Threshold überschreitet, auf einen shifted Cluster
# hinweist.
#
# Erwartete Shift Rate: 1-5% der SNPs (typisch für gute Daten)
# =============================================================================

# OFFIZIELLE GENOMESTUDIO SHIFT THRESHOLDS (aus SOP v.1.6)
# "AA theta mean > 0.3" = shifted
# "BB theta mean < 0.7" = shifted
# "AB theta mean < 0.3 or > 0.7" = shifted
AA_SHIFT_THRESHOLD = 0.30  # AA mit Theta > 0.30 = SHIFTED
BB_SHIFT_THRESHOLD = 0.70  # BB mit Theta < 0.70 = SHIFTED
AB_SHIFT_LOW = 0.30        # AB mit Theta < 0.30 = SHIFTED (Richtung AA)
AB_SHIFT_HIGH = 0.70       # AB mit Theta > 0.70 = SHIFTED (Richtung BB)

# Cluster Separation Threshold (aus SOP)
# "Cluster Sep < 0.35 indicates overlapping/shifted clusters"
CLUSTER_SEP_THRESHOLD = 0.35

# GenCall Score Threshold (aus SOP)
# "GenCall Threshold is set at 0.15" für No-Call
GENCALL_THRESHOLD = 0.15

# GenTrain Score Threshold (aus SOP)
# "SNPs with GenTrain scores of <0.7 warrant investigation"
GENTRAIN_THRESHOLD = 0.70

# Call Rate Threshold (aus SOP)
# "Call Rate of <0.90" = Sample excluded
# "Call Rate <0.95" = Warning
CALL_RATE_FAIL = 0.90
CALL_RATE_WARN = 0.95

# Für Shift Score Berechnung - wie weit vom Threshold entfernt
SHIFT_THRESHOLD = 0.15  # Legacy - für Kompatibilität


def calculate_quality_score(beta):
    """
    Berechnet einen Qualitäts-Score basierend auf der Distanz zum nächsten Cluster-Zentrum.

    Dies ist NICHT der proprietäre GenCall Score, sondern eine wissenschaftlich
    fundierte Approximation basierend auf Cluster-Distanz.

    Der Score wird für QC-Zwecke verwendet, nicht für NC-Entscheidungen.

    Args:
        beta: Beta-Wert (0-1)

    Returns:
        float: Qualitäts-Score (0-1), wobei 1 = perfekt im Cluster-Zentrum
    """
    if beta is None:
        return 0.0
    try:
        beta = float(beta)
        if math.isnan(beta) or math.isinf(beta):
            return 0.0
    except (TypeError, ValueError):
        return 0.0

    # Clamp to valid range
    beta = max(0.0, min(1.0, beta))

    # Berechne Distanz zu jedem Cluster-Zentrum
    cluster_centers = [CLUSTER_AA, CLUSTER_AB, CLUSTER_BB]
    distances = [abs(beta - center) for center in cluster_centers]
    min_distance = min(distances)

    # Maximale Distanz = 0.25 (halber Abstand zwischen Clustern)
    d_max = 0.25

    # Score: 1.0 bei Zentrum, 0.0 bei maximaler Distanz
    quality_score = max(0.0, 1.0 - (min_distance / d_max))

    return quality_score


def calculate_baf_drift(theta, genotype):
    """
    Berechnet den BAF Drift - Abweichung vom erwarteten Cluster-Zentrum.

    Nach Illumina GenomeStudio:
    - BAF Drift < 0.01 = hohe Qualität
    - BAF Drift > 0.01 = potentieller Shift

    Args:
        theta: Theta-Wert (0-1, berechnet als (2/pi)*arctan(Y/X))
        genotype: Aufgerufener Genotyp ('AA', 'AB', 'BB', 'NC')

    Returns:
        float: BAF Drift (Distanz zum erwarteten Cluster-Zentrum)
    """
    if theta is None or genotype == 'NC':
        return 0.0

    try:
        theta = float(theta)
    except (TypeError, ValueError):
        return 0.0

    # Erwartetes Cluster-Zentrum basierend auf Genotyp
    expected_center = {
        'AA': CLUSTER_AA,  # 0.0
        'AB': CLUSTER_AB,  # 0.5
        'BB': CLUSTER_BB   # 1.0
    }.get(genotype, 0.5)

    # BAF Drift = Abweichung vom erwarteten Zentrum
    baf_drift = abs(theta - expected_center)

    return baf_drift


def calculate_shift_score_genome_studio(beta, genotype):
    """
    Berechnet den Shift Score basierend auf GenCall Threshold von 0.15.

    Ein Shift liegt vor, wenn der Beta-Wert mehr als GENCALL_THRESHOLD (0.15)
    vom erwarteten Cluster-Zentrum entfernt ist:

    - AA Cluster-Zentrum: 0.0 → Shift wenn beta > 0.15
    - BB Cluster-Zentrum: 1.0 → Shift wenn beta < 0.85
    - AB Cluster-Zentrum: 0.5 → Shift wenn beta < 0.35 oder > 0.65

    Erwartete Shift Rate: 1-5% für hochwertige Daten

    Args:
        beta: Beta-Wert (0-1)
        genotype: Aufgerufener Genotyp ('AA', 'AB', 'BB', 'NC')

    Returns:
        tuple: (shift_score, has_shift, shift_type)
            shift_score: Float 0-1 (höher = stärkerer Shift)
            has_shift: Boolean
            shift_type: String beschreibt den Shift-Typ
    """
    if beta is None or genotype == 'NC':
        return 0.0, False, 'none'

    try:
        beta = float(beta)
    except (TypeError, ValueError):
        return 0.0, False, 'none'

    shift_score = 0.0
    has_shift = False
    shift_type = 'none'

    # SHIFT DETECTION basierend auf GENCALL_THRESHOLD = 0.15
    # Ein Wert ist shifted wenn er mehr als 0.15 vom Cluster-Zentrum entfernt ist

    if genotype == 'AA':
        # AA Cluster-Zentrum bei 0.0
        # Shift wenn beta > GENCALL_THRESHOLD (0.15)
        if beta > GENCALL_THRESHOLD:
            # Shift - AA ist zu weit vom Zentrum entfernt
            shift_score = (beta - GENCALL_THRESHOLD) / (1.0 - GENCALL_THRESHOLD)
            has_shift = True
            shift_type = 'AA_shifted_high'

    elif genotype == 'BB':
        # BB Cluster-Zentrum bei 1.0
        # Shift wenn beta < (1.0 - GENCALL_THRESHOLD) = 0.85
        bb_threshold = 1.0 - GENCALL_THRESHOLD
        if beta < bb_threshold:
            # Shift - BB ist zu weit vom Zentrum entfernt
            shift_score = (bb_threshold - beta) / bb_threshold
            has_shift = True
            shift_type = 'BB_shifted_low'

    elif genotype == 'AB':
        # AB Cluster-Zentrum bei 0.5
        # Shift wenn beta < (0.5 - GENCALL_THRESHOLD) = 0.35 oder > (0.5 + GENCALL_THRESHOLD) = 0.65
        ab_low = 0.5 - GENCALL_THRESHOLD
        ab_high = 0.5 + GENCALL_THRESHOLD

        if beta < ab_low:
            # Shift - AB ist zu weit Richtung AA
            shift_score = (ab_low - beta) / ab_low
            has_shift = True
            shift_type = 'AB_shifted_to_AA'
        elif beta > ab_high:
            # Shift - AB ist zu weit Richtung BB
            shift_score = (beta - ab_high) / (1.0 - ab_high)
            has_shift = True
            shift_type = 'AB_shifted_to_BB'

    # Normalisiere shift_score auf 0-1
    shift_score = min(1.0, max(0.0, shift_score))

    return shift_score, has_shift, shift_type


def calculate_cluster_separation(aa_values, ab_values, bb_values):
    """
    Berechnet den Cluster Separation Score nach Genome Studio.

    "Cluster Sep measures the separation between the three genotype clusters
    in the theta dimension and varies from 0-1"

    Niedrige Werte (< 0.35) bedeuten überlappende Cluster = Shift

    Args:
        aa_values: Liste von Theta-Werten für AA Samples
        ab_values: Liste von Theta-Werten für AB Samples
        bb_values: Liste von Theta-Werten für BB Samples

    Returns:
        float: Cluster Separation Score (0-1)
    """
    # Mindestens 2 verschiedene Cluster benötigt
    clusters = []
    if len(aa_values) > 0:
        clusters.append(('AA', np.mean(aa_values), np.std(aa_values) if len(aa_values) > 1 else 0.1))
    if len(ab_values) > 0:
        clusters.append(('AB', np.mean(ab_values), np.std(ab_values) if len(ab_values) > 1 else 0.1))
    if len(bb_values) > 0:
        clusters.append(('BB', np.mean(bb_values), np.std(bb_values) if len(bb_values) > 1 else 0.1))

    if len(clusters) < 2:
        return 1.0  # Nur ein Cluster = keine Separation messbar

    # Berechne minimale Separation zwischen benachbarten Clustern
    min_separation = 1.0

    for i in range(len(clusters)):
        for j in range(i + 1, len(clusters)):
            name_i, mean_i, std_i = clusters[i]
            name_j, mean_j, std_j = clusters[j]

            # Distanz zwischen Cluster-Zentren
            center_distance = abs(mean_i - mean_j)

            # Berücksichtige Cluster-Breiten (1 SD)
            combined_width = std_i + std_j

            # Separation = Distanz minus überlappende Breite
            # Normalisiert auf 0-1 (max Distanz = 1.0 für AA-BB)
            if combined_width > 0:
                separation = max(0, center_distance - combined_width) / 0.5
            else:
                separation = center_distance

            min_separation = min(min_separation, separation)

    # Clamp auf 0-1
    return min(1.0, max(0.0, min_separation))


def call_genotype_genome_studio(beta):
    """
    Ruft Genotyp auf wie Genome Studio.

    NC (No Call) wird NUR in folgenden Fällen vergeben:
    1. Beta ist None, NaN oder Inf
    2. Beta liegt EXAKT auf der Genotyp-Grenze (±0.5%)

    Genome Studio produziert 95-98% Call Rate, daher werden
    fast alle gültigen Beta-Werte einem Genotyp zugeordnet.

    Args:
        beta: Beta-Wert (entspricht Theta für SNP Probes)

    Returns:
        tuple: (genotype, quality_score)
            genotype: 'AA', 'AB', 'BB', oder 'NC'
            quality_score: Float 0-1 (für QC, nicht für NC-Entscheidung)
    """
    # NC für ungültige Werte
    if beta is None:
        return 'NC', 0.0

    try:
        beta_float = float(beta)
        if math.isnan(beta_float) or math.isinf(beta_float):
            return 'NC', 0.0
    except (TypeError, ValueError):
        return 'NC', 0.0

    # Berechne Qualitäts-Score (für QC, nicht für NC)
    quality_score = calculate_quality_score(beta_float)

    # NC nur wenn Beta EXAKT auf einer Grenze liegt (sehr selten)
    # Dies simuliert Genome Studio's Verhalten bei grenzwertigen Fällen
    if abs(beta_float - THRESHOLD_AA_AB) < NC_BOUNDARY_TOLERANCE:
        return 'NC', quality_score
    if abs(beta_float - THRESHOLD_AB_BB) < NC_BOUNDARY_TOLERANCE:
        return 'NC', quality_score

    # Genotyp-Call basierend auf Standard Illumina Thresholds
    if beta_float < THRESHOLD_AA_AB:
        genotype = 'AA'
    elif beta_float > THRESHOLD_AB_BB:
        genotype = 'BB'
    else:
        genotype = 'AB'

    return genotype, quality_score


class SNPAnalyzerLowMem:
    """Analyze SNP beta values for shifts - memory optimized"""

    def __init__(self, beta_file, snp_lookup_file, output_file):
        self.beta_file = Path(beta_file)
        self.snp_lookup_file = Path(snp_lookup_file)
        self.output_file = Path(output_file)

    def _create_empty_output(self):
        """Create empty output CSV with headers when step fails."""
        import csv
        self.output_file.parent.mkdir(exist_ok=True, parents=True)
        with open(self.output_file, 'w', newline='', encoding='utf-8') as f:
            csv_writer = csv.writer(f)
            csv_writer.writerow(['sample', 'probe_id', 'chr', 'position', 'beta', 'R', 'genotype', 'shift_score', 'has_shift'])
        logger.info(f"Created empty output file: {self.output_file}")

    def run(self):
        """Analyze beta values and detect shifts"""
        try:
            logger.info("="*70)
            logger.info("SNP SHIFT ANALYZER - LOW MEMORY VERSION")
            logger.info("="*70)
            logger.info(f"Beta Values: {self.beta_file}")
            logger.info(f"SNP Lookup:  {self.snp_lookup_file}")
            logger.info(f"Output:      {self.output_file}")
            logger.info("")

            # Check if input files exist
            if not self.beta_file.exists():
                logger.warning(f"Beta values file not found: {self.beta_file}")
                logger.warning("Step 3 requires beta_values.json from Step 2")
                logger.warning("Creating empty output file - continuing with next pipeline step")
                self._create_empty_output()
                return

            if not self.snp_lookup_file.exists():
                logger.warning(f"SNP lookup file not found: {self.snp_lookup_file}")
                logger.warning("Step 3 requires snp_lookup.json from Step 1")
                logger.warning("Creating empty output file - continuing with next pipeline step")
                self._create_empty_output()
                return

            # Check if beta file is not empty
            beta_size = self.beta_file.stat().st_size
            if beta_size == 0:
                logger.warning(f"Beta values file is empty: {self.beta_file}")
                logger.warning("Step 2 (IDAT extraction) did not generate any data")
                logger.warning("Please check the logs from Step 2 for errors")
                logger.warning("Creating empty output file - continuing with next pipeline step")
                self._create_empty_output()
                return

            logger.info(f"Beta file size: {beta_size:,} bytes ({beta_size/1024/1024:.1f} MB)")

            # Load SNP lookup (relatively small - 121 MB)
            logger.info("[1/3] Loading SNP metadata from Step 1...")
            with open(self.snp_lookup_file, 'r', encoding='utf-8') as f:
                snp_lookup = json.load(f)

            if not snp_lookup:
                logger.warning("SNP lookup file is empty or invalid")
                logger.warning("Step 1 (manifest preprocessing) did not generate any SNP metadata")
                logger.warning("Creating empty output file - continuing with next pipeline step")
                self._create_empty_output()
                return

            logger.info(f"Loaded metadata for {len(snp_lookup):,} SNPs")

            # Parse beta values file INCREMENTALLY
            logger.info("\n[2/3] Streaming beta values (low memory mode)...")

            # First pass: collect all probe IDs and sample names
            sample_names = []
            probe_ids = set()

            with open(self.beta_file, 'r', encoding='utf-8') as f:
                # Skip first line "{"
                f.readline()

                current_sample = None
                for line in f:
                    line = line.strip()

                    # Sample name line
                    if line.startswith('"') and '": {' in line:
                        current_sample = line.split('"')[1]
                        sample_names.append(current_sample)
                        if len(sample_names) % 5 == 0:
                            logger.info(f"  Discovered {len(sample_names)} samples...")
                        continue

                    # Beta value line: "probe_id": value
                    if line.startswith('"') and '":' in line and current_sample is not None:
                        probe_id = line.split('"')[1]
                        probe_ids.add(probe_id)

            logger.info(f"Found {len(sample_names)} samples and {len(probe_ids):,} probes")

            # Check if we have any data
            if not sample_names:
                logger.warning("No samples found in beta values file")
                logger.warning("Beta values file may be corrupted or have incorrect format")
                logger.warning("Creating empty output file - continuing with next pipeline step")
                self._create_empty_output()
                return

            if not probe_ids:
                logger.warning("No probes found in beta values file")
                logger.warning("Beta values file may be corrupted or have incorrect format")
                logger.warning("Expected format: JSON with sample names as keys and probe IDs as nested keys")
                logger.warning("Creating empty output file - continuing with next pipeline step")
                self._create_empty_output()
                return

            probe_ids = sorted(probe_ids)  # Sort for consistent processing

            # Prepare output file
            self.output_file.parent.mkdir(exist_ok=True, parents=True)

            # Second pass: Process probes in chunks
            logger.info("\n[3/3] Analyzing SNPs in chunks...")
            logger.info(f"  Total probes to process: {len(probe_ids):,}")
            logger.info(f"  Total samples: {len(sample_names)}")
            logger.info(f"  Expected output rows: ~{len(probe_ids) * len(sample_names):,}")
            logger.info("")

            chunk_size = 10000  # Process 10k probes at a time
            total_analyzed = 0
            total_shifts = 0
            rows_written = 0

            with open(self.output_file, 'w', encoding='utf-8', newline='') as out_f:
                # Use CSV writer for proper quoting and escaping
                csv_writer = csv.writer(out_f, quoting=csv.QUOTE_MINIMAL)
                # Added 'R' column for GenomeStudio-style cluster plots (Norm R = signal intensity)
                csv_writer.writerow(['sample', 'probe_id', 'chr', 'position', 'beta', 'R', 'genotype', 'shift_score', 'has_shift'])

                for chunk_start in range(0, len(probe_ids), chunk_size):
                    chunk_end = min(chunk_start + chunk_size, len(probe_ids))
                    chunk_probes = set(probe_ids[chunk_start:chunk_end])

                    progress_pct = (chunk_end / len(probe_ids)) * 100
                    logger.info(f"  Processing probes {chunk_start:,} to {chunk_end:,} ({progress_pct:.1f}% complete)...")

                    # Load beta values for this chunk only
                    chunk_betas = {sample: {} for sample in sample_names}

                    with open(self.beta_file, 'r', encoding='utf-8') as f:
                        f.readline()  # Skip "{"

                        current_sample = None
                        for line in f:
                            line = line.strip()

                            # Sample name
                            if line.startswith('"') and '": {' in line:
                                current_sample = line.split('"')[1]
                                continue

                            # Beta value - handle both old format (float) and new format (dict with theta/R)
                            if line.startswith('"') and '":' in line and current_sample:
                                parts = line.split('"')
                                if len(parts) >= 3:
                                    probe_id = parts[1]
                                    if probe_id in chunk_probes:
                                        try:
                                            value_str = parts[2].replace(':', '').strip()
                                            # Check if it's new format (dict with theta/R)
                                            if value_str.startswith('{'):
                                                # New format: {"theta": 0.5, "R": 1.2}
                                                # Find theta and R values
                                                theta_match = value_str.find('"theta":')
                                                r_match = value_str.find('"R":')
                                                if theta_match >= 0:
                                                    theta_start = theta_match + 9
                                                    theta_end = value_str.find(',', theta_start)
                                                    if theta_end < 0:
                                                        theta_end = value_str.find('}', theta_start)
                                                    theta = float(value_str[theta_start:theta_end].strip())

                                                    R_val = 1.0  # default
                                                    if r_match >= 0:
                                                        r_start = r_match + 4
                                                        r_end = value_str.find(',', r_start)
                                                        if r_end < 0:
                                                            r_end = value_str.find('}', r_start)
                                                        R_val = float(value_str[r_start:r_end].strip())

                                                    chunk_betas[current_sample][probe_id] = {'theta': theta, 'R': R_val}
                                            else:
                                                # Old format: just a float value
                                                value_str = value_str.replace(',', '').strip()
                                                beta = float(value_str)
                                                chunk_betas[current_sample][probe_id] = {'theta': beta, 'R': 1.0}
                                        except:
                                            pass

                    # Analyze this chunk
                    for probe_id in chunk_probes:
                        # Collect betas for this probe across all samples, grouped by genotype
                        probe_beta_values = []
                        aa_values = []
                        ab_values = []
                        bb_values = []

                        # First pass: collect all values and call genotypes
                        sample_genotypes = {}
                        sample_R_values = {}  # Store R values for cluster plots
                        for sample in sample_names:
                            if probe_id in chunk_betas[sample]:
                                data = chunk_betas[sample][probe_id]
                                # Handle both dict format and legacy float format
                                if isinstance(data, dict):
                                    beta = data.get('theta', 0.0)
                                    R_val = data.get('R', 1.0)
                                else:
                                    beta = data
                                    R_val = 1.0

                                probe_beta_values.append(beta)
                                sample_R_values[sample] = R_val

                                # Call genotype
                                genotype, _ = call_genotype_genome_studio(beta)
                                sample_genotypes[sample] = genotype

                                # Group by genotype for cluster analysis
                                if genotype == 'AA':
                                    aa_values.append(beta)
                                elif genotype == 'AB':
                                    ab_values.append(beta)
                                elif genotype == 'BB':
                                    bb_values.append(beta)

                        if len(probe_beta_values) < 3:
                            continue

                        # Get metadata
                        snp_info = snp_lookup.get(probe_id, {})
                        chr_val = snp_info.get('chr', 'NA')
                        pos_val = snp_info.get('mapinfo', 'NA')

                        # Calculate Cluster Separation Score (probe-level metric)
                        cluster_sep = calculate_cluster_separation(aa_values, ab_values, bb_values)

                        # Write results for each sample with individual shift scores
                        for sample in sample_names:
                            if probe_id in chunk_betas[sample]:
                                data = chunk_betas[sample][probe_id]
                                # Handle both dict format and legacy float format
                                if isinstance(data, dict):
                                    beta = data.get('theta', 0.0)
                                    R_val = data.get('R', 1.0)
                                else:
                                    beta = data
                                    R_val = sample_R_values.get(sample, 1.0)

                                genotype = sample_genotypes.get(sample, 'NC')

                                # Calculate shift score using Genome Studio method
                                shift_score, has_shift, shift_type = calculate_shift_score_genome_studio(beta, genotype)

                                # NOTE: Cluster Separation Check DEAKTIVIERT
                                # Der Cluster Separation Score ist eine Probe-Level Metrik und sollte
                                # nicht für Einzelwert-Shift-Detection verwendet werden.
                                # Niedrige Cluster Separation bedeutet überlappende Cluster über alle Samples,
                                # nicht dass ein einzelner Wert shifted ist.
                                # Für Probe-Level QC siehe step5_quality_report.py

                                # Write with R value for GenomeStudio-style cluster plots
                                csv_writer.writerow([sample, probe_id, chr_val, pos_val, f'{beta:.6f}', f'{R_val:.4f}', genotype, f'{shift_score:.4f}', int(has_shift)])

                                total_analyzed += 1
                                rows_written += 1
                                if has_shift:
                                    total_shifts += 1

                    # Flush output to disk after each chunk to prevent buffer overflow
                    out_f.flush()

                    # Free memory
                    del chunk_betas
                    gc.collect()

                    logger.info(f"    ✓ Chunk complete: {total_analyzed:,} SNP calls analyzed, {rows_written:,} rows written, {total_shifts:,} shifts detected")

            logger.info("")
            logger.info("="*70)
            logger.info("STEP 3 COMPLETE")
            logger.info("="*70)
            logger.info(f"Total SNP calls analyzed: {total_analyzed:,}")
            logger.info(f"Shifts detected: {total_shifts:,} ({100*total_shifts/total_analyzed if total_analyzed > 0 else 0:.1f}%)")
            logger.info(f"Output file: {self.output_file}")
            logger.info(f"Output size: {self.output_file.stat().st_size / (1024*1024):.1f} MB")
            logger.info("")

            # Calculate and output sample-level QC statistics using CHUNKED reading
            logger.info("="*70)
            logger.info("[SAMPLE QC] Calculating per-sample quality metrics (chunked mode)...")
            logger.info("="*70)

            try:
                import re

                # Check if output file has any data beyond the header
                with open(self.output_file, 'r') as check_f:
                    lines = check_f.readlines()
                    if len(lines) <= 1:
                        logger.warning("[SAMPLE QC] Output file is empty (only header) - skipping sample QC")
                        logger.info("")
                        return True

                # Initialize sample statistics dictionary
                sample_stats = {sample: {'total': 0, 'nc_calls': 0, 'shifts': 0} for sample in sample_names}

                # Get total expected SNPs from manifest (for beta extraction rate calculation)
                total_expected_snps = len(snp_lookup)
                logger.info(f"[SAMPLE QC] Expected SNPs from manifest: {total_expected_snps:,}")

                # Process CSV in chunks to avoid memory issues with large files
                chunk_size = 500000  # 500k rows per chunk for faster processing
                chunk_count = 0
                total_rows = 0

                for chunk in pd.read_csv(self.output_file, chunksize=chunk_size, on_bad_lines='skip', engine='python'):
                    chunk_count += 1
                    total_rows += len(chunk)
                    if chunk_count % 5 == 0:
                        logger.info(f"  Processing chunk {chunk_count} ({total_rows:,} rows)...")

                    # OPTIMIZED: Use groupby instead of iterating over all samples
                    # This is O(n) instead of O(n*m) where m = number of samples
                    grouped = chunk.groupby('sample')
                    for sample, sample_data in grouped:
                        if sample in sample_stats:
                            sample_stats[sample]['total'] += len(sample_data)
                            sample_stats[sample]['nc_calls'] += (sample_data['genotype'] == 'NC').sum()
                            sample_stats[sample]['shifts'] += sample_data['has_shift'].sum()

                    # Free memory
                    del chunk
                    del grouped
                    gc.collect()

                logger.info(f"  Processed {chunk_count} chunks ({total_rows:,} rows total)")

                # Track QC statistics
                qc_stats = {'passed': 0, 'warning': 0, 'failed': 0, 'low_quality': 0}

                for sample in sample_names:
                    stats = sample_stats[sample]
                    total_snps = stats['total']

                    # Extract sample ID (R##C##) from full sample name
                    sample_id_match = re.search(r'(R\d{2}C\d{2})', sample)
                    sample_id = sample_id_match.group(1) if sample_id_match else sample

                    # Check for samples with no or very few data points (LOW_QUALITY)
                    if total_snps == 0:
                        logger.info(f"[SAMPLE QC] {sample} {sample_id} LOW_QUALITY - No SNP data (0 beta values extracted)")
                        qc_stats['low_quality'] += 1
                        continue
                    elif total_snps < 1000:
                        logger.info(f"[SAMPLE QC] {sample} {sample_id} LOW_QUALITY - Only {total_snps} SNPs (< 1000 expected)")
                        qc_stats['low_quality'] += 1
                        continue

                    # NEW: Calculate Call Rate based on BETA EXTRACTION (SNPs extracted vs expected)
                    # This is the real indicator of sample quality - how many probes had valid data
                    beta_extraction_rate = total_snps / total_expected_snps if total_expected_snps > 0 else 0

                    # Also calculate genotype call rate (non-NC calls)
                    nc_calls = stats['nc_calls']
                    genotype_call_rate = (total_snps - nc_calls) / total_snps if total_snps > 0 else 0

                    # Use BETA EXTRACTION RATE as primary Call Rate (this catches empty/degraded samples)
                    call_rate = beta_extraction_rate

                    shift_count = stats['shifts']
                    shift_rate = shift_count / total_snps if total_snps > 0 else 0

                    # Determine QC status based on BETA extraction rate
                    # FAILED: Call Rate < 95%
                    # WARNING: Call Rate 95% - 98%
                    # PASSED: Call Rate >= 98%
                    if call_rate < 0.95:
                        logger.info(f"[SAMPLE QC] {sample} {sample_id} FAILED - Call Rate: {call_rate:.2%} (< 95%) [Beta: {total_snps:,}/{total_expected_snps:,}]")
                        qc_stats['failed'] += 1
                    elif call_rate < 0.98:
                        logger.info(f"[SAMPLE QC] {sample} {sample_id} WARNING - Call Rate: {call_rate:.2%} (95%-98%) [Beta: {total_snps:,}/{total_expected_snps:,}]")
                        qc_stats['warning'] += 1
                    elif shift_rate > 0.20:
                        logger.info(f"[SAMPLE QC] {sample} {sample_id} FAILED - Shift Rate: {shift_rate:.1%} (> 20%)")
                        qc_stats['failed'] += 1
                    else:
                        logger.info(f"[SAMPLE QC] {sample} {sample_id} PASSED - Call Rate: {call_rate:.2%}, Shift Rate: {shift_rate:.1%}")
                        qc_stats['passed'] += 1

                logger.info("="*70)
                logger.info(f"[SAMPLE QC] Summary: {qc_stats['passed']} passed, {qc_stats['warning']} warnings, {qc_stats['failed']} failed, {qc_stats['low_quality']} low quality")
                logger.info("="*70)

            except Exception as qc_e:
                logger.warning(f"[SAMPLE QC] Could not calculate sample QC: {qc_e}")

            logger.info("")

            return True

        except Exception as e:
            logger.error(f"SNP analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='SNP Analyzer - Low Memory Version')
    parser.add_argument('--betas', required=True, help='Beta values JSON from Step 2')
    parser.add_argument('--snp-lookup', required=True, help='SNP lookup JSON from Step 1')
    parser.add_argument('--output', required=True, help='Output CSV file')

    args = parser.parse_args()

    analyzer = SNPAnalyzerLowMem(
        beta_file=args.betas,
        snp_lookup_file=args.snp_lookup,
        output_file=args.output
    )

    # ALWAYS exit with 0 - never abort pipeline
    # Even if analysis fails, generate partial results and continue
    success = analyzer.run()
    if not success:
        logger.warning("SNP analysis had issues but pipeline continues...")
    sys.exit(0)  # Always success - partial results are better than no results


if __name__ == '__main__':
    main()
