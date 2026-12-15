@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist "runtime\python.exe" goto problem
"runtime\python.exe" -B -X utf8 "bridge\desk.py" --record
if not errorlevel 1 exit /b 0
:problem
echo ZIP dosyasini tamamen ayikla. Calisan diger kopyayi kontrol et.
echo Internet olmadan gecmis analiz icin BASLA.cmd, klasik ekran icin BASLA.html.
pause
exit /b 1
