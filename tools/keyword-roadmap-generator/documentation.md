# Keyword Roadmap Generator

**Python GUI Tool — GSC + Ranking Data → Excel (.xls)**

---

## 1. Tujuan Tool

Tool ini bertujuan untuk:

- Mengolah data keyword secara otomatis
- Mengelompokkan keyword menjadi:
  - **Quick Win**
  - **Optimasi**
  - **Konten Baru**
- Menyusun **Keyword Roadmap**
- Menghasilkan laporan **PDF siap eksekusi**

> **Catatan:** Tool tidak melakukan analisa subjektif (intent, bisnis, dsb). Semua keputusan rule-based & deterministic.

---

## 2. Batasan Sistem (WAJIB)

### ✅ Yang DILAKUKAN

| Aspek    | Keterangan           |
|----------|----------------------|
| Input    | Upload file (GUI)    |
| Proses   | Python (offline)     |
| Output   | Excel (.xls)         |

### ❌ Yang TIDAK DILAKUKAN

- Tidak crawl website
- Tidak konek API
- Tidak AI/ML
- Tidak database
- Tidak auto-publish task

---

## 3. User Flow (GUI)

1. User menjalankan aplikasi
2. Upload:
   - File GSC (CSV)
   - File Ranking Keyword (CSV) *(opsional)*
3. Atur settings:
   - **Impression Threshold** (default: 500)
   - **Max Output** - jumlah keyword maksimal di output (default: 100)
4. Klik **Generate Roadmap**
5. Tool memproses data
6. Tool menghasilkan **Excel (.xls) Keyword Roadmap**

---

## 4. Input Specification

### 4.1 File 1 — GSC Query Export (CSV)

Kolom wajib:

| Column      | Tipe    |
|-------------|---------|
| Query       | string  |
| Impressions | integer |
| Clicks      | integer |
| CTR         | float   |
| Position    | float   |

### 4.2 File 2 — Ranking Keyword (CSV) *(Opsional)*

Kolom wajib jika diupload:

| Column  | Tipe    |
|---------|---------|
| Keyword | string  |
| Position| integer |
| URL     | string  |
| Volume  | integer |

> **Catatan:** Jika file ini tidak ada → tool tetap berjalan menggunakan GSC saja.

---

## 5. Data Normalization (Otomatis)

Python **WAJIB** melakukan:

- `lowercase` keyword
- `trim` whitespace
- `remove` duplicate keyword
- `merge` keyword = query

> **Catatan:** Tidak ada stemming / NLP.

---

## 6. Keyword Classification Logic (CORE)

### 6.1 QUICK WIN

**Rule** (ALL must be true):

- Position ≥ 8 dan ≤ 20
- Impressions ≥ threshold (default: 500)
- URL tersedia

➡️ **Label:** `Quick Win`

### 6.2 OPTIMASI

**Rule** (ANY):

- Position 1–7
- Position > 20 dan URL ada

➡️ **Label:** `Optimasi`

### 6.3 KONTEN BARU

**Rule:**

- Tidak ada URL
- ATAU keyword hanya muncul di GSC tanpa page relevan

➡️ **Label:** `Konten Baru`

---

## 7. Priority Scoring (Otomatis)

### 7.1 Score Components

#### Position Score

| Posisi  | Score |
|---------|-------|
| 8–12    | 3     |
| 13–20   | 2     |
| 1–7     | 1     |

#### Impression Score

| Impression | Score |
|------------|-------|
| ≥ 1000     | 3     |
| 500–999    | 2     |
| < 500      | 1     |

### 7.2 Total Score

```
Total Score = Position Score + Impression Score
```

### 7.3 Priority Mapping

| Total Score | Priority |
|-------------|----------|
| ≥ 6         | HIGH     |
| 4–5         | MEDIUM   |
| ≤ 3         | LOW      |

---

## 8. Keyword Roadmap Output Model

Setiap keyword menghasilkan record:

| Field             | Keterangan                            |
|-------------------|---------------------------------------|
| Keyword           | Keyword yang dianalisis               |
| Category          | Quick Win / Optimasi / Konten Baru    |
| Current Position  | Posisi saat ini                       |
| Impressions       | Jumlah impression                     |
| URL               | URL terkait (jika ada)                |
| Priority          | HIGH / MEDIUM / LOW                   |
| Recommended Action| Aksi yang direkomendasikan            |

---

## 9. Recommended Action Logic (Rule-based)

| Category      | Action                          |
|---------------|---------------------------------|
| Quick Win     | On-page optimization            |
| Optimasi      | Content refresh & expansion     |
| Konten Baru   | Create new article              |

---

## 10. Output Specification

### 10.1 XLS Output

File Excel (.xls) terdiri dari 2 sheet:

#### Sheet 1 — Keyword Roadmap

- Judul: **Keyword Roadmap**
- Tanggal generate
- Data source (GSC file & Ranking file)
- Max Output setting
- Tabel detail keyword (limit sesuai Max Output):
   - Keyword
   - Category (dengan color coding)
   - Position
   - Impressions
   - Clicks
   - CTR
   - Priority (dengan color coding)
   - Recommended Action

#### Sheet 2 — Summary

- Total Keywords (in XLS) - jumlah yang masuk ke file
- Total Keywords (all) - jumlah semua keyword yang dianalisis
- Jumlah per kategori (Quick Win, Optimasi, Konten Baru)
- Jumlah per priority (HIGH, MEDIUM, LOW)
- Impression threshold yang digunakan

> **Note:** Urutan di file Excel: **Detail dulu, Summary di sheet kedua** untuk memudahkan review data sebelum membaca ringkasan.

---

## 11. Error Handling (Mandatory)

Tool harus **FAIL FAST** jika:

- File bukan CSV
- Kolom wajib tidak ditemukan
- File kosong

**Contoh error:**

```
ERROR: Column "Position" not found in GSC file
```

---

## 12. Teknologi (Python)

| Layer       | Library/Teknologi                         |
|-------------|-------------------------------------------|
| GUI         | tkinter / PySimpleGUI / custom minimal UI |
| Processing  | pandas, numpy                             |
| PDF         | reportlab (recommended) atau weasyprint   |

---

## 13. Prinsip Desain (Untuk AI Generator)

- Rule-based only
- Deterministic output
- No hidden logic
- No SEO assumption
- Fully auditable

---

## 14. Success Criteria

- [ ] User non-technical bisa generate roadmap
- [ ] Output bisa langsung dipakai untuk ClickUp
- [ ] Tidak perlu SEO expert untuk menjalankan tool

---

## 15. Integration dengan SEO Tools Lain

Tool ini terintegrasi dalam ekosistem SEO Tools utama melalui `app.py`:

```
seo-tools/
├── app.py                           # Main menu
├── tools/
│   ├── high-potential-queries/      # Tool 1: High-Potential Queries
│   ├── comparing-queries/           # Tool 2: Comparing Queries
│   └── keyword-roadmap-generator/   # Tool 3: Keyword Roadmap Generator (ini)
│       ├── main.py
│       ├── documentation.md
│       └── output/
```

### Alur Kerja Bersama Tools Lain

1. **High-Potential Queries Tool** → Identifikasi keyword dengan potensi tinggi (posisi 4-20)
2. **Comparing Queries Tool** → Bandingkan query antar periode untuk temukan query baru
3. **Keyword Roadmap Generator** → Kategorikan dan prioritaskan keyword untuk eksekusi

### Penggunaan Bersama

- Output dari tool lain bisa menjadi input Ranking Keyword untuk tool ini
- GSC Export bisa digunakan di multiple tools
- Format CSV konsisten antar tools

---

## 16. Future (Out of Scope)

- [ ] Intent analysis
- [ ] Business value weighting
- [ ] ClickUp API integration
- [ ] AI content generation
