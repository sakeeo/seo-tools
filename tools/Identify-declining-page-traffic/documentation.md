# 📉 Identify Declining Page Traffic Tool

## Overview

Tool ini digunakan untuk **mengidentifikasi halaman (pages) yang mengalami penurunan traffic signifikan** berdasarkan data Google Search Console (GSC) dengan mode **Compare date → Pages**.

Fokus utama:
- Mendeteksi halaman dengan **penurunan klik (clicks) > 20%** antara dua periode (MoM / periode yang dibandingkan di GSC)
- Memberikan **list halaman prioritas** untuk dianalisa dan dioptimasi lebih lanjut (content, internal link, CTR, dsb.)

---

## 🎯 Tujuan

Menemukan halaman yang:
- Mengalami **penurunan traffic (clicks) lebih dari 20%** antara Last X days vs Previous X days
- Memiliki **volume sebelumnya yang cukup** (misal ≥ 50 klik) sehingga penurunan dianggap signifikan
- Dapat diprioritaskan untuk **investigasi & perbaikan** (on-page, teknikal, atau faktor eksternal)

---

## 📥 Cara Mengambil Data dari GSC

### Langkah-langkah Export (Compare Date → Pages)

1. **Buka Google Search Console**
	- Masuk ke: https://search.google.com/search-console
	- Pilih property website yang ingin dianalisis

2. **Navigasi ke Performance Report**
	- Klik menu **"Performance" → "Search Results"** di sidebar kiri

3. **Atur Perbandingan Tanggal (Compare Dates)**
	- Klik dropdown **"Date range"** di atas grafik
	- Pilih tab **"Compare"**
	- Contoh pengaturan:
	  - **Compare:** `Last 28 days`
	  - **To:** `Previous period` atau `Previous 28 days`
	- Klik **"Apply"**

4. **Pindah ke Tab Pages**
	- Di bawah grafik, klik tab **"Pages"**

5. **Export Data Compare Pages**
	- Klik tombol **"Export"** (ikon download) di pojok kanan atas
	- Pilih format **"Download CSV"**
	- Simpan file, misalnya:
	  - `gsc_pages_compare_28days.csv`

---

## 📁 Struktur Folder

```
tools/Identify-declining-page-traffic/
├── documentation.md          # File dokumentasi ini
├── main.py                   # Script utama dengan GUI
└── output/                   # Folder untuk hasil output
	└── declining_pages_traffic_YYYYMMDD_HHMMSS.csv
```

**Catatan:** File CSV input dipilih melalui GUI, tidak wajib disimpan di folder tertentu.

---

## 📄 Format File Input CSV

Tool ini menggunakan **1 file CSV hasil export Compare Pages GSC** dengan field berikut (contoh untuk 28 hari):

| Kolom di CSV | Contoh Nama Kolom |
|--------------|-------------------|
| Page | `Top pages` |
| Clicks (periode terbaru) | `Last 28 days Clicks` |
| Clicks (periode sebelumnya) | `Previous 28 days Clicks` |
| Impressions (periode terbaru) | `Last 28 days Impressions` |
| Impressions (periode sebelumnya) | `Previous 28 days Impressions` |
| CTR (periode terbaru) | `Last 28 days CTR` |
| CTR (periode sebelumnya) | `Previous 28 days CTR` |
| Position (periode terbaru) | `Last 28 days Position` |
| Position (periode sebelumnya) | `Previous 28 days Position` |

> Catatan: Nama kolom bisa sedikit berbeda tergantung bahasa/setting GSC, namun pola umumnya sama: **Last X days ...** dan **Previous X days ...**.

### Contoh Struktur CSV (disederhanakan)

```csv
Top pages,Last 28 days Clicks,Previous 28 days Clicks,Last 28 days Impressions,Previous 28 days Impressions,Last 28 days CTR,Previous 28 days CTR,Last 28 days Position,Previous 28 days Position
"https://example.com/page-1",120,210,4800,5200,2.5%,4.0%,8.3,7.5
"https://example.com/page-2",60,80,3100,3400,1.9%,2.3%,11.2,10.8
```

---

## 🎯 Rule Analisis Penurunan (>20% MoM)

### 1. Definisi Penurunan Traffic

Tool ini mengukur penurunan berdasarkan **klik (clicks) per halaman**:

$$\text{Clicks Change %} = \frac{\text{Clicks Last} - \text{Clicks Previous}}{\text{Clicks Previous}} \times 100$$

Halaman dianggap mengalami **penurunan signifikan** jika:

- Clicks Previous > 0
- **Clicks Change % ≤ -20%**  (penurunan lebih dari 20%)

Contoh:
- Previous 28 days Clicks = 200
- Last 28 days Clicks = 140
- Change % = (140 - 200) / 200 × 100 = -30% → **TERMASUK** declining page

### 2. Filter Tambahan (Default)

Untuk menghindari noise dari traffic yang sangat kecil, tool menerapkan filter default:

- **Min Previous Clicks**: 50 (bisa diubah di GUI)
  - Hanya halaman dengan klik periode sebelumnya ≥ 50 yang dianalisis sebagai penurunan signifikan

### 3. Klasifikasi Tingkat Penurunan (untuk prioritas)

Tool mengklasifikasikan tingkat penurunan (di output) seperti berikut:

| Clicks Change % | Severity |
|-----------------|----------|
| ≤ -50% | **SEVERE DROP** |
| -35% s/d -49.9% | **HIGH DROP** |
| -20% s/d -34.9% | **MODERATE DROP** |

Klasifikasi ini berguna untuk memprioritaskan halaman mana yang perlu dicek terlebih dahulu.

---

## 🧮 Data yang Dihitung oleh Tool

Untuk setiap halaman yang lolos filter, tool akan menghitung:

- **Clicks Previous** dan **Clicks Last**
- **Clicks Change %**
- **Impressions Previous** dan **Impressions Last**
- **Impressions Change %**
- **CTR Previous** dan **CTR Last** (+ **Δ CTR**)
- **Position Previous** dan **Position Last** (+ **Δ Position** → apakah ranking turun/naik)
- **Severity**: MODERATE / HIGH / SEVERE DROP

---

## 🚀 Cara Penggunaan

### 1. Jalankan Aplikasi

```bash
cd tools/Identify-declining-page-traffic
python main.py
```

atau melalui main menu (jika sudah diintegrasikan):

```bash
python app.py
# Pilih menu: Identify Declining Page Traffic Tool (jika tersedia)
```

### 2. Pilih File & Atur Threshold Melalui GUI

GUI akan muncul dengan elemen berikut:

- **File**: Tombol **Browse** untuk memilih file CSV hasil export Compare Pages
- **Min Previous Clicks**: Default 50
- **Min Drop %**: Default 20 (artinya hanya halaman dengan penurunan ≥ 20% yang diambil)
- **Top N Pages**: Default 50 (jumlah maksimal halaman yang ditampilkan di output)

Langkah:
1. Klik **Browse** dan pilih file CSV Compare Pages dari GSC
2. Atur **Min Previous Clicks** dan **Min Drop %** jika perlu
3. Atur **Top N Pages** (misal 50)
4. Klik **Analyze**

Jika dibatalkan, program akan keluar tanpa melakukan analisis.

---

## 📊 Output yang Dihasilkan

### 1. Output di Terminal (Summary)

Contoh tampilan summary di terminal:

```
==================================================
		  IDENTIFY DECLINING PAGE TRAFFIC
==================================================

📊 Declining pages found: 18
	• Severe Drop (≥ 50%): 5
	• High Drop (35-49%): 6
	• Moderate Drop (20-34%): 7

📄 CSV Output: tools/Identify-declining-page-traffic/output/declining_pages_traffic_20260213_153000.csv
==================================================
```

### 2. File CSV Report

File CSV report berisi **semua halaman yang memenuhi kriteria penurunan** (setelah di-sort) dengan struktur:

- Disimpan di folder: `tools/Identify-declining-page-traffic/output/`
- Nama file: `declining_pages_traffic_YYYYMMDD_HHMMSS.csv`

#### Struktur CSV

```text
# Sheet: Summary
Metric,Value
Total Declining Pages,18
Severe Drop Pages,5
High Drop Pages,6
Moderate Drop Pages,7

# Sheet: Data
Rank,Page,Clicks Previous,Clicks Last,Clicks Change %,Impr Previous,Impr Last,Impr Change %,CTR Previous,CTR Last,CTR Δ,Pos Previous,Pos Last,Pos Δ,Severity
1,https://example.com/page-a,200,80,-60.0,5000,4200,-16.0,4.0,1.6,-2.4,5.2,8.9,-3.7,SEVERE DROP
2,https://example.com/page-b,150,75,-50.0,4000,3500,-12.5,3.2,1.9,-1.3,7.1,10.2,-3.1,HIGH DROP
...
```

### Kolom Penting di Sheet Data

| Kolom | Deskripsi |
|-------|-----------|
| **Rank** | Peringkat berdasarkan persentase penurunan clicks (terbesar ke terkecil) |
| **Page** | URL halaman |
| **Clicks Previous / Last** | Jumlah klik periode sebelumnya dan terbaru |
| **Clicks Change %** | Persentase penurunan/kenaikan klik |
| **Impr Previous / Last** | Impressions periode sebelumnya dan terbaru |
| **Impr Change %** | Persentase perubahan impressions |
| **CTR Previous / Last / Δ** | CTR lama, CTR baru, dan selisihnya |
| **Pos Previous / Last / Δ** | Position lama, position baru, dan perubahannya (positif = posisi memburuk) |
| **Severity** | MODERATE / HIGH / SEVERE DROP |

---

## 🔍 Contoh Kasus Penggunaan

### Skenario

Traffic organik website turun, dan Anda ingin tahu **halaman mana saja yang traffic-nya drop signifikan (>20%)** agar bisa difokuskan untuk investigasi.

### Hasil yang Diharapkan

| Page | Clicks Previous | Clicks Last | Change % | Severity |
|------|-----------------|------------|----------|----------|
| `/blog/jasa-seo-jakarta` | 300 | 120 | -60% | SEVERE DROP |
| `/produk/paket-seo` | 200 | 110 | -45% | HIGH DROP |
| `/blog/tutorial-wordpress` | 150 | 105 | -30% | MODERATE DROP |

Dari sini, Anda bisa:
- Cek perubahan di SERP (feature baru, competitor baru, dsb.)
- Review perubahan konten / layout / internal link di periode tersebut
- Audit technical issues (indexing, canonical, noindex, redirect, dsb.)

---

## 🛠️ Troubleshooting

### Masalah Umum

1. **Error: File CSV tidak ditemukan**
	- Pastikan path file benar dan file bisa dibuka secara normal

2. **Error: Format CSV tidak sesuai / kolom tidak ditemukan**
	- Pastikan file adalah hasil export **Compare Pages** dari GSC
	- Jangan menghapus atau mengedit header kolom

3. **Tidak ada halaman yang muncul di output**
	- Turunkan **Min Previous Clicks** (misal dari 50 ke 20)
	- Turunkan **Min Drop %** (misal dari 20 ke 10) jika ingin melihat penurunan yang lebih ringan

---

## ✅ Success Criteria

- [x] Menggunakan **1 file CSV Compare Pages** dari GSC
- [x] Mendeteksi halaman dengan **penurunan clicks > 20%** antara dua periode
- [x] Output utama berupa **list halaman** (CSV + summary di terminal)
- [x] Threshold bisa diatur (Min Previous Clicks, Min Drop %)
- [x] Mudah digunakan via GUI (browse file + parameter sederhana)

---

**Last Updated:** 2026-02-13  
**Version:** 1.0

