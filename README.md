# <img src="static/img/logo.png" height="32" align="center" alt="logo"> Silicoscan

**Sistem Skrining Paru-Paru Berbasis AI untuk Deteksi Dini Silikosis**

Aplikasi web prototipe untuk skrining awal kondisi paru-paru pekerja tambang menggunakan foto rontgen dada (chest X-ray). Sistem ini dirancang ringan dan portabel (Portable Edition) dengan menggunakan format ONNX, yang menjalankan pipeline dua tahap untuk memberikan hasil analisis yang komprehensif.

---

## 🌟 Fitur Terbaru: Admin Analytics Dashboard

Silicoscan kini dilengkapi dengan sistem Dashboard Admin yang komprehensif untuk memantau performa AI dan penggunaan sistem secara real-time. 
- **Statistik Interaktif**: Lacak jumlah kunjungan dan analisis harian, bulanan, serta tahunan.
- **Performa Model AI**: Bandingkan seberapa sering *Model Alpha* (3 kelas) dan *Model Beta* (11 kelas) digunakan oleh pengguna.
- **Sebaran Kelas Deteksi**: Pantau hasil deteksi terbanyak (misal: Paru Sehat, Reticulonodular Opacity, dll) secara rinci dari tiap model yang dipilih.
- **Galeri Diagnostik**: Semua riwayat X-Ray (sebelum dan sesudah diproses) tersimpan dengan rapi di dalam *Gallery* admin untuk mempermudah evaluasi klinis lanjutan atau keperluan retrain model di masa depan.
- **Sistem Keamanan Terintegrasi**: Halaman admin diamankan dengan autentikasi berbasis sesi (Session-based) menggunakan API dan MySQL database.

Akses dashboard admin di URL: `http://localhost:8000/admin` (atau `/admin` di URL servermu).

---

## 🔬 Arsitektur & Cara Kerja

Sistem ini tidak lagi menggunakan classifier terpisah, melainkan langsung berfokus pada melokalisasi dan mendeteksi probabilitas abnormalitas menggunakan pendekatan deteksi objek setelah paru-paru disegmentasi.

```text
Upload X-Ray → [U-Net Masking] → [YOLO Detection] → Hasil Lokasi & Kelas Abnormalitas 🔍
```

### 2 Tahap Pipeline AI:

| Tahap | Model AI | Format & Kompresi | Fungsi Utama |
|-------|-----------|--------|--------------|
| **Tahap 1: Segmentasi Paru** | U-Net (ResNet34 backbone) | ONNX (FP32) | Memotong (crop) area paru-paru dari *background* untuk menghilangkan noise di luar region-of-interest. |
| **Tahap 2: Deteksi Lesi** | YOLO11s | ONNX (FP16) | Mencari, mendeteksi, dan menandai lokasi spesifik serta memberikan nilai *confidence* untuk setiap temuan. |

### Pilihan Model Deteksi
Terdapat 2 opsi model deteksi yang dapat dipilih pengguna saat melakukan skrining:
1. **Model Alpha (3 Kelompok Utama)**: Mengelompokkan penyakit paru menjadi 3 kategori (*Silicosis Nodular*, *Silicosis Advanced*, dll).
2. **Model Beta (11 Kelas Detail)**: Mendeteksi kelainan secara spesifik dari 11 kelas tanpa pengelompokan.

---

## 🚀 Instalasi di Server (Production & Docker)

Aplikasi ini sudah diatur sedemikian rupa agar sangat mudah dipasang di server Linux berbasis Docker. Sistem ini juga sudah menggunakan **MySQL / MariaDB** agar sangat stabil di lingkungan produksi.

### Langkah 1: Kloning Repositori
Pastikan servermu memiliki Git LFS untuk mengunduh model AI berukuran besar.
```bash
sudo apt update && sudo apt install git-lfs -y
git clone https://github.com/USERNAME-KAMU/Silicoscan_with-admin.git
cd Silicoscan_with-admin
git lfs pull
```

### Langkah 2: Konfigurasi Database (File `.env`)
Aplikasi membutuhkan konfigurasi `.env`. Salin contoh yang sudah disediakan:
```bash
cp .env.example .env
```
Edit file `.env` (misal dengan `nano .env`) dan sesuaikan dengan *database* MariaDB/MySQL milikmu:
```env
ADMIN_PASSWORD=password_admin_kamu
SECRET_KEY=kunci-rahasia-sistem
DB_HOST=127.0.0.1  # Ganti dengan IP DB Server jika terpisah
DB_PORT=3306
DB_USER=root
DB_PASSWORD=password_db_kamu
DB_NAME=silicoscan
```

### Langkah 3: Menjalankan Container
Pastikan kamu telah menginstall Docker dan Docker Compose.
```bash
docker-compose up -d --build
```
Selesai! Aplikasi (termasuk fitur web, API, dan AI) akan berjalan secara otomatis di port yang ditentukan di `docker-compose.yml`. Semua tabel *database* yang dibutuhkan (analitik, histori, dan sesi) akan dibuat secara otomatis di MySQL-mu saat pertama kali aplikasi menyala.

---

## 🛠️ Tech Stack & Modul

- **Backend / API**: FastAPI + Uvicorn
- **Database**: MySQL / MariaDB (dengan integrasi `aiomysql`)
- **AI Inference Engine**: ONNX Runtime (Super ringan & CPU-friendly)
- **Image Processing**: OpenCV, NumPy, Pillow
- **Frontend**: Vanilla HTML / CSS (Flexbox & CSS Grid) / JS (Chart.js untuk Admin Dashboard)

---

## ⚠️ Disclaimer Medis

Aplikasi ini dikembangkan untuk keperluan prototipe dan riset keselamatan kesehatan kerja (K3) untuk deteksi awal *Silikosis*. Hasil yang diberikan **BUKAN** merupakan diagnosis medis akhir. Selalu lakukan validasi dan pemeriksaan klinis bersama ahli medis (Radiolog/Dokter Paru) yang berwenang.
