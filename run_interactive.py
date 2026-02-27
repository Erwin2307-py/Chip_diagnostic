#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Interaktives Menue"""

import sys
from pathlib import Path
from genome_studio_complete import GenomeStudioPipeline
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def print_menu():
    print("\n" + "="*60)
    print("  GENOME STUDIO ALTERNATIVE")
    print("="*60)
    print("\n1) SNP-Analyse mit mepylome")
    print("2) SNP-Analyse mit methylprep")
    print("3) Komplette Pipeline")
    print("4) Info")
    print("5) Beenden")

def get_paths():
    print("\n--- Konfiguration ---")
    idat = input("IDAT-Verzeichnis [/data/idats]: ").strip() or "/data/idats"
    output = input("Output-Verzeichnis [/data/output]: ").strip() or "/data/output"
    return idat, output

def run_analysis(tool, full=False):
    idat, output = get_paths()
    pipeline = GenomeStudioPipeline(idat, output, tool)
    
    if full:
        success = pipeline.run_full_pipeline()
    else:
        success = pipeline.analyze_snps() is not None
    
    print("\n" + ("Erfolgreich!" if success else "Fehlgeschlagen!"))

def show_info():
    print("\n--- System-Info ---")
    print("Tools: mepylome, methylprep, numpy, pandas")
    print("IDAT-Format: *_Grn.idat und *_Red.idat")
    input("\nEnter...")

def main():
    while True:
        print_menu()
        choice = input("\nWaehle [1-5]: ").strip()
        
        try:
            if choice == '1':
                run_analysis('mepylome')
            elif choice == '2':
                run_analysis('methylprep')
            elif choice == '3':
                tool = input("Tool (1=mepylome, 2=methylprep) [1]: ").strip() or "1"
                run_analysis('mepylome' if tool == '1' else 'methylprep', full=True)
            elif choice == '4':
                show_info()
            elif choice == '5':
                print("\nAuf Wiedersehen!")
                break
            else:
                print("\nUngueltige Auswahl!")
        except KeyboardInterrupt:
            print("\n\nUnterbrochen")
            break
        except Exception as e:
            print(f"\nFehler: {e}")

if __name__ == "__main__":
    main()
