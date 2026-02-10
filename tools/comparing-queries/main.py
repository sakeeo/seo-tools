#!/usr/bin/env python3
"""
Comparing Queries Tool
Membandingkan data query GSC antara dua periode untuk menemukan query baru dengan potensi peningkatan impression
"""

import os
import sys
import csv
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
class QueryData:
    """Data class untuk menyimpan informasi query"""
    query: str
    clicks: int = 0
    impressions: int = 0
    ctr: float = 0.0
    position: float = 0.0


@dataclass
class SEOToolsQuery:
    """Data class untuk menyimpan informasi query dari SEO Tools"""
    keyword: str
    position: float = 0.0
    search_volume: int = 0


@dataclass
class ComparisonResult:
    """Data class untuk hasil perbandingan query"""
    query: str
    clicks_new: int = 0
    impressions_new: int = 0
    ctr_new: float = 0.0
    position_new: float = 0.0
    clicks_old: int = 0
    impressions_old: int = 0
    ctr_old: float = 0.0
    position_old: float = 0.0
    status: str = ""  # "New Query" atau "Improved"
    potential: str = "Low"  # High/Medium/Low
    in_seo_tools: bool = False  # Apakah query sudah ada di SEO Tools
    seo_tools_position: float = 0.0
    search_volume: int = 0


class QueryComparator:
    """Class untuk membandingkan query antara dua periode"""
    
    # Column mappings untuk berbagai format GSC
    COLUMN_MAPPINGS = {
        'query': ['Query', 'Top queries', 'query', 'Keyword', 'Keywords'],
        'clicks': ['Clicks', 'clicks'],
        'impressions': ['Impressions', 'impressions', 'Impr.'],
        'ctr': ['CTR', 'ctr', 'Click-through rate'],
        'position': ['Position', 'position', 'Avg. position']
    }
    
    # Column mappings untuk SEO Tools CSV
    SEO_TOOLS_MAPPINGS = {
        'keyword': ['Keyword', 'Keywords', 'keyword', 'keywords', 'Query', 'query'],
        'position': ['Position', 'position', 'Pos', 'pos', 'Rank', 'rank'],
        'search_volume': ['Search Volume', 'search volume', 'Volume', 'volume', 'SV', 'Vol', 'vol']
    }
    
    def __init__(self, min_impressions: int = 100):
        self.min_impressions = min_impressions
        self.old_queries: Dict[str, QueryData] = {}
        self.new_queries: Dict[str, QueryData] = {}
        self.seo_tools_queries: Dict[str, SEOToolsQuery] = {}
        self.comparison_results: List[ComparisonResult] = []
    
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
    
    def parse_search_volume(self, sv_value) -> int:
        """Parse search volume value"""
        if isinstance(sv_value, int):
            return sv_value
        if isinstance(sv_value, str):
            sv_clean = sv_value.replace(',', '').replace('.', '').strip()
            try:
                return int(sv_clean)
            except ValueError:
                return 0
        return 0
    
    def find_column(self, headers: List[str], column_type: str, mappings: Dict = None) -> Optional[str]:
        """Find actual column name from headers based on column type"""
        if mappings is None:
            mappings = self.COLUMN_MAPPINGS
        
        headers_lower = {h.lower(): h for h in headers}
        for variant in mappings.get(column_type, []):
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
                
                # Check required columns
                required_types = ['query', 'impressions']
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
    
    def load_csv(self, filepath: Path, is_old_period: bool = False) -> bool:
        """Load dan proses data dari CSV file"""
        if not self.validate_csv(filepath):
            return False
        
        queries_dict = self.old_queries if is_old_period else self.new_queries
        queries_dict.clear()
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                # Map header names
                headers = reader.fieldnames
                header_map = {
                    'query': self.find_column(headers, 'query'),
                    'clicks': self.find_column(headers, 'clicks'),
                    'impressions': self.find_column(headers, 'impressions'),
                    'ctr': self.find_column(headers, 'ctr'),
                    'position': self.find_column(headers, 'position')
                }
                
                for row in reader:
                    try:
                        query_text = row.get(header_map['query'], '').strip()
                        if not query_text:
                            continue
                        
                        impressions = self.parse_impressions(row.get(header_map['impressions'], '0'))
                        clicks = self.parse_clicks(row.get(header_map['clicks'], '0')) if header_map['clicks'] else 0
                        ctr = self.parse_ctr(row.get(header_map['ctr'], '0')) if header_map['ctr'] else 0.0
                        position = self.parse_position(row.get(header_map['position'], '0')) if header_map['position'] else 0.0
                        
                        query_data = QueryData(
                            query=query_text,
                            clicks=clicks,
                            impressions=impressions,
                            ctr=ctr,
                            position=position
                        )
                        
                        queries_dict[query_text] = query_data
                        
                    except Exception as e:
                        # Skip rows with errors
                        continue
            
            period_name = "old" if is_old_period else "new"
            print(f"[INFO] Loaded {len(queries_dict)} queries from {period_name} period")
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal memproses file CSV: {e}")
            return False
    
    def load_seo_tools_csv(self, filepath: Path) -> bool:
        """Load dan proses data dari CSV SEO Tools"""
        if not filepath.exists():
            print(f"[ERROR] File SEO Tools tidak ditemukan: {filepath}")
            return False
        
        self.seo_tools_queries.clear()
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames
                
                if not headers:
                    print("[ERROR] File CSV SEO Tools kosong atau tidak memiliki header")
                    return False
                
                # Find columns
                keyword_col = self.find_column(headers, 'keyword', self.SEO_TOOLS_MAPPINGS)
                position_col = self.find_column(headers, 'position', self.SEO_TOOLS_MAPPINGS)
                sv_col = self.find_column(headers, 'search_volume', self.SEO_TOOLS_MAPPINGS)
                
                if not keyword_col:
                    print(f"[ERROR] Kolom Keyword tidak ditemukan di file SEO Tools")
                    print(f"[INFO] Available columns: {', '.join(headers)}")
                    return False
                
                for row in reader:
                    try:
                        keyword_text = row.get(keyword_col, '').strip()
                        if not keyword_text:
                            continue
                        
                        position = self.parse_position(row.get(position_col, '0')) if position_col else 0.0
                        search_volume = self.parse_search_volume(row.get(sv_col, '0')) if sv_col else 0
                        
                        seo_data = SEOToolsQuery(
                            keyword=keyword_text,
                            position=position,
                            search_volume=search_volume
                        )
                        
                        self.seo_tools_queries[keyword_text.lower()] = seo_data
                        
                    except Exception as e:
                        # Skip rows with errors
                        continue
            
            print(f"[INFO] Loaded {len(self.seo_tools_queries)} queries from SEO Tools")
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal memproses file SEO Tools CSV: {e}")
            return False
    
    def check_in_seo_tools(self, query: str) -> Tuple[bool, float, int]:
        """Cek apakah query ada di SEO Tools"""
        query_lower = query.lower()
        if query_lower in self.seo_tools_queries:
            seo_data = self.seo_tools_queries[query_lower]
            return True, seo_data.position, seo_data.search_volume
        return False, 0.0, 0
    
    def determine_potential(self, result: ComparisonResult) -> str:
        """Tentukan tingkat potensi berdasarkan kriteria"""
        # High potential: New query with good impressions and position 5-15
        if result.status == "New Query":
            if result.impressions_new >= 500 and 5 <= result.position_new <= 15:
                return "High"
            elif result.impressions_new >= 200 and 5 <= result.position_new <= 20:
                return "Medium"
            else:
                return "Low"
        
        # For improved queries
        impression_growth = result.impressions_new - result.impressions_old
        if impression_growth >= 1000 and result.position_new <= 15:
            return "High"
        elif impression_growth >= 500:
            return "Medium"
        else:
            return "Low"
    
    def compare_queries(self, filter_by_seo_tools: bool = True) -> List[ComparisonResult]:
        """Bandingkan query antara periode lama dan baru"""
        self.comparison_results = []
        
        # Find new queries and improved queries
        for query_text, new_data in self.new_queries.items():
            result = ComparisonResult(query=query_text)
            result.clicks_new = new_data.clicks
            result.impressions_new = new_data.impressions
            result.ctr_new = new_data.ctr
            result.position_new = new_data.position
            
            # Check if query exists in SEO Tools
            in_seo_tools, seo_pos, sv = self.check_in_seo_tools(query_text)
            result.in_seo_tools = in_seo_tools
            result.seo_tools_position = seo_pos
            result.search_volume = sv
            
            # Skip if query exists in SEO Tools and filter is enabled
            if filter_by_seo_tools and in_seo_tools:
                continue
            
            if query_text in self.old_queries:
                # Query exists in both periods - check if improved
                old_data = self.old_queries[query_text]
                result.clicks_old = old_data.clicks
                result.impressions_old = old_data.impressions
                result.ctr_old = old_data.ctr
                result.position_old = old_data.position
                
                # Mark as improved if impressions increased
                if new_data.impressions > old_data.impressions:
                    result.status = "Improved"
                    result.potential = self.determine_potential(result)
                    self.comparison_results.append(result)
            else:
                # New query - only include if meets minimum impressions
                if new_data.impressions >= self.min_impressions:
                    result.status = "New Query"
                    result.potential = self.determine_potential(result)
                    self.comparison_results.append(result)
        
        # Sort by potential (High > Medium > Low), then by impressions
        potential_order = {"High": 0, "Medium": 1, "Low": 2}
        self.comparison_results.sort(
            key=lambda x: (potential_order.get(x.potential, 3), -x.impressions_new)
        )
        
        return self.comparison_results
    
    def generate_pdf_report(self, output_path: Path, old_file: str, new_file: str, seo_tools_file: str, top_n: int = 50) -> bool:
        """Generate PDF report using ReportLab"""
        try:
            # Extract only filenames
            old_filename = os.path.basename(old_file)
            new_filename = os.path.basename(new_file)
            seo_filename = os.path.basename(seo_tools_file) if seo_tools_file else "Not provided"
            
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
            elements.append(Paragraph("New Potential Queries Report", title_style))
            elements.append(Paragraph(f"Comparing Queries Analysis | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", subtitle_style))
            elements.append(Spacer(1, 0.2*inch))
            
            # Input files info
            elements.append(Paragraph(f"<b>Old Period:</b> {old_filename}", styles['Normal']))
            elements.append(Paragraph(f"<b>New Period:</b> {new_filename}", styles['Normal']))
            elements.append(Paragraph(f"<b>SEO Tools:</b> {seo_filename}", styles['Normal']))
            elements.append(Spacer(1, 0.3*inch))
            
            # New Potential Queries section
            elements.append(Paragraph(f"New Potential Queries (Top {min(top_n, len(self.comparison_results))})", header_style))
            
            # Table data
            table_data = [['Rank', 'Query', 'Status', 'Impr (New)', 'CTR (%)', 'Pos', 'Potential']]
            
            for i, result in enumerate(self.comparison_results[:top_n], 1):
                query_display = result.query[:40] + "..." if len(result.query) > 40 else result.query
                
                # Color coding for potential
                potential_color = {
                    'High': colors.HexColor('#e74c3c'),
                    'Medium': colors.HexColor('#f39c12'),
                    'Low': colors.HexColor('#27ae60')
                }.get(result.potential, colors.black)
                
                # Color coding for status
                status_color = {
                    'New Query': colors.HexColor('#3498db'),
                    'Improved': colors.HexColor('#9b59b6')
                }.get(result.status, colors.black)
                
                table_data.append([
                    str(i),
                    query_display,
                    Paragraph(f"<font color='{status_color.hexval()}'><b>{result.status}</b></font>", styles['Normal']),
                    f"{result.impressions_new:,}",
                    f"{result.ctr_new:.2f}",
                    f"{result.position_new:.1f}",
                    Paragraph(f"<font color='{potential_color.hexval()}'><b>{result.potential}</b></font>", styles['Normal'])
                ])
            
            # Create table
            if len(table_data) > 1:
                queries_table = Table(table_data, colWidths=[0.6*inch, 3.5*inch, 1.2*inch, 1.2*inch, 0.9*inch, 0.7*inch, 1.0*inch])
                queries_table.setStyle(TableStyle([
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
                elements.append(queries_table)
            else:
                elements.append(Paragraph("No new potential queries found.", styles['Normal']))
            
            # Summary Statistics
            elements.append(Spacer(1, 0.3*inch))
            elements.append(Paragraph("Summary Statistics", header_style))
            
            new_queries_count = sum(1 for r in self.comparison_results if r.status == "New Query")
            improved_queries_count = sum(1 for r in self.comparison_results if r.status == "Improved")
            high_potential_count = sum(1 for r in self.comparison_results if r.potential == "High")
            
            summary_data = [
                ['Metric', 'Value'],
                ['Total New Queries (Not in SEO Tools)', str(new_queries_count)],
                ['Total Improved Queries', str(improved_queries_count)],
                ['High Potential Queries', str(high_potential_count)],
                ['Total Queries Analyzed (New Period)', str(len(self.new_queries))],
                ['Total Queries Analyzed (Old Period)', str(len(self.old_queries))],
                ['Total Queries in SEO Tools', str(len(self.seo_tools_queries))]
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

    def generate_xls_report(self, output_path: Path, old_file: str, new_file: str, seo_tools_file: str, top_n: int = 50) -> bool:
        """Generate XLS report using xlwt"""
        if not XLS_SUPPORT:
            print("[WARNING] xlwt not installed. Run: pip install xlwt")
            return False
        
        try:
            # Extract only filenames
            old_filename = os.path.basename(old_file)
            new_filename = os.path.basename(new_file)
            seo_filename = os.path.basename(seo_tools_file) if seo_tools_file else "Not provided"
            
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
            
            # Status styles
            new_query_style = xlwt.easyxf(
                'font: bold 1, colour blue;'
                'align: vert centre, horiz centre;'
                'borders: left thin, right thin, top thin, bottom thin;'
            )
            improved_style = xlwt.easyxf(
                'font: bold 1, colour purple;'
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
            
            # Sheet 1: New Potential Queries
            worksheet1 = workbook.add_sheet('New Potential Queries')
            
            # Title row
            worksheet1.write_merge(0, 0, 0, 7, 'New Potential Queries Report', title_style)
            worksheet1.write_merge(1, 1, 0, 7, 
                f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", 
                subtitle_style)
            worksheet1.write_merge(2, 2, 0, 7, f"Old: {old_filename} | New: {new_filename}", info_style)
            worksheet1.write_merge(3, 3, 0, 7, f"SEO Tools: {seo_filename}", info_style)
            
            worksheet1.row(4).height = 300
            
            # Header row
            headers = ['Rank', 'Query', 'Status', 'Impr (New)', 'CTR (%)', 'Pos', 'Potential', 'Clicks']
            for col, header in enumerate(headers):
                worksheet1.write(5, col, header, header_style)
            
            # Set column widths
            worksheet1.col(0).width = 1200  # Rank
            worksheet1.col(1).width = 10000  # Query
            worksheet1.col(2).width = 2200  # Status
            worksheet1.col(3).width = 2200  # Impressions
            worksheet1.col(4).width = 1500  # CTR
            worksheet1.col(5).width = 1200  # Position
            worksheet1.col(6).width = 2000  # Potential
            worksheet1.col(7).width = 1500  # Clicks
            
            # Data rows
            for i, result in enumerate(self.comparison_results[:top_n], 1):
                row = 5 + i
                worksheet1.write(row, 0, i, center_style)
                worksheet1.write(row, 1, result.query, normal_style)
                
                # Status with color
                if result.status == 'New Query':
                    worksheet1.write(row, 2, result.status, new_query_style)
                else:
                    worksheet1.write(row, 2, result.status, improved_style)
                
                worksheet1.write(row, 3, result.impressions_new, center_style)
                worksheet1.write(row, 4, f"{result.ctr_new:.2f}", center_style)
                worksheet1.write(row, 5, f"{result.position_new:.1f}", center_style)
                
                # Potential with color
                if result.potential == 'High':
                    worksheet1.write(row, 6, result.potential, high_style)
                elif result.potential == 'Medium':
                    worksheet1.write(row, 6, result.potential, medium_style)
                else:
                    worksheet1.write(row, 6, result.potential, low_style)
                
                worksheet1.write(row, 7, result.clicks_new, center_style)
            
            # Sheet 2: All Queries Comparison
            worksheet2 = workbook.add_sheet('All Queries Comparison')
            
            worksheet2.write_merge(0, 0, 0, 10, 'All Queries Comparison', title_style)
            worksheet2.row(1).height = 300
            
            headers2 = ['Query', 'Status', 'Impr (Old)', 'Impr (New)', 'Clicks (Old)', 'Clicks (New)', 
                       'CTR (Old)', 'CTR (New)', 'Pos (Old)', 'Pos (New)', 'Potential']
            for col, header in enumerate(headers2):
                worksheet2.write(2, col, header, header_style)
            
            # Set column widths
            worksheet2.col(0).width = 10000  # Query
            worksheet2.col(1).width = 2200  # Status
            worksheet2.col(2).width = 1800  # Impr Old
            worksheet2.col(3).width = 1800  # Impr New
            worksheet2.col(4).width = 1800  # Clicks Old
            worksheet2.col(5).width = 1800  # Clicks New
            worksheet2.col(6).width = 1500  # CTR Old
            worksheet2.col(7).width = 1500  # CTR New
            worksheet2.col(8).width = 1500  # Pos Old
            worksheet2.col(9).width = 1500  # Pos New
            worksheet2.col(10).width = 2000  # Potential
            
            for i, result in enumerate(self.comparison_results, 1):
                row = 2 + i
                worksheet2.write(row, 0, result.query, normal_style)
                
                if result.status == 'New Query':
                    worksheet2.write(row, 1, result.status, new_query_style)
                else:
                    worksheet2.write(row, 1, result.status, improved_style)
                
                worksheet2.write(row, 2, result.impressions_old, center_style)
                worksheet2.write(row, 3, result.impressions_new, center_style)
                worksheet2.write(row, 4, result.clicks_old, center_style)
                worksheet2.write(row, 5, result.clicks_new, center_style)
                worksheet2.write(row, 6, f"{result.ctr_old:.2f}", center_style)
                worksheet2.write(row, 7, f"{result.ctr_new:.2f}", center_style)
                worksheet2.write(row, 8, f"{result.position_old:.1f}", center_style)
                worksheet2.write(row, 9, f"{result.position_new:.1f}", center_style)
                
                if result.potential == 'High':
                    worksheet2.write(row, 10, result.potential, high_style)
                elif result.potential == 'Medium':
                    worksheet2.write(row, 10, result.potential, medium_style)
                else:
                    worksheet2.write(row, 10, result.potential, low_style)
            
            # Sheet 3: Summary Statistics
            worksheet3 = workbook.add_sheet('Summary Statistics')
            
            worksheet3.write_merge(0, 0, 0, 1, 'Summary Statistics', title_style)
            worksheet3.row(1).height = 300
            
            headers3 = ['Metric', 'Value']
            for col, header in enumerate(headers3):
                worksheet3.write(2, col, header, header_style)
            
            worksheet3.col(0).width = 5000
            worksheet3.col(1).width = 3000
            
            new_queries_count = sum(1 for r in self.comparison_results if r.status == "New Query")
            improved_queries_count = sum(1 for r in self.comparison_results if r.status == "Improved")
            high_potential_count = sum(1 for r in self.comparison_results if r.potential == "High")
            medium_potential_count = sum(1 for r in self.comparison_results if r.potential == "Medium")
            low_potential_count = sum(1 for r in self.comparison_results if r.potential == "Low")
            
            summary_stats = [
                ['Total New Queries (Not in SEO Tools)', new_queries_count],
                ['Total Improved Queries', improved_queries_count],
                ['High Potential Queries', high_potential_count],
                ['Medium Potential Queries', medium_potential_count],
                ['Low Potential Queries', low_potential_count],
                ['Total Potential Queries', len(self.comparison_results)],
                ['Total Queries Analyzed (New Period)', len(self.new_queries)],
                ['Total Queries Analyzed (Old Period)', len(self.old_queries)],
                ['Total Queries in SEO Tools', len(self.seo_tools_queries)]
            ]
            
            for i, (metric, value) in enumerate(summary_stats, 1):
                row = 2 + i
                worksheet3.write(row, 0, metric, normal_style)
                worksheet3.write(row, 1, value, center_style)
            
            # Save workbook
            workbook.save(str(output_path))
            return True
            
        except Exception as e:
            print(f"[ERROR] Gagal generate XLS report: {e}")
            import traceback
            traceback.print_exc()
            return False


def gui_select_files() -> Tuple[Optional[Path], Optional[Path], Optional[Path], int, int]:
    """GUI untuk memilih 3 file CSV (Old Period, New Period, SEO Tools)"""
    root = tk.Tk()
    root.title("Comparing Queries Tool - Input")
    root.geometry("650x450")
    root.resizable(False, False)
    
    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    old_file_path = tk.StringVar()
    new_file_path = tk.StringVar()
    seo_tools_path = tk.StringVar()
    min_impressions = tk.IntVar(value=100)
    top_n = tk.IntVar(value=50)
    
    def browse_old_file():
        filename = filedialog.askopenfilename(
            title="Select Old Period CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            old_file_path.set(filename)
    
    def browse_new_file():
        filename = filedialog.askopenfilename(
            title="Select New Period CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            new_file_path.set(filename)
    
    def browse_seo_tools():
        filename = filedialog.askopenfilename(
            title="Select SEO Tools CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            seo_tools_path.set(filename)
    
    def on_submit():
        if not old_file_path.get():
            messagebox.showerror("Error", "Please select Old Period CSV file!")
            return
        if not new_file_path.get():
            messagebox.showerror("Error", "Please select New Period CSV file!")
            return
        root.destroy()
    
    def on_cancel():
        old_file_path.set("")
        new_file_path.set("")
        seo_tools_path.set("")
        root.destroy()
    
    # Style
    bg_color = "#f0f0f0"
    root.configure(bg=bg_color)
    
    # Title
    tk.Label(root, text="📊 Comparing Queries Tool", font=("Arial", 18, "bold"), 
             bg=bg_color, fg="#333").pack(pady=12)
    
    # Old Period file input
    frame1 = tk.Frame(root, bg=bg_color)
    frame1.pack(pady=6, padx=30, fill=tk.X)
    tk.Label(frame1, text="Old Period:", bg=bg_color, width=15, anchor="w").pack(side=tk.LEFT)
    tk.Entry(frame1, textvariable=old_file_path, width=40).pack(side=tk.LEFT, padx=5)
    tk.Button(frame1, text="Browse", command=browse_old_file).pack(side=tk.LEFT)
    
    # New Period file input
    frame2 = tk.Frame(root, bg=bg_color)
    frame2.pack(pady=6, padx=30, fill=tk.X)
    tk.Label(frame2, text="New Period:", bg=bg_color, width=15, anchor="w").pack(side=tk.LEFT)
    tk.Entry(frame2, textvariable=new_file_path, width=40).pack(side=tk.LEFT, padx=5)
    tk.Button(frame2, text="Browse", command=browse_new_file).pack(side=tk.LEFT)
    
    # SEO Tools file input (optional)
    frame3 = tk.Frame(root, bg=bg_color)
    frame3.pack(pady=6, padx=30, fill=tk.X)
    tk.Label(frame3, text="SEO Tools List:", bg=bg_color, width=15, anchor="w").pack(side=tk.LEFT)
    tk.Entry(frame3, textvariable=seo_tools_path, width=40).pack(side=tk.LEFT, padx=5)
    tk.Button(frame3, text="Browse", command=browse_seo_tools).pack(side=tk.LEFT)
    
    # Settings
    frame4 = tk.Frame(root, bg=bg_color)
    frame4.pack(pady=12, padx=30, fill=tk.X)
    tk.Label(frame4, text="Min Impressions:", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame4, from_=10, to=1000, increment=10, textvariable=min_impressions, width=10).pack(side=tk.LEFT, padx=5)
    tk.Label(frame4, text="   Top N:", bg=bg_color).pack(side=tk.LEFT)
    tk.Spinbox(frame4, from_=10, to=500, increment=10, textvariable=top_n, width=10).pack(side=tk.LEFT, padx=5)
    
    # Description
    frame_desc = tk.Frame(root, bg=bg_color)
    frame_desc.pack(pady=8, padx=30, fill=tk.X)
    desc_text = "Tool ini membandingkan query dari dua periode GSC\nuntuk menemukan query baru yang BELUM ADA di SEO Tools."
    tk.Label(frame_desc, text=desc_text, bg=bg_color, fg="#666", 
             font=("Arial", 9), justify=tk.CENTER).pack()
    
    # Buttons
    frame5 = tk.Frame(root, bg=bg_color)
    frame5.pack(pady=15)
    tk.Button(frame5, text="✅ Process", command=on_submit, bg="#4CAF50", fg="white", 
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    tk.Button(frame5, text="❌ Cancel", command=on_cancel, bg="#f44336", fg="white",
              font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=10)
    
    root.mainloop()
    
    old_file = Path(old_file_path.get()) if old_file_path.get() else None
    new_file = Path(new_file_path.get()) if new_file_path.get() else None
    seo_tools_file = Path(seo_tools_path.get()) if seo_tools_path.get() else None
    
    return old_file, new_file, seo_tools_file, min_impressions.get(), top_n.get()


def main():
    """Main function"""
    print("\n" + "=" * 60)
    print("     COMPARING QUERIES TOOL")
    print("=" * 60)
    
    # GUI Input - Three files
    print("\n[INFO] Opening GUI for file selection...")
    old_file, new_file, seo_tools_file, min_impressions, top_n = gui_select_files()
    
    # Check if user cancelled
    if not old_file or not new_file:
        print("\n[INFO] File selection cancelled. Exiting.")
        sys.exit(0)
    
    print(f"\n[INFO] Old Period File: {old_file.name}")
    print(f"[INFO] New Period File: {new_file.name}")
    if seo_tools_file:
        print(f"[INFO] SEO Tools File: {seo_tools_file.name}")
    else:
        print(f"[INFO] SEO Tools File: Not provided")
    print(f"[INFO] Minimum Impressions: {min_impressions}")
    print(f"[INFO] Top N: {top_n}")
    
    # Initialize comparator
    comparator = QueryComparator(min_impressions=min_impressions)
    
    # Load old period data
    print(f"\n[INFO] Loading old period data...")
    if not comparator.load_csv(old_file, is_old_period=True):
        print("\n[ERROR] Failed to load old period CSV file!")
        sys.exit(1)
    
    # Load new period data
    print(f"[INFO] Loading new period data...")
    if not comparator.load_csv(new_file, is_old_period=False):
        print("\n[ERROR] Failed to load new period CSV file!")
        sys.exit(1)
    
    # Load SEO Tools data (optional)
    if seo_tools_file:
        print(f"[INFO] Loading SEO Tools data...")
        if not comparator.load_seo_tools_csv(seo_tools_file):
            print("\n[WARNING] Failed to load SEO Tools CSV file! Continuing without SEO Tools filter.")
    
    if not comparator.old_queries or not comparator.new_queries:
        print("\n[ERROR] No queries found in input files!")
        sys.exit(1)
    
    # Compare queries
    print(f"\n[INFO] Comparing queries...")
    filter_by_seo_tools = len(comparator.seo_tools_queries) > 0
    if filter_by_seo_tools:
        print(f"[INFO] Filtering out queries that already exist in SEO Tools...")
    results = comparator.compare_queries(filter_by_seo_tools=filter_by_seo_tools)
    
    if not results:
        print("\n[WARNING] No new potential queries found!")
        print("[INFO] This could mean:")
        print("  - No new queries in the new period")
        print("  - All new queries have impressions below the minimum threshold")
        if filter_by_seo_tools:
            print("  - All new queries already exist in SEO Tools list")
        print(f"  - Try lowering the minimum impressions threshold (current: {min_impressions})")
    
    # Generate reports
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    xls_output_path = output_dir / f"new_potential_queries_{timestamp}.xls"
    
    print(f"\n[INFO] Generating XLS report...")
    
    seo_tools_path_str = str(seo_tools_file) if seo_tools_file else ""
    xls_success = comparator.generate_xls_report(xls_output_path, str(old_file), str(new_file), seo_tools_path_str, top_n=top_n)
    
    # Terminal: Summary only
    print("\n" + "=" * 60)
    print("              ANALYSIS SUMMARY")
    print("=" * 60)
    print(f"\n📊 Found {len(results)} new potential queries")
    if filter_by_seo_tools:
        print(f"   (Filtered: Queries already in SEO Tools are excluded)")
    high_count = sum(1 for r in results if r.potential == "High")
    medium_count = sum(1 for r in results if r.potential == "Medium")
    low_count = sum(1 for r in results if r.potential == "Low")
    print(f"   • High Potential: {high_count}")
    print(f"   • Medium Potential: {medium_count}")
    print(f"   • Low Potential: {low_count}")
    
    if xls_success:
        print(f"\n📄 XLS Output: {xls_output_path}")
        print("=" * 60)
    else:
        print("\n[ERROR] Failed to generate XLS report!")
        sys.exit(1)


if __name__ == "__main__":
    main()
