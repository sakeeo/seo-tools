#!/usr/bin/env python3
"""
Identify Declining Page Traffic Tool
Menganalisis data GSC Compare Pages (Last X days vs Previous X days)
untuk mengidentifikasi halaman dengan penurunan traffic signifikan (>20% clicks).
"""

import csv
import os
import re
import sys
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import List, Optional, Dict, Tuple


@dataclass
class DecliningPageResult:
	"""Data class untuk hasil analisis penurunan traffic per halaman"""
	page: str
	clicks_previous: int = 0
	clicks_last: int = 0
	clicks_change_pct: float = 0.0
	impressions_previous: int = 0
	impressions_last: int = 0
	impressions_change_pct: float = 0.0
	ctr_previous: float = 0.0
	ctr_last: float = 0.0
	ctr_change: float = 0.0
	position_previous: float = 0.0
	position_last: float = 0.0
	position_change: float = 0.0  # Positif = posisi memburuk (angka naik)
	severity: str = "MODERATE DROP"  # MODERATE / HIGH / SEVERE


class DecliningPageTrafficDetector:
	"""Class untuk mendeteksi halaman dengan penurunan traffic signifikan"""

	def __init__(self, min_previous_clicks: int = 50, min_drop_pct: float = 20.0):
		self.min_previous_clicks = min_previous_clicks
		self.min_drop_pct = min_drop_pct
		self.results: List[DecliningPageResult] = []

	def parse_ctr(self, ctr_value) -> float:
		"""Parse CTR value dari format GSC (e.g., '2.5%' -> 2.5)"""
		if isinstance(ctr_value, (int, float)):
			return float(ctr_value)
		if isinstance(ctr_value, str):
			ctr_clean = ctr_value.replace('%', '').replace(',', '.').strip()
			try:
				return float(ctr_clean)
			except ValueError:
				return 0.0
		return 0.0

	def parse_impressions(self, imp_value) -> int:
		"""Parse impressions value"""
		if isinstance(imp_value, int):
			return imp_value
		if isinstance(imp_value, str):
			imp_clean = imp_value.replace(',', '').replace('.', '').strip()
			try:
				return int(imp_clean)
			except ValueError:
				return 0
		return 0

	def parse_clicks(self, clicks_value) -> int:
		"""Parse clicks value"""
		if isinstance(clicks_value, int):
			return clicks_value
		if isinstance(clicks_value, str):
			clicks_clean = clicks_value.replace(',', '').strip()
			try:
				return int(float(clicks_clean))
			except ValueError:
				return 0
		return 0

	def parse_position(self, pos_value) -> float:
		"""Parse position value"""
		if isinstance(pos_value, (int, float)):
			return float(pos_value)
		if isinstance(pos_value, str):
			pos_clean = pos_value.replace(',', '.').strip()
			try:
				return float(pos_clean)
			except ValueError:
				return 0.0
		return 0.0

	def calculate_percentage_change(self, previous: float, last: float) -> float:
		"""Hitung persentase perubahan dibanding periode sebelumnya"""
		if previous == 0:
			return 0.0 if last == 0 else 100.0
		return ((last - previous) / previous) * 100.0

	def find_column_by_pattern(self, headers: List[str], pattern: str) -> Optional[str]:
		"""Cari kolom dengan regex pattern (case insensitive)"""
		for header in headers:
			if re.search(pattern, header, re.IGNORECASE):
				return header
		return None

	def identify_columns(self, headers: List[str]) -> Dict[str, str]:
		"""Identifikasi kolom untuk format Compare Pages (Last / Previous X days)"""
		column_map: Dict[str, str] = {}

		# Page column
		page_patterns = [
			r'^Top pages?$',
			r'^Page$',
			r'^URL$',
			r'^Landing Page$',
		]
		for pattern in page_patterns:
			col = self.find_column_by_pattern(headers, pattern)
			if col:
				column_map['page'] = col
				break

		# Last period (new) columns
		column_map['clicks_last'] = self.find_column_by_pattern(headers, r'Last \d+ days Clicks') or ''
		column_map['impressions_last'] = self.find_column_by_pattern(headers, r'Last \d+ days Impressions') or ''
		column_map['ctr_last'] = self.find_column_by_pattern(headers, r'Last \d+ days CTR') or ''
		column_map['position_last'] = self.find_column_by_pattern(headers, r'Last \d+ days Position') or ''

		# Previous period (old) columns
		column_map['clicks_previous'] = self.find_column_by_pattern(headers, r'Previous \d+ days Clicks') or ''
		column_map['impressions_previous'] = self.find_column_by_pattern(headers, r'Previous \d+ days Impressions') or ''
		column_map['ctr_previous'] = self.find_column_by_pattern(headers, r'Previous \d+ days CTR') or ''
		column_map['position_previous'] = self.find_column_by_pattern(headers, r'Previous \d+ days Position') or ''

		return column_map

	def validate_csv(self, filepath: Path) -> Tuple[bool, Dict[str, str]]:
		"""Validasi file CSV dan identifikasi kolom penting"""
		if not filepath.exists():
			print(f"[ERROR] File tidak ditemukan: {filepath}")
			return False, {}

		try:
			with open(filepath, 'r', encoding='utf-8-sig') as f:
				reader = csv.DictReader(f)
				headers = reader.fieldnames

				if not headers:
					print("[ERROR] File CSV kosong atau tidak memiliki header")
					return False, {}

				print(f"[INFO] Detected columns: {', '.join(headers[:8])}...")

				column_map = self.identify_columns(headers)

				missing = []
				if 'page' not in column_map or not column_map['page']:
					missing.append('Page / Top pages')
				if not column_map.get('clicks_last'):
					missing.append('Last X days Clicks')
				if not column_map.get('clicks_previous'):
					missing.append('Previous X days Clicks')

				if missing:
					print(f"[ERROR] Missing required columns: {', '.join(missing)}")
					print(f"[INFO] Available columns: {', '.join(headers)}")
					return False, {}

				return True, column_map

		except Exception as e:
			print(f"[ERROR] Gagal membaca file CSV: {e}")
			return False, {}

	def classify_severity(self, change_pct: float) -> str:
		"""Klasifikasikan tingkat penurunan berdasarkan persentase perubahan clicks"""
		if change_pct <= -50.0:
			return "SEVERE DROP"
		if change_pct <= -35.0:
			return "HIGH DROP"
		if change_pct <= -20.0:
			return "MODERATE DROP"
		return "NO DROP"

	def load_csv(self, filepath: Path) -> bool:
		"""Load dan proses data dari CSV Compare Pages"""
		is_valid, column_map = self.validate_csv(filepath)
		if not is_valid:
			return False

		self.results = []

		try:
			with open(filepath, 'r', encoding='utf-8-sig') as f:
				reader = csv.DictReader(f)

				for row in reader:
					try:
						page_url = row.get(column_map['page'], '').strip()
						if not page_url:
							continue

						clicks_prev = self.parse_clicks(row.get(column_map['clicks_previous'], '0'))
						clicks_last = self.parse_clicks(row.get(column_map['clicks_last'], '0'))

						# Skip jika clicks previous terlalu kecil
						if clicks_prev < self.min_previous_clicks:
							continue

						clicks_change_pct = self.calculate_percentage_change(clicks_prev, clicks_last)

						# Hanya ambil jika penurunan >= min_drop_pct
						if clicks_change_pct > -self.min_drop_pct:
							continue

						# Impressions
						imp_prev = self.parse_impressions(row.get(column_map.get('impressions_previous', ''), '0')) if column_map.get('impressions_previous') else 0
						imp_last = self.parse_impressions(row.get(column_map.get('impressions_last', ''), '0')) if column_map.get('impressions_last') else 0
						impr_change_pct = self.calculate_percentage_change(imp_prev, imp_last) if imp_prev or imp_last else 0.0

						# CTR
						ctr_prev = self.parse_ctr(row.get(column_map.get('ctr_previous', ''), '0')) if column_map.get('ctr_previous') else 0.0
						ctr_last = self.parse_ctr(row.get(column_map.get('ctr_last', ''), '0')) if column_map.get('ctr_last') else 0.0
						ctr_change = ctr_last - ctr_prev

						# Position (posisi memburuk jika angka naik)
						pos_prev = self.parse_position(row.get(column_map.get('position_previous', ''), '0')) if column_map.get('position_previous') else 0.0
						pos_last = self.parse_position(row.get(column_map.get('position_last', ''), '0')) if column_map.get('position_last') else 0.0
						pos_change = pos_last - pos_prev

						severity = self.classify_severity(clicks_change_pct)
						if severity == "NO DROP":
							continue

						result = DecliningPageResult(
							page=page_url,
							clicks_previous=clicks_prev,
							clicks_last=clicks_last,
							clicks_change_pct=clicks_change_pct,
							impressions_previous=imp_prev,
							impressions_last=imp_last,
							impressions_change_pct=impr_change_pct,
							ctr_previous=ctr_prev,
							ctr_last=ctr_last,
							ctr_change=ctr_change,
							position_previous=pos_prev,
							position_last=pos_last,
							position_change=pos_change,
							severity=severity,
						)

						self.results.append(result)

					except Exception:
						# Skip rows dengan error parsing
						continue

			print(f"[INFO] Analyzed {len(self.results)} declining pages (after filters)")
			return True

		except Exception as e:
			print(f"[ERROR] Gagal memproses file CSV: {e}")
			return False

	def sort_results(self):
		"""Sort hasil berdasarkan persentase penurunan clicks dan clicks previous"""
		# Urutkan dari penurunan terbesar (paling negatif) ke terkecil
		self.results.sort(key=lambda r: (r.clicks_change_pct, -r.clicks_previous))

	def get_summary_stats(self) -> Dict[str, int]:
		"""Hitung statistik summary berdasarkan severity"""
		severe = sum(1 for r in self.results if r.severity == "SEVERE DROP")
		high = sum(1 for r in self.results if r.severity == "HIGH DROP")
		moderate = sum(1 for r in self.results if r.severity == "MODERATE DROP")
		return {
			'total': len(self.results),
			'severe': severe,
			'high': high,
			'moderate': moderate,
		}

	def generate_csv_report(self, output_dir: Path, input_file: str, timestamp: str, top_n: int = 50) -> Optional[Path]:
		"""Generate CSV report dengan summary dan data halaman menurun"""
		if not self.results:
			return None

		try:
			input_filename = os.path.basename(input_file)
			csv_path = output_dir / f"declining_pages_traffic_{timestamp}.csv"

			with open(csv_path, 'w', newline='', encoding='utf-8') as f:
				writer = csv.writer(f)

				# Sheet 1: Summary
				writer.writerow(["# Sheet: Summary"])
				writer.writerow(['Metric', 'Value'])
				stats = self.get_summary_stats()
				summary_rows = [
					['Input File', input_filename],
					['Total Declining Pages', stats['total']],
					['Severe Drop Pages (>= 50%)', stats['severe']],
					['High Drop Pages (35-49%)', stats['high']],
					['Moderate Drop Pages (20-34%)', stats['moderate']],
					['Min Previous Clicks (Filter)', self.min_previous_clicks],
					['Min Drop % (Filter)', f"{self.min_drop_pct:.1f}%"],
				]
				for metric, value in summary_rows:
					writer.writerow([metric, value])
				writer.writerow([])

				# Sheet 2: Data
				writer.writerow(["# Sheet: Data"])
				writer.writerow([
					'Rank',
					'Page',
					'Clicks Previous',
					'Clicks Last',
					'Clicks Change %',
					'Impr Previous',
					'Impr Last',
					'Impr Change %',
					'CTR Previous',
					'CTR Last',
					'CTR Δ',
					'Pos Previous',
					'Pos Last',
					'Pos Δ',
					'Severity',
				])

				for i, r in enumerate(self.results[:top_n], start=1):
					writer.writerow([
						i,
						r.page,
						r.clicks_previous,
						r.clicks_last,
						f"{r.clicks_change_pct:.1f}",
						r.impressions_previous,
						r.impressions_last,
						f"{r.impressions_change_pct:.1f}",
						f"{r.ctr_previous:.2f}",
						f"{r.ctr_last:.2f}",
						f"{r.ctr_change:.2f}",
						f"{r.position_previous:.1f}",
						f"{r.position_last:.1f}",
						f"{r.position_change:.1f}",
						r.severity,
					])

			return csv_path

		except Exception as e:
			print(f"[ERROR] Gagal generate CSV report: {e}")
			return None


def gui_input() -> tuple[Optional[Path], int, float, int]:
	"""GUI untuk memilih file CSV dan mengatur threshold"""
	root = tk.Tk()
	root.title("Identify Declining Page Traffic - Input")
	root.geometry("600x380")
	root.resizable(False, False)

	# Center window
	root.update_idletasks()
	width = root.winfo_width()
	height = root.winfo_height()
	x = (root.winfo_screenwidth() // 2) - (width // 2)
	y = (root.winfo_screenheight() // 2) - (height // 2)
	root.geometry(f'{width}x{height}+{x}+{y}')

	file_path = tk.StringVar()
	min_prev_clicks = tk.IntVar(value=50)
	min_drop_pct = tk.DoubleVar(value=20.0)
	top_n = tk.IntVar(value=50)

	def browse_file():
		filename = filedialog.askopenfilename(
			title="Select GSC Compare Pages CSV",
			filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
		)
		if filename:
			file_path.set(filename)

	def on_submit():
		if not file_path.get():
			messagebox.showerror("Error", "Please select a CSV file!")
			return
		if min_prev_clicks.get() < 0:
			messagebox.showerror("Error", "Min Previous Clicks must be >= 0")
			return
		if min_drop_pct.get() <= 0:
			messagebox.showerror("Error", "Min Drop % must be > 0")
			return
		root.destroy()

	def on_cancel():
		file_path.set("")
		root.destroy()

	# Style
	bg_color = "#f0f0f0"
	root.configure(bg=bg_color)

	# Title
	tk.Label(
		root,
		text="📉 Identify Declining Page Traffic",
		font=("Arial", 18, "bold"),
		bg=bg_color,
		fg="#333",
	).pack(pady=15)

	# File input
	frame1 = tk.Frame(root, bg=bg_color)
	frame1.pack(pady=10, padx=30, fill=tk.X)
	tk.Label(frame1, text="File:", bg=bg_color, width=16, anchor="w").pack(side=tk.LEFT)
	tk.Entry(frame1, textvariable=file_path, width=40).pack(side=tk.LEFT, padx=5)
	tk.Button(frame1, text="Browse", command=browse_file).pack(side=tk.LEFT)

	# Settings
	settings_frame = tk.Frame(root, bg=bg_color)
	settings_frame.pack(pady=10, padx=30, fill=tk.X)

	# Min Previous Clicks
	tk.Label(
		settings_frame,
		text="Min Previous Clicks:",
		bg=bg_color,
		width=20,
		anchor="w",
	).grid(row=0, column=0, pady=5, sticky="w")
	tk.Spinbox(
		settings_frame,
		from_=0,
		to=100000,
		increment=10,
		textvariable=min_prev_clicks,
		width=10,
	).grid(row=0, column=1, pady=5, padx=5, sticky="w")

	# Min Drop %
	tk.Label(
		settings_frame,
		text="Min Drop % (Clicks):",
		bg=bg_color,
		width=20,
		anchor="w",
	).grid(row=1, column=0, pady=5, sticky="w")
	tk.Spinbox(
		settings_frame,
		from_=5.0,
		to=100.0,
		increment=1.0,
		textvariable=min_drop_pct,
		width=10,
	).grid(row=1, column=1, pady=5, padx=5, sticky="w")

	# Top N
	tk.Label(
		settings_frame,
		text="Top N Pages:",
		bg=bg_color,
		width=20,
		anchor="w",
	).grid(row=2, column=0, pady=5, sticky="w")
	tk.Spinbox(
		settings_frame,
		from_=5,
		to=500,
		increment=5,
		textvariable=top_n,
		width=10,
	).grid(row=2, column=1, pady=5, padx=5, sticky="w")

	# Buttons
	button_frame = tk.Frame(root, bg=bg_color)
	button_frame.pack(pady=25)
	tk.Button(
		button_frame,
		text="✅ Analyze",
		command=on_submit,
		bg="#27ae60",
		fg="white",
		font=("Arial", 12, "bold"),
		width=14,
	).pack(side=tk.LEFT, padx=10)
	tk.Button(
		button_frame,
		text="❌ Cancel",
		command=on_cancel,
		bg="#95a5a6",
		fg="white",
		font=("Arial", 12, "bold"),
		width=14,
	).pack(side=tk.LEFT, padx=10)

	root.mainloop()

	selected_file = Path(file_path.get()) if file_path.get() else None
	return selected_file, min_prev_clicks.get(), float(min_drop_pct.get()), top_n.get()


def main():
	"""Main function"""
	print("\n" + "=" * 58)
	print("       IDENTIFY DECLINING PAGE TRAFFIC (COMPARE PAGES)")
	print("=" * 58)

	# GUI Input
	print("\n[INFO] Opening GUI for file selection and thresholds...")
	input_file, min_prev_clicks, min_drop_pct, top_n = gui_input()

	if not input_file:
		print("\n[INFO] No file selected. Exiting.")
		sys.exit(0)

	detector = DecliningPageTrafficDetector(
		min_previous_clicks=min_prev_clicks,
		min_drop_pct=min_drop_pct,
	)

	print(f"\n[INFO] Loading and analyzing file: {input_file}")
	if not detector.load_csv(input_file):
		print("\n[ERROR] Failed to load CSV file. Exiting.")
		sys.exit(1)

	if not detector.results:
		print("\n[INFO] No declining pages found with current filters.")
		sys.exit(0)

	detector.sort_results()

	# Output directory
	output_dir = input_file.parent / "output"
	output_dir.mkdir(parents=True, exist_ok=True)

	timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
	csv_path = detector.generate_csv_report(output_dir, str(input_file), timestamp, top_n=top_n)

	stats = detector.get_summary_stats()

	print("\n" + "=" * 58)
	print("        IDENTIFY DECLINING PAGE TRAFFIC SUMMARY")
	print("=" * 58 + "\n")
	print(f"📊 Declining pages found: {stats['total']}")
	print(f"   • Severe Drop (>= 50%): {stats['severe']}")
	print(f"   • High Drop (35-49%): {stats['high']}")
	print(f"   • Moderate Drop (20-34%): {stats['moderate']}")

	if csv_path:
		try:
			rel_path = csv_path.relative_to(Path.cwd())
		except ValueError:
			rel_path = csv_path
		print(f"\n📄 CSV Output: {rel_path}")
	else:
		print("\n[WARN] CSV report was not generated.")

	print("=" * 58)


if __name__ == "__main__":
	main()

