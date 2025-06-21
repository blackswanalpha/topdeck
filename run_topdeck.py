#!/usr/bin/env python3
"""
Simplified TopDeck launcher that should work reliably.
"""

import sys
import os
from pathlib import Path

# Add src directory to Python path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def main():
    """Run TopDeck application."""
    try:
        print("Starting TopDeck System Monitor...")
        
        # Import Qt components
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import QTimer
        
        # Create application
        app = QApplication(sys.argv)
        app.setApplicationName("TopDeck")
        app.setApplicationVersion("1.0.0")
        
        print("✓ Qt Application created")
        
        # Import and create main window
        from ui.main_window import MainWindow
        
        print("✓ Importing main window...")
        main_window = MainWindow()
        
        print("✓ Main window created")
        
        # Show the window
        main_window.show()
        
        print("✓ TopDeck window should now be visible")
        print("✓ Use Ctrl+Q to quit or close the window")
        
        # Run the application
        exit_code = app.exec()
        
        print(f"✓ Application exited with code: {exit_code}")
        return exit_code
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        print("Make sure all dependencies are installed: pip install -r requirements.txt")
        return 1
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
