# Lampiran 1: Catatan Pengerjaan Anggota (Kelompok 4)

- **Proyek**: Perancangan dan Evaluasi Pipeline Prapemrosesan Citra Sampah untuk Optimasi Efisiensi Penyimpanan dan Kualitas Visual
- **Mata Kuliah**: Komputasi Multimedia (Semester 5, Universitas Pertamina)

| No | Tanggal | Nama anggota | Pekerjaan yang dilakukan | Bagian (A/B/C/D/Laporan) | Durasi (jam) | Bukti (tautan, nama berkas, atau tangkapan layar) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Inisiasi repositori, struktur folder proyek, template KPI (logging, version pinning, dokumentasi), dan panduan AGENTS.md | Laporan | 0.4 | `commit 591cded, 0fdf264, 8adb6f1`; `README.md`, `AGENTS.md`, `requirements.txt` |
| 2 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Finalisasi parameter tunggal di `config/config.yaml` serta implementasi unduh & seleksi subset TrashNet reproducible (240 citra, 6 kelas × 40) ke `data/data_ids.csv` | A/B | 0.4 | `commit de5ed39, 5899170`; `config/config.yaml`, `src/download_data.py`, `data/data_ids.csv` |
| 3 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Pembuatan `LOG_AI.md` dan penambahan aturan auto-logging catatan pengerjaan serta log AI di `AGENTS.md` dan `README.md` | Laporan | 0.2 | `LOG_AI.md`, `AGENTS.md`, `README.md`, `docs/catatan_pengerjaan.md` |
| 4 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Penyusunan struktur laporan LaTeX modular (`laporan/main.tex`, `references.bib` APA 7, `sections/*.tex`), penambahan aturan `.gitignore` LaTeX/Biber, serta pembaruan aturan penulisan laporan di `AGENTS.md` dan `README.md` | Laporan | 0.3 | `laporan/`, `.gitignore`, `AGENTS.md`, `README.md`, `LOG_AI.md`, `docs/catatan_pengerjaan.md` |
| 5 | 2026-12-28 | Rizqy Hergiansyah | [PROGRES SEMENTARA] Setup environment `.venv`, unduh 240 citra TrashNet, perbaiki bug key `config["outputs"]` menjadi `config["paths"]` di `src/experiments.py`, serta implementasi dan eksekusi eksperimen 3x3 OFAT (sisi pendek 512/224/64, JPEG quality 95/50/10, kuantisasi warna 256/64/16) dengan penyelarasan referensi PSNR/SSIM; posisi terakhir: 9 baris hasil tersimpan di `outputs/tables/experiment_results.csv`, lanjut visualisasi artefak (`src/visualize_artifacts.py`) pada sesi berikutnya | C | 1.0 | branch `feat/experiments-rizqy`; `src/experiments.py`, `outputs/tables/experiment_results.csv`, `logs/pipeline_run.log` |
