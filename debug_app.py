#!/usr/bin/env python3
"""Debug version of TopDeck to identify issues."""

import sys
import os

# Add src to path
sys.path.insert(0, 'src')

def test_gui_creation():
    """Test GUI creation step by step."""
    print("Testing GUI creation...")
    
    try:
        print("1. Importing PyQt6...")
        from PyQt6.QtWidgets import QApplication, QMainWindow, QLabel
        from PyQt6.QtCore import Qt
        print("✓ PyQt6 imported")
        
        print("2. Creating QApplication...")
        app = QApplication(sys.argv)
        print("✓ QApplication created")
        
        print("3. Creating simple window...")
        window = QMainWindow()
        window.setWindowTitle("Test Window")
        window.resize(400, 300)
        
        label = QLabel("Hello TopDeck!")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        window.setCentralWidget(label)
        print("✓ Simple window created")
        
        print("4. Testing TopDeck imports...")
        from core.config_manager import config
        from core.logger import get_logger
        print("✓ Core imports successful")
        
        print("5. Testing service imports...")
        from services.disk_service import DiskService
        from services.process_service import ProcessService
        print("✓ Service imports successful")
        
        print("6. Testing UI imports...")
        from ui.sidebar import Sidebar
        print("✓ Sidebar import successful")
        
        from ui.views.base_view import BaseView
        print("✓ BaseView import successful")
        
        from ui.views.home_view import HomeView
        print("✓ HomeView import successful")
        
        print("7. Creating TopDeck main window...")
        from ui.main_window import MainWindow
        main_window = MainWindow()
        print("✓ MainWindow created")
        
        print("8. Showing window...")
        main_window.show()
        print("✓ Window shown")
        
        print("9. Running event loop for 2 seconds...")
        from PyQt6.QtCore import QTimer
        timer = QTimer()
        timer.singleShot(2000, app.quit)
        
        result = app.exec()
        print(f"✓ Event loop completed with result: {result}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run debug test."""
    print("TopDeck Debug Test")
    print("=" * 40)
    
    if test_gui_creation():
        print("\n✓ GUI creation test passed!")
        return 0
    else:
        print("\n✗ GUI creation test failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
