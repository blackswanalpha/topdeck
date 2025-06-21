#!/usr/bin/env python3
"""
Demo script for TopDeck splash screen.

This script demonstrates the splash screen functionality without
launching the full TopDeck application.
"""

import sys
import time
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def main():
    """Run splash screen demo."""
    try:
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import QTimer
        from ui.splash_screen import create_splash_screen
        
        print("TopDeck Splash Screen Demo")
        print("=" * 30)
        print("Starting splash screen demonstration...")
        
        # Create Qt application
        app = QApplication(sys.argv)
        
        # Create splash screen
        splash = create_splash_screen()
        
        # Show splash screen with fade-in
        splash.show_with_fade()
        
        # Simulate loading process
        loading_stages = [
            (10, "Initializing application..."),
            (20, "Loading configuration..."),
            (30, "Checking dependencies..."),
            (40, "Setting up directories..."),
            (50, "Loading styles..."),
            (60, "Creating components..."),
            (70, "Initializing services..."),
            (80, "Setting up UI..."),
            (90, "Finalizing setup..."),
            (100, "Ready!")
        ]
        
        def update_progress(stage_index=0):
            """Update progress through loading stages."""
            if stage_index < len(loading_stages):
                progress, message = loading_stages[stage_index]
                splash.update_progress(progress, message)
                print(f"Progress: {progress}% - {message}")
                
                # Schedule next update
                QTimer.singleShot(500, lambda: update_progress(stage_index + 1))
            else:
                # Loading complete, hide splash screen
                print("Loading complete! Hiding splash screen...")
                QTimer.singleShot(1000, splash.hide_with_fade)
                
                # Exit after splash screen is hidden
                QTimer.singleShot(2000, app.quit)
        
        # Start the loading simulation
        QTimer.singleShot(1000, update_progress)
        
        print("Splash screen shown. Watch for the loading progress...")
        print("The demo will automatically close when complete.")
        
        # Run the application
        return app.exec()
        
    except ImportError as e:
        print(f"Import error: {e}")
        print("Make sure PyQt6 is installed: pip install PyQt6")
        return 1
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
