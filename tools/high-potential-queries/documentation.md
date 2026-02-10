# High-Potential Queries Tool
## Python CLI – GSC Export → PDF Report

---

## 1. Tujuan Tool

Tool ini digunakan untuk mengidentifikasi **High-Potential Queries** dari data Google Search Console dengan filter:
- Impressions ≥ 100 (existing search demand)
- Position 4 – 20 (realistic ranking improvement range)
- CTR < 3% (underperforming, optimization opportunity)

---

## 2. Filter High-Potential Queries

| Metric | Rule | Reason |
|--------|------|--------|
| **Impressions** | ≥ 100 | Indicates existing search demand |
| **Position** | 4 – 20 | Keywords within realistic ranking improvement range |
| **CTR** | < 3% | Underperforming click-through rate, optimization opportunity |

---

## 3. Batasan & Scope Tool

### 3.1 Batasan (WAJIB)
- Input **hanya 1 file** CSV dari Google Search Console (Queries.csv atau Pages.csv)
- Output **PDF** (berisi detail report & summary)
- Terminal hanya menampilkan **summary**
- Program dijalankan via terminal dengan GUI untuk input file
- Tidak ada database
- Tidak ada koneksi API (offline processing)
- **Cannibalization detection tidak dilakukan** (tidak bisa dideteksi otomatis)
- **Tidak ada rekomendasi** pada output

### 3.2 Out of Scope
- Tidak melakukan crawl website
- Tidak melakukan update GSC
- Tidak melakukan optimasi otomatis (hanya analisis)
- Tidak mendeteksi cannibalization

---

## 4. Environment & Teknologi

- Python ≥ 3.10
- OS: Linux / macOS / Windows

### 4.1 Library yang Diperlukan
| Library | Fungsi |
|---------|--------|
| reportlab | PDF generation |
| tkinter | GUI interface (built-in) |

Install dependencies:
```bash
pip install reportlab
```

---

## 5. Input Specification

### 5.1 Format Input File
- File: `.csv`
- Source: **Export Google Search Console**
- Menu GSC: Performance → Search Results → Export CSV

### 5.2 Kolom Minimum yang Wajib Ada

| Column Name | Deskripsi |
|-------------|-----------|
| Query / Top queries | Keyword (Queries.csv) |
| Page / Top pages | URL halaman (Pages.csv) |
| Position | Average position |
| Impressions | Jumlah impression |
| CTR | Click-through rate (%) |

---

## 6. Scoring Rules

### 6.1 Position Score

| Position Range | Score |
|----------------|-------|
| 8 – 12 | +3 |
| 13 – 20 | +2 |
| 4 – 7 | 0 |

### 6.2 Impression Score

| Impressions | Score |
|-------------|-------|
| ≥ 1.000 | +3 |
| 500 – 999 | +2 |
| 100 – 499 | 0 |

### 6.3 CTR Score

| CTR | Score |
|-----|-------|
| < 3% | +2 (underperforming) |

### 6.4 Total Score & Priority

| Total Score | Priority |
|-------------|----------|
| ≥ 10 | HIGH |
| 7 – 9 | MEDIUM |
| < 7 | LOW |

---

## 7. Interface Design

### 7.1 GUI Input

Saat program dijalankan, muncul GUI dengan:
- **File**: Browse untuk memilih CSV file
- **Impression Threshold**: Default 100 (minimum)
- **Top N**: Jumlah keyword yang ditampilkan (default: 50)
- **Analyze Button**: Mulai analisis
- **Cancel Button**: Batal dan keluar

### 7.2 Output di Terminal (Summary Only)

```
==================================================
              ANALYSIS SUMMARY
==================================================

📊 Found 50 high-potential queries
   • High Priority: 15
   • Medium Priority: 20
   • Low Priority: 15

📄 PDF Output: .../high_potential_queries_20260209_165500.pdf
==================================================
```

---

## 8. Output File (PDF)

### 8.1 Struktur PDF Report
PDF berisi:
1. **Header**: Judul dan timestamp
2. **Input File**: Nama file yang dianalisis (tanpa path)
3. **Keywords Table**: Rank, Keyword/Page, Position, Impressions, CTR, Score, Priority
4. **Summary Statistics**: Total queries, priority breakdown, dll.

### 8.2 Tabel PDF

| Kolom | Deskripsi |
|-------|-----------|
| Rank | Peringkat berdasarkan score |
| Keyword/Page | Query atau URL halaman |
| Pos | Posisi rata-rata |
| Impressions | Jumlah tayangan |
| CTR(%) | Click-through rate |
| Score | Total score |
| Priority | HIGH / MEDIUM / LOW |

---

## 9. Cara Penggunaan

### 9.1 Langsung ke Tool
```bash
python tools/high-potential-queries/main.py
```

atau melalui main menu:

```bash
python app.py
# Pilih menu 1. High-Potential Queries Tool
```

### 9.2 Langkah Penggunaan
1. Jalankan program
2. GUI muncul → Klik Browse untuk pilih file CSV
3. Atur Impression Threshold (default: 100)
4. Atur Top N (opsional)
5. Klik Analyze
6. Tunggu analisis selesai
7. Buka file PDF di folder `output/`

---

## 10. Success Criteria

- [x] Tool dapat dijalankan tanpa konfigurasi rumit
- [x] PDF bisa dipahami non-technical stakeholder
- [x] Filter: Impressions ≥ 100, Position 4-20, CTR < 3%
- [x] GUI mudah digunakan
- [x] Input hanya 1 file
- [x] Output berupa PDF (detail report & summary)
- [x] Terminal hanya menampilkan summary
- [x] Tidak ada kolom rekomendasi
- [x] Input file hanya menampilkan nama file (tanpa path)

---

**Last Updated:** 2026-02-09  
**Version:** 1.1
