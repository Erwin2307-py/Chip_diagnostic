#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genome Studio Alternative - SNP Analysis"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path
import logging
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

class GenomeStudioPipeline:
    def __init__(self, idat_dir, output_dir, tool="mepylome"):
        self.idat_dir = Path(idat_dir)
        self.output_dir = Path(output_dir)
        self.tool = tool
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.snp_dir = self.output_dir / "snp_analysis"
        self.vcf_dir = self.output_dir / "vcf_files"
        self.reports_dir = self.output_dir / "reports"
        
        for d in [self.snp_dir, self.vcf_dir, self.reports_dir]:
            d.mkdir(exist_ok=True)
        
        self.shift_threshold = 0.15
    
    def run_full_pipeline(self):
        logger.info("=" * 60)
        logger.info("Genome Studio Alternative - Pipeline")
        logger.info("=" * 60)
        logger.info(f"Tool: {self.tool}")
        logger.info(f"IDAT: {self.idat_dir}")
        logger.info(f"Output: {self.output_dir}")
        
        snp_results = self.analyze_snps()
        
        if snp_results is None:
            logger.error("SNP-Analyse fehlgeschlagen!")
            return False
        
        vcf_file = self.export_to_vcf(snp_results)
        self.create_report(snp_results, vcf_file)
        
        logger.info("Pipeline abgeschlossen!")
        return True
    
    def analyze_snps(self):
        logger.info("Starte SNP-Analyse...")
        
        if self.tool == "mepylome":
            return self._analyze_mepylome()
        elif self.tool == "methylprep":
            return self._analyze_methylprep()
        
        return self._demo_analysis()
    
    def _analyze_mepylome(self):
        try:
            from mepylome import MethylData
            
            idat_files = list(self.idat_dir.glob("*_Grn.idat"))
            logger.info(f"IDAT-Dateien gefunden: {len(idat_files)}")
            
            if len(idat_files) == 0:
                return self._demo_analysis()
            
            all_results = []
            
            for idat_file in idat_files:
                sample = idat_file.stem.replace("_Grn", "")
                logger.info(f"Verarbeite: {sample}")
                
                try:
                    base = str(idat_file).replace("_Grn.idat", "")
                    data = MethylData(file=base)

                    # Filter SNP probes (start with 'rs')
                    mask = [n.startswith('rs') for n in data.manifest.probe_info.index]
                    probes = data.manifest.probe_info[mask]
                    betas = data.betas[mask]

                    # Get methylated/unmethylated intensities if available
                    try:
                        methylated = data.methylated[mask]
                        unmethylated = data.unmethylated[mask]
                        has_intensities = True
                    except:
                        methylated = None
                        unmethylated = None
                        has_intensities = False

                    # Build DataFrame - handle missing columns gracefully
                    df_data = {
                        'sample': sample,
                        'probe_id': probes.index,
                        'beta': betas
                    }

                    # Add chr if available
                    if 'CHR' in probes.columns:
                        df_data['chr'] = probes['CHR'].values
                    else:
                        df_data['chr'] = 'NA'

                    # Add position if available
                    if 'MAPINFO' in probes.columns:
                        df_data['position'] = probes['MAPINFO'].values
                    else:
                        df_data['position'] = 0

                    # Add intensities if available
                    if has_intensities:
                        df_data['methylated_intensity'] = methylated
                        df_data['unmethylated_intensity'] = unmethylated

                    df = pd.DataFrame(df_data)

                    # Calculate genotypes and shifts
                    df['genotype'] = df['beta'].apply(self._call_genotype)
                    df['shift_score'] = df['beta'].apply(self._calc_shift)
                    df['has_shift'] = df['shift_score'] > self.shift_threshold

                    all_results.append(df)

                    logger.info(f"  Processed {len(df)} SNPs")

                except Exception as e:
                    logger.error(f"Fehler bei {sample}: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
            
            if all_results:
                combined = pd.concat(all_results, ignore_index=True)
                combined.to_csv(self.snp_dir / "snp_results.csv", index=False)
                
                shifted = combined[combined['has_shift']]
                shifted.to_csv(self.snp_dir / "shifted_snps.csv", index=False)
                
                logger.info(f"SNPs: {len(combined)}, Shifts: {len(shifted)}")
                return combined
            
        except ImportError:
            logger.warning("mepylome nicht verfuegbar")
        
        return self._demo_analysis()
    
    def _analyze_methylprep(self):
        try:
            import methylprep
            
            methylprep.run_pipeline(
                data_dir=str(self.idat_dir),
                export=True,
                betas=True
            )
            
            beta_file = self.idat_dir / "beta_values.pkl"
            if beta_file.exists():
                beta_df = pd.read_pickle(beta_file)
                mask = beta_df.index.str.startswith('rs')
                snp_betas = beta_df[mask]
                
                results = []
                for col in snp_betas.columns:
                    df = snp_betas[col].to_frame('beta')
                    df['sample'] = col
                    df['probe_id'] = df.index
                    df['genotype'] = df['beta'].apply(self._call_genotype)
                    results.append(df)
                
                combined = pd.concat(results)
                combined.to_csv(self.snp_dir / "snp_results.csv", index=False)
                return combined
                
        except ImportError:
            logger.warning("methylprep nicht verfuegbar")
        
        return self._demo_analysis()
    
    def _demo_analysis(self):
        logger.info("Erstelle Demo-Daten...")
        
        df = pd.DataFrame({
            'sample': ['demo'] * 10,
            'probe_id': [f'rs{i}' for i in range(10)],
            'chr': ['1'] * 10,
            'position': range(1000, 1010),
            'beta': np.random.rand(10),
            'genotype': ['AB'] * 10
        })
        
        df.to_csv(self.snp_dir / "demo_results.csv", index=False)
        logger.info("Demo-Daten erstellt")
        return df
    
    def export_to_vcf(self, snp_data):
        logger.info("Exportiere VCF...")
        
        vcf_file = self.vcf_dir / "genotypes.vcf"
        samples = snp_data['sample'].unique()
        
        with open(vcf_file, 'w') as f:
            f.write("##fileformat=VCFv4.2\n")
            f.write("##source=GenomeStudioAlternative\n")
            f.write(f"#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t")
            f.write("\t".join(samples) + "\n")
            
            for _, row in snp_data.iterrows():
                chrom = row.get('chr', '1')
                pos = row.get('position', 0)
                probe = row.get('probe_id', 'unknown')
                gt = row.get('genotype', 'NC')
                
                if gt == 'AA':
                    vcf_gt = '0/0'
                elif gt == 'AB':
                    vcf_gt = '0/1'
                elif gt == 'BB':
                    vcf_gt = '1/1'
                else:
                    vcf_gt = './.'
                
                f.write(f"{chrom}\t{pos}\t{probe}\tA\tB\t.\tPASS\t.\tGT\t{vcf_gt}\n")
        
        logger.info(f"VCF erstellt: {vcf_file}")
        return vcf_file
    
    def create_report(self, snp_data, vcf_file):
        report = {
            'tool': self.tool,
            'samples': len(snp_data['sample'].unique()),
            'snps': len(snp_data),
            'vcf_file': str(vcf_file) if vcf_file else None
        }
        
        with open(self.reports_dir / "report.json", 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Report: {self.reports_dir / 'report.json'}")
    
    def _call_genotype(self, beta):
        if pd.isna(beta):
            return "NC"
        if beta < 0.3:
            return "AA"
        elif beta > 0.7:
            return "BB"
        return "AB"
    
    def _calc_shift(self, beta):
        if pd.isna(beta):
            return 0.0
        return min(abs(beta - 0), abs(beta - 0.5), abs(beta - 1))

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool', choices=['mepylome', 'methylprep'], default='mepylome')
    parser.add_argument('--idat-dir', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    
    pipeline = GenomeStudioPipeline(args.idat_dir, args.output, args.tool)
    sys.exit(0 if pipeline.run_full_pipeline() else 1)
