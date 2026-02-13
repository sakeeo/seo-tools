#!/usr/bin/env python3
"""
SEO Tools - Main Menu
Program utama untuk menjalankan berbagai tools SEO
"""

import subprocess
import sys
from pathlib import Path


def show_menu():
    """Menampilkan menu utama"""
    print("\n" + "=" * 50)
    print("           SEO TOOLS - MAIN MENU")
    print("=" * 50)
    print("\nPilih tools yang ingin dijalankan:")
    print("  1. High-Potential Queries Tool")
    print("  2. Comparing Queries Tool")
    print("  3. Keyword Roadmap Generator")
    print("  4. Pages with High Impression Low CTR Tool")
    print("  5. Significant Change Detector")
    print("  6. Identify Declining Page Traffic Tool")
    print("  7. Keluar")
    print("\n" + "=" * 50)


def run_high_potential_queries_tool():
    """Menjalankan High-Potential Queries Tool"""
    tool_path = Path(__file__).parent / "tools" / "high-potential-queries" / "main.py"
    
    if not tool_path.exists():
        print(f"\n[ERROR] File tidak ditemukan: {tool_path}")
        return
    
    print("\n" + "-" * 50)
    print("Memulai High-Potential Queries Tool...")
    print("-" * 50 + "\n")
    
    try:
        # Jalankan tool sebagai subprocess, inherit stdin untuk GUI
        result = subprocess.run(
            [sys.executable, str(tool_path)],
            cwd=str(tool_path.parent),
            stdin=sys.stdin
        )
        return result.returncode
    except Exception as e:
        print(f"\n[ERROR] Gagal menjalankan tool: {e}")
        return 1


def run_comparing_queries_tool():
    """Menjalankan Comparing Queries Tool"""
    tool_path = Path(__file__).parent / "tools" / "comparing-queries" / "main.py"
    
    if not tool_path.exists():
        print(f"\n[ERROR] File tidak ditemukan: {tool_path}")
        return
    
    print("\n" + "-" * 50)
    print("Memulai Comparing Queries Tool...")
    print("-" * 50 + "\n")
    
    try:
        # Jalankan tool sebagai subprocess, inherit stdin untuk GUI
        result = subprocess.run(
            [sys.executable, str(tool_path)],
            cwd=str(tool_path.parent),
            stdin=sys.stdin
        )
        return result.returncode
    except Exception as e:
        print(f"\n[ERROR] Gagal menjalankan tool: {e}")
        return 1


def run_keyword_roadmap_generator():
    """Menjalankan Keyword Roadmap Generator Tool"""
    tool_path = Path(__file__).parent / "tools" / "keyword-roadmap-generator" / "main.py"
    
    if not tool_path.exists():
        print(f"\n[ERROR] File tidak ditemukan: {tool_path}")
        return
    
    print("\n" + "-" * 50)
    print("Memulai Keyword Roadmap Generator...")
    print("-" * 50 + "\n")
    
    try:
        # Jalankan tool sebagai subprocess, inherit stdin untuk GUI
        result = subprocess.run(
            [sys.executable, str(tool_path)],
            cwd=str(tool_path.parent),
            stdin=sys.stdin
        )
        return result.returncode
    except Exception as e:
        print(f"\n[ERROR] Gagal menjalankan tool: {e}")
        return 1


def run_pages_high_impression_low_ctr_tool():
    """Menjalankan Pages with High Impression Low CTR Tool"""
    tool_path = Path(__file__).parent / "tools" / "page-with-hight-impression-low-ctr" / "main.py"
    
    if not tool_path.exists():
        print(f"\n[ERROR] File tidak ditemukan: {tool_path}")
        return
    
    print("\n" + "-" * 50)
    print("Memulai Pages with High Impression Low CTR Tool...")
    print("-" * 50 + "\n")
    
    try:
        # Jalankan tool sebagai subprocess, inherit stdin untuk GUI
        result = subprocess.run(
            [sys.executable, str(tool_path)],
            cwd=str(tool_path.parent),
            stdin=sys.stdin
        )
        return result.returncode
    except Exception as e:
        print(f"\n[ERROR] Gagal menjalankan tool: {e}")
        return 1


def run_significant_change_detector_tool():
    """Menjalankan Significant Change Detector Tool"""
    tool_path = Path(__file__).parent / "tools" / "significant-change-detector" / "main.py"
    
    if not tool_path.exists():
        print(f"\n[ERROR] File tidak ditemukan: {tool_path}")
        return
    
    print("\n" + "-" * 50)
    print("Memulai Significant Change Detector Tool...")
    print("-" * 50 + "\n")
    
    try:
        # Jalankan tool sebagai subprocess, inherit stdin untuk GUI
        result = subprocess.run(
            [sys.executable, str(tool_path)],
            cwd=str(tool_path.parent),
            stdin=sys.stdin
        )
        return result.returncode
    except Exception as e:
        print(f"\n[ERROR] Gagal menjalankan tool: {e}")
        return 1


def run_identify_declining_page_traffic_tool():
    """Menjalankan Identify Declining Page Traffic Tool"""
    tool_path = Path(__file__).parent / "tools" / "Identify-declining-page-traffic" / "main.py"
    
    if not tool_path.exists():
        print(f"\n[ERROR] File tidak ditemukan: {tool_path}")
        return
    
    print("\n" + "-" * 50)
    print("Memulai Identify Declining Page Traffic Tool...")
    print("-" * 50 + "\n")
    
    try:
        result = subprocess.run(
            [sys.executable, str(tool_path)],
            cwd=str(tool_path.parent),
            stdin=sys.stdin
        )
        return result.returncode
    except Exception as e:
        print(f"\n[ERROR] Gagal menjalankan tool: {e}")
        return 1


def main():
    """Fungsi utama"""
    while True:
        show_menu()
        
        try:
            choice = input("\nMasukkan pilihan (1-7): ").strip()
        except KeyboardInterrupt:
            print("\n\nKeluar dari program.")
            sys.exit(0)
        
        if choice == "1":
            run_high_potential_queries_tool()
        elif choice == "2":
            run_comparing_queries_tool()
        elif choice == "3":
            run_keyword_roadmap_generator()
        elif choice == "4":
            run_pages_high_impression_low_ctr_tool()
        elif choice == "5":
            run_significant_change_detector_tool()
        elif choice == "6":
            run_identify_declining_page_traffic_tool()
        elif choice == "7":
            print("\nTerima kasih! Sampai jumpa.")
            sys.exit(0)
        else:
            print("\n[ERROR] Pilihan tidak valid. Silakan pilih 1-7.")
        
        # Tunggu user menekan Enter sebelum kembali ke menu
        try:
            input("\nTekan Enter untuk kembali ke menu...")
        except KeyboardInterrupt:
            print("\n\nKeluar dari program.")
            sys.exit(0)


if __name__ == "__main__":
    main()
