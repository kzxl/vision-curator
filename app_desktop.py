"""
app_desktop.py - Entry point for the VisionCurator AI desktop studio (CustomTkinter UI).
Launches the modular CustomTkinter desktop UI.
"""

import sys
import os

# Đảm bảo UTF-8 encoding cho Windows stdout/stderr
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Đảm bảo đường dẫn gốc được thêm vào sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.gui.main_window import MainWindow

if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
