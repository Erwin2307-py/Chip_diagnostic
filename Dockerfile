FROM python:3.11-slim

LABEL maintainer="Bioinformatics Pipeline"
LABEL description="Illumina Array SNP Analyzer"

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Basis-Pakete
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gcc g++ make wget curl unzip git \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Entwicklungsbibliotheken
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        zlib1g-dev libbz2-dev liblzma-dev \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/* || true

# Java für Beagle
RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-17-jre-headless && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* || echo "Java optional"

# Python-Pakete
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

RUN pip install --no-cache-dir numpy==1.24.3 pandas==2.0.3
RUN pip install --no-cache-dir scipy==1.11.1
RUN pip install --no-cache-dir mepylome || echo "mepylome optional"
RUN pip install --no-cache-dir methylprep || echo "methylprep optional"
RUN pip install --no-cache-dir pysam || echo "pysam optional"
RUN pip install --no-cache-dir git+https://github.com/Illumina/BeadArrayFiles.git || echo "IlluminaBeadArrayFiles optional"

# Beagle
WORKDIR /opt/tools
RUN wget -q --timeout=30 https://faculty.washington.edu/browning/beagle/beagle.22Jul22.46e.jar -O beagle.jar 2>/dev/null || echo "Beagle optional"

WORKDIR /analysis
COPY genome_studio_complete.py /analysis/
COPY genome_studio_robust.py /analysis/
COPY genome_studio_with_manifest.py /analysis/
COPY genome_studio_lowmem.py /analysis/
COPY genome_studio_fast.py /analysis/
COPY analysis_report_generator.py /analysis/
COPY manifest_manager.py /analysis/
COPY novoscreen_to_vcf.py /analysis/
COPY run_interactive.py /analysis/
COPY step1_manifest_preprocessor.py /analysis/
COPY step2_idat_extractor_lowmem.py /analysis/
COPY step3_snp_analyzer_lowmem.py /analysis/
COPY step3_snp_analyzer_aggregated.py /analysis/
COPY step4_report_generator.py /analysis/
COPY pipeline_orchestrator.py /analysis/
COPY run_complete_analysis.py /analysis/
COPY analyze_novoscreen_manifest.py /analysis/
COPY advanced_shift_analysis.py /analysis/
COPY complete_diagnostic_workflow.py /analysis/
COPY generate_enhanced_dashboard.py /analysis/
COPY comprehensive_snp_diagnostics.py /analysis/
COPY shift_cause_analyzer.py /analysis/
COPY run_analysis_with_diagnostics.py /analysis/
COPY step5_quality_report_lowmem.py /analysis/
COPY chip_detector.py /analysis/
COPY array_type_detector.py /analysis/
COPY sample_status_tracker.py /analysis/
COPY chip_visualization_dual_logs.html /analysis/
COPY naoh_quality_detector.py /analysis/
COPY naoh_quality_detector_improved.py /analysis/
COPY reagent_failure_detector.py /analysis/
COPY download_reference_data.py /analysis/
COPY methylaid_qc_plots.py /analysis/
COPY step6_pca_analysis.py /analysis/
COPY step7_cnv_analysis.py /analysis/
COPY step8_hwe_analysis.py /analysis/
COPY step9_control_probe_qc.py /analysis/
COPY step10_cluster_plots.py /analysis/
COPY step11_control_probe_root_cause.py /analysis/
COPY step12_internal_control_extractor.py /analysis/
COPY step13_comprehensive_dashboard.py /analysis/
COPY step14_naoh_dashboard.py /analysis/
COPY step15_reagent_quality_analyzer.py /analysis/
COPY step16_chip_selector_dashboard.py /analysis/
COPY step17_per_snp_cluster_plots.py /analysis/
COPY gsa_hidden_controls_extractor.py /analysis/
COPY step18_advanced_reagent_detection.py /analysis/
COPY step25_pre_hybridization_qc.py /analysis/
COPY epic_control_definitions.json /analysis/

# Install additional Python packages for advanced analysis
RUN pip install --no-cache-dir scikit-learn || echo "scikit-learn optional"
RUN pip install --no-cache-dir plotly || echo "plotly optional"
RUN pip install --no-cache-dir openpyxl || echo "openpyxl optional"
RUN pip install --no-cache-dir "matplotlib<3.8" || echo "matplotlib optional"

# CRITICAL: Reinstall numpy/pandas to fix version conflicts from mepylome/methylprep
# These packages install numpy 2.x which breaks pandas 2.0.3
RUN pip install --no-cache-dir --force-reinstall "numpy==1.24.3" "pandas==2.0.3"

# Create directories for manifests and data
RUN mkdir -p /data/illumina_manifest /data/reference_idats /data/manifest

# Copy NovoScreen custom manifest into the image (required for analysis)
# This is the primary manifest for NovoScreen array analysis (~308 MB)
COPY ManifestFile/NovoScreen01_20032937X376089_A2.csv /data/manifest/NovoScreen01_20032937X376089_A2.csv

# Verify manifest was copied and show size
RUN echo "=== Installed Manifests ===" && \
    ls -lh /data/manifest/ && \
    echo "NovoScreen manifest:" && \
    du -h /data/manifest/NovoScreen01_20032937X376089_A2.csv && \
    wc -l /data/manifest/NovoScreen01_20032937X376089_A2.csv

WORKDIR /analysis

# Default: Run full 25-step pipeline with PCA, CNV, HWE, Control Probe Root Cause analysis, Internal Controls, Dashboards, QC plots, NaOH Dashboard, Reagent Quality, Per-SNP Cluster Plots, Hidden Controls Extraction, Advanced Reagent Detection, and Pre-Hybridization QC (Mode 3)
CMD ["python", "/analysis/run_analysis_with_diagnostics.py", "--mode", "3"]
