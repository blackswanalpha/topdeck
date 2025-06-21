#!/usr/bin/env python3
"""
TopDeck - Linux Desktop System Monitor

A comprehensive system monitoring application built with PyQt6.
"""

import sys
import os
import signal
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon

# Add src directory to Python path
src_dir = Path(__file__).parent
sys.path.insert(0, str(src_dir))

from core.logger import get_logger
from core.config_manager import config
from ui.main_window import MainWindow
from ui.splash_screen import create_splash_screen


class TopDeckApplication:
    """Main application class for TopDeck."""
    
    def __init__(self):
        """Initialize the application."""
        self.logger = get_logger("TopDeckApplication")
        self.app = None
        self.main_window = None
        self.splash_screen = None

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle system signals for graceful shutdown.
        
        Args:
            signum: Signal number
            frame: Current stack frame
        """
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        if self.app:
            self.app.quit()
    
    def _setup_application(self) -> QApplication:
        """Setup the Qt application.
        
        Returns:
            QApplication instance
        """
        app = QApplication(sys.argv)
        
        # Set application properties
        app.setApplicationName("TopDeck")
        app.setApplicationVersion(config.get('app.version', '1.0.0'))
        app.setOrganizationName("TopDeck")
        app.setOrganizationDomain("topdeck.local")
        
        # Set application icon (if available)
        icon_path = src_dir / "resources" / "icons" / "app.png"
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
        
        # High DPI scaling is enabled by default in PyQt6
        
        return app
    
    def _check_dependencies(self) -> bool:
        """Check if all required dependencies are available.
        
        Returns:
            True if all dependencies are available, False otherwise
        """
        missing_deps = []
        
        try:
            import psutil
        except ImportError:
            missing_deps.append("psutil")
        
        try:
            import PyQt6
        except ImportError:
            missing_deps.append("PyQt6")
        
        if missing_deps:
            error_msg = f"Missing required dependencies: {', '.join(missing_deps)}\n"
            error_msg += "Please install them using: pip install -r requirements.txt"
            
            if self.app:
                QMessageBox.critical(None, "Missing Dependencies", error_msg)
            else:
                print(f"Error: {error_msg}")
            
            return False
        
        return True
    
    def _check_platform(self) -> bool:
        """Check if running on a supported platform.
        
        Returns:
            True if platform is supported, False otherwise
        """
        if sys.platform != "linux":
            error_msg = "TopDeck is designed for Linux systems only."
            
            if self.app:
                QMessageBox.warning(None, "Unsupported Platform", error_msg)
            else:
                print(f"Warning: {error_msg}")
            
            # Don't exit on non-Linux, just warn
            return True
        
        return True
    
    def _setup_directories(self) -> None:
        """Setup required application directories."""
        # Get paths from config
        db_path = config.get('database.path', '~/.local/share/topdeck/notes.db')
        log_path = config.get('logging.file', '~/.cache/topdeck/logs/app.log')
        
        # Expand paths
        db_path = config.expand_path(db_path)
        log_path = config.expand_path(log_path)
        
        # Create directories
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Plugin directories
        plugin_paths = config.get('plugins.paths', [])
        for plugin_path in plugin_paths:
            expanded_path = config.expand_path(plugin_path)
            Path(expanded_path).mkdir(parents=True, exist_ok=True)
    
    def _load_styles(self) -> None:
        """Load application stylesheets."""
        style_path = src_dir / "resources" / "styles" / "main.qss"

        if style_path.exists():
            try:
                with open(style_path, 'r') as f:
                    stylesheet = f.read()
                self.app.setStyleSheet(stylesheet)
                self.logger.info("Loaded application stylesheet")
            except Exception as e:
                self.logger.warning(f"Failed to load stylesheet: {e}")

    def _create_splash_screen(self) -> None:
        """Create and show the splash screen."""
        if not config.get('app.splash.enabled', True):
            return

        try:
            self.splash_screen = create_splash_screen()
            self.splash_screen.show_with_fade()
            self.logger.info("Splash screen created and shown")
        except Exception as e:
            self.logger.warning(f"Failed to create splash screen: {e}")

    def _update_splash_progress(self, progress: int, message: str) -> None:
        """Update splash screen progress.

        Args:
            progress: Progress percentage (0-100)
            message: Status message
        """
        if self.splash_screen:
            self.splash_screen.update_progress(progress, message)

    def _hide_splash_screen(self) -> None:
        """Hide the splash screen."""
        if self.splash_screen:
            self.splash_screen.hide_with_fade()
            self.splash_screen = None

    def _finish_startup(self) -> None:
        """Finish the application startup process."""
        # Complete progress
        self._update_splash_progress(100, "TopDeck is ready to monitor everything!")

        # Show main window
        if self.main_window:
            self.main_window.show()

        # Hide splash screen after a short delay
        QTimer.singleShot(800, self._hide_splash_screen)
    
    def run(self) -> int:
        """Run the application.

        Returns:
            Exit code
        """
        try:
            # Setup Qt application
            self.app = self._setup_application()
            self._update_splash_progress(10, "Convincing Qt to cooperate...")

            # Create and show splash screen
            self._create_splash_screen()
            self._update_splash_progress(20, "Checking if dependencies are still friends...")

            # Check dependencies and platform
            if not self._check_dependencies():
                return 1

            self._update_splash_progress(30, "Verifying this isn't Windows (phew!)...")
            if not self._check_platform():
                return 1

            # Setup directories
            self._update_splash_progress(40, "Creating secret hideouts for data...")
            self._setup_directories()

            # Load styles
            self._update_splash_progress(50, "Making everything look pretty...")
            self._load_styles()

            # Create main window (but don't show yet)
            self._update_splash_progress(70, "Assembling the command center...")
            self.main_window = MainWindow()

            # Setup timer for periodic Qt event processing
            # This helps with signal handling
            self._update_splash_progress(80, "Teaching the system to multitask...")
            timer = QTimer()
            timer.timeout.connect(lambda: None)
            timer.start(100)

            # Final initialization
            self._update_splash_progress(90, "Putting on the finishing touches...")

            # Small delay to ensure splash screen is visible for minimum time
            QTimer.singleShot(500, self._finish_startup)

            self.logger.info("TopDeck application started successfully")

            # Run the application
            return self.app.exec()
            
        except KeyboardInterrupt:
            self.logger.info("Application interrupted by user")
            return 0
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}", exc_info=True)
            
            if self.app:
                QMessageBox.critical(
                    None, 
                    "Application Error", 
                    f"An unexpected error occurred:\n{str(e)}\n\nCheck the logs for more details."
                )
            
            return 1
        finally:
            # Cleanup
            if self.splash_screen:
                self.splash_screen.hide()
                self.splash_screen = None

            if self.main_window:
                self.main_window.close()

            self.logger.info("TopDeck application shutdown complete")


def main():
    """Main entry point."""
    app = TopDeckApplication()
    exit_code = app.run()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
