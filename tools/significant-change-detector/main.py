#!/usr/bin/env python3
"""
Significant Change Detector Tool
Mendeteksi perubahan signifikan pada level page dari data GSC
Format input: 1 file CSV dengan kolom Last X days dan Previous X days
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
    """Data class untuk menyimpan informasi page"""
    page: str
    clicks: int = 0
    impressions: int = 0
    ctr: float = 0.0
    position: float = 0.0


@dataclass
class PageChangeResult:
    """Data class untuk hasil perubahan page"""
    page: str
    clicks_old: int = 0
    clicks_new: int = 0
    clicks_change_pct: float = 0.0
    impressions_old: int = 0
    impressions_new: int = 0
    impressions_change_pct: float = 0.0
    ctr_old: float = 0.0
    ctr_new: float = 0.0
    ctr_change: float = 0.0
    position_old: float = 0.0
    position_new: float = 0.0
    position_change: float = 0.0
    status: str = ""  # "GAIN", "DROP", "STABLE"
    classification: str = ""  # "Gain Page", "Drop Page", "CTR Issue", "Demand Shift"


class PageChangeDetector:
    """Class untuk mendeteksi perubahan signifikan pada pages"""
    
    def __init__(self, 
                 clicks_threshold: float = 30.0,
                 impressions_threshold: float = 30.0,
                 position_threshold: float = 3.0,
                 ctr_threshold: float = 1.5):
        self.clicks_threshold = clicks_threshold
        self.impressions_threshold = impressions_threshold
        self.position_threshold = position_threshold
        self.ctr_threshold = ctr_threshold
        
        self.results: List[PageChangeResult] = []
        self.risk_pages: List[PageChangeResult] = []
        self.opportunity_pages: List[PageChangeResult] = []
    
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
    
    def find_column_by_pattern(self, headers: List[str], pattern: str) -> Optional[str]:
        """Find column by regex pattern (case insensitive)"""
        for header in headers:
            if re.search(pattern, header, re.IGNORECASE):
                return header
        return None
    
    def identify_columns(self, headers: List[str]) -> Dict[str, str]:
        """
        Identify columns for single-file format with Last/Previous periods
        Returns mapping of column types to actual header names
        """
        column_map = {}
        
        # Page column - various patterns
        page_patterns = [
            r'^Top pages?$',
            r'^Page$',
            r'^URL$',
            r'^Landing Page$'
        ]
        for pattern in page_patterns:
            col = self.find_column_by_pattern(headers, pattern)
            if col:
                column_map['page'] = col
                break
        
        # Last period columns (New)
        last_clicks = self.find_column_by_pattern(headers, r'Last \d+ days Clicks')
        last_impressions = self.find_column_by_pattern(headers, r'Last \d+ days Impressions')
        last_ctr = self.find_column_by_pattern(headers, r'Last \d+ days CTR')
        last_position = self.find_column_by_pattern(headers, r'Last \d+ days Position')
        
        # Previous period columns (Old)
        prev_clicks = self.find_column_by_pattern(headers, r'Previous \d+ days Clicks')
        prev_impressions = self.find_column_by_pattern(headers, r'Previous \d+ days Impressions')
        prev_ctr = self.find_column_by_pattern(headers, r'Previous \d+ days CTR')
        prev_position = self.find_column_by_pattern(headers, r'Previous \d+ days Position')
        
        if last_clicks:
            column_map['clicks_new'] = last_clicks
        if prev_clicks:
            column_map['clicks_old'] = prev_clicks
        if last_impressions:
            column_map['impressions_new'] = last_impressions
        if prev_impressions:
            column_map['impressions_old'] = prev_impressions
        if last_ctr:
            column_map['ctr_new'] = last_ctr
        if prev_ctr:
            column_map['ctr_old'] = prev_ctr
        if last_position:
            column_map['position_new'] = last_position
        if prev_position:
            column_map['position_old'] = prev_position
        
        return column_map
    
    def validate_csv(self, filepath: Path) -> Tuple[bool, Dict[str, str]]:
        """Validasi file CSV dan identifikasi kolom"""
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
                
                print(f"[INFO] Detected columns: {', '.join(headers[:5])}...")
                
                # Try to identify columns
                column_map = self.identify_columns(headers)
                
                # Check required columns
                required = ['page']
                missing = []
                for col in required:
                    if col not in column_map:
                        missing.append(col)
                
                # Need at least new period data
                if 'clicks_new' not in column_map and 'impressions_new' not in column_map:
                    missing.append('Last X days data (Clicks or Impressions)')
                
                if missing:
                    print(f"[ERROR] Missing required columns: {', '.join(missing)}")
                    print(f"[INFO] Available columns: {', '.join(headers)}")
                    return False, {}
                
                return True, column_map
                
        except Exception as e:
            print(f"[ERROR] Gagal membaca file CSV: {e}")
            return False, {}
    
    def load_csv(self, filepath: Path) -> bool:
        """Load dan proses data dari CSV file (single file format)"""
        is_valid, column_map = self.validate_csv(filepath)
        if not is_valid:
            return False
        
        self.results = []
        self.risk_pages = []
        self.opportunity_pages = []
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    try:
                        page_url = row.get(column_map.get('page', ''), '').strip()
                        if not page_url:
                            continue
                        
                        result = PageChangeResult(page=page_url)
                        
                        # Parse new period data (Last X days)
                        if 'clicks_new' in column_map:
                            result.clicks_new = self.parse_clicks(row.get(column_map['clicks_new'], '0'))
                        if 'impressions_new' in column_map:
                            result.impressions_new = self.parse_impressions(row.get(column_map['impressions_new'], '0'))
                        if 'ctr_new' in column_map:
                            result.ctr_new = self.parse_ctr(row.get(column_map['ctr_new'], '0'))
                        if 'position_new' in column_map:
                            result.position_new = self.parse_position(row.get(column_map['position_new'], '0'))
                        
                        # Parse old period data (Previous X days)
                        if 'clicks_old' in column_map:
                            result.clicks_old = self.parse_clicks(row.get(column_map['clicks_old'], '0'))
                        else:
                            result.clicks_old = 0
                            
                        if 'impressions_old' in column_map:
                            result.impressions_old = self.parse_impressions(row.get(column_map['impressions_old'], '0'))
                        else:
                            result.impressions_old = 0
                            
                        if 'ctr_old' in column_map:
                            result.ctr_old = self.parse_ctr(row.get(column_map['ctr_old'], '0'))
                        else:
                            result.ctr_old = 0.0
                            
                        if 'position_old' in column_map:
                            result.position_old = self.parse_position(row.get(column_map['position_old'], '0'))
                        else:
                            result.position_old = 0.0
                        
                        # Calculate changes
                        result.clicks_change_pct = self.calculate_percentage_change(result.clicks_old, result.clicks_new)
                        result.impressions_change_pct = self.calculate_percentage_change(result.impressions_old, result.impressions_new)
                        result.ctr_change = result.ctr_new - result.ctr_old
                        result.position_change = result.position_old - result.position_new  # Positive = improved
                        
                        # Determine status - prioritize clicks change
                        clicks_significant = abs(result.clicks_change_pct) >= self.clicks_threshold
                        position_significant = abs(result.position_change) >= self.position_threshold
                        
                        if clicks_significant:
                            # If clicks change significantly, use clicks direction
                            if result.clicks_change_pct > 0:
                                result.status = "GAIN"
                            else:
                                result.status = "DROP"
                        elif position_significant:
                            # If only position changes significantly
                            if result.position_change > 0:
                                result.status = "GAIN"
                            else:
                                result.status = "DROP"
                        else:
                            result.status = "STABLE"
                        
                        # Classification
                        result.classification = self.classify_page(result)
                        
                        # Add to results if significant or has classification
                        if result.status != "STABLE" or result.classification:
                            self.results.append(result)
                            
                            # Categorize for CSV output
                            if result.status == "DROP":
                                self.risk_pages.append(result)
                            elif result.classification in ["Gain Page", "Demand Shift"]:
                                self.opportunity_pages.append(result)
                        
                    except Exception as e:
                        # Skip rows with errors
                        continue
            
            print(f"[INFO] Loaded and analyzed {len(self.results)} pages with significant changes")
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal memproses file CSV: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def calculate_percentage_change(self, old_val: float, new_val: float) -> float:
        """Hitung persentase perubahan"""
        if old_val == 0:
            return 100.0 if new_val > 0 else 0.0
        return ((new_val - old_val) / old_val) * 100
    
    def classify_page(self, result: PageChangeResult) -> str:
        """Klasifikasikan page berdasarkan pola perubahan"""
        # CTR Issue: Position stabil tapi CTR turun signifikan
        position_stable = abs(result.position_change) < 1.0
        ctr_dropped = result.ctr_change <= -self.ctr_threshold
        
        if position_stable and ctr_dropped:
            return "CTR Issue"
        
        # Demand Shift: Impressions naik tapi clicks turun
        impr_up = result.impressions_change_pct >= self.impressions_threshold
        clicks_down = result.clicks_change_pct <= -self.clicks_threshold
        
        if impr_up and clicks_down:
            return "Demand Shift"
        
        # Gain Page: Clicks naik atau position naik signifikan
        clicks_up = result.clicks_change_pct >= self.clicks_threshold
        position_up = result.position_change >= self.position_threshold
        
        if clicks_up or position_up:
            return "Gain Page"
        
        # Drop Page: Clicks turun atau position turun signifikan
        clicks_dropped = result.clicks_change_pct <= -self.clicks_threshold
        position_dropped = result.position_change <= -self.position_threshold
        
        if clicks_dropped or position_dropped:
            return "Drop Page"
        
        return ""
    
    def get_summary_stats(self) -> Dict:
        """Get summary statistics"""
        gain_pages = [r for r in self.results if r.status == "GAIN"]
        drop_pages = [r for r in self.results if r.status == "DROP"]
        ctr_issues = [r for r in self.results if r.classification == "CTR Issue"]
        demand_shifts = [r for r in self.results if r.classification == "Demand Shift"]
        
        # Top 5 losing and winning
        sorted_by_clicks = sorted(self.results, key=lambda x: x.clicks_change_pct)
        top_losing = sorted_by_clicks[:5]
        top_winning = sorted(self.results, key=lambda x: x.clicks_change_pct, reverse=True)[:5]
        
        return {
            'total_analyzed': len(self.results),
            'significant_changes': len(self.results),
            'gain_count': len(gain_pages),
            'drop_count': len(drop_pages),
            'ctr_issue_count': len(ctr_issues),
            'demand_shift_count': len(demand_shifts),
            'risk_count': len(self.risk_pages),
            'opportunity_count': len(self.opportunity_pages),
            'top_losing': top_losing,
            'top_winning': top_winning
        }
    
    def generate_csv_reports(self, output_dir: Path, timestamp: str):
        """Generate CSV reports untuk risk dan opportunity pages"""
        # Risk pages
        if self.risk_pages:
            risk_path = output_dir / f"pages_to_fix_{timestamp}.csv"
            with open(risk_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Page', 'Clicks Old', 'Clicks New', 'Clicks Change %', 
                               'Position Old', 'Position New', 'Position Change', 'Classification'])
                for r in self.risk_pages:
                    writer.writerow([r.page, r.clicks_old, r.clicks_new, f"{r.clicks_change_pct:.1f}%",
                                   r.position_old, r.position_new, r.position_change, r.classification])
            print(f"[INFO] Risk pages saved: {risk_path}")
        
        # Opportunity pages
        if self.opportunity_pages:
            opp_path = output_dir / f"pages_to_scale_{timestamp}.csv"
            with open(opp_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Page', 'Clicks Old', 'Clicks New', 'Clicks Change %',
                               'Impressions Change %', 'Position New', 'Classification'])
                for r in self.opportunity_pages:
                    writer.writerow([r.page, r.clicks_old, r.clicks_new, f"{r.clicks_change_pct:.1f}%",
                                   f"{r.impressions_change_pct:.1f}%", r.position_new, r.classification])
            print(f"[INFO] Opportunity pages saved: {opp_path}")
    
    def generate_xls_report(self, output_path: Path, input_file: str, top_n: int = 50) -> bool:
        """Generate XLS report menggunakan xlwt"""
        if not XLS_SUPPORT:
            print("[WARNING] xlwt not installed. Run: pip install xlwt")
            return False
        
        try:
            input_filename = os.path.basename(input_file)
            
            # Create workbook
            workbook = xlwt.Workbook()
            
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
            
            # Status styles
            gain_style = xlwt.easyxf(
                'font: bold 1, colour green;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            drop_style = xlwt.easyxf(
                'font: bold 1, colour red;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            stable_style = xlwt.easyxf(
                'font: bold 1, colour gray50;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            
            # Classification styles
            gain_page_style = xlwt.easyxf(
                'font: bold 1, colour green;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            drop_page_style = xlwt.easyxf(
                'font: bold 1, colour red;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            ctr_issue_style = xlwt.easyxf(
                'font: bold 1, colour orange;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            demand_shift_style = xlwt.easyxf(
                'font: bold 1, colour blue;'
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
            
            stats = self.get_summary_stats()
            
            # Sheet 1: All Changes
            worksheet1 = workbook.add_sheet('All Changes')
            
            # Title row
            worksheet1.write_merge(0, 0, 0, 8, 'Significant Page Change Report', title_style)
            worksheet1.write_merge(1, 1, 0, 8, 
                f"Page-Level Analysis | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", 
                subtitle_style)
            worksheet1.write_merge(2, 2, 0, 8, f"Input File: {input_filename}", info_style)
            
            worksheet1.row(3).height = 300
            
            # Header row
            headers = ['Page', 'Status', 'Clicks Old', 'Clicks New', 'Clicks Δ%', 'Impr Δ%', 'Pos Δ', 'CTR Δ', 'Classification']
            for col, header in enumerate(headers):
                worksheet1.write(4, col, header, header_style)
            
            # Set column widths
            worksheet1.col(0).width = 12000  # Page
            worksheet1.col(1).width = 2000   # Status
            worksheet1.col(2).width = 2000   # Clicks Old
            worksheet1.col(3).width = 2000   # Clicks New
            worksheet1.col(4).width = 2000   # Clicks Δ%
            worksheet1.col(5).width = 2000   # Impr Δ%
            worksheet1.col(6).width = 1500   # Pos Δ
            worksheet1.col(7).width = 1500   # CTR Δ
            worksheet1.col(8).width = 2500   # Classification
            
            # Data rows
            for i, result in enumerate(self.results[:top_n], 1):
                row = 4 + i
                worksheet1.write(row, 0, result.page, normal_style)
                
                # Status with color
                if result.status == 'GAIN':
                    worksheet1.write(row, 1, result.status, gain_style)
                elif result.status == 'DROP':
                    worksheet1.write(row, 1, result.status, drop_style)
                else:
                    worksheet1.write(row, 1, result.status, stable_style)
                
                worksheet1.write(row, 2, result.clicks_old, center_style)
                worksheet1.write(row, 3, result.clicks_new, center_style)
                worksheet1.write(row, 4, f"{result.clicks_change_pct:+.1f}%", center_style)
                worksheet1.write(row, 5, f"{result.impressions_change_pct:+.1f}%", center_style)
                worksheet1.write(row, 6, f"{result.position_change:+.1f}", center_style)
                worksheet1.write(row, 7, f"{result.ctr_change:+.2f}", center_style)
                
                # Classification with color
                if result.classification == 'Gain Page':
                    worksheet1.write(row, 8, result.classification, gain_page_style)
                elif result.classification == 'Drop Page':
                    worksheet1.write(row, 8, result.classification, drop_page_style)
                elif result.classification == 'CTR Issue':
                    worksheet1.write(row, 8, result.classification, ctr_issue_style)
                elif result.classification == 'Demand Shift':
                    worksheet1.write(row, 8, result.classification, demand_shift_style)
                else:
                    worksheet1.write(row, 8, result.classification, center_style)
            
            # Sheet 2: Summary
            worksheet2 = workbook.add_sheet('Summary')
            
            worksheet2.write_merge(0, 0, 0, 1, 'Executive Summary', title_style)
            worksheet2.row(1).height = 300
            
            headers2 = ['Metric', 'Value']
            for col, header in enumerate(headers2):
                worksheet2.write(2, col, header, header_style)
            
            worksheet2.col(0).width = 5000
            worksheet2.col(1).width = 3000
            
            summary_stats = [
                ['Pages with Significant Changes', stats['significant_changes']],
                ['Pages with Significant Gain', stats['gain_count']],
                ['Pages with Significant Drop', stats['drop_count']],
                ['Pages with CTR Issues', stats['ctr_issue_count']],
                ['Pages with Demand Shift', stats['demand_shift_count']],
                ['Risk Pages (To Fix)', stats['risk_count']],
                ['Opportunity Pages (To Scale)', stats['opportunity_count']]
            ]
            
            for i, (metric, value) in enumerate(summary_stats, 1):
                row = 2 + i
                worksheet2.write(row, 0, metric, normal_style)
                worksheet2.write(row, 1, value, center_style)
            
            # Save workbook
            workbook.save(str(output_path))
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal generate XLS report: {e}")
            import traceback
            traceback.print_exc()
            return False

    def generate_pdf_report(self, output_path: Path, input_file: str, top_n: int = 50) -> bool:
        """Generate PDF report menggunakan ReportLab"""
        try:
            # Extract only filename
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
            
            elements = []
            stats = self.get_summary_stats()
            
            # Styles
            styles = getSampleStyleSheet()
            
            # Style untuk URL dengan wrap
            url_style = ParagraphStyle(
                'URLStyle',
                parent=styles['Normal'],
                fontSize=8,
                wordWrap='CJK',
                leading=10
            )
            
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#667eea'),
                spaceAfter=20,
                alignment=1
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
            elements.append(Paragraph("Significant Page Change Report", title_style))
            elements.append(Paragraph(f"Page-Level Analysis | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", subtitle_style))
            elements.append(Spacer(1, 0.2*inch))
            
            # Input file info
            elements.append(Paragraph(f"<b>Input File:</b> {input_filename}", styles['Normal']))
            elements.append(Spacer(1, 0.3*inch))
            
            # Top 5 Losing Pages
            if stats['top_losing']:
                elements.append(Paragraph("Top 5 Losing Pages", header_style))
                losing_data = [['Page', 'Status', 'Clicks Δ', 'Impr Δ', 'Pos Δ', 'CTR Δ', 'Classification']]
                for r in stats['top_losing']:
                    status_color = colors.HexColor('#e74c3c')
                    class_color = colors.HexColor('#e74c3c') if r.classification == 'Drop Page' else colors.black
                    losing_data.append([
                        Paragraph(r.page, url_style),
                        Paragraph(f"<font color='{status_color.hexval()}'><b>{r.status}</b></font>", styles['Normal']),
                        f"{r.clicks_change_pct:.1f}%",
                        f"{r.impressions_change_pct:+.1f}%",
                        f"{r.position_change:+.1f}",
                        f"{r.ctr_change:+.2f}%",
                        Paragraph(f"<font color='{class_color.hexval()}'><b>{r.classification}</b></font>", styles['Normal']) if r.classification else "-"
                    ])
                
                losing_table = Table(losing_data, colWidths=[3.0*inch, 0.7*inch, 0.8*inch, 0.8*inch, 0.7*inch, 0.8*inch, 1.2*inch])
                losing_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                ]))
                elements.append(losing_table)
                elements.append(Spacer(1, 0.2*inch))
            
            # Top 5 Winning Pages
            if stats['top_winning']:
                elements.append(Paragraph("Top 5 Winning Pages", header_style))
                winning_data = [['Page', 'Status', 'Clicks Δ', 'Impr Δ', 'Pos Δ', 'CTR Δ', 'Classification']]
                for r in stats['top_winning']:
                    status_color = colors.HexColor('#27ae60')
                    class_color = colors.HexColor('#27ae60') if r.classification == 'Gain Page' else colors.black
                    winning_data.append([
                        Paragraph(r.page, url_style),
                        Paragraph(f"<font color='{status_color.hexval()}'><b>{r.status}</b></font>", styles['Normal']),
                        f"{r.clicks_change_pct:+.1f}%",
                        f"{r.impressions_change_pct:+.1f}%",
                        f"{r.position_change:+.1f}",
                        f"{r.ctr_change:+.2f}%",
                        Paragraph(f"<font color='{class_color.hexval()}'><b>{r.classification}</b></font>", styles['Normal']) if r.classification else "-"
                    ])
                
                winning_table = Table(winning_data, colWidths=[3.0*inch, 0.7*inch, 0.8*inch, 0.8*inch, 0.7*inch, 0.8*inch, 1.2*inch])
                winning_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                ]))
                elements.append(winning_table)
                elements.append(Spacer(1, 0.3*inch))
            
            # Significant Changes Table (All Results)
            elements.append(Paragraph(f"All Significant Page Changes (Top {min(top_n, len(self.results))})", header_style))
            
            table_data = [['Page', 'Status', 'Clicks Δ', 'Impr Δ', 'Pos Δ', 'CTR Δ', 'Classification']]
            
            for result in self.results[:top_n]:
                # Gunakan Paragraph untuk URL agar bisa wrap
                page_paragraph = Paragraph(result.page, url_style)
                
                # Color coding
                status_color = {
                    'GAIN': colors.HexColor('#27ae60'),
                    'DROP': colors.HexColor('#e74c3c'),
                    'STABLE': colors.HexColor('#95a5a6')
                }.get(result.status, colors.black)
                
                classification_colors = {
                    'Gain Page': colors.HexColor('#27ae60'),
                    'Drop Page': colors.HexColor('#e74c3c'),
                    'CTR Issue': colors.HexColor('#f39c12'),
                    'Demand Shift': colors.HexColor('#3498db')
                }
                class_color = classification_colors.get(result.classification, colors.black)
                
                table_data.append([
                    page_paragraph,
                    Paragraph(f"<font color='{status_color.hexval()}'><b>{result.status}</b></font>", styles['Normal']),
                    f"{result.clicks_change_pct:+.1f}%",
                    f"{result.impressions_change_pct:+.1f}%",
                    f"{result.position_change:+.1f}",
                    f"{result.ctr_change:+.2f}%",
                    Paragraph(f"<font color='{class_color.hexval()}'><b>{result.classification}</b></font>", styles['Normal']) if result.classification else "-"
                ])
            
            if len(table_data) > 1:
                # Lebar kolom diadjust - Page lebih lebar untuk wrap
                changes_table = Table(table_data, colWidths=[3.5*inch, 0.7*inch, 0.9*inch, 0.9*inch, 0.7*inch, 0.8*inch, 1.2*inch])
                changes_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                ]))
                elements.append(changes_table)
            else:
                elements.append(Paragraph("No significant changes detected.", styles['Normal']))
            
            elements.append(Spacer(1, 0.3*inch))
            
            # Summary Statistics (SELALU DI AKHIR)
            elements.append(Paragraph("Executive Summary", header_style))
            
            summary_data = [
                ['Metric', 'Value'],
                ['Pages with Significant Changes', str(stats['significant_changes'])],
                ['Pages with Significant Gain', str(stats['gain_count'])],
                ['Pages with Significant Drop', str(stats['drop_count'])],
                ['Pages with CTR Issues', str(stats['ctr_issue_count'])],
                ['Pages with Demand Shift', str(stats['demand_shift_count'])],
                ['Risk Pages (To Fix)', str(stats['risk_count'])],
                ['Opportunity Pages (To Scale)', str(stats['opportunity_count'])]
            ]
            
            summary_table = Table(summary_data, colWidths=[3.5*inch, 1.5*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            elements.append(summary_table)
            
            # Build PDF
            doc.build(elements)
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal generate PDF report: {e}")
            import traceback
            traceback.print_exc()
            return False


def gui_select_file() -> Tuple[Optional[Path], float, int]:
    """GUI untuk memilih 1 file CSV"""
    root = tk.Tk()
    root.title("Significant Change Detector - Input")
    root.geometry("550x380")
    root.resizable(False, False)
    
    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    file_path = tk.StringVar()
    clicks_threshold = tk.DoubleVar(value=30.0)
    top_n = tk.IntVar(value=50)
    
    def browse_file():
        filename = filedialog.askopenfilename(
            title="Select GSC Pages CSV File",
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
    tk.Label(root, text="📊 Significant Change Detector", font=("Arial", 18, "bold"), 
             bg=bg_color, fg="#333").pack(pady=12)
    
    # Description
    tk.Label(root, text="Detect significant changes from GSC Pages export", 
             bg=bg_color, fg="#666", font=("Arial", 10)).pack()
    
    # File input
    frame1 = tk.Frame(root, bg=bg_color)
    frame1.pack(pady=10, padx=30, fill=tk.X)
    tk.Label(frame1, text="GSC File:", bg=bg_color, width=12, anchor="w").pack(side=tk.LEFT)
    tk.Entry(frame1, textvariable=file_path, width=35).pack(side=tk.LEFT, padx=5)
    tk.Button(frame1, text="Browse", command=browse_file).pack(side=tk.LEFT)
    
    # Info text
    frame_info = tk.Frame(root, bg=bg_color)
    frame_info.pack(pady=5, padx=30, fill=tk.X)
    info_text = "Expected format:\n• Top pages\n• Last X days Clicks / Previous X days Clicks\n• Last X days Impressions / Previous X days Impressions\n• etc."
    tk.Label(frame_info, text=info_text, bg=bg_color, fg="#666", 
             font=("Arial", 9), justify=tk.LEFT).pack(anchor=tk.W)
    
    # Settings
    frame2 = tk.Frame(root, bg=bg_color)
    frame2.pack(pady=10, padx=30, fill=tk.X)
    tk.Label(frame2, text="Clicks Threshold (%):", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame2, from_=10, to=100, increment=5, textvariable=clicks_threshold, width=10).pack(side=tk.LEFT, padx=5)
    tk.Label(frame2, text="   Top N:", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame2, from_=10, to=500, increment=10, textvariable=top_n, width=10).pack(side=tk.LEFT, padx=5)
    
    # Buttons
    frame3 = tk.Frame(root, bg=bg_color)
    frame3.pack(pady=15)
    tk.Button(frame3, text="✅ Analyze", command=on_submit, bg="#4CAF50", fg="white", 
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    tk.Button(frame3, text="❌ Cancel", command=on_cancel, bg="#f44336", fg="white",
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    
    root.mainloop()
    
    selected_file = Path(file_path.get()) if file_path.get() else None
    
    return selected_file, clicks_threshold.get(), top_n.get()


def main():
    """Main function"""
    print("\n" + "=" * 60)
    print("     SIGNIFICANT CHANGE DETECTOR")
    print("=" * 60)
    
    # GUI Input
    print("\n[INFO] Opening GUI for file selection...")
    input_file, clicks_threshold, top_n = gui_select_file()
    
    # Check if user cancelled
    if not input_file:
        print("\n[INFO] File selection cancelled. Exiting.")
        sys.exit(0)
    
    print(f"\n[INFO] Input File: {input_file.name}")
    print(f"[INFO] Clicks Threshold: {clicks_threshold}%")
    print(f"[INFO] Top N: {top_n}")
    
    # Initialize detector
    detector = PageChangeDetector(
        clicks_threshold=clicks_threshold,
        impressions_threshold=30.0,
        position_threshold=3.0,
        ctr_threshold=1.5
    )
    
    # Load and analyze data
    print(f"\n[INFO] Loading and analyzing data...")
    if not detector.load_csv(input_file):
        print("\n[ERROR] Failed to load CSV file!")
        sys.exit(1)
    
    if not detector.results:
        print("\n[INFO] No significant changes detected.")
        print("[INFO] Try lowering the threshold values.")
    
    # Generate reports
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    xls_output_path = output_dir / f"significant_change_{timestamp}.xls"
    
    print(f"\n[INFO] Generating XLS report...")
    xls_success = detector.generate_xls_report(xls_output_path, str(input_file), top_n=top_n)
    
    # Generate CSV reports
    print(f"[INFO] Generating CSV reports...")
    detector.generate_csv_reports(output_dir, timestamp)
    
    # Terminal: Summary
    stats = detector.get_summary_stats()
    
    print("\n" + "=" * 60)
    print("              ANALYSIS SUMMARY")
    print("=" * 60)
    print(f"\n📊 Pages with Significant Changes: {stats['significant_changes']}")
    print(f"   • Gain: {stats['gain_count']} | Drop: {stats['drop_count']}")
    print(f"   • CTR Issues: {stats['ctr_issue_count']}")
    print(f"   • Demand Shifts: {stats['demand_shift_count']}")
    print(f"\n🚨 Risk Pages (To Fix): {stats['risk_count']}")
    print(f"💡 Opportunity Pages (To Scale): {stats['opportunity_count']}")
    
    if xls_success:
        print(f"\n📄 XLS Output: {xls_output_path}")
        print("=" * 60)
    else:
        print("\n[ERROR] Failed to generate XLS report!")
        sys.exit(1)


if __name__ == "__main__":
    main()
