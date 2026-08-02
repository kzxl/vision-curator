"""
app_desktop.py - Entry Point ứng dụng Desktop App (Canon 5D M2 AI Studio)
Khởi chạy giao diện Modular CustomTkinter Desktop UI.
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
