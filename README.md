# Perancangan dan Evaluasi Pipeline Prapemrosesan Citra Sampah untuk Optimasi Efisiensi Penyimpanan dan Kualitas Visual

Final Project mata kuliah **Komputasi Multimedia** (Semester 5, Universitas Pertamina) — Kelompok 4.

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
├── logs/
│   └── .gitkeep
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

## Instalasi Virtual Environment

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Cara Menjalankan Proyek

Setelah implementasi setiap skrip selesai, jalankan berurutan dari root folder `TubesKomulCitra4`:

```bash
python src/download_data.py
python src/metadata_analysis.py
python src/pipeline.py
python src/experiments.py
python src/visualize_artifacts.py
```

Untuk demonstrasi interaktif, buka notebook:

```bash
jupyter notebook notebooks/demo_pipeline.ipynb
```
