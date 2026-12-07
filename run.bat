@echo off
setlocal
rem SNFEN latent fingerprint enhancement - fully offline, no installation needed.
rem Usage: run.bat INPUT [INPUT ...] --out OUTDIR [--dpi 500] [--mask auto|FILE|DIR] [--viz] ...
set "HERE=%~dp0"
set KERAS_BACKEND=tensorflow
set TF_CPP_MIN_LOG_LEVEL=2
set TF_ENABLE_ONEDNN_OPTS=1
"%HERE%python\python.exe" "%HERE%app\snfen_pipeline.py" %*
set RC=%ERRORLEVEL%
endlocal & exit /b %RC%
