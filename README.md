# SENTRA - Dashboard Deteksi APD

SENTRA (Safety Enforcement, Notification, Tracking & Risk Analytics) adalah dashboard pemantauan APD berbasis YOLO. Sistem membaca rekaman CCTV dari `assets/cctv_apd.mp4`, memproses setiap frame dengan model `models/best.pt`, menggambar bbox dan label APD, lalu menampilkannya sebagai siaran MJPEG di dashboard web.

## Fitur

- Dashboard web dengan tema gelap/terang.
- Stream CCTV demo dengan deteksi YOLO sinkron.
- Bounding box berwarna untuk orang, helm, rompi, masker, dan pelanggaran APD.
- Ringkasan jumlah deteksi dan status pelanggaran.
- Log deteksi terbaru.

## Struktur Proyek

```text
.
|-- assets/
|   `-- cctv_apd.mp4
|-- models/
|   `-- best.pt
|-- app.js
|-- index.html
|-- README.md
|-- requirements.txt
|-- run-sentra.bat
|-- sentra_live_server.py
`-- styles.css
```

## Prasyarat

- Python 3.10 atau lebih baru.
- Git.
- Koneksi internet saat instalasi dependency pertama kali.

## Instalasi

Clone repository:

```bash
git clone <url-repository>
cd <nama-folder-repository>
```

Buat virtual environment:

```bash
python -m venv .venv
```

Aktifkan virtual environment di Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instal dependency:

```bash
pip install -r requirements.txt
```

## Menjalankan Aplikasi

Cara paling mudah di Windows:

```powershell
.\run-sentra.bat
```

Atau jalankan langsung:

```bash
python sentra_live_server.py --host 127.0.0.1 --port 5501 --source assets/cctv_apd.mp4 --model models/best.pt --imgsz 640 --detect-every 1 --stream-fps 10
```

Buka dashboard:

```text
http://127.0.0.1:5501/index.html
```

## Alur Sistem

1. Frontend membuka endpoint `/api/live.mjpeg`.
2. Backend membaca video `assets/cctv_apd.mp4`.
3. Setiap frame diproses oleh YOLO `models/best.pt`.
4. Backend menggambar bbox dan label pada frame.
5. Frame hasil deteksi dikirim ke dashboard sebagai stream MJPEG.
6. Frontend polling `/api/live/state` untuk memperbarui metrik dan log.

## Catatan

- Model dan video demo sengaja disimpan di repository agar dosen bisa langsung menjalankan aplikasi.
- Jika performa CPU lambat, turunkan `--imgsz` menjadi `480` atau naikkan `--detect-every`.
- Jangan tutup terminal server selama dashboard digunakan.
