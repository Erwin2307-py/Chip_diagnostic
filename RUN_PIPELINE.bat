@echo off
echo =================================================================
echo NOVOSCREEN ANALYSIS PIPELINE
echo =================================================================
echo.
echo Starting 4-Step Analysis Pipeline...
echo.

docker run --rm ^
  -v C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155:/data/idats ^
  -v C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat:/data/output ^
  -v C:\Users\ErwinSchimak\Desktop\genome_studio_docker\ManifestFile:/data/manifest ^
  -v C:\Users\ErwinSchimak\Desktop\genome_studio_docker\temp:/data/temp ^
  genome-studio-pipeline ^
  python /analysis/pipeline_orchestrator.py ^
  --idat-dir /data/idats ^
  --manifest /data/manifest/NovoScreen01_20032937X376089_A2.csv ^
  --output /data/output ^
  --temp /data/temp

echo.
echo =================================================================
echo Pipeline finished
echo =================================================================
pause
