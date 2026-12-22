@echo off
cd /d "%~dp0"
python "src\main.py"
if errorlevel 1 (
  echo Analisis gagal. Periksa pesan kesalahan dan instal requirements.txt.
  exit /b 1
)
echo Analisis selesai. Buka folder output (gambar, tabel_laporan, validasi, bukti).
