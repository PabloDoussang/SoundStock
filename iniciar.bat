@echo off
setlocal
cd /d "%~dp0"
if not exist ".env" (
  echo Copia .env.example como .env y configura una base MySQL.
  goto failed
)
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py preparar
if errorlevel 1 goto failed
echo Panel Django: http://127.0.0.1:8000/
echo Inventario React: http://127.0.0.1:8000/app/
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000 --noreload
goto end
:failed
echo No se pudo iniciar. Revisa la configuracion MySQL y el mensaje anterior.
pause
:end
