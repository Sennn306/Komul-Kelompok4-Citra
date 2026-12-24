# AGENTS.md

Panduan konteks wajib bagi semua AI coding assistant yang digunakan oleh anggota Kelompok 4 pada repositori ini. Patuhi seluruh aturan di bawah ini tanpa terkecuali.

## 1. Identitas & Ruang Lingkup Proyek

- **Mata Kuliah**: Komputasi Multimedia (`21307`), Semester 5, S1 Ilmu Komputer, Universitas Pertamina (Kelompok 4).
- **Judul**: Perancangan dan Evaluasi Pipeline Prapemrosesan Citra Sampah untuk Optimasi Efisiensi Penyimpanan dan Kualitas Visual.
- **Jenis Data**: Citra (*Image*) menggunakan dataset publik **TrashNet** (minimal 200 citra dari minimal 2 kelas).
- **Fokus Utama**: Pipeline prapemrosesan citra yang *reproducible* serta analisis *trade-off* parameter efisiensi penyimpanan dan kualitas visual. Pelatihan model klasifikasi/AI bersifat opsional dan **BUKAN** fokus utama.

## 2. Aturan Teknis & KPI Wajib (JANGAN DILANGGAR)

- **Tanpa Hardcode Parameter**: Dilarang melakukan *hardcode* parameter di dalam skrip Python. Seluruh parameter wajib dibaca dari `config/config.yaml`.
- **Kebijakan Data di GitHub**: Dilarang mengunggah dataset mentah (`data/raw/*`) maupun hasil proses massal (`data/processed/*`) ke GitHub. Gunakan `data/data_ids.csv` dan `src/download_data.py` untuk reproduksi dataset.
- **5 Tahap Wajib di `src/pipeline.py`**:
  1. Pembacaan citra & koreksi orientasi (EXIF).
  2. Sampling/resize dengan interpolasi yang tepat.
  3. Transformasi ruang warna & augmentasi (**HANYA** pada data latih / *train*).
  4. Normalisasi nilai piksel.
  5. Split `train`/`val`/`test` berdasarkan citra asli/subjek **SEBELUM** augmentasi untuk mencegah *data leakage*.
- **Reproducibility & Logging**: Wajib mencatat `seed`, versi Python & library utama (`Pillow`, `scikit-image`, `opencv-python`, `numpy`, `pandas`, `matplotlib`, `PyYAML`), timestamp, jumlah data masuk/keluar, ukuran data, serta waktu proses tiap tahap ke `logs/pipeline_run.log`.
- **Eksperimen Bagian C (`src/experiments.py`)**: Minimal 3 parameter × 3 level dengan skema *one-factor-at-a-time* (ubah satu parameter saja per percobaan, parameter lain tetap):
  - Resolusi sisi pendek: `512`, `224`, `64` px
  - Kualitas JPEG: `95`, `50`, `10`
  - Kuantisasi warna: `256`, `64`, `16` level
  - Sebelum menghitung PSNR/SSIM, kembalikan hasil ke resolusi referensi dan pastikan piksel sejajar.
- **Bukti Artefak (`src/visualize_artifacts.py`)**: Tampilkan minimal 1 bukti artefak visual (*blocking*, *banding*, atau *moiré*) pada potongan (*crop*) citra.
- **Auto-logging `docs/catatan_pengerjaan.md` (Lampiran 1)**: Setiap kali seorang anggota selesai mengerjakan suatu tugas **ATAU** menyatakan ingin berhenti/istirahat di tengah jalan (misal `"udah dulu"`, `"lanjut besok"`, `"stop dulu"`, `"capek"`, atau mengakhiri sesi), AI assistant **WAJIB** langsung menambahkan baris baru di `docs/catatan_pengerjaan.md` berisi:
  - `No` (urut otomatis)
  - `Tanggal` (format `YYYY-MM-DD`)
  - `Nama anggota` (tanyakan jika belum disebutkan)
  - `Pekerjaan yang dilakukan` (jelaskan juga statusnya jika berhenti di tengah jalan, misal `"[PROGRES SEMENTARA] ..."` beserta posisi terakhir agar mudah dilanjutkan)
  - `Bagian (A/B/C/D/Laporan)`
  - `Durasi (jam)` (estimasi durasi sesi, tanyakan jika tidak jelas)
  - `Bukti` (nama berkas, commit/PR, atau tangkapan layar)
- **Auto-logging `LOG_AI.md` (Beriringan dengan `docs/catatan_pengerjaan.md`)**: Aturan auto-logging `LOG_AI.md` dan `docs/catatan_pengerjaan.md` **WAJIB** selalu dijalankan beriringan pada akhir setiap sesi pengerjaan maupun saat berhenti sementara sebelum `git push`/selesai. Catat tanggal, nama anggota, alat/model AI, aktivitas penggunaan AI, berkas terdampak, dan verifikasi manual di `LOG_AI.md`.
- **Penulisan Laporan (LaTeX & APA 7)**:
  - Laporan dikerjakan secara modular di `laporan/sections/` sesuai pembagian tugas anggota (jangan mengedit berkas bagian anggota lain tanpa koordinasi).
  - Format sitasi wajib **APA 7th edition** menggunakan `biblatex` dengan `style=apa` dan `backend=biber`.
  - Setiap referensi baru wajib ditambahkan dalam format BibTeX lengkap ke `laporan/references.bib` (dilarang mengunggah PDF paper ke repositori) dan dipanggil di teks menggunakan `\textcite{key}` (misal: Menurut Wang et al. (2004)...) atau `\parencite{key}` (misal: ...(Wang et al., 2004)).
  - Gambar grafik dan bukti artefak wajib diambil dari `../outputs/figures/`.
  - Tetap patuhi aturan auto-logging `LOG_AI.md` dan `docs/catatan_pengerjaan.md` setiap selesai mengedit berkas `.tex` atau `.bib`.

## 3. Konvensi Repositori & Kolaborasi

- Jangan mengubah struktur folder utama tanpa koordinasi kelompok.
- Gunakan Python dengan library dan versi yang sudah di-pin di `requirements.txt`.
- Pada akhir setiap sesi pengerjaan atau saat berhenti sementara, jalankan auto-logging ke `docs/catatan_pengerjaan.md` (Lampiran 1) dan `LOG_AI.md` secara beriringan, serta ingatkan pengguna untuk memperbarui bagian **Pernyataan Penggunaan AI** di `README.md`.
- Gunakan pesan commit yang jelas dengan prefiks konvensional (`feat:`, `fix:`, `docs:`, `chore:`).
- Jangan menambahkan komentar kode berlebihan yang tidak diminta.
