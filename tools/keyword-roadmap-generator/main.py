#!/usr/bin/env python3
"""
Keyword Roadmap Generator Tool
Mengolah data GSC dan Ranking Keyword untuk menghasilkan Keyword Roadmap dalam format PDF
"""

import csv
import os
import sys
import tkinter as tk
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import List, Optional, Dict, Tuple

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
class GSCData:
    """Data class untuk menyimpan data GSC"""
    query: str
    impressions: int = 0
    clicks: int = 0
    ctr: float = 0.0
    position: float = 0.0


@dataclass
class RankingData:
    """Data class untuk menyimpan data Ranking Keyword"""
    keyword: str
    position: int = 0
    url: str = ""
    volume: int = 0


@dataclass
class RoadmapItem:
    """Data class untuk item roadmap"""
    keyword: str
    category: str = ""  # Quick Win / Optimasi / Konten Baru
    current_position: float = 0.0
    impressions: int = 0
    clicks: int = 0
    ctr: float = 0.0
    url: str = ""
    volume: int = 0
    priority: str = "LOW"  # HIGH / MEDIUM / LOW
    position_score: int = 0
    impression_score: int = 0
    total_score: int = 0
    recommended_action: str = ""


class KeywordRoadmapGenerator:
    """Class untuk generate keyword roadmap"""
    
    # Column mappings untuk berbagai format GSC
    GSC_COLUMN_MAPPINGS = {
        'query': ['Query', 'Top queries', 'query', 'Keyword', 'Keywords'],
        'impressions': ['Impressions', 'impressions', 'Impr.'],
        'clicks': ['Clicks', 'clicks'],
        'ctr': ['CTR', 'ctr', 'Click-through rate'],
        'position': ['Position', 'position', 'Avg. position']
    }
    
    # Column mappings untuk Ranking Keyword
    RANKING_COLUMN_MAPPINGS = {
        'keyword': ['Keyword', 'Keywords', 'keyword', 'Query', 'query'],
        'position': ['Position', 'position', 'Pos', 'Rank', 'rank'],
        'url': ['URL', 'url', 'Page', 'page', 'Landing Page'],
        'volume': ['Volume', 'volume', 'Search Volume', 'SV', 'Vol', 'vol']
    }
    
    def __init__(self, impression_threshold: int = 500):
        self.impression_threshold = impression_threshold
        self.gsc_data: Dict[str, GSCData] = {}
        self.ranking_data: Dict[str, RankingData] = {}
        self.roadmap_items: List[RoadmapItem] = []
    
    def normalize_keyword(self, keyword: str) -> str:
        """Normalisasi keyword: lowercase, trim, remove extra spaces"""
        return ' '.join(keyword.lower().strip().split())
    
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
    
    def parse_volume(self, vol_value) -> int:
        """Parse search volume value"""
        if isinstance(vol_value, int):
            return vol_value
        if isinstance(vol_value, str):
            vol_clean = vol_value.replace(',', '').replace('.', '').strip()
            try:
                return int(vol_clean)
            except ValueError:
                return 0
        return 0
    
    def find_column(self, headers: List[str], column_type: str, mappings: Dict = None) -> Optional[str]:
        """Find actual column name from headers based on column type"""
        if mappings is None:
            mappings = self.GSC_COLUMN_MAPPINGS
        
        headers_lower = {h.lower(): h for h in headers}
        for variant in mappings.get(column_type, []):
            if variant.lower() in headers_lower:
                return headers_lower[variant.lower()]
        return None
    
    def validate_gsc_csv(self, filepath: Path) -> bool:
        """Validasi file GSC CSV memiliki kolom yang diperlukan"""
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
                
                # Check required columns for GSC
                required_types = ['query', 'impressions', 'clicks', 'ctr', 'position']
                missing = []
                for col_type in required_types:
                    if not self.find_column(headers, col_type, self.GSC_COLUMN_MAPPINGS):
                        missing.append(col_type)
                
                if missing:
                    print(f"[ERROR] Missing required columns: {', '.join(missing)}")
                    print(f"[INFO] Available columns: {', '.join(headers)}")
                    return False
                
                return True
                
        except Exception as e:
            print(f"[ERROR] Gagal membaca file CSV: {e}")
            return False
    
    def validate_ranking_csv(self, filepath: Path) -> bool:
        """Validasi file Ranking CSV memiliki kolom yang diperlukan"""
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
                
                # Check required columns for Ranking - keyword is mandatory
                keyword_col = self.find_column(headers, 'keyword', self.RANKING_COLUMN_MAPPINGS)
                if not keyword_col:
                    print(f"[ERROR] Missing required column: keyword")
                    print(f"[INFO] Available columns: {', '.join(headers)}")
                    return False
                
                return True
                
        except Exception as e:
            print(f"[ERROR] Gagal membaca file CSV: {e}")
            return False
    
    def load_gsc_csv(self, filepath: Path) -> bool:
        """Load dan proses data dari GSC CSV file"""
        if not self.validate_gsc_csv(filepath):
            return False
        
        self.gsc_data.clear()
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                # Map header names
                headers = reader.fieldnames
                header_map = {
                    'query': self.find_column(headers, 'query', self.GSC_COLUMN_MAPPINGS),
                    'impressions': self.find_column(headers, 'impressions', self.GSC_COLUMN_MAPPINGS),
                    'clicks': self.find_column(headers, 'clicks', self.GSC_COLUMN_MAPPINGS),
                    'ctr': self.find_column(headers, 'ctr', self.GSC_COLUMN_MAPPINGS),
                    'position': self.find_column(headers, 'position', self.GSC_COLUMN_MAPPINGS)
                }
                
                seen_keywords = set()
                
                for row in reader:
                    try:
                        query_text = row.get(header_map['query'], '').strip()
                        if not query_text:
                            continue
                        
                        # Normalize keyword
                        normalized = self.normalize_keyword(query_text)
                        
                        # Skip duplicates (keep first occurrence)
                        if normalized in seen_keywords:
                            continue
                        seen_keywords.add(normalized)
                        
                        impressions = self.parse_impressions(row.get(header_map['impressions'], '0'))
                        clicks = self.parse_clicks(row.get(header_map['clicks'], '0'))
                        ctr = self.parse_ctr(row.get(header_map['ctr'], '0'))
                        position = self.parse_position(row.get(header_map['position'], '0'))
                        
                        gsc_item = GSCData(
                            query=normalized,
                            impressions=impressions,
                            clicks=clicks,
                            ctr=ctr,
                            position=position
                        )
                        
                        self.gsc_data[normalized] = gsc_item
                        
                    except Exception as e:
                        # Skip rows with errors
                        continue
            
            print(f"[INFO] Loaded {len(self.gsc_data)} unique queries from GSC")
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal memproses file GSC CSV: {e}")
            return False
    
    def load_ranking_csv(self, filepath: Path) -> bool:
        """Load dan proses data dari Ranking Keyword CSV file (opsional)"""
        if not filepath:
            return True  # Ranking file is optional
        
        if not self.validate_ranking_csv(filepath):
            return False
        
        self.ranking_data.clear()
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                # Map header names
                headers = reader.fieldnames
                header_map = {
                    'keyword': self.find_column(headers, 'keyword', self.RANKING_COLUMN_MAPPINGS),
                    'position': self.find_column(headers, 'position', self.RANKING_COLUMN_MAPPINGS),
                    'url': self.find_column(headers, 'url', self.RANKING_COLUMN_MAPPINGS),
                    'volume': self.find_column(headers, 'volume', self.RANKING_COLUMN_MAPPINGS)
                }
                
                for row in reader:
                    try:
                        keyword_text = row.get(header_map['keyword'], '').strip()
                        if not keyword_text:
                            continue
                        
                        # Normalize keyword
                        normalized = self.normalize_keyword(keyword_text)
                        
                        position = self.parse_position(row.get(header_map['position'], '0')) if header_map['position'] else 0
                        url = row.get(header_map['url'], '') if header_map['url'] else ''
                        volume = self.parse_volume(row.get(header_map['volume'], '0')) if header_map['volume'] else 0
                        
                        ranking_item = RankingData(
                            keyword=normalized,
                            position=int(position),
                            url=url,
                            volume=volume
                        )
                        
                        self.ranking_data[normalized] = ranking_item
                        
                    except Exception as e:
                        # Skip rows with errors
                        continue
            
            print(f"[INFO] Loaded {len(self.ranking_data)} keywords from Ranking file")
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal memproses file Ranking CSV: {e}")
            return False
    
    def calculate_position_score(self, position: float) -> int:
        """Hitung position score berdasarkan rules"""
        if 8 <= position <= 12:
            return 3
        elif 13 <= position <= 20:
            return 2
        elif 1 <= position <= 7:
            return 1
        return 0
    
    def calculate_impression_score(self, impressions: int) -> int:
        """Hitung impression score berdasarkan rules"""
        if impressions >= 1000:
            return 3
        elif impressions >= 500:
            return 2
        return 1
    
    def get_priority(self, total_score: int) -> str:
        """Tentukan priority berdasarkan total score"""
        if total_score >= 6:
            return "HIGH"
        elif total_score >= 4:
            return "MEDIUM"
        return "LOW"
    
    def classify_keyword(self, gsc_item: GSCData) -> Tuple[str, str]:
        """
        Klasifikasikan keyword ke dalam kategori dan tentukan action
        Returns: (category, recommended_action)
        """
        position = gsc_item.position
        has_url = gsc_item.query in self.ranking_data and self.ranking_data[gsc_item.query].url
        
        # QUICK WIN: Position 8-20, impressions >= threshold, URL tersedia
        if 8 <= position <= 20 and gsc_item.impressions >= self.impression_threshold and has_url:
            return "Quick Win", "On-page optimization + internal link"
        
        # OPTIMASI: Position 1-7 OR Position > 20 dengan URL
        if (1 <= position <= 7) or (position > 20 and has_url):
            return "Optimasi", "Content refresh & expansion"
        
        # KONTEN BARU: Tidak ada URL atau keyword hanya di GSC
        return "Konten Baru", "Create new article"
    
    def generate_roadmap(self) -> List[RoadmapItem]:
        """Generate keyword roadmap dari data GSC dan Ranking"""
        self.roadmap_items = []
        
        for query_text, gsc_item in self.gsc_data.items():
            # Create roadmap item
            item = RoadmapItem(
                keyword=query_text,
                current_position=gsc_item.position,
                impressions=gsc_item.impressions,
                clicks=gsc_item.clicks,
                ctr=gsc_item.ctr
            )
            
            # Get URL and volume from ranking data if available
            if query_text in self.ranking_data:
                ranking = self.ranking_data[query_text]
                item.url = ranking.url
                item.volume = ranking.volume
                # Use ranking position if available and GSC position is 0
                if item.current_position == 0 and ranking.position > 0:
                    item.current_position = float(ranking.position)
            
            # Classify keyword
            item.category, item.recommended_action = self.classify_keyword(gsc_item)
            
            # Calculate scores
            item.position_score = self.calculate_position_score(item.current_position)
            item.impression_score = self.calculate_impression_score(item.impressions)
            item.total_score = item.position_score + item.impression_score
            item.priority = self.get_priority(item.total_score)
            
            self.roadmap_items.append(item)
        
        # Sort by priority (HIGH > MEDIUM > LOW), then by total score, then by impressions
        priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        self.roadmap_items.sort(
            key=lambda x: (
                priority_order.get(x.priority, 3),
                -x.total_score,
                -x.impressions
            )
        )
        
        return self.roadmap_items
    
    def get_summary_stats(self) -> Dict:
        """Get summary statistics untuk report"""
        stats = {
            'total_keywords': len(self.roadmap_items),
            'quick_win_count': sum(1 for item in self.roadmap_items if item.category == "Quick Win"),
            'optimasi_count': sum(1 for item in self.roadmap_items if item.category == "Optimasi"),
            'konten_baru_count': sum(1 for item in self.roadmap_items if item.category == "Konten Baru"),
            'high_priority_count': sum(1 for item in self.roadmap_items if item.priority == "HIGH"),
            'medium_priority_count': sum(1 for item in self.roadmap_items if item.priority == "MEDIUM"),
            'low_priority_count': sum(1 for item in self.roadmap_items if item.priority == "LOW"),
        }
        return stats
    
    def generate_csv_report(self, output_dir: Path, gsc_file: str, ranking_file: str, timestamp: str, max_output: int = 100) -> bool:
        """Generate single CSV report with all sections (roadmap, summary) separated by sheet-like headers"""
        try:
            gsc_filename = os.path.basename(gsc_file)
            ranking_filename = os.path.basename(ranking_file) if ranking_file else "Not provided"
            limited_items = self.roadmap_items[:max_output]
            csv_path = output_dir / f"keyword_roadmap_{timestamp}.csv"
            with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)

                # Sheet 1: Keyword Roadmap
                writer.writerow(["# Sheet: Keyword Roadmap"])
                writer.writerow([f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"])
                writer.writerow([f"GSC: {gsc_filename}"])
                writer.writerow([f"Ranking: {ranking_filename}"])
                writer.writerow([])
                writer.writerow(['Keyword', 'Category', 'Position', 'Impressions', 'Clicks', 'CTR', 'Priority', 'Action'])
                for item in limited_items:
                    writer.writerow([
                        item.keyword,
                        item.category,
                        f"{item.current_position:.1f}",
                        item.impressions,
                        item.clicks,
                        f"{item.ctr:.2f}",
                        item.priority,
                        item.recommended_action
                    ])
                writer.writerow([])

                # Sheet 2: Summary
                writer.writerow(["# Sheet: Summary"])
                writer.writerow(['Metric', 'Value'])
                stats = self.get_summary_stats()
                summary_stats = [
                    ['Total Keywords (in CSV)', len(limited_items)],
                    ['Total Keywords (all)', stats['total_keywords']],
                    ['', ''],
                    ['By Category:', ''],
                    ['Quick Win', stats['quick_win_count']],
                    ['Optimasi', stats['optimasi_count']],
                    ['Konten Baru', stats['konten_baru_count']],
                    ['', ''],
                    ['By Priority:', ''],
                    ['HIGH Priority', stats['high_priority_count']],
                    ['MEDIUM Priority', stats['medium_priority_count']],
                    ['LOW Priority', stats['low_priority_count']],
                    ['', ''],
                    ['Impression Threshold', self.impression_threshold]
                ]
                for metric, value in summary_stats:
                    writer.writerow([metric, value])
            return True
        except Exception as e:
            print(f"[ERROR] Gagal generate CSV report: {e}")
            import traceback
            traceback.print_exc()
            return False
    

def gui_select_files() -> Tuple[Optional[Path], Optional[Path], int, int]:
    """GUI untuk memilih file GSC dan Ranking (opsional)"""
    root = tk.Tk()
    root.title("Keyword Roadmap Generator - Input")
    root.geometry("650x450")
    root.resizable(False, False)
    
    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    gsc_file_path = tk.StringVar()
    ranking_file_path = tk.StringVar()
    impression_threshold = tk.IntVar(value=500)
    max_output = tk.IntVar(value=100)
    
    def browse_gsc_file():
        filename = filedialog.askopenfilename(
            title="Select GSC CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            gsc_file_path.set(filename)
    
    def browse_ranking_file():
        filename = filedialog.askopenfilename(
            title="Select Ranking Keyword CSV File (Optional)",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            ranking_file_path.set(filename)
    
    def on_submit():
        if not gsc_file_path.get():
            messagebox.showerror("Error", "Please select GSC CSV file!")
            return
        root.destroy()
    
    def on_cancel():
        gsc_file_path.set("")
        ranking_file_path.set("")
        root.destroy()
    
    # Style
    bg_color = "#f0f0f0"
    root.configure(bg=bg_color)
    
    # Title
    tk.Label(root, text="📊 Keyword Roadmap Generator", font=("Arial", 18, "bold"), 
             bg=bg_color, fg="#333").pack(pady=15)
    
    # GSC file input (required)
    frame1 = tk.Frame(root, bg=bg_color)
    frame1.pack(pady=8, padx=30, fill=tk.X)
    tk.Label(frame1, text="GSC File*:", bg=bg_color, width=15, anchor="w", fg="red").pack(side=tk.LEFT)
    tk.Entry(frame1, textvariable=gsc_file_path, width=40).pack(side=tk.LEFT, padx=5)
    tk.Button(frame1, text="Browse", command=browse_gsc_file).pack(side=tk.LEFT)
    
    # Ranking file input (optional)
    frame2 = tk.Frame(root, bg=bg_color)
    frame2.pack(pady=8, padx=30, fill=tk.X)
    tk.Label(frame2, text="Ranking File:", bg=bg_color, width=15, anchor="w").pack(side=tk.LEFT)
    tk.Entry(frame2, textvariable=ranking_file_path, width=40).pack(side=tk.LEFT, padx=5)
    tk.Button(frame2, text="Browse", command=browse_ranking_file).pack(side=tk.LEFT)
    
    # Settings
    frame3 = tk.Frame(root, bg=bg_color)
    frame3.pack(pady=10, padx=30, fill=tk.X)
    tk.Label(frame3, text="Impression Threshold:", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame3, from_=100, to=5000, increment=100, textvariable=impression_threshold, width=10).pack(side=tk.LEFT, padx=5)
    tk.Label(frame3, text="   Max Output:", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame3, from_=10, to=1000, increment=10, textvariable=max_output, width=10).pack(side=tk.LEFT, padx=5)
    
    # Description
    frame_desc = tk.Frame(root, bg=bg_color)
    frame_desc.pack(pady=10, padx=30, fill=tk.X)
    desc_text = """Tool ini menganalisis data GSC dan Ranking Keyword
untuk menghasilkan Keyword Roadmap dengan kategori:
• Quick Win • Optimasi • Konten Baru"""
    tk.Label(frame_desc, text=desc_text, bg=bg_color, fg="#666", 
             font=("Arial", 9), justify=tk.CENTER).pack()
    
    # Buttons
    frame4 = tk.Frame(root, bg=bg_color)
    frame4.pack(pady=20)
    tk.Button(frame4, text="✅ Generate Roadmap", command=on_submit, bg="#4CAF50", fg="white", 
              font=("Arial", 12, "bold"), width=16).pack(side=tk.LEFT, padx=10)
    tk.Button(frame4, text="❌ Cancel", command=on_cancel, bg="#f44336", fg="white",
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    
    root.mainloop()
    
    gsc_file = Path(gsc_file_path.get()) if gsc_file_path.get() else None
    ranking_file = Path(ranking_file_path.get()) if ranking_file_path.get() else None
    
    return gsc_file, ranking_file, impression_threshold.get(), max_output.get()


def main():
    """Main function"""
    print("\n" + "=" * 60)
    print("     KEYWORD ROADMAP GENERATOR")
    print("=" * 60)
    
    # GUI Input
    print("\n[INFO] Opening GUI for file selection...")
    gsc_file, ranking_file, impression_threshold, max_output = gui_select_files()
    
    # Check if user cancelled
    if not gsc_file:
        print("\n[INFO] File selection cancelled. Exiting.")
        sys.exit(0)
    
    print(f"\n[INFO] GSC File: {gsc_file.name}")
    if ranking_file:
        print(f"[INFO] Ranking File: {ranking_file.name}")
    else:
        print(f"[INFO] Ranking File: Not provided")
    print(f"[INFO] Impression Threshold: {impression_threshold}")
    print(f"[INFO] Max Output: {max_output}")
    
    # Initialize generator
    generator = KeywordRoadmapGenerator(impression_threshold=impression_threshold)
    
    # Load GSC data
    print(f"\n[INFO] Loading GSC data...")
    if not generator.load_gsc_csv(gsc_file):
        print("\n[ERROR] Failed to load GSC CSV file!")
        sys.exit(1)
    
    if not generator.gsc_data:
        print("\n[ERROR] No data found in GSC file!")
        sys.exit(1)
    
    # Load Ranking data (optional)
    if ranking_file:
        print(f"[INFO] Loading Ranking data...")
        if not generator.load_ranking_csv(ranking_file):
            print("\n[WARNING] Failed to load Ranking CSV file! Continuing without ranking data.")
    
    # Generate roadmap
    print(f"\n[INFO] Generating keyword roadmap...")
    roadmap = generator.generate_roadmap()
    
    if not roadmap:
        print("\n[WARNING] No roadmap items generated!")
        sys.exit(1)
    
    # Generate reports
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    print(f"\n[INFO] Generating CSV report (max {max_output} keywords)...")
    ranking_file_str = str(ranking_file) if ranking_file else ""
    csv_success = generator.generate_csv_report(output_dir, str(gsc_file), ranking_file_str, timestamp, max_output)
    stats = generator.get_summary_stats()
    print("\n" + "=" * 60)
    print("              KEYWORD ROADMAP SUMMARY")
    print("=" * 60)
    print(f"\n📊 Total Keywords: {stats['total_keywords']}")
    print(f"\n📁 By Category:")
    print(f"   • Quick Win: {stats['quick_win_count']}")
    print(f"   • Optimasi: {stats['optimasi_count']}")
    print(f"   • Konten Baru: {stats['konten_baru_count']}")
    print(f"\n🎯 By Priority:")
    print(f"   • HIGH: {stats['high_priority_count']}")
    print(f"   • MEDIUM: {stats['medium_priority_count']}")
    print(f"   • LOW: {stats['low_priority_count']}")
    print(f"\n📄 CSV Output: {output_dir}/keyword_roadmap_{timestamp}.csv (all sections in one file)")
    if not csv_success:
        print("\n[ERROR] Failed to generate CSV report!")
        sys.exit(1)
    print("=" * 60)


if __name__ == "__main__":
    main()
