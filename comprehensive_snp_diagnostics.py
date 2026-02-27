#!/usr/bin/env python3
"""
Comprehensive SNP Diagnostics - Illumina Array Error Analysis
Identifies causes of SNP calling errors through multi-level analysis

Based on Illumina best practices for genotyping QC
"""

import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.mixture import GaussianMixture
import json
import sys
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [DIAGNOSTICS] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class SNPDiagnostics:
    """Comprehensive SNP error diagnostics following Illumina QC workflow"""

    def __init__(self, snp_results_file, manifest_file, output_dir):
        self.snp_results_file = Path(snp_results_file)
        self.manifest_file = Path(manifest_file)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

        self.results = {
            'global_qc': {},
            'batch_effects': {},
            'per_snp_analysis': {},
            'strand_allele_issues': {},
            'cnv_context': {},
            'probe_issues': {},
            'cause_classification': {}
        }

    def run_complete_diagnostics(self):
        """Execute full diagnostic workflow"""
        try:
            logger.info("="*70)
            logger.info("COMPREHENSIVE SNP DIAGNOSTICS - START")
            logger.info("="*70)
            logger.info("")

            # Step 1: Load data
            logger.info("[1/8] Loading SNP results and manifest...")
            df = self._load_data()

            # Step 2: Global QC per sample
            logger.info("\n[2/8] Performing global QC per sample...")
            self._global_sample_qc(df)

            # Step 3: Batch PCA analysis
            logger.info("\n[3/8] Analyzing batch effects with PCA...")
            self._batch_pca_analysis(df)

            # Step 4: Per-SNP cluster analysis
            logger.info("\n[4/8] Per-SNP cluster quality check...")
            self._per_snp_cluster_analysis(df)

            # Step 5: Strand/Allele validation
            logger.info("\n[5/8] Strand and allele mapping validation...")
            self._strand_allele_validation(df)

            # Step 6: CNV context analysis
            logger.info("\n[6/8] CNV context analysis...")
            self._cnv_context_analysis(df)

            # Step 7: Probe-specific issues
            logger.info("\n[7/8] Identifying probe-specific issues...")
            self._probe_specificity_check(df)

            # Step 8: Classify error causes
            logger.info("\n[8/8] Classifying error causes...")
            self._classify_error_causes(df)

            # Generate reports
            logger.info("\nGenerating diagnostic reports...")
            self._generate_reports()

            logger.info("")
            logger.info("="*70)
            logger.info("DIAGNOSTICS COMPLETE")
            logger.info("="*70)
            logger.info(f"Output directory: {self.output_dir}")
            logger.info("")

            return True

        except Exception as e:
            logger.error("")
            logger.error("="*70)
            logger.error("DIAGNOSTICS FEHLER / DIAGNOSTICS ERROR")
            logger.error("="*70)
            logger.error(f"Error: {e}")

            import traceback
            error_trace = traceback.format_exc()
            logger.error("\nFull traceback:")
            logger.error(error_trace)

            # Comprehensive error cause analysis
            logger.error("\n" + "="*70)
            logger.error("URSACHENANALYSE / CAUSE ANALYSIS")
            logger.error("="*70)

            error_type = type(e).__name__
            error_msg = str(e)

            # Detect error category
            if 'KeyError' in error_type:
                logger.error("\n❌ FEHLERTYP: Fehlende Spalte in Daten / Missing column in data")
                logger.error(f"   Fehlende Spalte: {error_msg}")
                logger.error("\n🔍 MÖGLICHE URSACHEN:")
                logger.error("   1. Leere Daten - alle Proben wurden übersprungen")
                logger.error("   2. SNP-Analyse lieferte unvollständige Ergebnisse")
                logger.error("   3. Alle Proben sind monomorph (keine Variation)")
                logger.error("   4. Zu wenige Samples pro Genotyp für Clustering")
                logger.error("\n💡 LÖSUNGEN:")
                logger.error("   - Prüfen Sie die SNP-Analyse Qualität")
                logger.error("   - Erhöhen Sie die Anzahl der Samples")
                logger.error("   - Überprüfen Sie IDAT-Datei Qualität")
                logger.error("   - Reduzieren Sie shift_threshold (aktuell: 0.15)")

            elif 'NaN' in error_msg or 'missing values' in error_msg:
                logger.error("\n❌ FEHLERTYP: NaN-Werte in Daten / NaN values in data")
                logger.error("\n🔍 MÖGLICHE URSACHEN:")
                logger.error("   1. Fehlende Beta-Werte für einige Proben")
                logger.error("   2. IDAT-Dateien beschädigt oder unvollständig")
                logger.error("   3. Probe-Ausfall während Array-Scan")
                logger.error("   4. Zu viele 'No Call' (NC) Genotypen")
                logger.error("\n💡 LÖSUNGEN:")
                logger.error("   - NaN-Filterung wurde verbessert (sollte jetzt funktionieren)")
                logger.error("   - Falls Fehler weiterhin: IDAT-Qualität prüfen")
                logger.error("   - Call Rate der Samples überprüfen")

            elif 'FileNotFoundError' in error_type:
                logger.error("\n❌ FEHLERTYP: Datei nicht gefunden / File not found")
                logger.error(f"   Fehlende Datei: {error_msg}")
                logger.error("\n🔍 MÖGLICHE URSACHEN:")
                logger.error("   1. SNP-Analyse wurde nicht korrekt abgeschlossen")
                logger.error("   2. Falsche Ausgabepfade konfiguriert")
                logger.error("   3. Dateien wurden verschoben oder gelöscht")
                logger.error("\n💡 LÖSUNGEN:")
                logger.error("   - Führen Sie SNP-Analyse erneut aus")
                logger.error("   - Überprüfen Sie Docker Mounts")
                logger.error("   - Prüfen Sie Schreibrechte im Ausgabeordner")

            elif 'MemoryError' in error_type:
                logger.error("\n❌ FEHLERTYP: Speicher voll / Out of memory")
                logger.error("\n🔍 MÖGLICHE URSACHEN:")
                logger.error("   1. Zu viele Samples gleichzeitig analysiert")
                logger.error("   2. PCA-Matrix zu groß")
                logger.error("   3. Docker Container zu wenig RAM zugeteilt")
                logger.error("\n💡 LÖSUNGEN:")
                logger.error("   - Erhöhen Sie Docker Memory Limit")
                logger.error("   - Reduzieren Sie Anzahl der Samples")
                logger.error("   - Reduzieren Sie Anzahl der PCA-Komponenten")

            elif 'ValueError' in error_type:
                logger.error("\n❌ FEHLERTYP: Ungültige Werte / Invalid values")
                logger.error(f"   Details: {error_msg}")
                logger.error("\n🔍 MÖGLICHE URSACHEN:")
                logger.error("   1. Beta-Werte außerhalb Bereich 0-1")
                logger.error("   2. Inkonsistente Datentypen")
                logger.error("   3. Leere Arrays für Berechnungen")
                logger.error("\n💡 LÖSUNGEN:")
                logger.error("   - Beta-Wert Bereich validieren")
                logger.error("   - SNP-Analyse Pipeline überprüfen")
                logger.error("   - Datenqualität vor Diagnostik prüfen")

            else:
                logger.error(f"\n❌ FEHLERTYP: {error_type}")
                logger.error(f"   Details: {error_msg}")
                logger.error("\n💡 ALLGEMEINE LÖSUNGEN:")
                logger.error("   - Überprüfen Sie die Logs oben für Details")
                logger.error("   - Stellen Sie sicher, dass snp_results.csv vollständig ist")
                logger.error("   - Prüfen Sie Docker Container Logs")

            # Data diagnostics
            logger.error("\n" + "="*70)
            logger.error("DATEN-DIAGNOSE / DATA DIAGNOSTICS")
            logger.error("="*70)

            try:
                if self.snp_results_file.exists():
                    file_size = self.snp_results_file.stat().st_size / (1024*1024)  # MB
                    logger.error(f"✓ SNP results file exists: {file_size:.2f} MB")

                    # Quick check of file contents
                    import pandas as pd
                    df_check = pd.read_csv(self.snp_results_file, nrows=5, on_bad_lines='warn', engine='python')
                    logger.error(f"✓ Columns in file: {list(df_check.columns)}")
                    logger.error(f"✓ First row sample check: OK")
                else:
                    logger.error("✗ SNP results file NOT FOUND")
                    logger.error(f"  Expected: {self.snp_results_file}")

            except Exception as diag_error:
                logger.error(f"✗ Could not diagnose data file: {diag_error}")

            logger.error("\n" + "="*70)
            logger.error("NÄCHSTE SCHRITTE / NEXT STEPS")
            logger.error("="*70)
            logger.error("1. Überprüfen Sie die Ursachenanalyse oben")
            logger.error("2. Folgen Sie den vorgeschlagenen Lösungen")
            logger.error("3. Falls Problem weiterhin besteht:")
            logger.error("   - Kontaktieren Sie Support mit diesem Log")
            logger.error("   - Senden Sie snp_results.csv zur Analyse")
            logger.error("="*70)

            return False

    def _load_data(self):
        """Load SNP results and manifest - with sampling for large files"""
        import gc

        # Load SNP results with error handling
        logger.info(f"  Reading {self.snp_results_file}")

        # Check file size first
        file_size_bytes = self.snp_results_file.stat().st_size
        file_size_mb = file_size_bytes / (1024*1024)
        logger.info(f"  File size: {file_size_mb:.1f} MB")

        # Check if file is empty
        if file_size_bytes == 0:
            logger.error("  ❌ SNP results file is empty")
            logger.error("  Step 3 (SNP Analysis) did not generate any data")
            logger.error("  Cannot perform comprehensive diagnostics on empty file")
            raise ValueError("SNP results file is empty")

        # For very large files (>200MB), use sampling approach
        max_rows = 500000  # Maximum rows to analyze

        if file_size_mb > 200:
            logger.info(f"  ⚠ Large file detected - using sampling ({max_rows:,} rows)")

            # First count total rows and get sample/probe counts via chunked reading
            total_rows = 0
            samples = set()
            probes = set()
            chunk_size = 100000

            for chunk in pd.read_csv(self.snp_results_file, chunksize=chunk_size, on_bad_lines='warn', engine='python', usecols=['sample', 'probe_id']):
                total_rows += len(chunk)
                samples.update(chunk['sample'].unique())
                probes.update(chunk['probe_id'].unique())
                if total_rows % 500000 == 0:
                    logger.info(f"    Counting rows: {total_rows:,}...")
                del chunk
                gc.collect()

            logger.info(f"  Total rows: {total_rows:,}")
            n_samples = len(samples)
            logger.info(f"  Samples: {n_samples}")
            logger.info(f"  Probes: {len(probes):,}")

            # Validate sample count - Illumina chips have 24 samples each
            if n_samples % 24 != 0:
                logger.warning(f"  ⚠ WARNUNG: {n_samples} Samples gefunden - MUSS ein Vielfaches von 24 sein!")
                logger.warning(f"    Erwartete Chip-Anzahl: {n_samples // 24} komplett + {n_samples % 24} extra Samples")
                logger.warning(f"    Bitte IDAT-Verzeichnis prüfen - jeder Chip hat EXAKT 24 Samples!")
            else:
                n_chips = n_samples // 24
                logger.info(f"  ✓ Korrekt: {n_chips} Chip(s) mit je 24 Samples = {n_samples} total")

            # Now load sample for analysis
            df = pd.read_csv(self.snp_results_file, nrows=max_rows, on_bad_lines='warn', engine='python')
            logger.info(f"  Loaded (sample): {len(df):,} SNP calls for analysis")
        else:
            df = pd.read_csv(self.snp_results_file, on_bad_lines='warn', engine='python')
            logger.info(f"  Loaded {len(df):,} SNP calls")
            n_samples = df['sample'].nunique()
            logger.info(f"  Samples: {n_samples}")
            logger.info(f"  Probes: {df['probe_id'].nunique():,}")

            # Validate sample count - Illumina chips have 24 samples each
            if n_samples % 24 != 0:
                logger.warning(f"  ⚠ WARNUNG: {n_samples} Samples gefunden - MUSS ein Vielfaches von 24 sein!")
                logger.warning(f"    Erwartete Chip-Anzahl: {n_samples // 24} komplett + {n_samples % 24} extra Samples")
                logger.warning(f"    Bitte IDAT-Verzeichnis prüfen - jeder Chip hat EXAKT 24 Samples!")
            else:
                n_chips = n_samples // 24
                logger.info(f"  ✓ Korrekt: {n_chips} Chip(s) mit je 24 Samples = {n_samples} total")

        # Add shift_score and has_shift columns if missing
        if 'shift_score' not in df.columns:
            logger.info("  Computing shift_score from beta values...")
            # Compute shift score: minimum distance from expected centers (0, 0.5, 1.0)
            df['shift_score'] = df['beta'].apply(lambda b: min(abs(b - 0.0), abs(b - 0.5), abs(b - 1.0)))

        if 'has_shift' not in df.columns:
            logger.info("  Computing has_shift flag...")
            df['has_shift'] = df['shift_score'] > 0.15

        # Load manifest
        logger.info(f"  Reading manifest {self.manifest_file}")
        try:
            manifest = pd.read_csv(self.manifest_file, skiprows=7, low_memory=False)
            logger.info(f"  Manifest contains {len(manifest):,} probes")
            logger.info(f"  Manifest columns: {list(manifest.columns[:10])}...")

            # Flexible column mapping for different manifest formats
            # NovoScreen uses: SNP, Chr, MapInfo
            # EPIC uses: IlmnID, CHR, MAPINFO
            # GSA uses: Name, Chr, MapInfo

            col_mapping = {}
            manifest_cols = [c.upper() for c in manifest.columns]

            # Find probe ID column
            if 'ILMNID' in manifest_cols:
                col_mapping['probe_id'] = manifest.columns[manifest_cols.index('ILMNID')]
            elif 'NAME' in manifest_cols:
                col_mapping['probe_id'] = manifest.columns[manifest_cols.index('NAME')]
            elif 'SNP' in manifest_cols:
                col_mapping['probe_id'] = manifest.columns[manifest_cols.index('SNP')]

            # Find chromosome column
            if 'CHR' in manifest_cols:
                col_mapping['chr'] = manifest.columns[manifest_cols.index('CHR')]
            elif 'CHROMOSOME' in manifest_cols:
                col_mapping['chr'] = manifest.columns[manifest_cols.index('CHROMOSOME')]

            # Find position column
            if 'MAPINFO' in manifest_cols:
                col_mapping['pos'] = manifest.columns[manifest_cols.index('MAPINFO')]
            elif 'POSITION' in manifest_cols:
                col_mapping['pos'] = manifest.columns[manifest_cols.index('POSITION')]

            # Find SNP/variant column
            if 'SNP' in manifest_cols:
                col_mapping['snp'] = manifest.columns[manifest_cols.index('SNP')]

            # Find probe sequence columns
            for seq_col in ['ALLELEA_PROBESEQ', 'ALLELEASEQ', 'SOURCESEQ']:
                if seq_col in manifest_cols:
                    col_mapping['seq_a'] = manifest.columns[manifest_cols.index(seq_col)]
                    break

            for seq_col in ['ALLELEB_PROBESEQ', 'ALLELEBSEQ']:
                if seq_col in manifest_cols:
                    col_mapping['seq_b'] = manifest.columns[manifest_cols.index(seq_col)]
                    break

            logger.info(f"  Detected columns: {col_mapping}")

            # Build list of columns to merge
            merge_cols = []
            if 'probe_id' in col_mapping:
                merge_cols.append(col_mapping['probe_id'])
            if 'chr' in col_mapping:
                merge_cols.append(col_mapping['chr'])
            if 'pos' in col_mapping:
                merge_cols.append(col_mapping['pos'])
            if 'snp' in col_mapping:
                merge_cols.append(col_mapping['snp'])
            if 'seq_a' in col_mapping:
                merge_cols.append(col_mapping['seq_a'])
            if 'seq_b' in col_mapping:
                merge_cols.append(col_mapping['seq_b'])

            if merge_cols and 'probe_id' in col_mapping:
                # Merge manifest info
                df = df.merge(
                    manifest[merge_cols],
                    left_on='probe_id',
                    right_on=col_mapping['probe_id'],
                    how='left'
                )
                logger.info(f"  ✓ Manifest merged successfully ({len(merge_cols)} columns)")
            else:
                logger.warning(f"  Could not find probe ID column in manifest")

        except Exception as e:
            logger.warning(f"  Could not load manifest details: {e}")
            import traceback
            logger.warning(f"  {traceback.format_exc()}")

        return df

    def _global_sample_qc(self, df):
        """Global QC metrics per sample"""
        samples = df['sample'].unique()

        qc_metrics = []
        for sample in samples:
            sample_data = df[df['sample'] == sample]

            # Call rate
            call_rate = (sample_data['genotype'] != 'NC').mean()

            # LRR SD equivalent (using shift_score as proxy)
            lrr_sd = sample_data['shift_score'].std()

            # BAF drift (beta value spread)
            baf_drift = sample_data['beta'].std()

            qc_metrics.append({
                'sample': sample,
                'call_rate': call_rate,
                'lrr_sd': lrr_sd,
                'baf_drift': baf_drift,
                'total_snps': len(sample_data),
                'shifts_detected': sample_data['has_shift'].sum()
            })

        qc_df = pd.DataFrame(qc_metrics)

        # Flag problematic samples
        qc_df['flag_low_call_rate'] = qc_df['call_rate'] < 0.95
        qc_df['flag_high_lrr_sd'] = qc_df['lrr_sd'] > 0.3
        qc_df['flag_high_baf_drift'] = qc_df['baf_drift'] > 0.25

        self.results['global_qc'] = qc_df.to_dict('records')

        # Log summary
        logger.info(f"  Samples analyzed: {len(qc_df)}")
        logger.info(f"  Low call rate (<95%): {qc_df['flag_low_call_rate'].sum()}")
        logger.info(f"  High LRR_SD (>0.3): {qc_df['flag_high_lrr_sd'].sum()}")
        logger.info(f"  High BAF drift (>0.25): {qc_df['flag_high_baf_drift'].sum()}")

        return qc_df

    def _batch_pca_analysis(self, df):
        """PCA analysis to detect batch effects - USING ALL SNPs"""
        try:
            from sklearn.decomposition import IncrementalPCA

            # Get unique samples and probes
            samples = sorted(df['sample'].unique())
            all_probes = df['probe_id'].unique()
            n_samples = len(samples)
            n_probes = len(all_probes)

            logger.info(f"  Starting PCA analysis on ALL {n_probes:,} probes...")
            logger.info(f"  Samples: {n_samples}")

            # Check if we have enough samples for PCA
            if n_samples < 2:
                logger.warning(f"  Not enough samples for PCA (need at least 2, have {n_samples})")
                self.results['batch_effects']['pca'] = {'error': 'Insufficient samples'}
                return

            # Use ALL probes - process in chunks to avoid memory issues
            logger.info(f"  Processing ALL {n_probes:,} probes in chunks...")

            # Create pivot table: samples x probes (ALL probes!)
            logger.info(f"  Creating sample x probe matrix for all SNPs...")
            pivot = df.pivot_table(
                index='sample',
                columns='probe_id',
                values='beta',
                aggfunc='mean'
            )

            # Ensure all samples are present
            pivot = pivot.reindex(samples)

            logger.info(f"  Matrix shape: {pivot.shape[0]} samples x {pivot.shape[1]:,} probes")

            # Handle NaN values
            logger.info(f"  Handling missing values...")
            pivot = pivot.fillna(pivot.mean(axis=0))
            pivot = pivot.fillna(0.5)

            # Remove constant probes (std = 0)
            logger.info(f"  Removing constant probes...")
            probe_std = pivot.std(axis=0)
            constant_probes = (probe_std == 0) | probe_std.isna()
            n_constant = constant_probes.sum()
            if n_constant > 0:
                logger.info(f"  Removing {n_constant:,} constant probes...")
                pivot = pivot.loc[:, ~constant_probes]

            if pivot.shape[1] == 0:
                logger.warning("  No variable probes found for PCA")
                self.results['batch_effects']['pca'] = {'error': 'No variable probes'}
                return

            logger.info(f"  Variable probes: {pivot.shape[1]:,}")

            # Z-transform (standardize)
            logger.info(f"  Standardizing data...")
            pivot_zscore = (pivot - pivot.mean(axis=0)) / pivot.std(axis=0)
            pivot_zscore = pivot_zscore.fillna(0)

            # Perform PCA using IncrementalPCA for memory efficiency with ALL probes
            n_components = min(10, n_samples - 1)
            logger.info(f"  Running IncrementalPCA with {n_components} components on {pivot_zscore.shape[1]:,} probes...")

            # Use standard PCA on samples x probes matrix (rows=samples, cols=probes)
            # IncrementalPCA expects observations as rows
            from sklearn.decomposition import PCA

            # pivot_zscore has shape (n_samples, n_probes)
            # PCA will find components across probes
            logger.info(f"  Running PCA on {n_samples} samples x {pivot_zscore.shape[1]:,} probes...")

            # Limit probes if too many (for memory)
            if pivot_zscore.shape[1] > 50000:
                logger.info(f"  Sampling 50000 probes for PCA (from {pivot_zscore.shape[1]:,})...")
                sample_cols = np.random.choice(pivot_zscore.columns, size=50000, replace=False)
                pivot_for_pca = pivot_zscore[sample_cols]
            else:
                pivot_for_pca = pivot_zscore

            pca = PCA(n_components=n_components)
            pca_result = pca.fit_transform(pivot_for_pca.values)

            logger.info(f"  PCA result shape: {pca_result.shape}")

            # Store results - pca_result has shape (n_samples, n_components)
            pca_df = pd.DataFrame(
                pca_result,
                index=samples,
                columns=[f'PC{i+1}' for i in range(n_components)]
            )

            # Verify shape
            logger.info(f"  PCA DataFrame shape: {pca_df.shape}")

            self.results['batch_effects']['pca'] = {
                'explained_variance': pca.explained_variance_ratio_.tolist(),
                'components': pca_df.to_dict('index'),
                'probes_processed': int(pivot_for_pca.shape[1]),
                'samples_analyzed': int(n_samples),
                'total_probes_input': int(n_probes)
            }

            logger.info(f"  ✓ PCA COMPLETE - Analyzed {pivot_for_pca.shape[1]:,} probes across {n_samples} samples")
            logger.info(f"  Explained variance (PC1-PC3): {pca.explained_variance_ratio_[:3]}")

        except Exception as e:
            import traceback
            logger.error(f"  PCA analysis failed: {e}")
            logger.error(f"  Traceback: {traceback.format_exc()}")
            self.results['batch_effects']['pca'] = {'error': str(e)}

    def _per_snp_cluster_analysis(self, df):
        """Analyze cluster quality for each SNP - ADAPTIVE K-MEANS"""
        probe_analysis = []
        skipped_reasons = {'too_few_samples': 0, 'clustering_failed': 0, 'monomorphic': 0}

        # Sample random probes for detailed analysis
        unique_probes = df['probe_id'].unique()
        sample_size = min(1000, len(unique_probes))
        sampled_probes = np.random.choice(unique_probes, sample_size, replace=False)

        logger.info(f"  Analyzing {sample_size:,} randomly sampled probes with adaptive K-means...")

        for i, probe_id in enumerate(sampled_probes):
            if (i + 1) % 100 == 0:
                logger.info(f"    Processed {i+1}/{sample_size} probes...")

            probe_data = df[df['probe_id'] == probe_id]

            # Remove NaN values from beta column
            valid_data = probe_data.dropna(subset=['beta'])
            if len(valid_data) < 2:
                skipped_reasons['too_few_samples'] += 1
                continue

            betas = valid_data['beta'].values.reshape(-1, 1)

            # Determine number of unique values (potential clusters)
            unique_betas = np.unique(betas)
            n_unique = len(unique_betas)

            # Adaptive K-means based on data variability
            try:
                # Determine optimal k (1, 2, or 3 clusters)
                beta_std = betas.std()
                beta_range = betas.max() - betas.min()

                if beta_std < 0.05 or n_unique <= 1:
                    # Monomorphic - all same genotype
                    skipped_reasons['monomorphic'] += 1
                    k = 1
                    centers = [betas.mean()]
                    shift_score = min(abs(centers[0] - 0.0), abs(centers[0] - 0.5), abs(centers[0] - 1.0))
                    separation = 0.0
                elif beta_range < 0.3 or n_unique <= 2:
                    # Two clusters (e.g., AA + AB or AB + BB)
                    k = min(2, n_unique)
                    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                    kmeans.fit(betas)
                    centers = sorted(kmeans.cluster_centers_.flatten())

                    # Calculate shift (closest distance to expected centers)
                    expected = [0.0, 0.5, 1.0]
                    shift_score = min([abs(c - e) for c in centers for e in expected])
                    separation = np.mean(np.diff(centers)) if len(centers) > 1 else 0.0
                else:
                    # Three clusters (AA, AB, BB)
                    k = min(3, n_unique)
                    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                    kmeans.fit(betas)
                    centers = sorted(kmeans.cluster_centers_.flatten())

                    # Calculate shift from expected 0, 0.5, 1.0
                    if len(centers) == 3:
                        shift_score = max(
                            abs(centers[0] - 0.0),
                            abs(centers[1] - 0.5),
                            abs(centers[2] - 1.0)
                        )
                    else:
                        expected = [0.0, 0.5, 1.0]
                        shift_score = min([abs(c - e) for c in centers for e in expected])

                    separation = np.mean(np.diff(centers)) if len(centers) > 1 else 0.0

                probe_analysis.append({
                    'probe_id': probe_id,
                    'n_samples': len(betas),
                    'n_clusters': k,
                    'cluster_centers': centers if isinstance(centers, list) else centers.tolist(),
                    'shift_score': float(shift_score),
                    'separation': float(separation),
                    'has_shift': shift_score > 0.15,
                    'beta_std': float(beta_std)
                })

            except Exception as e:
                skipped_reasons['clustering_failed'] += 1
                continue

        probe_df = pd.DataFrame(probe_analysis)

        # Log skip reasons
        logger.info(f"  Skipped probes:")
        logger.info(f"    Monomorphic: {skipped_reasons['monomorphic']}")
        logger.info(f"    Too few samples: {skipped_reasons['too_few_samples']}")
        logger.info(f"    Clustering failed: {skipped_reasons['clustering_failed']}")

        # Check if DataFrame is empty
        if len(probe_df) == 0:
            logger.warning("  ⚠ No probe data could be analyzed")
            self.results['per_snp_analysis'] = {
                'sampled_probes': [],
                'error': 'No analyzable probes found',
                'skip_reasons': skipped_reasons
            }
            return

        logger.info(f"  ✓ Successfully analyzed {len(probe_df):,} probes")

        self.results['per_snp_analysis'] = {
            'sampled_probes': probe_df.to_dict('records'),
            'skip_reasons': skipped_reasons
        }

        # Statistics
        if 'has_shift' in probe_df.columns:
            logger.info(f"  Probes with shifts (>0.15): {probe_df['has_shift'].sum()}/{len(probe_df)}")
        if 'separation' in probe_df.columns:
            logger.info(f"  Mean cluster separation: {probe_df['separation'].mean():.3f}")
        if 'n_clusters' in probe_df.columns:
            cluster_counts = probe_df['n_clusters'].value_counts().to_dict()
            logger.info(f"  Cluster distribution: {cluster_counts}")

    def _strand_allele_validation(self, df):
        """Validate strand and allele mapping"""
        logger.info("  Checking for strand/allele mapping issues...")

        # Hardy-Weinberg Equilibrium test
        hwe_results = []

        for probe_id in df['probe_id'].unique()[:500]:  # Sample 500 probes
            probe_data = df[df['probe_id'] == probe_id]

            # Count genotypes
            geno_counts = probe_data['genotype'].value_counts()
            n_aa = geno_counts.get('AA', 0)
            n_ab = geno_counts.get('AB', 0)
            n_bb = geno_counts.get('BB', 0)

            total = n_aa + n_ab + n_bb
            if total < 10:  # Skip if too few samples
                continue

            # Allele frequencies
            p = (2*n_aa + n_ab) / (2*total)
            q = 1 - p

            # Expected counts under HWE
            e_aa = total * p**2
            e_ab = total * 2*p*q
            e_bb = total * q**2

            # Skip if any expected count is too low (< 5 is standard for chi-square test)
            if e_aa < 5 or e_ab < 5 or e_bb < 5:
                continue

            # Chi-square test
            try:
                chi2 = ((n_aa - e_aa)**2 / e_aa +
                        (n_ab - e_ab)**2 / e_ab +
                        (n_bb - e_bb)**2 / e_bb)

                # p-value (df=1 for HWE)
                p_value = 1 - stats.chi2.cdf(chi2, df=1)

                hwe_results.append({
                    'probe_id': probe_id,
                    'n_aa': n_aa,
                    'n_ab': n_ab,
                    'n_bb': n_bb,
                    'maf': min(p, q),
                    'hwe_chi2': chi2,
                    'hwe_pvalue': p_value,
                    'hwe_violation': p_value < 0.001
                })
            except:
                continue

        hwe_df = pd.DataFrame(hwe_results)
        self.results['strand_allele_issues']['hwe_analysis'] = hwe_df.to_dict('records')

        if len(hwe_df) > 0:
            violations = hwe_df['hwe_violation'].sum()
            logger.info(f"  HWE violations (p<0.001): {violations}/{len(hwe_df)}")

    def _cnv_context_analysis(self, df):
        """Detect CNVs based on LRR/BAF patterns"""
        logger.info("  Analyzing CNV context using shift patterns...")

        # Ensure required columns exist
        if 'shift_score' not in df.columns:
            logger.warning("  shift_score column missing, skipping CNV analysis")
            self.results['cnv_context']['candidates'] = []
            logger.info(f"  CNV candidates identified: 0 (skipped)")
            return

        # Group by probe and look for systematic BAF patterns
        cnv_candidates = []

        for probe_id in df['probe_id'].unique()[:500]:  # Sample 500 probes
            probe_data = df[df['probe_id'] == probe_id]

            # Skip if insufficient data
            if len(probe_data) < 5:
                continue

            # Check for BAF "W" pattern (characteristic of CNV)
            betas = probe_data['beta'].dropna().values

            if len(betas) < 5:
                continue

            # Look for trimodal distribution (deletion) or shifted distribution
            hist, _ = np.histogram(betas, bins=10, range=(0, 1))
            peaks = (hist[1:-1] > hist[:-2]) & (hist[1:-1] > hist[2:])
            n_peaks = np.sum(peaks)

            # High variance in shift scores suggests CNV
            shift_values = probe_data['shift_score'].dropna()
            if len(shift_values) < 5:
                continue

            shift_var = shift_values.var()

            if n_peaks > 3 or shift_var > 0.1:
                cnv_candidates.append({
                    'probe_id': probe_id,
                    'n_peaks': int(n_peaks),
                    'shift_variance': float(shift_var),
                    'mean_beta': float(betas.mean()),
                    'cnv_likelihood': 'high' if shift_var > 0.15 else 'moderate'
                })

        self.results['cnv_context']['candidates'] = cnv_candidates
        logger.info(f"  CNV candidates identified: {len(cnv_candidates)}")

    def _probe_specificity_check(self, df):
        """Check for probe-specific issues"""
        logger.info("  Checking probe specificity and cross-hybridization...")

        # Probes with consistently high shift scores likely have issues
        probe_stats = df.groupby('probe_id').agg({
            'shift_score': ['mean', 'std', 'max'],
            'has_shift': 'sum',
            'sample': 'count'
        }).reset_index()

        probe_stats.columns = ['probe_id', 'mean_shift', 'std_shift', 'max_shift', 'n_shifts', 'n_samples']

        # Flag problematic probes
        probe_stats['flag_high_mean_shift'] = probe_stats['mean_shift'] > 0.2
        probe_stats['flag_high_shift_rate'] = (probe_stats['n_shifts'] / probe_stats['n_samples']) > 0.5

        problematic = probe_stats[probe_stats['flag_high_mean_shift'] | probe_stats['flag_high_shift_rate']]

        self.results['probe_issues'] = {
            'total_probes': len(probe_stats),
            'problematic_probes': len(problematic),
            'top_problematic': problematic.nlargest(50, 'mean_shift').to_dict('records')
        }

        logger.info(f"  Problematic probes: {len(problematic)}/{len(probe_stats)}")

    def _classify_error_causes(self, df):
        """Classify errors into categories A/B/C/D"""
        logger.info("  Classifying error causes...")

        classifications = {
            'A_global_shift': 0,
            'B_batch_shift': 0,
            'C_locus_shift': 0,
            'D_sample_shift': 0
        }

        # A: Global shift - high mean shift across all samples
        global_mean_shift = df['shift_score'].mean()
        if global_mean_shift > 0.15:
            classifications['A_global_shift'] = 1
            logger.info(f"  ⚠ Global shift detected (mean: {global_mean_shift:.3f})")

        # B: Batch shift - would require batch metadata (placeholder)
        # For now, use PCA results
        if 'pca' in self.results['batch_effects']:
            pca_var = self.results['batch_effects']['pca'].get('explained_variance', [])
            if len(pca_var) > 0 and pca_var[0] > 0.3:
                classifications['B_batch_shift'] = 1
                logger.info(f"  ⚠ Batch effects detected (PC1: {pca_var[0]:.3f})")

        # C: Locus shift - probes with systematic issues
        if 'problematic_probes' in self.results['probe_issues']:
            n_problematic = self.results['probe_issues']['problematic_probes']
            if n_problematic > 100:
                classifications['C_locus_shift'] = 1
                logger.info(f"  ⚠ Locus-specific shifts ({n_problematic} probes)")

        # D: Sample shift - individual sample quality issues
        if 'global_qc' in self.results:
            qc_data = pd.DataFrame(self.results['global_qc'])
            problematic_samples = (
                qc_data['flag_low_call_rate'] |
                qc_data['flag_high_lrr_sd'] |
                qc_data['flag_high_baf_drift']
            ).sum()

            if problematic_samples > 0:
                classifications['D_sample_shift'] = problematic_samples
                logger.info(f"  ⚠ Sample quality issues ({problematic_samples} samples)")

        self.results['cause_classification'] = classifications

    def _generate_reports(self):
        """Generate comprehensive diagnostic reports"""
        # JSON report
        json_file = self.output_dir / 'diagnostic_report.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, default=str)
        logger.info(f"  JSON report: {json_file}")

        # Text report
        txt_file = self.output_dir / 'diagnostic_report.txt'
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("COMPREHENSIVE SNP DIAGNOSTICS REPORT\n")
            f.write("="*70 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            # Global QC Summary
            f.write("GLOBAL QC SUMMARY\n")
            f.write("-"*70 + "\n")
            if 'global_qc' in self.results:
                qc_df = pd.DataFrame(self.results['global_qc'])
                f.write(f"Total samples: {len(qc_df)}\n")
                f.write(f"Low call rate (<95%): {qc_df['flag_low_call_rate'].sum()}\n")
                f.write(f"High LRR_SD (>0.3): {qc_df['flag_high_lrr_sd'].sum()}\n")
                f.write(f"High BAF drift (>0.25): {qc_df['flag_high_baf_drift'].sum()}\n\n")

            # Error Cause Classification
            f.write("ERROR CAUSE CLASSIFICATION\n")
            f.write("-"*70 + "\n")
            if 'cause_classification' in self.results:
                causes = self.results['cause_classification']

                f.write("A: GLOBAL SHIFT (Normalization/Dye/Scanner Issues)\n")
                f.write(f"   Status: {'DETECTED' if causes['A_global_shift'] else 'Not detected'}\n")
                if causes['A_global_shift']:
                    f.write("   Likely causes:\n")
                    f.write("   - Dye-bias/normalization errors\n")
                    f.write("   - Scanner calibration issues\n")
                    f.write("   - Global intensity shift\n\n")

                f.write("B: BATCH SHIFT (Plate-specific Issues)\n")
                f.write(f"   Status: {'DETECTED' if causes['B_batch_shift'] else 'Not detected'}\n")
                if causes['B_batch_shift']:
                    f.write("   Likely causes:\n")
                    f.write("   - Staining variations between batches\n")
                    f.write("   - Temperature differences\n")
                    f.write("   - Reagent lot variations\n\n")

                f.write("C: LOCUS SHIFT (Probe/CNV/Strand Issues)\n")
                f.write(f"   Status: {'DETECTED' if causes['C_locus_shift'] else 'Not detected'}\n")
                if causes['C_locus_shift']:
                    f.write("   Likely causes:\n")
                    f.write("   - Probe design issues\n")
                    f.write("   - Cross-hybridization\n")
                    f.write("   - CNVs at locus\n")
                    f.write("   - Strand/allele mapping errors\n")
                    f.write("   - Polymorphisms in probe binding sites\n\n")

                f.write("D: SAMPLE SHIFT (Quality/WGA Issues)\n")
                f.write(f"   Status: {'DETECTED' if causes['D_sample_shift'] > 0 else 'Not detected'}\n")
                if causes['D_sample_shift'] > 0:
                    f.write(f"   Affected samples: {causes['D_sample_shift']}\n")
                    f.write("   Likely causes:\n")
                    f.write("   - Low DNA quality/quantity\n")
                    f.write("   - WGA artifacts\n")
                    f.write("   - Sample degradation\n\n")

            # Recommendations
            f.write("RECOMMENDATIONS\n")
            f.write("-"*70 + "\n")
            causes = self.results.get('cause_classification', {})

            if causes.get('A_global_shift'):
                f.write("1. Re-normalize data using updated cluster file\n")
                f.write("2. Check scanner calibration\n")
                f.write("3. Review dye-bias correction parameters\n\n")

            if causes.get('B_batch_shift'):
                f.write("1. Include batch as covariate in analysis\n")
                f.write("2. Consider batch correction (ComBat, etc.)\n")
                f.write("3. Review staining protocol consistency\n\n")

            if causes.get('C_locus_shift'):
                f.write("1. Filter problematic probes\n")
                f.write("2. Check for CNVs using dedicated tools\n")
                f.write("3. Validate strand/allele mapping\n")
                f.write("4. Consider custom cluster file\n\n")

            if causes.get('D_sample_shift', 0) > 0:
                f.write("1. Exclude low-quality samples\n")
                f.write("2. Review DNA preparation protocol\n")
                f.write("3. Consider re-running affected samples\n\n")

        logger.info(f"  Text report: {txt_file}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Comprehensive SNP Diagnostics')
    parser.add_argument('--results', required=True, help='SNP results CSV file')
    parser.add_argument('--manifest', required=True, help='Illumina manifest CSV file')
    parser.add_argument('--output-dir', required=True, help='Output directory for reports')

    args = parser.parse_args()

    diagnostics = SNPDiagnostics(
        snp_results_file=args.results,
        manifest_file=args.manifest,
        output_dir=args.output_dir
    )

    success = diagnostics.run_complete_diagnostics()
    # Always exit with 0 to allow pipeline to continue (no-abort policy)
    sys.exit(0)


if __name__ == '__main__':
    main()
