@echo off
setlocal
cd /d "%~dp0"
if not exist ".env" (
  echo Falta .env. Copia .env.example y completa MYSQL_HOST, MYSQL_PORT, MYSQL_DATABASE, MYSQL_USER y MYSQL_PASSWORD.
  goto failed
)
if not exist ".venv\Scripts\python.exe" (
  call :crear_entorno
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py verificar_bd --conexion
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py preparar
if errorlevel 1 goto failed
echo Panel Django: http://127.0.0.1:8000/
echo Inventario React: http://127.0.0.1:8000/app/
echo Bodega externa: http://127.0.0.1:8000/bodega-externa/
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000 --noreload
if errorlevel 1 goto failed
exit /b 0

:crear_entorno
where.exe py >nul 2>&1
if not errorlevel 1 (
  py -3.12 -c "import sys" >nul 2>&1
  if not errorlevel 1 (
    py -3.12 -m venv .venv
    goto :eof
  )
)
set "python_codex=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%python_codex%" (
  "%python_codex%" -m venv .venv
  goto :eof
)
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>&1
if errorlevel 1 (
  echo Instala Python 3.12 y habilita el lanzador py o agrega python al PATH.
  exit /b 1
)
python -m venv .venv
goto :eof

:failed
echo No se pudo iniciar SoundStock. Revisa el mensaje anterior.
pause
exit /b 1
