"""
TopDeck Splash Screen

A modern splash screen for the TopDeck application with loading progress
and branding elements.
"""

import sys
from pathlib import Path
from PyQt6.QtWidgets import (
    QSplashScreen, QLabel, QProgressBar, QVBoxLayout,
    QHBoxLayout, QWidget, QApplication
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QPixmap, QFont, QPainter, QColor, QLinearGradient

# Try to import SVG support, fallback gracefully if not available
try:
    from PyQt6.QtSvg import QSvgRenderer
    SVG_AVAILABLE = True
except ImportError:
    SVG_AVAILABLE = False
    print("PyQt6 SVG support not available, using fallback logo")

from core.logger import get_logger
from core.config_manager import config


class TopDeckSplashScreen(QSplashScreen):
    """Custom splash screen for TopDeck application."""
    
    # Signals
    progress_updated = pyqtSignal(int, str)  # progress, message
    finished = pyqtSignal()
    
    def __init__(self, pixmap: QPixmap = None):
        """Initialize the splash screen.
        
        Args:
            pixmap: Optional background pixmap. If None, creates a default one.
        """
        # Create default pixmap if none provided
        if pixmap is None:
            pixmap = self._create_default_pixmap()
            
        super().__init__(pixmap, Qt.WindowType.WindowStaysOnTopHint)
        
        self.logger = get_logger(self.__class__.__name__)
        
        # Configuration
        self.min_display_time = config.get('app.splash.min_display_time', 2000)  # ms
        self.show_progress = config.get('app.splash.show_progress', True)
        self.fade_duration = config.get('app.splash.fade_duration', 500)  # ms
        
        # State
        self._progress = 0
        self._message = "Starting TopDeck..."
        self._start_time = None
        
        # Setup UI
        self._setup_ui()
        
        # Setup animations
        self._setup_animations()
        
        # Connect signals
        self.progress_updated.connect(self._update_display)
        
    def _create_default_pixmap(self) -> QPixmap:
        """Create a modern default splash screen pixmap with enhanced design.

        Returns:
            QPixmap with modern splash screen design
        """
        width, height = 700, 450
        pixmap = QPixmap(width, height)

        # Create painter
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        # Create enhanced gradient background with professional colors
        gradient = QLinearGradient(0, 0, width, height)
        gradient.setColorAt(0, QColor("#667eea"))    # Soft purple-blue
        gradient.setColorAt(0.3, QColor("#764ba2"))  # Deep purple
        gradient.setColorAt(0.7, QColor("#2c3e50"))  # Dark blue-gray
        gradient.setColorAt(1, QColor("#1a252f"))    # Very dark blue

        painter.fillRect(pixmap.rect(), gradient)

        # Add subtle geometric pattern overlay
        painter.setOpacity(0.08)
        for i in range(0, width + height, 60):
            painter.setPen(QColor("white"))
            painter.drawLine(i, 0, i - height, height)
            painter.drawLine(0, i, width, i - width)
        painter.setOpacity(1.0)

        # Draw custom TopDeck logo above the title
        self._draw_logo_image(painter, width, height)

        # Draw main title area with modern rounded rectangle (positioned below logo)
        title_rect = pixmap.rect().adjusted(60, 140, -60, -180)
        painter.setBrush(QColor(255, 255, 255, 15))
        painter.setPen(QColor(255, 255, 255, 40))
        painter.drawRoundedRect(title_rect, 20, 20)

        # Draw application name with enhanced typography
        painter.setPen(QColor("white"))

        # Main title with enhanced shadow effect
        title_font = QFont("Inter", 36, QFont.Weight.Bold)  # Slightly smaller to fit better
        if not title_font.exactMatch():
            title_font = QFont("Segoe UI", 36, QFont.Weight.Bold)
        painter.setFont(title_font)

        # Enhanced shadow with blur effect
        painter.setPen(QColor(0, 0, 0, 120))
        shadow_rect = title_rect.adjusted(2, 2, 2, 2)
        painter.drawText(shadow_rect, Qt.AlignmentFlag.AlignCenter, "TopDeck")

        # Main text with gradient effect simulation
        painter.setPen(QColor("#f8f9fa"))  # Slightly off-white for better contrast
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignCenter, "TopDeck")

        # Subtitle with modern styling
        subtitle_font = QFont("Inter", 13, QFont.Weight.Medium)
        if not subtitle_font.exactMatch():
            subtitle_font = QFont("Segoe UI", 13, QFont.Weight.Medium)
        painter.setFont(subtitle_font)
        painter.setPen(QColor("#a8dadc"))  # Soft blue-green accent

        subtitle_rect = pixmap.rect()
        subtitle_rect.setTop(title_rect.bottom() + 10)
        subtitle_rect.setHeight(25)
        painter.drawText(subtitle_rect, Qt.AlignmentFlag.AlignCenter, "Advanced Linux System Monitor")

        # Features list with better spacing
        features_font = QFont("Inter", 9, QFont.Weight.Normal)
        if not features_font.exactMatch():
            features_font = QFont("Segoe UI", 9, QFont.Weight.Normal)
        painter.setFont(features_font)
        painter.setPen(QColor("#b8c5d1"))  # Muted blue-gray

        features_rect = pixmap.rect()
        features_rect.setTop(subtitle_rect.bottom() + 8)
        features_rect.setHeight(20)
        painter.drawText(features_rect, Qt.AlignmentFlag.AlignCenter,
                        "Real-time Monitoring  •  Process Management  •  System Analytics")

        # Version information positioned above progress bar area
        version = config.get('app.version', '1.0.0')
        version_font = QFont("Inter", 10, QFont.Weight.Medium)
        if not version_font.exactMatch():
            version_font = QFont("Segoe UI", 10, QFont.Weight.Medium)
        painter.setFont(version_font)
        painter.setPen(QColor("#a8dadc"))  # Matching subtitle color for consistency

        # Version positioned above where progress bar will be
        version_rect = pixmap.rect()
        version_rect.setTop(height - 120)  # Above progress bar area
        version_rect.setHeight(20)
        painter.drawText(version_rect, Qt.AlignmentFlag.AlignCenter, f"Version {version}")

        # Copyright at the bottom
        copyright_font = QFont("Inter", 8, QFont.Weight.Normal)
        if not copyright_font.exactMatch():
            copyright_font = QFont("Segoe UI", 8, QFont.Weight.Normal)
        painter.setFont(copyright_font)
        painter.setPen(QColor("#8892b0"))  # Subtle gray-blue

        copyright_rect = pixmap.rect()
        copyright_rect.setTop(height - 25)
        copyright_rect.setHeight(15)
        painter.drawText(copyright_rect, Qt.AlignmentFlag.AlignCenter, "© 2024 TopDeck Project")

        painter.end()
        return pixmap

        # Draw main title area with modern rounded rectangle (positioned below logo)
        title_rect = pixmap.rect().adjusted(60, 140, -60, -180)
        painter.setBrush(QColor(255, 255, 255, 15))
        painter.setPen(QColor(255, 255, 255, 40))
        painter.drawRoundedRect(title_rect, 20, 20)

        # Draw application name with enhanced typography
        painter.setPen(QColor("white"))

        # Main title with enhanced shadow effect
        title_font = QFont("Inter", 36, QFont.Weight.Bold)  # Slightly smaller to fit better
        if not title_font.exactMatch():
            title_font = QFont("Segoe UI", 36, QFont.Weight.Bold)
        painter.setFont(title_font)

        # Enhanced shadow with blur effect
        painter.setPen(QColor(0, 0, 0, 120))
        shadow_rect = title_rect.adjusted(2, 2, 2, 2)
        painter.drawText(shadow_rect, Qt.AlignmentFlag.AlignCenter, "TopDeck")

        # Main text with gradient effect simulation
        painter.setPen(QColor("#f8f9fa"))  # Slightly off-white for better contrast
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignCenter, "TopDeck")

        # Subtitle with modern styling
        subtitle_font = QFont("Inter", 13, QFont.Weight.Medium)
        if not subtitle_font.exactMatch():
            subtitle_font = QFont("Segoe UI", 13, QFont.Weight.Medium)
        painter.setFont(subtitle_font)
        painter.setPen(QColor("#a8dadc"))  # Soft blue-green accent

        subtitle_rect = pixmap.rect()
        subtitle_rect.setTop(title_rect.bottom() + 10)
        subtitle_rect.setHeight(25)
        painter.drawText(subtitle_rect, Qt.AlignmentFlag.AlignCenter, "Advanced Linux System Monitor")

        # Features list with better spacing
        features_font = QFont("Inter", 9, QFont.Weight.Normal)
        if not features_font.exactMatch():
            features_font = QFont("Segoe UI", 9, QFont.Weight.Normal)
        painter.setFont(features_font)
        painter.setPen(QColor("#b8c5d1"))  # Muted blue-gray

        features_rect = pixmap.rect()
        features_rect.setTop(subtitle_rect.bottom() + 8)
        features_rect.setHeight(20)
        painter.drawText(features_rect, Qt.AlignmentFlag.AlignCenter,
                        "Real-time Monitoring  •  Process Management  •  System Analytics")

        # Version information positioned above progress bar area
        version = config.get('app.version', '1.0.0')
        version_font = QFont("Inter", 10, QFont.Weight.Medium)
        if not version_font.exactMatch():
            version_font = QFont("Segoe UI", 10, QFont.Weight.Medium)
        painter.setFont(version_font)
        painter.setPen(QColor("#a8dadc"))  # Matching subtitle color for consistency

        # Version positioned above where progress bar will be
        version_rect = pixmap.rect()
        version_rect.setTop(height - 120)  # Above progress bar area
        version_rect.setHeight(20)
        painter.drawText(version_rect, Qt.AlignmentFlag.AlignCenter, f"Version {version}")

        # Copyright at the bottom
        copyright_font = QFont("Inter", 8, QFont.Weight.Normal)
        if not copyright_font.exactMatch():
            copyright_font = QFont("Segoe UI", 8, QFont.Weight.Normal)
        painter.setFont(copyright_font)
        painter.setPen(QColor("#8892b0"))  # Subtle gray-blue

        copyright_rect = pixmap.rect()
        copyright_rect.setTop(height - 25)
        copyright_rect.setHeight(15)
        painter.drawText(copyright_rect, Qt.AlignmentFlag.AlignCenter, "© 2024 TopDeck Project")

        painter.end()
        return pixmap

    def _draw_logo_image(self, painter: QPainter, width: int, height: int) -> None:
        """Draw the TopDeck logo image above the title."""
        # Try to load the generated logo image
        logo_paths = [
            Path(__file__).parent.parent.parent / "img" / "topdeck_logo.png",  # Main generated logo
            Path(__file__).parent.parent.parent / "img" / "topdeck_simple.png",  # Simple fallback
            Path(__file__).parent.parent / "resources" / "icons" / "app_128.png"  # Original fallback
        ]

        logo_rendered = False
        logo_size = 90
        logo_x = (width - logo_size) // 2
        logo_y = 40

        for logo_path in logo_paths:
            if logo_path.exists():
                logo_pixmap = QPixmap(str(logo_path))
                if not logo_pixmap.isNull():
                    # Scale logo to appropriate size
                    scaled_logo = logo_pixmap.scaled(logo_size, logo_size,
                                                   Qt.AspectRatioMode.KeepAspectRatio,
                                                   Qt.TransformationMode.SmoothTransformation)

                    # Draw the logo
                    painter.drawPixmap(logo_x, logo_y, scaled_logo)
                    logo_rendered = True
                    print(f"Logo rendered from {logo_path.name} at ({logo_x}, {logo_y})")
                    break
                else:
                    print(f"Failed to load logo from {logo_path}")
            else:
                print(f"Logo not found: {logo_path}")

        # Draw a simple fallback if no logo could be loaded
        if not logo_rendered:
            self._draw_fallback_logo(painter, logo_x, logo_y, logo_size)

    def _draw_fallback_logo(self, painter: QPainter, x: int, y: int, size: int) -> None:
        """Draw a simple fallback logo when image files are not available."""
        # Save painter state
        painter.save()

        from PyQt6.QtCore import QRectF

        # Draw a simple circular logo with gradient
        logo_rect = QRectF(x, y, size, size)

        # Create white to black gradient
        gradient = QLinearGradient(x, y, x + size, y + size)
        gradient.setColorAt(0, QColor("#ffffff"))
        gradient.setColorAt(0.5, QColor("#e0e0e0"))
        gradient.setColorAt(1, QColor("#2c2c2c"))

        # Draw circle
        painter.setBrush(gradient)
        painter.setPen(QColor("#ffffff"))
        painter.drawEllipse(logo_rect)

        # Draw "TD" text in the center
        painter.setPen(QColor("#ffffff"))
        font = QFont("Inter", 24, QFont.Weight.Bold)
        if not font.exactMatch():
            font = QFont("Segoe UI", 24, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(logo_rect, Qt.AlignmentFlag.AlignCenter, "TD")

        # Restore painter state
        painter.restore()
        print(f"Fallback logo drawn at ({x}, {y})")
        
    def _setup_ui(self) -> None:
        """Setup the splash screen UI elements."""
        # The splash screen uses the pixmap as background
        # We'll draw progress and messages directly on it
        pass
        
    def _setup_animations(self) -> None:
        """Setup fade animations."""
        self.fade_animation = QPropertyAnimation(self, b"windowOpacity")
        self.fade_animation.setDuration(self.fade_duration)
        self.fade_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
        
    def show_with_fade(self) -> None:
        """Show the splash screen with fade-in animation."""
        self.setWindowOpacity(0.0)
        self.show()
        
        # Record start time
        from time import time
        self._start_time = time() * 1000  # Convert to milliseconds
        
        # Fade in
        self.fade_animation.setStartValue(0.0)
        self.fade_animation.setEndValue(1.0)
        self.fade_animation.start()
        
        self.logger.info("Splash screen shown")
        
    def hide_with_fade(self) -> None:
        """Hide the splash screen with fade-out animation."""
        # Check minimum display time
        if self._start_time:
            from time import time
            elapsed = (time() * 1000) - self._start_time
            
            if elapsed < self.min_display_time:
                # Wait for minimum time before hiding
                remaining = self.min_display_time - elapsed
                QTimer.singleShot(int(remaining), self._do_fade_out)
            else:
                self._do_fade_out()
        else:
            self._do_fade_out()
            
    def _do_fade_out(self) -> None:
        """Perform the actual fade-out animation."""
        self.fade_animation.finished.connect(self._on_fade_finished)
        self.fade_animation.setStartValue(1.0)
        self.fade_animation.setEndValue(0.0)
        self.fade_animation.start()
        
    def _on_fade_finished(self) -> None:
        """Handle fade animation completion."""
        self.hide()
        self.finished.emit()
        self.logger.info("Splash screen hidden")
        
    def update_progress(self, progress: int, message: str = "") -> None:
        """Update the loading progress.
        
        Args:
            progress: Progress percentage (0-100)
            message: Status message to display
        """
        self._progress = max(0, min(100, progress))
        if message:
            self._message = message
            
        self.progress_updated.emit(self._progress, self._message)
        
    def _update_display(self, progress: int, message: str) -> None:
        """Update the splash screen display.

        Args:
            progress: Progress percentage
            message: Status message
        """
        # Store message for custom drawing
        self._message = message

        # Force repaint to show updated progress and message
        self.repaint()

        # Process events to keep UI responsive
        QApplication.processEvents()
        
    def drawContents(self, painter: QPainter) -> None:
        """Draw custom content on the splash screen.

        Args:
            painter: QPainter instance
        """
        super().drawContents(painter)

        if not self.show_progress:
            return

        # Draw enhanced modern progress bar (smaller and more rounded)
        rect = self.rect()
        # Make progress bar smaller and thinner
        progress_rect = rect.adjusted(120, rect.height() - 90, -120, -75)

        # Progress bar background with enhanced rounded corners
        painter.setBrush(QColor(255, 255, 255, 25))
        painter.setPen(QColor(255, 255, 255, 50))
        painter.drawRoundedRect(progress_rect, 12, 12)  # Increased border radius

        # Progress fill with enhanced gradient
        if self._progress > 0:
            progress_width = int(progress_rect.width() * self._progress / 100)
            progress_fill_rect = progress_rect.adjusted(1, 1, progress_width - progress_rect.width() + 1, -1)

            # Create enhanced gradient for progress fill
            progress_gradient = QLinearGradient(progress_fill_rect.left(), 0, progress_fill_rect.right(), 0)
            progress_gradient.setColorAt(0, QColor("#00d4aa"))  # Teal green
            progress_gradient.setColorAt(0.5, QColor("#00b4d8"))  # Sky blue
            progress_gradient.setColorAt(1, QColor("#0077b6"))  # Deep blue

            painter.setBrush(progress_gradient)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(progress_fill_rect, 11, 11)  # Matching border radius

        # Progress percentage text with improved styling
        painter.setPen(QColor("#f8f9fa"))
        progress_font = QFont("Inter", 9, QFont.Weight.Medium)
        if not progress_font.exactMatch():
            progress_font = QFont("Segoe UI", 9, QFont.Weight.Medium)
        painter.setFont(progress_font)

        progress_text_rect = rect.adjusted(0, rect.height() - 65, 0, -50)
        painter.drawText(progress_text_rect, Qt.AlignmentFlag.AlignCenter, f"{self._progress}%")

        # Status message with enhanced typography and positioning
        if self._message:
            message_font = QFont("Inter", 10, QFont.Weight.Normal)
            if not message_font.exactMatch():
                message_font = QFont("Segoe UI", 10, QFont.Weight.Normal)
            painter.setFont(message_font)
            painter.setPen(QColor("#a8dadc"))  # Soft blue-green to match theme

            message_rect = rect.adjusted(0, rect.height() - 45, 0, -25)
            painter.drawText(message_rect, Qt.AlignmentFlag.AlignCenter, self._message)


def create_splash_screen() -> TopDeckSplashScreen:
    """Create and configure the splash screen.

    Returns:
        Configured TopDeckSplashScreen instance
    """
    # Use our custom-designed splash screen with SVG logo
    # Pass None to force the use of _create_default_pixmap
    return TopDeckSplashScreen(None)


if __name__ == "__main__":
    # Test the splash screen
    app = QApplication(sys.argv)

    splash = create_splash_screen()
    splash.show_with_fade()

    # Simulate loading progress
    def update_progress():
        for i in range(0, 101, 10):
            splash.update_progress(i, f"Loading... {i}%")
            QApplication.processEvents()
            import time
            time.sleep(0.2)

        splash.hide_with_fade()

    QTimer.singleShot(1000, update_progress)

    sys.exit(app.exec())
