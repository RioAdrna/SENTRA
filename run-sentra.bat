@echo off
cd /d "%~dp0"
echo Menjalankan dashboard Sentra...
echo URL: http://127.0.0.1:5501/index.html
python -u sentra_live_server.py --host 127.0.0.1 --port 5501 --source assets/cctv_apd.mp4 --model models/best.pt --imgsz 640 --detect-every 1 --stream-fps 10
echo.
echo Server Sentra berhenti. Jika ada galat di atas, kirimkan ke sini.
pause
