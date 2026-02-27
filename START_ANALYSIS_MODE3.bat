@echo off
REM ============================================================================
REM NOVOSCREEN 8-STEP ANALYSIS PIPELINE (MODE 3)
REM ============================================================================
REM
REM This script runs the COMPLETE 8-step analysis pipeline:
REM   STEP 1: Manifest Preprocessing
REM   STEP 2: IDAT Beta Value Extraction
REM   STEP 3: SNP Analysis & Genotype Calling
REM   STEP 4: Report Generation
REM   STEP 5: SNP Quality Report (Excel + CSV)
REM   STEP 6: Comprehensive Diagnostics (A/B/C/D error classification)
REM   STEP 7: Shift Cause Analysis
REM   STEP 8: Final Comprehensive Summary
REM
REM ============================================================================

echo.
echo ============================================================================
echo NOVOSCREEN 8-STEP ANALYSIS PIPELINE
echo ============================================================================
echo.
echo This will run the COMPLETE diagnostic analysis including:
echo   - SNP Genotyping
echo   - Quality Reports (Excel + CSV)
echo   - Comprehensive Diagnostics
echo   - Shift Cause Analysis
echo   - Final Summary Report
echo.
echo Press Ctrl+C to cancel, or
pause

echo.
echo Starting Docker container with full 8-step pipeline...
echo.

docker run --rm ^
  -v "%cd%\208491470155:/data/idats" ^
  -v "%cd%\output_idat:/data/output" ^
  -v "%cd%\ManifestFile:/data/manifest" ^
  -v "%cd%\temp:/data/temp" ^
  -v "%cd%\manifests:/data/illumina_manifest" ^
  genome-studio-complete

echo.
echo ============================================================================
echo ANALYSIS COMPLETE!
echo ============================================================================
echo.
echo Results are in: output_idat\
echo.
echo Key output files:
echo   - snp_results.csv                    (All SNP data)
echo   - analysis_report.json               (Step 4 summary)
echo   - SNP_Quality_Report.xlsx            (Step 5 Excel report)
echo   - problematic_snps.csv               (Step 5 quality issues)
echo   - diagnostics\diagnostic_report.txt  (Step 6 A/B/C/D errors)
echo   - shift_cause_analysis\...           (Step 7 shift causes)
echo   - comprehensive_summary.json         (Step 8 final summary)
echo.
pause
