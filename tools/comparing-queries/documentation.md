# 📊 Comparing Queries Tool

## Overview

Tool ini digunakan untuk **membandingkan data query dari Google Search Console (GSC)** antara dua periode waktu yang berbeda untuk menemukan **query baru dengan potensi peningkatan impression**.

---

## 🎯 Tujuan

Menemukan query baru yang:
- Muncul di periode terbaru (new queries)
- Memiliki **tren impression naik** dibandingkan periode sebelumnya
- **Belum terdaftar di SEO Tools** (optional filter)
- Berpotensi untuk dioptimasi lebih lanjut

---

## 📥 Cara Mengambil Data dari GSC

### Langkah-langkah:

1. **Buka Google Search Console**
   - Masuk ke: https://search.google.com/search-console
   - Pilih property website yang ingin dianalisis

2. **Navigasi ke Performance Report**
   - Klik menu **"Performance"** di sidebar kiri

3. **Atur Perbandingan Tanggal (Compare Dates)**
   - Klik dropdown **"Date range"** di atas grafik
   - Pilih tab **"Compare"**
   - Atur periode yang ingin dibandingkan:
     - **Compare:** Periode terbaru (contoh: Last 28 days)
     - **To:** Periode sebelumnya (contoh: Previous period)
   - Klik **"Apply"**

4. **Export Data Queries**
   - Klik tab **"Queries"** di bawah grafik
   - Klik tombol **"Export"** (icon download) di pojok kanan atas
   - Pilih format **"Download CSV"**
   - Simpan file dengan nama yang jelas, misalnya:
     - `queries_old_period.csv` - untuk periode lama
     - `queries_new_period.csv` - untuk periode baru

---

## 📥 Cara Mengambil Data dari SEO Tools (Opsional)

Data SEO Tools digunakan untuk **mengecualikan query yang sudah terdaftar**.

### Format CSV SEO Tools:
Minimal memiliki kolom:
- **Keyword** (atau Query/Keywords)
- **Position** (atau Pos/Rank) - opsional
- **Search Volume** (atau Volume/SV) - opsional

---

## 📁 Struktur Folder

```
tools/comparing-queries/
├── documentation.md          # File dokumentasi ini
├── main.py                   # Script utama dengan GUI
└── output/                   # Folder untuk hasil output
   └── new_potential_queries_YYYYMMDD_HHMMSS.csv
```

**Catatan:** File CSV input dipilih melalui GUI, tidak perlu diletakkan di folder khusus.

---

## 📄 Format File Input CSV

### Contoh Struktur CSV dari GSC:

```csv
Query,Clicks,Impressions,CTR,Position
"contoh query 1",150,2500,6.0,8.5
"contoh query 2",80,1200,6.7,12.3
"contoh query 3",45,800,5.6,15.2
```

### Kolom yang Diperlukan:

| Kolom | Deskripsi |
|-------|-----------|
| `Query` | Kata kunci/pencarian yang digunakan user |
| `Clicks` | Jumlah klik dari query tersebut |
| `Impressions` | Jumlah tayangan (muncul di hasil pencarian) |
| `CTR` | Click-Through Rate (Clicks ÷ Impressions × 100) |
| `Position` | Posisi rata-rata di hasil pencarian Google |

---

## 🚀 Cara Penggunaan

### 1. Jalankan Aplikasi

```bash
cd tools/comparing-queries
python main.py
```

atau melalui main menu:

```bash
python app.py
# Pilih menu 2. Comparing Queries Tool
```

### 2. Pilih File Melalui GUI

Aplikasi akan menampilkan GUI (Graphical User Interface) untuk memilih file:

1. **Pilih File Periode Lama (Old)**
   - Klik tombol **"Browse"**
   - Pilih file CSV query dari periode sebelumnya

2. **Pilih File Periode Baru (New)**
   - Klik tombol **"Browse"**
   - Pilih file CSV query dari periode terbaru

3. **Pilih File SEO Tools (Opsional)**
   - Klik tombol **"Browse"**
   - Pilih file CSV yang berisi list query dari SEO Tools
   - Query yang sudah ada di SEO Tools akan di-filter

### 3. Atur Pengaturan

- **Min Impressions**: Minimum impression untuk query baru (default: 100)
- **Top N**: Jumlah query yang ditampilkan di report (default: 50)

### 4. Proses Data

- Klik tombol **"Process"**
- Tunggu hingga proses selesai
- Hasil akan tersimpan di folder `output/`

---

## 📊 Output yang Dihasilkan

### Terminal Output (Summary)

```
==================================================
              ANALYSIS SUMMARY
==================================================

📊 Found 25 new potential queries
   (Filtered: Queries already in SEO Tools are excluded)
   • High Potential: 5
   • Medium Potential: 10
   • Low Potential: 10

📄 CSV Output: tools/comparing-queries/output/new_potential_queries_20260209_165500.csv (all sections in one file)
==================================================
```

### File PDF Report

CSV berisi:
- **Sheet 1: New Potential Queries**: Tabel query baru dengan kolom:
   - Rank, Query, Status, Impr (New), CTR (%), Pos, Potential
- **Sheet 2: All Queries Comparison**: Perbandingan query lama dan baru
- **Sheet 3: Summary Statistics**: Total new queries, improved queries, high potential queries, dll.

Semua bagian digabung dalam satu file CSV, dipisahkan dengan header seperti `# Sheet: New Potential Queries`, `# Sheet: All Queries Comparison`, dan `# Sheet: Summary Statistics`.

### Status Query:

| Status | Deskripsi |
|--------|-----------|
| **New Query** | Query baru di periode terbaru yang tidak ada di periode lama |
| **Improved** | Query yang impression-nya meningkat dari periode sebelumnya |

### Tingkat Potensi:

| Potential | Kriteria |
|-----------|----------|
| **High** | New query dengan impressions ≥ 500 dan position 5-15 |
| **Medium** | New query dengan impressions ≥ 200 dan position 5-20 |
| **Low** | Lainnya |

---

## 🔍 Contoh Kasus Penggunaan

### Skenario:
Anda ingin mengetahui query apa saja yang baru muncul di website Anda dalam 28 hari terakhir dibandingkan 28 hari sebelumnya, yang BELUM ADA di daftar SEO Tools.

### Hasil yang Diharapkan:

| Query | Impressions_New | Position_New | Potential |
|-------|-----------------|--------------|-----------|
| "jasa seo jakarta" | 1,250 | 8.2 | High |
| "tutorial wordpress" | 890 | 12.5 | Medium |
| "tips digital marketing" | 650 | 15.1 | Medium |

Dari hasil ini, Anda bisa:
- Fokus optimasi konten untuk query "jasa seo jakarta" (posisi 8, potensi naik ke halaman 1)
- Buat konten baru yang relevan dengan query-query tersebut

---

## 💡 Tips dan Best Practices

1. **Periode Perbandingan yang Ideal**
   - Gunakan periode 28 hari untuk menghindari bias akhir pekan
   - Hindari periode yang mencakup hari libur atau event khusus

2. **Threshold Minimum Impression**
   - Fokus pada query dengan impression > 100 untuk hasil yang signifikan
   - Query dengan impression sangat rendah mungkin belum stabil

3. **Analisis Position**
   - Prioritaskan query dengan position 5-15 (di halaman 1 bawah atau halaman 2)
   - Query ini paling mudah dinaikkan ke posisi lebih tinggi

4. **Filter SEO Tools**
   - Gunakan file SEO Tools untuk mengecualikan query yang sudah terdaftar
   - Ini membantu fokus pada query baru yang benar-benar belum teroptimasi

---

## 🛠️ Troubleshooting

### Masalah Umum:

1. **Error: File CSV tidak ditemukan**
   - Pastikan file CSV valid dan bisa dibaca
   - Periksa nama file tidak mengandung karakter spesial

2. **Error: Format CSV tidak sesuai**
   - Pastikan CSV diexport langsung dari GSC tanpa modifikasi
   - Jangan hapus header kolom

3. **Tidak ada query yang muncul di output**
   - Periksa apakah ada query baru di periode terbaru
   - Turunkan threshold `Min Impressions` jika perlu
   - Cek apakah semua query baru sudah ada di SEO Tools

---

## 📞 Butuh Bantuan?

Jika menemukan masalah atau punya saran perbaikan:
1. Periksa error message di terminal
2. Pastikan format CSV sesuai dengan contoh di atas
3. Hubungi tim SEO untuk konsultasi lebih lanjut

---

**Last Updated:** 2026-02-09  
**Version:** 1.1
