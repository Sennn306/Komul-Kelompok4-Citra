# Log Penggunaan AI (Kelompok 4)

- **Proyek**: Perancangan dan Evaluasi Pipeline Prapemrosesan Citra Sampah untuk Optimasi Efisiensi Penyimpanan dan Kualitas Visual
- **Mata Kuliah**: Komputasi Multimedia (Semester 5, Universitas Pertamina)

Berkas ini wajib diperbarui beriringan dengan [`docs/catatan_pengerjaan.md`](docs/catatan_pengerjaan.md) setiap akhir sesi pengerjaan atau saat berhenti sementara sebelum `git push`/selesai.

| No | Tanggal | Nama anggota | Alat / Model AI | Aktivitas / Tujuan Penggunaan | Berkas Terdampak | Verifikasi Manual |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Antigravity (Gemini Neon) | Inisiasi struktur proyek Python, skeleton skrip, Git init, dan push awal ke GitHub | `config/config.yaml`, `src/*.py`, `notebooks/demo_pipeline.ipynb`, `requirements.txt`, `.gitignore`, `README.md`, `data/data_ids.csv` | Validasi AST Python, JSON notebook, dan push `591cded` |
| 2 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Antigravity (Gemini Neon) | Penambahan template KPI: `logs/pipeline_run.log`, helper logging, pin versi `requirements.txt`, `docs/catatan_pengerjaan.md`, dan bagian lisensi/AI di `README.md` | `logs/pipeline_run.log`, `docs/catatan_pengerjaan.md`, `src/pipeline.py`, `src/experiments.py`, `requirements.txt`, `README.md` | Validasi AST, pin versi `==`, `git status`, dan push `0fdf264` |
| 3 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Antigravity (Gemini Neon) | Pembuatan `AGENTS.md` untuk konteks bersama dan aturan KPI wajib serta tautan dari `README.md` | `AGENTS.md`, `README.md` | Tinjauan isi aturan KPI dan push `8adb6f1` |
| 4 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Antigravity (Gemini Neon) | Finalisasi parameter tunggal di `config/config.yaml` dan validasi dengan `PyYAML` | `config/config.yaml` | `yaml.safe_load` (`PyYAML==6.0.2`), assertions struktur, dan push `de5ed39` |
| 5 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Antigravity (Gemini Neon) | Implementasi dan eksekusi `src/download_data.py` untuk mengunduh serta menyeleksi subset TrashNet (240 citra, 6 kelas × 40) | `src/download_data.py`, `data/data_ids.csv` | Verifikasi 240 citra di `data/raw/`, uji idempotensi, cek `.gitignore`, dan push `5899170` |
| 6 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Antigravity (Gemini Neon) | Penambahan aturan wajib auto-logging `docs/catatan_pengerjaan.md` dan `LOG_AI.md` di `AGENTS.md` dan `README.md`, serta pengisian entri awal catatan pengerjaan | `AGENTS.md`, `README.md`, `docs/catatan_pengerjaan.md`, `LOG_AI.md` | Tinjauan konsistensi tabel, `git status`, dan push ke `origin main` |
| 7 | 2026-12-24 | Robby (Adrenalin Syahrobby) | Antigravity (Gemini Neon) | Pembuatan template laporan LaTeX modular `laporan/` dengan sitasi APA 7 (`biblatex` + `biber`), referensi BibTeX awal, aturan `.gitignore` LaTeX, serta pembaruan `AGENTS.md` dan `README.md` | `laporan/main.tex`, `laporan/references.bib`, `laporan/sections/*.tex`, `.gitignore`, `AGENTS.md`, `README.md`, `LOG_AI.md`, `docs/catatan_pengerjaan.md` | Verifikasi kelengkapan field BibTeX APA 7, struktur modular `.tex`, `.gitignore`, `git status`, dan push ke `origin main` |
