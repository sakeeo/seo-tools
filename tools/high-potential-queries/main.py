#!/usr/bin/env python3
"""
High-Potential Queries Tool
Menganalisis data GSC untuk mengidentifikasi high-potential queries
"""

import argparse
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
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak

# Import for XLS output
try:
    import xlwt
    XLS_SUPPORT = True
except ImportError:
    XLS_SUPPORT = False


@dataclass
class KeywordData:
    """Data class untuk menyimpan informasi keyword"""
    query: str
    page: str
    position: float
    impressions: int
    ctr: float
    clicks: int = 0
    position_score: int = 0
    impression_score: int = 0
    ctr_score: int = 0
    total_score: int = 0
    priority: str = "LOW"


class QuickWinScorer:
    """Class untuk melakukan scoring keyword"""
    
    # Column mappings untuk berbagai format GSC
    COLUMN_MAPPINGS = {
        'query': ['Query', 'Top queries', 'query', 'Keyword', 'Keywords'],
        'page': ['Page', 'Top pages', 'page', 'URL', 'Landing Page'],
        'position': ['Position', 'position', 'Avg. position'],
        'impressions': ['Impressions', 'impressions', 'Impr.'],
        'ctr': ['CTR', 'ctr', 'Click-through rate'],
        'clicks': ['Clicks', 'clicks']
    }
    
    def __init__(self, impression_threshold: int = 100):
        self.impression_threshold = impression_threshold
        self.keywords: List[KeywordData] = []
    
    def parse_ctr(self, ctr_value: str) -> float:
        """Parse CTR value dari format GSC (e.g., '2.5%' -> 2.5)"""
        if isinstance(ctr_value, (int, float)):
            return float(ctr_value)
        if isinstance(ctr_value, str):
            # Remove % sign and convert to float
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
            # Remove any separators
            imp_clean = imp_value.replace(',', '').replace('.', '').strip()
            try:
                return int(imp_clean)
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
    
    def calculate_position_score(self, position: float) -> int:
        """Hitung position score berdasarkan rules"""
        if 8 <= position <= 12:
            return 3
        elif 13 <= position <= 20:
            return 2
        return 0
    
    def calculate_impression_score(self, impressions: int) -> int:
        """Hitung impression score berdasarkan rules"""
        if impressions >= 1000:
            return 3
        elif impressions >= 500:
            return 2
        return 0
    
    def calculate_ctr_score(self, ctr: float) -> int:
        """Hitung CTR score berdasarkan rules"""
        if ctr < 3.0:
            return 2
        return 0
    
    def get_priority(self, total_score: int) -> str:
        """Tentukan priority berdasarkan total score"""
        if total_score >= 10:
            return "HIGH"
        elif total_score >= 7:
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
                
                # Check required columns using mappings
                # For query, also accept page as fallback (for Pages.csv)
                required_types = ['position', 'impressions', 'ctr']
                missing = []
                for col_type in required_types:
                    if not self.find_column(headers, col_type):
                        missing.append(col_type)
                
                # Check for either query or page column
                has_query = self.find_column(headers, 'query') is not None
                has_page = self.find_column(headers, 'page') is not None
                if not (has_query or has_page):
                    missing.append('query (or page)')
                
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
        
        self.keywords = []
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                # Map header names using COLUMN_MAPPINGS
                headers = reader.fieldnames
                header_map = {
                    'query': self.find_column(headers, 'query'),
                    'page': self.find_column(headers, 'page'),
                    'position': self.find_column(headers, 'position'),
                    'impressions': self.find_column(headers, 'impressions'),
                    'ctr': self.find_column(headers, 'ctr'),
                    'clicks': self.find_column(headers, 'clicks')
                }
                
                for row in reader:
                    try:
                        position = self.parse_position(row.get(header_map['position'], ''))
                        impressions = self.parse_impressions(row.get(header_map['impressions'], ''))
                        ctr = self.parse_ctr(row.get(header_map['ctr'], ''))
                        
                        # Filter: Position 4-20 dan impressions >= threshold (High-Potential Queries)
                        if not (4 <= position <= 20):
                            continue
                        if impressions < self.impression_threshold:
                            continue
                        
                        # Parse clicks if available
                        clicks = 0
                        clicks_header = header_map.get('clicks')
                        if clicks_header:
                            clicks_val = row.get(clicks_header, '0')
                            try:
                                clicks = int(float(str(clicks_val).replace(',', '')))
                            except:
                                clicks = 0
                        
                        # Get query and page values
                        # For Pages.csv, use page as query if query column not found
                        if header_map['query']:
                            query_val = row.get(header_map['query'], '').strip()
                        else:
                            query_val = ''
                        
                        if header_map['page']:
                            page_val = row.get(header_map['page'], '').strip()
                            # If no query, use page URL as query (for Pages.csv)
                            if not query_val:
                                query_val = page_val
                        else:
                            page_val = ''
                        
                        keyword = KeywordData(
                            query=query_val,
                            page=page_val,
                            position=position,
                            impressions=impressions,
                            ctr=ctr,
                            clicks=clicks
                        )
                        
                        # Calculate scores
                        keyword.position_score = self.calculate_position_score(position)
                        keyword.impression_score = self.calculate_impression_score(impressions)
                        keyword.ctr_score = self.calculate_ctr_score(ctr)
                        keyword.total_score = (keyword.position_score + 
                                              keyword.impression_score + 
                                              keyword.ctr_score)
                        keyword.priority = self.get_priority(keyword.total_score)
                        
                        self.keywords.append(keyword)
                        
                    except Exception as e:
                        # Skip rows with errors
                        continue
            
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal memproses file CSV: {e}")
            return False
    
    def sort_keywords(self):
        """Sort keywords by total score (descending), then by impressions"""
        self.keywords.sort(key=lambda k: (-k.total_score, -k.impressions))
    
    
    def generate_pdf_report(self, output_path: Path, input_file: str, top_n: int = 50) -> bool:
        """Generate PDF report using ReportLab"""
        try:
            # Extract only filename from input_file
            input_filename = os.path.basename(input_file)
            
            # Create PDF document
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=landscape(A4),
                rightMargin=30,
                leftMargin=30,
                topMargin=30,
                bottomMargin=30
            )
            
            # Container for elements
            elements = []
            
            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#667eea'),
                spaceAfter=20,
                alignment=1  # Center
            )
            
            subtitle_style = ParagraphStyle(
                'CustomSubtitle',
                parent=styles['Normal'],
                fontSize=12,
                textColor=colors.gray,
                alignment=1
            )
            
            header_style = ParagraphStyle(
                'CustomHeader',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#667eea'),
                spaceAfter=12
            )
            
            # Title
            elements.append(Paragraph("High-Potential Queries Report", title_style))
            elements.append(Paragraph(f"Google Search Console Analysis | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", subtitle_style))
            elements.append(Spacer(1, 0.2*inch))
            
            # Input file info - only filename
            elements.append(Paragraph(f"<b>Input File:</b> {input_filename}", styles['Normal']))
            elements.append(Spacer(1, 0.3*inch))
            
            # Keywords table section
            elements.append(Paragraph(f"Top {min(top_n, len(self.keywords))} High-Potential Queries", header_style))
            
            # Table data
            table_data = [['Rank', 'Keyword/Page', 'Pos', 'Impressions', 'CTR(%)', 'Score', 'Priority']]
            
            for i, kw in enumerate(self.keywords[:top_n], 1):
                query_display = kw.query[:40] + "..." if len(kw.query) > 40 else kw.query
                
                # Color coding for priority
                priority_color = {
                    'HIGH': colors.HexColor('#e74c3c'),
                    'MEDIUM': colors.HexColor('#f39c12'),
                    'LOW': colors.HexColor('#27ae60')
                }.get(kw.priority, colors.black)
                
                table_data.append([
                    str(i),
                    query_display,
                    f"{kw.position:.1f}",
                    f"{kw.impressions:,}",
                    f"{kw.ctr:.2f}",
                    str(kw.total_score),
                    Paragraph(f"<font color='{priority_color.hexval()}'><b>{kw.priority}</b></font>", styles['Normal'])
                ])
            
            # Create table
            keywords_table = Table(table_data, colWidths=[0.6*inch, 3.2*inch, 0.7*inch, 1.2*inch, 0.8*inch, 0.7*inch, 1.0*inch])
            keywords_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 1), (1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            
            elements.append(keywords_table)
            
            # Build PDF
            doc.build(elements)
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal generate PDF report: {e}")
            import traceback
            traceback.print_exc()
            return False

    def generate_xls_report(self, output_path: Path, input_file: str, top_n: int = 50) -> bool:
        """Generate XLS report using xlwt"""
        if not XLS_SUPPORT:
            print("[WARNING] xlwt not installed. Run: pip install xlwt")
            return False
        
        try:
            # Extract only filename from input_file
            input_filename = os.path.basename(input_file)
            
            # Create workbook
            workbook = xlwt.Workbook()
            worksheet = workbook.add_sheet('High-Potential Queries')
            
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
            worksheet.write_merge(0, 0, 0, 6, 'High-Potential Queries Report', title_style)
            worksheet.write_merge(1, 1, 0, 6, 
                f"Google Search Console Analysis | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", 
                subtitle_style)
            worksheet.write_merge(2, 2, 0, 6, f"Input File: {input_filename}", info_style)
            
            # Empty row
            worksheet.row(3).height = 300
            
            # Header row
            headers = ['Rank', 'Keyword/Page', 'Pos', 'Impressions', 'CTR(%)', 'Score', 'Priority']
            for col, header in enumerate(headers):
                worksheet.write(4, col, header, header_style)
            
            # Set column widths
            worksheet.col(0).width = 1500  # Rank
            worksheet.col(1).width = 12000  # Keyword/Page
            worksheet.col(2).width = 1800  # Pos
            worksheet.col(3).width = 3000  # Impressions
            worksheet.col(4).width = 2200  # CTR
            worksheet.col(5).width = 1800  # Score
            worksheet.col(6).width = 2200  # Priority
            
            # Data rows
            for i, kw in enumerate(self.keywords[:top_n], 1):
                row = 4 + i
                worksheet.write(row, 0, i, center_style)
                worksheet.write(row, 1, kw.query, normal_style)
                worksheet.write(row, 2, f"{kw.position:.1f}", center_style)
                worksheet.write(row, 3, kw.impressions, center_style)
                worksheet.write(row, 4, f"{kw.ctr:.2f}", center_style)
                worksheet.write(row, 5, kw.total_score, center_style)
                
                # Priority with color
                if kw.priority == 'HIGH':
                    worksheet.write(row, 6, kw.priority, high_style)
                elif kw.priority == 'MEDIUM':
                    worksheet.write(row, 6, kw.priority, medium_style)
                else:
                    worksheet.write(row, 6, kw.priority, low_style)
            
            # Save workbook
            workbook.save(str(output_path))
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal generate XLS report: {e}")
            import traceback
            traceback.print_exc()
            return False


def list_input_files() -> List[Path]:
    """List semua file CSV di folder input"""
    input_dir = Path(__file__).parent / "input"
    if not input_dir.exists():
        return []
    
    csv_files = list(input_dir.glob("*.csv"))
    return sorted(csv_files)


def select_input_file() -> Optional[Path]:
    """Tampilkan menu pilihan file input"""
    csv_files = list_input_files()
    
    if not csv_files:
        print("[ERROR] Tidak ada file CSV di folder 'input/'")
        return None
    
    print("\n" + "-" * 50)
    print("File input yang tersedia:")
    print("-" * 50)
    
    for i, file_path in enumerate(csv_files, 1):
        print(f"  {i}. {file_path.name}")
    
    print("-" * 50)
    
    while True:
        try:
            choice = input(f"\nPilih file (1-{len(csv_files)}): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(csv_files):
                return csv_files[idx]
            else:
                print("[ERROR] Pilihan tidak valid.")
        except ValueError:
            print("[ERROR] Masukkan angka yang valid.")
        except KeyboardInterrupt:
            print("\n")
            return None


def gui_input_file() -> tuple[Optional[Path], int, int]:
    """GUI untuk input 1 file CSV"""
    root = tk.Tk()
    root.title("High-Potential Queries Tool - Input")
    root.geometry("550x300")
    root.resizable(False, False)
    
    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    file_path = tk.StringVar()
    threshold = tk.IntVar(value=100)
    top_n = tk.IntVar(value=50)
    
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
    tk.Label(root, text="📊 High-Potential Queries Tool", font=("Arial", 18, "bold"), 
             bg=bg_color, fg="#333").pack(pady=15)
    
    # File input
    frame = tk.Frame(root, bg=bg_color)
    frame.pack(pady=10, padx=30, fill=tk.X)
    tk.Label(frame, text="File:", bg=bg_color, width=8, anchor="w").pack(side=tk.LEFT)
    tk.Entry(frame, textvariable=file_path, width=38).pack(side=tk.LEFT, padx=5)
    tk.Button(frame, text="Browse", command=browse_file).pack(side=tk.LEFT)
    
    # Settings
    frame3 = tk.Frame(root, bg=bg_color)
    frame3.pack(pady=15, padx=30, fill=tk.X)
    tk.Label(frame3, text="Impression Threshold:", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame3, from_=100, to=10000, increment=100, textvariable=threshold, width=10).pack(side=tk.LEFT, padx=5)
    tk.Label(frame3, text="   Top N:", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame3, from_=10, to=500, increment=10, textvariable=top_n, width=10).pack(side=tk.LEFT, padx=5)
    
    # Buttons
    frame4 = tk.Frame(root, bg=bg_color)
    frame4.pack(pady=20)
    tk.Button(frame4, text="✅ Analyze", command=on_submit, bg="#4CAF50", fg="white", 
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    tk.Button(frame4, text="❌ Cancel", command=on_cancel, bg="#f44336", fg="white",
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    
    root.mainloop()
    
    selected_file = Path(file_path.get()) if file_path.get() else None
    
    return selected_file, threshold.get(), top_n.get()


def main():
    """Main function"""
    print("\n" + "=" * 60)
    print("     HIGH-POTENTIAL QUERIES TOOL")
    print("=" * 60)
    
    # GUI Input - Single file
    print("\n[INFO] Opening GUI for file selection...")
    input_file, threshold, top_n = gui_input_file()
    
    # Check if user cancelled
    if not input_file:
        print("\n[INFO] No file selected. Exiting.")
        sys.exit(0)
    
    print(f"\n[INFO] Selected file: {input_file.name}")
    print(f"[INFO] Impression threshold: {threshold}")
    print(f"[INFO] Top N: {top_n}")
    
    # Initialize scorer
    scorer = QuickWinScorer(impression_threshold=threshold)
    
    # Load data from file
    print(f"\n[INFO] Processing file...")
    if not scorer.load_csv(input_file):
        print("\n[ERROR] Failed to load CSV file!")
        sys.exit(1)
    
    if not scorer.keywords:
        print("\n[ERROR] No keywords found in file!")
        sys.exit(1)
    
    # Sort keywords
    scorer.sort_keywords()
    
    # Generate reports
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    xls_output_path = output_dir / f"high_potential_queries_{timestamp}.xls"
    
    print(f"\n[INFO] Generating XLS report...")
    
    xls_success = scorer.generate_xls_report(xls_output_path, str(input_file), top_n=top_n)
    
    # Terminal: Summary only
    high_count = sum(1 for k in scorer.keywords[:top_n] if k.priority == "HIGH")
    medium_count = sum(1 for k in scorer.keywords[:top_n] if k.priority == "MEDIUM")
    low_count = sum(1 for k in scorer.keywords[:top_n] if k.priority == "LOW")
    
    print("\n" + "=" * 60)
    print("              ANALYSIS SUMMARY")
    print("=" * 60)
    print(f"\n📊 Found {len(scorer.keywords[:top_n])} high-potential queries")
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
