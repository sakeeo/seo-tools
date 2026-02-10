# 📄 Pages with High Impression Low CTR Tool

## Overview

Tool ini digunakan untuk mengidentifikasi **halaman (pages) yang memiliki impression tinggi namun CTR rendah** dari data Google Search Console (GSC). Halaman-halaman ini merupakan peluang optimasi yang besar karena sudah mendapatkan exposure di hasil pencarian namun kurang menarik klik dari user.

---

## 🎯 Tujuan

Menemukan halaman yang:
- Memiliki **impression tinggi** (sudah muncul di hasil pencarian)
- Memiliki **CTR rendah** (kurang menarik klik user)
- Berpotensi untuk **peningkatan traffic signifikan** dengan optimasi title, meta description, atau rich snippets

---

## 📥 Cara Mengambil Data dari GSC

### Langkah-langkah:

1. **Buka Google Search Console**
   - Masuk ke: https://search.google.com/search-console
   - Pilih property website yang ingin dianalisis

2. **Navigasi ke Performance Report**
   - Klik menu **"Performance"** di sidebar kiri

3. **Atur Date Range**
   - Klik dropdown **"Date range"** di atas grafik
   - Pilih periode yang ingin dianalisis (rekomendasi: Last 28 days atau Last 3 months)
   - Klik **"Apply"**

4. **Export Data Pages**
   - Klik tab **"Pages"** di bawah grafik
   - Klik tombol **"Export"** (icon download) di pojok kanan atas
   - Pilih format **"Download CSV"**
   - Simpan file dengan nama yang jelas, misalnya:
     - `pages.csv`
     - `gsc_pages_analysis.csv`

---

## 📁 Struktur Folder

```
tools/page-with-hight-impression-low-ctr/
├── documentation.md          # File dokumentasi ini
├── main.py                   # Script utama dengan GUI
└── output/                   # Folder untuk hasil output
   └── pages_high_impr_low_ctr_YYYYMMDD_HHMMSS.csv
```

**Catatan:** File CSV input dipilih melalui GUI, tidak perlu diletakkan di folder khusus.

---

## 📄 Format File Input CSV

### Contoh Struktur CSV dari GSC:

```csv
Page,Clicks,Impressions,CTR,Position
"https://example.com/page-1",150,2500,6.0,8.5
"https://example.com/page-2",80,1200,6.7,12.3
"https://example.com/page-3",45,800,5.6,15.2
```

### Kolom yang Diperlukan:

| Kolom | Deskripsi |
|-------|-----------|
| `Page` / `Top pages` | URL halaman yang muncul di hasil pencarian |
| `Clicks` | Jumlah klik dari halaman tersebut |
| `Impressions` | Jumlah tayangan (muncul di hasil pencarian) |
| `CTR` | Click-Through Rate (Clicks ÷ Impressions × 100) |
| `Position` | Posisi rata-rata di hasil pencarian Google |

---

## 🎯 Kriteria Filter

### Filter High Impression Low CTR

| Metric | Rule | Reason |
|--------|------|--------|
| **Impressions** | ≥ Threshold (default: 500) | Halaman dengan exposure tinggi di hasil pencarian |
| **CTR** | < Threshold (default: 3%) | CTR rendah menandakan opportunity untuk optimasi |

### Scoring System

#### 1. Impression Score

| Impressions | Score |
|-------------|-------|
| ≥ 10,000 | +5 |
| 5,000 – 9,999 | +4 |
| 2,000 – 4,999 | +3 |
| 1,000 – 1,999 | +2 |
| 500 – 999 | +1 |
| < 500 | 0 |

#### 2. CTR Score (Low CTR = Higher Opportunity)

| CTR | Score |
|-----|-------|
| < 1% | +5 |
| 1% – 1.5% | +4 |
| 1.5% – 2% | +3 |
| 2% – 2.5% | +2 |
| 2.5% – 3% | +1 |
| ≥ 3% | 0 |

#### 3. Position Score

| Position | Score |
|----------|-------|
| 1 – 3 | +3 (Top 3, high visibility) |
| 4 – 10 | +2 (Page 1) |
| 11 – 20 | +1 (Page 2) |
| > 20 | 0 |

#### Total Score & Priority

| Total Score | Priority |
|-------------|----------|
| ≥ 12 | HIGH |
| 8 – 11 | MEDIUM |
| < 8 | LOW |

---

## 🚀 Cara Penggunaan

### 1. Jalankan Aplikasi

```bash
cd tools/page-with-hight-impression-low-ctr
python main.py
```

atau melalui main menu:

```bash
python app.py
# Pilih menu: Pages with High Impression Low CTR Tool
```

### 2. Pilih File Melalui GUI

Aplikasi akan menampilkan GUI (Graphical User Interface) untuk memilih file dan pengaturan:

1. **Pilih File CSV**
   - Klik tombol **"Browse"**
   - Pilih file CSV Pages dari Google Search Console

2. **Atur Pengaturan**
   - **Min Impressions**: Minimum impression untuk difilter (default: 500)
   - **Max CTR**: Maksimum CTR untuk difilter (default: 3%)
   - **Top N**: Jumlah halaman yang ditampilkan di report (default: 10)

### 3. Proses Data

- Klik tombol **"Analyze"**
- Tunggu hingga proses selesai
- Hasil akan tersimpan di folder `output/`

---

## 📊 Output yang Dihasilkan
### Terminal Output (Summary)

```
==================================================
       HIGH IMPRESSION LOW CTR ANALYSIS
==================================================

📊 Found 10 pages with high impression & low CTR
   • High Priority: 3
   • Medium Priority: 4
   • Low Priority: 3

📄 CSV Output: tools/page-with-hight-impression-low-ctr/output/pages_high_impr_low_ctr_20260209_165500.csv (all sections in one file)
==================================================
```

### File CSV Report

File CSV berisi:
- **Sheet 1: Summary**: Statistik summary (total pages, priority breakdown, average CTR, dll.)
- **Sheet 2: Data**: Tabel halaman dengan kolom:
   - Rank, Page, Impressions, Clicks, CTR (%), Position, Score, Priority

Semua bagian digabung dalam satu file CSV, dipisahkan dengan header seperti `# Sheet: Summary` dan `# Sheet: Data`.

### Kolom Tabel CSV:

| Kolom | Deskripsi |
|-------|-----------|
| **Rank** | Peringkat berdasarkan score |
| **Page** | URL halaman |
| **Impressions** | Jumlah tayangan |
| **Clicks** | Jumlah klik |
| **CTR(%)** | Click-through rate |
| **Pos** | Posisi rata-rata |
| **Score** | Total score |
| **Priority** | HIGH / MEDIUM / LOW |

---

## 🔍 Contoh Kasus Penggunaan

### Skenario:
Website Anda memiliki halaman produk yang muncul di hasil pencarian 5,000+ kali per bulan tapi CTR hanya 1.5%. Ini menandakan opportunity besar untuk optimasi.

### Hasil yang Diharapkan:

| Page | Impressions | CTR | Position | Priority |
|------|-------------|-----|----------|----------|
| `/produk/jasa-seo-jakarta` | 8,500 | 1.2% | 6.5 | HIGH |
| `/blog/tutorial-wordpress` | 4,200 | 2.1% | 8.2 | MEDIUM |
| `/layanan/digital-marketing` | 3,800 | 1.8% | 12.4 | MEDIUM |

### Rekomendasi Optimasi:
- **Title Tag**: Buat lebih compelling dan relevan dengan search intent
- **Meta Description**: Tambahkan CTA dan value proposition
- **Rich Snippets**: Implement FAQ, rating, atau breadcrumbs
- **Content Refresh**: Update konten agar lebih relevan

---

## 💡 Tips dan Best Practices

1. **Periode Analisis yang Ideal**
   - Gunakan periode 28 hari untuk menghindari bias akhir pekan
   - Untuk website seasonal, gunakan periode yang sesuai dengan musim bisnis

2. **Threshold Minimum Impression**
   - Fokus pada halaman dengan impression > 500 untuk hasil yang signifikan
   - Semakin tinggi impression, semakin besar potensi peningkatan traffic

3. **Analisis CTR berdasarkan Position**
   - Halaman di posisi 1-3 dengan CTR < 3% adalah prioritas tertinggi
   - Halaman di page 1 (posisi 4-10) dengan CTR rendah perlu optimasi title/meta

4. **Faktor yang Mempengaruhi CTR Rendah**
   - Title tag tidak compelling
   - Meta description kurang menarik
   - Tidak ada rich snippets
   - Mismatch antara search intent dan konten
   - Competitor memiliki result yang lebih menarik

---

## 🛠️ Troubleshooting

### Masalah Umum:

1. **Error: File CSV tidak ditemukan**
   - Pastikan file CSV valid dan bisa dibaca
   - Periksa nama file tidak mengandung karakter spesial

2. **Error: Format CSV tidak sesuai**
   - Pastikan CSV diexport langsung dari GSC tanpa modifikasi
   - Jangan hapus header kolom

3. **Tidak ada halaman yang muncul di output**
   - Turunkan threshold `Min Impressions` jika perlu
   - Naikkan threshold `Max CTR` jika perlu
   - Pastikan file CSV memiliki data yang cukup

4. **Hasil tidak sesuai ekspektasi**
   - Cek apakah date range di GSC sudah sesuai
   - Pastikan tidak ada filter aktif di GSC saat export

---

## 📞 Butuh Bantuan?

Jika menemukan masalah atau punya saran perbaikan:
1. Periksa error message di terminal
2. Pastikan format CSV sesuai dengan contoh di atas
3. Hubungi tim SEO untuk konsultasi lebih lanjut

---

**Last Updated:** 2026-02-09  
**Version:** 1.0
