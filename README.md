# Perancangan dan Evaluasi Pipeline Prapemrosesan Citra Sampah untuk Optimasi Efisiensi Penyimpanan dan Kualitas Visual

Final Project mata kuliah **Komputasi Multimedia** (Semester 5, Universitas Pertamina) — Kelompok 4.

> **Catatan:** Seluruh kontributor dan AI coding assistant wajib membaca [`AGENTS.md`](AGENTS.md) terlebih dahulu sebelum memodifikasi kode atau konfigurasi proyek.

## Deskripsi Singkat

Proyek ini merancang dan mengevaluasi pipeline prapemrosesan citra sampah menggunakan dataset publik **TrashNet** (minimal 200 citra dari minimal 2 kelas). Ruang lingkup proyek mencakup:

- **Bagian A**: Analisis metadata citra, ukuran mentah, rasio kompresi, *bits per pixel* (bpp), dan estimasi ukuran cetak pada 300 DPI.
- **Bagian B**: Pipeline prapemrosesan 5 tahap (pembacaan & perbaikan EXIF, resize sisi pendek, split train/val/test sebelum augmentasi, konversi ruang warna & augmentasi khusus data latih, serta normalisasi).
- **Bagian C**: Eksperimen 3 parameter × 3 level untuk mengevaluasi trade-off efisiensi penyimpanan dan kualitas visual (ukuran file, waktu proses, PSNR, SSIM) beserta visualisasi artefak blocking, banding, dan moire.

## Struktur Folder

```text
TubesKomulCitra4/
├── config/
│   └── config.yaml
├── data/
│   ├── raw/
│   │   └── .gitkeep
│   ├── processed/
│   │   └── .gitkeep
│   └── data_ids.csv
├── docs/
│   └── catatan_pengerjaan.md
├── laporan/
│   ├── main.tex
│   ├── references.bib
│   └── sections/
│       ├── bagian_a.tex
│       ├── bagian_b.tex
│       ├── bagian_c.tex
│       ├── bagian_d.tex
│       └── lampiran.tex
├── logs/
│   ├── .gitkeep
│   └── pipeline_run.log
├── notebooks/
│   └── demo_pipeline.ipynb
├── outputs/
│   ├── figures/
│   │   └── .gitkeep
│   ├── sample_processed/
│   │   └── .gitkeep
│   └── tables/
│       └── .gitkeep
├── src/
│   ├── download_data.py
│   ├── experiments.py
│   ├── metadata_analysis.py
│   ├── pipeline.py
│   └── visualize_artifacts.py
├── .gitignore
├── AGENTS.md
├── LOG_AI.md
├── README.md
└── requirements.txt
```

## Rencana Eksperimen 3x3

Seluruh parameter disimpan di `config/config.yaml` dengan `seed: 42`:

| Parameter | Level 1 | Level 2 | Level 3 |
| --- | :---: | :---: | :---: |
| Sisi pendek resize (px) | 512 | 224 | 64 |
| Kualitas JPEG | 95 | 50 | 10 |
| Kuantisasi warna (level) | 256 | 64 | 16 |

## Panduan Instalasi & Eksekusi (Step-by-Step)

1. **Clone repositori dan masuk ke direktori proyek**

   ```bash
   git clone https://github.com/Sennn306/Komul-Kelompok4-Citra.git
   cd Komul-Kelompok4-Citra
   ```

   > **Prasyarat Python**: Gunakan **Python 3.12** (mis. `3.12.x`). Versi library yang di-pin di `requirements.txt` hanya menyediakan wheel hingga Python 3.12; Python 3.13/3.14 akan gagal saat instalasi dependensi.

2. **Buat dan aktifkan virtual environment**

   Windows (PowerShell):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   Linux / macOS:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Perbarui `pip` dan instal dependensi dengan versi terpin**

   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Unduh dan seleksi subset dataset TrashNet**

   ```bash
   python src/download_data.py
   ```

5. **Jalankan analisis metadata dan ukuran cetak 300 DPI (Bagian A)**

   ```bash
   python src/metadata_analysis.py
   ```

6. **Jalankan pipeline prapemrosesan 5 tahap (Bagian B)**

   ```bash
   python src/pipeline.py
   ```

7. **Jalankan eksperimen 3×3 dan evaluasi metrik (Bagian C)**

   ```bash
   python src/experiments.py
   ```

8. **Hasilkan grafik trade-off dan visualisasi artefak (Bagian C)**

   ```bash
   python src/visualize_artifacts.py
   ```

9. **(Opsional) Buka notebook demo dan periksa log eksekusi**

   ```bash
   jupyter notebook notebooks/demo_pipeline.ipynb
   ```

   Catatan eksekusi (seed, versi Python dan library, timestamp, jumlah dan ukuran data, serta durasi tiap tahap) akan tersimpan otomatis di `logs/pipeline_run.log`.

## Penyusunan & Kompilasi Laporan (LaTeX + APA 7)

Laporan akhir disusun secara modular di folder `laporan/` dengan standar sitasi **APA 7th edition** (`biblatex` + `biber`):

- **Pengeditan modular**: Edit berkas bagian masing-masing di `laporan/sections/` (`bagian_a.tex`, `bagian_b.tex`, `bagian_c.tex`, `bagian_d.tex`, `lampiran.tex`) yang dipanggil otomatis dari `laporan/main.tex`. Gambar grafik dan artefak diambil relatif dari `../outputs/figures/`.
- **Menambah sitasi APA 7**: Tambahkan entri BibTeX lengkap ke `laporan/references.bib` (jangan unggah PDF paper ke repo), lalu sitasi di teks dengan `\textcite{key}` atau `\parencite{key}`.
- **Kompilasi di Overleaf**: Unggah/sinkronkan proyek ke Overleaf, set **Main document** ke `laporan/main.tex`, gunakan compiler **pdfLaTeX** (Overleaf otomatis menjalankan **Biber** untuk `biblatex`).
- **Kompilasi lokal (TeX Live / MiKTeX atau VS Code LaTeX Workshop)**:

  ```bash
  cd laporan
  pdflatex main.tex
  biber main
  pdflatex main.tex
  pdflatex main.tex
  ```

## Sumber Dataset & Lisensi (TrashNet)

- **Nama Dataset**: TrashNet (dibuat oleh Gary Thung & Mindy Yang, Stanford University)
- **Tautan Sumber**: https://github.com/garythung/trashnet
- **Lisensi**: MIT License
- **Cakupan Asli**: 6 kelas (`cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`) dengan sekitar 2.527 citra beresolusi `512 x 384` piksel.
- **Penggunaan dalam Proyek**: Menggunakan subset minimal 200 citra dari minimal 2 kelas yang indeks serta sumber berkasnya dicatat di `data/data_ids.csv`.

## Dokumentasi Kontribusi & Kolaborasi

Setiap anggota Kelompok 4 (dan AI assistant yang digunakan) wajib memperbarui [`docs/catatan_pengerjaan.md`](docs/catatan_pengerjaan.md) (Lampiran 1) serta [`LOG_AI.md`](LOG_AI.md) secara beriringan, baik saat suatu tugas selesai maupun saat berhenti sementara di tengah jalan. Jika sesi dihentikan sebelum selesai, tandai entri dengan `[PROGRES SEMENTARA]` dan cantumkan posisi terakhir agar mudah dilanjutkan.

## Pernyataan Penggunaan AI

> Bagian ini wajib dilengkapi oleh anggota Kelompok 4 sebelum pengumpulan akhir. Catatan pengerjaan lengkap tersedia di [`docs/catatan_pengerjaan.md`](docs/catatan_pengerjaan.md) dan riwayat penggunaan AI di [`LOG_AI.md`](LOG_AI.md).

- **Alat AI yang digunakan**: `[Isi nama alat/model AI, atau tulis "Tidak ada" jika tidak menggunakan]`
- **Ruang lingkup / tujuan penggunaan**: `[Contoh: inisiasi struktur proyek, bantuan debugging, peninjauan tata bahasa laporan]`
- **Verifikasi dan modifikasi manual**: `[Jelaskan bagaimana seluruh kode, metrik, dan analisis telah ditinjau serta diverifikasi ulang oleh anggota kelompok]`
- **Pernyataan integritas akademik**: Kelompok 4 bertanggung jawab penuh atas keabsahan data, kode, hasil eksperimen, dan isi laporan yang dikumpulkan.
