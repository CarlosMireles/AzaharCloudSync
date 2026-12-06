$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
py -3.12 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Instala Python 3.12 de python.org para compilar.' }
& .\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw 'Fallo instalando dependencias' }
& .\.venv\Scripts\python.exe -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'No se compilará: han fallado las pruebas' }
& .\.venv\Scripts\python.exe build.py
if ($LASTEXITCODE -ne 0) { throw 'Ha fallado la compilación' }
