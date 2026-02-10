#!/usr/bin/env python3
"""
Pages with High Impression Low CTR Tool
Menganalisis data GSC Pages untuk mengidentifikasi halaman dengan impression tinggi tapi CTR rendah
"""

import csv
import os
import sys
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

# Import for XLS output
try:
    import xlwt
    XLS_SUPPORT = True
except ImportError:
    XLS_SUPPORT = False


@dataclass
class PageData:
    """Data class untuk menyimpan informasi halaman"""
    page: str
    clicks: int
    impressions: int
    ctr: float
    position: float
    impression_score: int = 0
    ctr_score: int = 0
    position_score: int = 0
    total_score: int = 0
    priority: str = "LOW"


class HighImpressionLowCTRScorer:
    """Class untuk melakukan scoring halaman berdasarkan high impression & low CTR"""
    
    # Column mappings untuk berbagai format GSC
    COLUMN_MAPPINGS = {
        'page': ['Page', 'Top pages', 'page', 'URL', 'Landing Page'],
        'clicks': ['Clicks', 'clicks'],
        'impressions': ['Impressions', 'impressions', 'Impr.'],
        'ctr': ['CTR', 'ctr', 'Click-through rate'],
        'position': ['Position', 'position', 'Avg. position']
    }
    
    def __init__(self, min_impressions: int = 500, max_ctr: float = 3.0):
        self.min_impressions = min_impressions
        self.max_ctr = max_ctr
        self.pages: List[PageData] = []
    
    def parse_ctr(self, ctr_value: str) -> float:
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
            clicks_clean = clicks_value.replace(',', '').replace('.', '').strip()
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
    
    def calculate_impression_score(self, impressions: int) -> int:
        """Hitung impression score berdasarkan rules"""
        if impressions >= 10000:
            return 5
        elif impressions >= 5000:
            return 4
        elif impressions >= 2000:
            return 3
        elif impressions >= 1000:
            return 2
        elif impressions >= 500:
            return 1
        return 0
    
    def calculate_ctr_score(self, ctr: float) -> int:
        """Hitung CTR score - semakin rendah CTR, semakin tinggi score (opportunity)"""
        if ctr < 1.0:
            return 5
        elif ctr < 1.5:
            return 4
        elif ctr < 2.0:
            return 3
        elif ctr < 2.5:
            return 2
        elif ctr < 3.0:
            return 1
        return 0
    
    def calculate_position_score(self, position: float) -> int:
        """Hitung position score berdasarkan rules"""
        if 1 <= position <= 3:
            return 3
        elif 4 <= position <= 10:
            return 2
        elif 11 <= position <= 20:
            return 1
        return 0
    
    def get_priority(self, total_score: int) -> str:
        """Tentukan priority berdasarkan total score"""
        if total_score >= 12:
            return "HIGH"
        elif total_score >= 8:
            return "MEDIUM"
        return "LOW"
    
    def find_column(self, headers: List[str], column_type: str) -> Optional[str]:
        """Find actual column name from headers based on column type"""
        headers_lower = {h.lower(): h for h in headers}
        for variant in self.COLUMN_MAPPINGS.get(column_type, []):
            if variant.lower() in headers_lower:
                return headers_lower[variant.lower()]
        return None
    
    def validate_csv(self, filepath: Path) -> bool:
        """Validasi file CSV memiliki kolom yang diperlukan"""
        if not filepath.exists():
            print(f"[ERROR] File tidak ditemukan: {filepath}")
            return False
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames
                
                if not headers:
                    print("[ERROR] File CSV kosong atau tidak memiliki header")
                    return False
                
                required_types = ['page', 'impressions', 'ctr']
                missing = []
                for col_type in required_types:
                    if not self.find_column(headers, col_type):
                        missing.append(col_type)
                
                if missing:
                    print(f"[ERROR] Missing required columns: {', '.join(missing)}")
                    print(f"[INFO] Available columns: {', '.join(headers)}")
                    return False
                
                return True
                
        except Exception as e:
            print(f"[ERROR] Gagal membaca file CSV: {e}")
            return False
    
    def load_csv(self, filepath: Path) -> bool:
        """Load dan proses data dari CSV file"""
        if not self.validate_csv(filepath):
            return False
        
        self.pages = []
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                headers = reader.fieldnames
                header_map = {
                    'page': self.find_column(headers, 'page'),
                    'clicks': self.find_column(headers, 'clicks'),
                    'impressions': self.find_column(headers, 'impressions'),
                    'ctr': self.find_column(headers, 'ctr'),
                    'position': self.find_column(headers, 'position')
                }
                
                for row in reader:
                    try:
                        impressions = self.parse_impressions(row.get(header_map['impressions'], ''))
                        ctr = self.parse_ctr(row.get(header_map['ctr'], ''))
                        
                        # Filter: Impressions >= min_impressions dan CTR < max_ctr
                        if impressions < self.min_impressions:
                            continue
                        if ctr >= self.max_ctr:
                            continue
                        
                        page = row.get(header_map['page'], '').strip()
                        clicks = self.parse_clicks(row.get(header_map.get('clicks', ''), '0'))
                        position = self.parse_position(row.get(header_map.get('position', ''), '0'))
                        
                        page_data = PageData(
                            page=page,
                            clicks=clicks,
                            impressions=impressions,
                            ctr=ctr,
                            position=position
                        )
                        
                        # Calculate scores
                        page_data.impression_score = self.calculate_impression_score(impressions)
                        page_data.ctr_score = self.calculate_ctr_score(ctr)
                        page_data.position_score = self.calculate_position_score(position)
                        page_data.total_score = (page_data.impression_score + 
                                                page_data.ctr_score + 
                                                page_data.position_score)
                        page_data.priority = self.get_priority(page_data.total_score)
                        
                        self.pages.append(page_data)
                        
                    except Exception as e:
                        continue
            
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal memproses file CSV: {e}")
            return False
    
    def sort_pages(self):
        """Sort pages by total score (descending), then by impressions"""
        self.pages.sort(key=lambda p: (-p.total_score, -p.impressions))
    
    def calculate_potential_gain(self, page: PageData, target_ctr: float = 5.0) -> int:
        """Calculate potential traffic gain if CTR improved to target"""
        current_clicks = page.clicks
        potential_clicks = int(page.impressions * (target_ctr / 100))
        return potential_clicks - current_clicks
    
    def generate_xls_report(self, output_path: Path, input_file: str, top_n: int = 10) -> bool:
        """Generate XLS report using xlwt"""
        if not XLS_SUPPORT:
            print("[WARNING] xlwt not installed. Run: pip install xlwt")
            return False
        
        try:
            input_filename = os.path.basename(input_file)
            
            # Create workbook
            workbook = xlwt.Workbook()
            worksheet = workbook.add_sheet('High Impr Low CTR')
            
            # Styles
            header_style = xlwt.easyxf(
                'font: bold 1, colour white;'
                'pattern: pattern solid, fore_colour indigo;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            
            title_style = xlwt.easyxf(
                'font: bold 1, height 280;'
                'align: vert centre, horiz centre;'
            )
            
            subtitle_style = xlwt.easyxf(
                'font: height 180, colour gray50;'
                'align: vert centre, horiz centre;'
            )
            
            info_style = xlwt.easyxf(
                'font: height 180;'
            )
            
            # Priority styles
            high_style = xlwt.easyxf(
                'font: bold 1, colour red;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            medium_style = xlwt.easyxf(
                'font: bold 1, colour orange;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            low_style = xlwt.easyxf(
                'font: bold 1, colour green;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            
            normal_style = xlwt.easyxf(
                'align: vert centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            
            center_style = xlwt.easyxf(
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            
            # Title row
            worksheet.write_merge(0, 0, 0, 7, 'Pages with High Impression & Low CTR Report', title_style)
            worksheet.write_merge(1, 1, 0, 7, 
                f"Google Search Console Analysis | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", 
                subtitle_style)
            worksheet.write_merge(2, 2, 0, 7, f"Input File: {input_filename}", info_style)
            worksheet.write_merge(3, 3, 0, 7, f"Filters: Impressions ≥ {self.min_impressions}, CTR < {self.max_ctr}%", info_style)
            
            # Empty row
            worksheet.row(4).height = 300
            
            # Header row
            headers = ['Rank', 'Page', 'Impressions', 'Clicks', 'CTR(%)', 'Pos', 'Score', 'Priority']
            for col, header in enumerate(headers):
                worksheet.write(5, col, header, header_style)
            
            # Set column widths
            worksheet.col(0).width = 1200  # Rank
            worksheet.col(1).width = 12000  # Page
            worksheet.col(2).width = 2500  # Impressions
            worksheet.col(3).width = 2000  # Clicks
            worksheet.col(4).width = 1800  # CTR
            worksheet.col(5).width = 1500  # Pos
            worksheet.col(6).width = 1500  # Score
            worksheet.col(7).width = 2000  # Priority
            
            # Data rows
            for i, page in enumerate(self.pages[:top_n], 1):
                row = 5 + i
                worksheet.write(row, 0, i, center_style)
                worksheet.write(row, 1, page.page, normal_style)
                worksheet.write(row, 2, page.impressions, center_style)
                worksheet.write(row, 3, page.clicks, center_style)
                worksheet.write(row, 4, f"{page.ctr:.2f}", center_style)
                worksheet.write(row, 5, f"{page.position:.1f}", center_style)
                worksheet.write(row, 6, page.total_score, center_style)
                
                # Priority with color
                if page.priority == 'HIGH':
                    worksheet.write(row, 7, page.priority, high_style)
                elif page.priority == 'MEDIUM':
                    worksheet.write(row, 7, page.priority, medium_style)
                else:
                    worksheet.write(row, 7, page.priority, low_style)
            
            # Summary Statistics
            worksheet.row(6 + top_n).height = 300
            
            summary_start = 7 + top_n
            worksheet.write_merge(summary_start, summary_start, 0, 1, 'Summary Statistics', title_style)
            
            headers2 = ['Metric', 'Value']
            for col, header in enumerate(headers2):
                worksheet.write(summary_start + 1, col, header, header_style)
            
            high_count = sum(1 for p in self.pages[:top_n] if p.priority == "HIGH")
            medium_count = sum(1 for p in self.pages[:top_n] if p.priority == "MEDIUM")
            low_count = sum(1 for p in self.pages[:top_n] if p.priority == "LOW")
            
            total_impressions = sum(p.impressions for p in self.pages[:top_n])
            total_clicks = sum(p.clicks for p in self.pages[:top_n])
            avg_ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
            
            summary_stats = [
                ['Total Pages Analyzed', len(self.pages[:top_n])],
                ['High Priority Pages', high_count],
                ['Medium Priority Pages', medium_count],
                ['Low Priority Pages', low_count],
                ['Total Impressions', total_impressions],
                ['Total Clicks', total_clicks],
                ['Average CTR', f"{avg_ctr:.2f}%"]
            ]
            
            for i, (metric, value) in enumerate(summary_stats, 1):
                row = summary_start + 1 + i
                worksheet.write(row, 0, metric, normal_style)
                worksheet.write(row, 1, value, center_style)
            
            # Save workbook
            workbook.save(str(output_path))
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal generate XLS report: {e}")
            import traceback
            traceback.print_exc()
            return False


def gui_input() -> tuple[Optional[Path], int, float, int]:
    """GUI untuk input file CSV dan pengaturan"""
    root = tk.Tk()
    root.title("High Impression Low CTR Tool - Input")
    root.geometry("550x350")
    root.resizable(False, False)
    
    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    file_path = tk.StringVar()
    min_impressions = tk.IntVar(value=500)
    max_ctr = tk.DoubleVar(value=3.0)
    top_n = tk.IntVar(value=10)
    
    def browse_file():
        filename = filedialog.askopenfilename(
            title="Select CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            file_path.set(filename)
    
    def on_submit():
        if not file_path.get():
            messagebox.showerror("Error", "Please select a CSV file!")
            return
        root.destroy()
    
    def on_cancel():
        file_path.set("")
        root.destroy()
    
    # Style
    bg_color = "#f0f0f0"
    root.configure(bg=bg_color)
    
    # Title
    tk.Label(root, text="📄 High Impression Low CTR Tool", font=("Arial", 18, "bold"), 
             bg=bg_color, fg="#333").pack(pady=15)
    
    # File input
    frame1 = tk.Frame(root, bg=bg_color)
    frame1.pack(pady=10, padx=30, fill=tk.X)
    tk.Label(frame1, text="File:", bg=bg_color, width=12, anchor="w").pack(side=tk.LEFT)
    tk.Entry(frame1, textvariable=file_path, width=35).pack(side=tk.LEFT, padx=5)
    tk.Button(frame1, text="Browse", command=browse_file).pack(side=tk.LEFT)
    
    # Settings frame
    settings_frame = tk.Frame(root, bg=bg_color)
    settings_frame.pack(pady=10, padx=30, fill=tk.X)
    
    # Min Impressions
    tk.Label(settings_frame, text="Min Impressions:", bg=bg_color, width=15, anchor="w").grid(row=0, column=0, pady=5)
    tk.Spinbox(settings_frame, from_=100, to=50000, increment=100, textvariable=min_impressions, width=12).grid(row=0, column=1, pady=5, padx=5)
    
    # Max CTR
    tk.Label(settings_frame, text="Max CTR (%):", bg=bg_color, width=15, anchor="w").grid(row=1, column=0, pady=5)
    tk.Spinbox(settings_frame, from_=0.5, to=10.0, increment=0.5, textvariable=max_ctr, width=12).grid(row=1, column=1, pady=5, padx=5)
    
    # Top N
    tk.Label(settings_frame, text="Top N Pages:", bg=bg_color, width=15, anchor="w").grid(row=2, column=0, pady=5)
    tk.Spinbox(settings_frame, from_=5, to=100, increment=5, textvariable=top_n, width=12).grid(row=2, column=1, pady=5, padx=5)
    
    # Buttons
    button_frame = tk.Frame(root, bg=bg_color)
    button_frame.pack(pady=20)
    tk.Button(button_frame, text="✅ Analyze", command=on_submit, bg="#e74c3c", fg="white", 
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    tk.Button(button_frame, text="❌ Cancel", command=on_cancel, bg="#95a5a6", fg="white",
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    
    root.mainloop()
    
    selected_file = Path(file_path.get()) if file_path.get() else None
    
    return selected_file, min_impressions.get(), max_ctr.get(), top_n.get()


def main():
    """Main function"""
    print("\n" + "=" * 60)
    print("     HIGH IMPRESSION LOW CTR ANALYSIS")
    print("=" * 60)
    
    # GUI Input
    print("\n[INFO] Opening GUI for file selection...")
    input_file, min_impressions, max_ctr, top_n = gui_input()
    
    # Check if user cancelled
    if not input_file:
        print("\n[INFO] No file selected. Exiting.")
        sys.exit(0)
    
    print(f"\n[INFO] Selected file: {input_file.name}")
    print(f"[INFO] Min Impressions: {min_impressions}")
    print(f"[INFO] Max CTR: {max_ctr}%")
    print(f"[INFO] Top N: {top_n}")
    
    # Initialize scorer
    scorer = HighImpressionLowCTRScorer(min_impressions=min_impressions, max_ctr=max_ctr)
    
    # Load data from file
    print(f"\n[INFO] Processing file...")
    if not scorer.load_csv(input_file):
        print("\n[ERROR] Failed to load CSV file!")
        sys.exit(1)
    
    if not scorer.pages:
        print(f"\n[ERROR] No pages found matching criteria (Impressions ≥ {min_impressions}, CTR < {max_ctr})!")
        print("[INFO] Try adjusting the thresholds.")
        sys.exit(1)
    
    # Sort pages
    scorer.sort_pages()
    
    # Generate reports
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    xls_output_path = output_dir / f"pages_high_impr_low_ctr_{timestamp}.xls"
    
    print(f"\n[INFO] Generating XLS report...")
    
    xls_success = scorer.generate_xls_report(xls_output_path, str(input_file), top_n=top_n)
    
    # Terminal: Summary only
    high_count = sum(1 for p in scorer.pages[:top_n] if p.priority == "HIGH")
    medium_count = sum(1 for p in scorer.pages[:top_n] if p.priority == "MEDIUM")
    low_count = sum(1 for p in scorer.pages[:top_n] if p.priority == "LOW")
    
    print("\n" + "=" * 60)
    print("       HIGH IMPRESSION LOW CTR ANALYSIS")
    print("=" * 60)
    print(f"\n📊 Found {len(scorer.pages[:top_n])} pages with high impression & low CTR")
    print(f"   • High Priority: {high_count}")
    print(f"   • Medium Priority: {medium_count}")
    print(f"   • Low Priority: {low_count}")
    
    if xls_success:
        print(f"\n📄 XLS Output: {xls_output_path}")
        print("=" * 60)
    else:
        print("\n[ERROR] Failed to generate XLS report!")
        sys.exit(1)


if __name__ == "__main__":
    main()
