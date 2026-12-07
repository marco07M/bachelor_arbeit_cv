@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
pushd "%~dp0"
if errorlevel 1 exit /b 1
set "QWEN35_PROFILE=configs\benchmark-qwen35-9b.yaml"
set "QWEN35_TRANSFORMERS=transformers==5.12.0"
set "BENCHMARK_EXIT_CODE=1"

if not exist ".venv\Scripts\participant-bench.exe" (
    echo Bitte zuerst im Ordner software uv sync --locked --extra models ausfuehren.
    goto :finish
)
if /I "%~1"=="--pruefen" goto :check
if /I "%~1"=="--setup" goto :setup
if /I "%~1"=="--help" goto :help
if exist "models\qwen3.5-9b\download_manifest.json" goto :run
echo Bitte zuerst %~nx0 --setup ausfuehren, um Qwen3.5-9B einzurichten.
goto :finish

:setup
set "HF_HUB_DISABLE_IMPLICIT_TOKEN=1"
set "HF_XET_CACHE=%CD%\.cache\huggingface-xet"
if not defined HF_HUB_DOWNLOAD_TIMEOUT set "HF_HUB_DOWNLOAD_TIMEOUT=90"
uv --cache-dir ".cache\uv" run --no-sync --with "%QWEN35_TRANSFORMERS%" python -c "from transformers import Qwen3_5ForConditionalGeneration"
if errorlevel 1 goto :finish
".venv\Scripts\participant-bench.exe" download-models --config "%QWEN35_PROFILE%" --method ocr_llm
set "BENCHMARK_EXIT_CODE=%ERRORLEVEL%"
goto :finish

:check
".venv\Scripts\python.exe" "testframework\main.py" check
set "BENCHMARK_EXIT_CODE=%ERRORLEVEL%"
if not exist "models\qwen3.5-9b\download_manifest.json" echo Die Qwen3.5-Gewichte sind noch nicht vollstaendig. Einrichtung mit %~nx0 --setup.
goto :finish

:help
echo %~nx0 --setup     Qwen3.5-Laufzeit und Gewichte herunterladen
echo %~nx0 --pruefen   PDFs und Referenz pruefen
".venv\Scripts\python.exe" "testframework\main.py" run --help
set "BENCHMARK_EXIT_CODE=%ERRORLEVEL%"
goto :finish

:run
uv --cache-dir ".cache\uv" run --offline --no-sync --with "%QWEN35_TRANSFORMERS%" python "testframework\main.py" run --prompt-documents %* --extraction-config "%QWEN35_PROFILE%"
set "BENCHMARK_EXIT_CODE=%ERRORLEVEL%"
if not "%BENCHMARK_EXIT_CODE%"=="0" echo Bei fehlender Qwen3.5-Laufzeit %~nx0 --setup ausfuehren.

:finish
popd
if "%~1"=="" pause
exit /b %BENCHMARK_EXIT_CODE%
