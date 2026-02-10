# Significant Change Detector Tool

## 1. Overview

Tool untuk Page-level analysis GSC yang membandingkan data antara dua periode untuk mendeteksi perubahan signifikan pada halaman. Level keputusan SEO, bukan sekadar reporting.

## 2. Input

### File yang Dibutuhkan
- **1 File CSV**: Data Pages GSC yang sudah membandingkan 2 periode (Compare mode)

### Format CSV GSC yang Didukung
Export dari GSC Pages report dengan format Compare (Last X days vs Previous X days):

| Kolom | Deskripsi |
|-------|-----------|
| Top pages | URL halaman |
| Last X days Clicks | Clicks periode terbaru |
| Previous X days Clicks | Clicks periode sebelumnya |
| Last X days Impressions | Impressions periode terbaru |
| Previous X days Impressions | Impressions periode sebelumnya |
| Last X days CTR | CTR periode terbaru |
| Previous X days CTR | CTR periode sebelumnya |
| Last X days Position | Position periode terbaru |
| Previous X days Position | Position periode sebelumnya |

**Note**: Jumlah hari (X) bisa bervariasi (28, 30, 7, dll). Tool akan auto-detect kolom.

## 3. Output


### Output #1 — Significant Page Change Detector (CORE)
Mendeteksi perubahan signifikan per halaman:

| Metric | Significant Change |
|--------|-------------------|
| Clicks | ±30% |
| Impressions | ±30% |
| Position | ±3 |
| CTR | ±1.5% absolute |

**Status Penjelasan:**
| Status | Kondisi | Arti |
|--------|---------|------|
| **GAIN** | Clicks naik ≥30% ATAU Position naik ≥3 | Peningkatan performa signifikan |
| **DROP** | Clicks turun ≥30% ATAU Position turun ≥3 | Penurunan performa signifikan |
| **STABLE** | Perubahan di bawah threshold | Tidak ada perubahan signifikan |

> **Note Position:** Position 1 = terbaik, Position 10 = lebih buruk. Position "naik" berarti angkanya turun (contoh: dari posisi 10 → 5 = naik/improvement).

**Output Tabel (CSV):**
File: significant_change_[timestamp].csv

| Page | Status | Clicks Old | Clicks New | Clicks Δ% | Impr Δ% | Pos Δ | CTR Δ | Classification |
|------|--------|------------|------------|-----------|---------|-------|-------|----------------|
| /treatment-x | DROP | 100 | 58 | -42% | -18% | -5 | +0.2% | Drop Page |
| /service-y | GAIN | 80 | 129 | +61% | +33% | +4 | -0.8% | Gain Page |

### Output #2 — Page Issue Classification (Action-Oriented)
Mengelompokkan halaman ke bucket aksi:

| Page Status | Rule | Makna SEO | Action |
|-------------|------|-----------|--------|
| **Gain Page** | Clicks ↑ atau Position ↑ signifikan | Optimasi berhasil | Scale |
| **Drop Page** | Clicks ↓ atau Position ↓ signifikan | Risiko traffic | Audit |
| **CTR Issue** | Position stabil, CTR ↓ | Snippet kalah | Rewrite title/meta |
| **Demand Shift** | Impr ↑ tapi clicks ↓ | Opportunity | Expand content |

### Output #3 — SEO Risk & Opportunity List
- **Risk Pages**: pages_to_fix.csv - Halaman dengan clicks turun ≥30% atau position turun ≥3
- **Opportunity Pages**: pages_to_scale.csv - Halaman dengan impressions naik ≥30% dan position belum top 3



### Output #4 — Executive Summary (CSV-Ready)
Ringkasan otomatis yang siap untuk laporan bulanan:
- File: significant_change_summary_[timestamp].csv
- Total pages dianalisa
- Pages with significant drop
- Pages with significant gain
- Pages with CTR issues
- Risk Pages (To Fix)
- Opportunity Pages (To Scale)
- Top 5 losing pages (file: top5_losing_[timestamp].csv)
- Top 5 winning pages (file: top5_winning_[timestamp].csv)

## 4. Cara Penggunaan

### CLI Mode
```bash
cd tools/significant-change-detector
python main.py
```

### GUI Mode
Tool akan membuka window GUI untuk memilih file:
1. Pilih file CSV dari GSC Pages export (format Compare)
2. Set threshold (default: 30%)
3. Set top N (default: 50)
4. Klik "Analyze"

### Cara Export dari GSC
1. Buka Google Search Console
2. Pilih property website
3. Menu "Pages" (atau "Search results" > Pages tab)
4. Klik icon "Compare" (di sebelah date range)
5. Pilih "Compare last X days to previous X days"
6. Klik "Export" > "Download CSV"

## 5. Struktur Output Folder


```
output/
├── significant_change_[timestamp].csv           # All changes (utama)
├── significant_change_summary_[timestamp].csv   # Summary
├── top5_losing_[timestamp].csv                  # Top 5 losing pages
├── top5_winning_[timestamp].csv                 # Top 5 winning pages
├── pages_to_fix_[timestamp].csv                 # Risk pages
└── pages_to_scale_[timestamp].csv               # Opportunity pages
```

## 6. Threshold Default

| Metric | Threshold | Keterangan |
|--------|-----------|------------|
| Clicks Change | ±30% | Significant drop/gain |
| Impressions Change | ±30% | Significant demand shift |
| Position Change | ±3 | Ranking movement |
| CTR Change | ±1.5% | Absolute percentage point |

## 7. Integrasi dengan Workflow SEO

### Monthly SEO Review
1. Export Pages.csv dari GSC (Compare mode: Last 28 days vs Previous 28 days)
2. Jalankan tool ini
3. Review hasil CSV
4. Prioritaskan pages_to_fix
5. Scale pages_to_scale

### Task Creation
- Pages DROP → Buat task audit di ClickUp
- Pages CTR Issue → Buat task rewrite meta
- Pages Opportunity → Buat task content expansion
