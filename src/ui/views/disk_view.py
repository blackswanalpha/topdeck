"""Enhanced disk usage monitoring view with historical data and modern UI."""

import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
                            QTableWidgetItem, QHeaderView, QProgressBar,
                            QPushButton, QLabel, QFrame, QGridLayout, QSizePolicy,
                            QScrollArea, QSpacerItem, QTabWidget, QComboBox,
                            QGroupBox, QCheckBox, QMessageBox, QFileDialog)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QPalette, QColor, QPainter, QBrush, QPen

from ui.views.base_view import BaseView
from services.base_service import service_manager
from ui.components.charts import DiskUsageChart, TimeRangeSelector
from ui.components.data_widgets import AlertsWidget, HistoricalDataTable, SummaryStatsWidget
from core.logger import get_logger

try:
    from services.disk_service import DiskService
except ImportError:
    # Fallback to simple disk service
    from services.simple_disk_service import SimpleDiskService as DiskService


class CircularProgressWidget(QWidget):
    """Modern circular progress widget for disk usage with enhanced visuals."""

    def __init__(self, parent=None):
        """Initialize circular progress widget."""
        super().__init__(parent)
        self.percentage = 0
        self.setMinimumSize(240, 240)
        self.setMaximumSize(280, 280)
    
    def set_percentage(self, percentage: float):
        """Set the percentage and update display."""
        self.percentage = percentage
        self.update()
    
    def paintEvent(self, event):
        """Paint the modern circular progress with enhanced visuals."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Get widget dimensions
        width = self.width()
        height = self.height()
        side = min(width, height)
        center = side // 2

        # Determine color based on percentage with modern color palette
        if self.percentage >= 90:
            color = QColor("#dc2626")  # Modern red
            bg_color = QColor("#fef2f2")  # Light red background
        elif self.percentage >= 75:
            color = QColor("#f59e0b")  # Modern orange
            bg_color = QColor("#fffbeb")  # Light orange background
        elif self.percentage >= 50:
            color = QColor("#eab308")  # Modern yellow
            bg_color = QColor("#fefce8")  # Light yellow background
        else:
            color = QColor("#059669")  # Modern green
            bg_color = QColor("#f0fdf4")  # Light green background

        # Draw subtle background circle
        painter.setPen(QPen(QColor("#f3f4f6"), 12))
        painter.drawEllipse(20, 20, side - 40, side - 40)

        # Draw progress arc with modern styling
        painter.setPen(QPen(color, 12))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        start_angle = 90 * 16  # Start from top
        span_angle = -int((self.percentage / 100) * 360 * 16)  # Clockwise
        painter.drawArc(20, 20, side - 40, side - 40, start_angle, span_angle)

        # Draw inner circle with subtle background
        inner_radius = (side - 80) // 2
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(bg_color))
        painter.drawEllipse(center - inner_radius, center - inner_radius,
                          inner_radius * 2, inner_radius * 2)

        # Draw percentage text with modern typography
        painter.setPen(QPen(QColor("#1f2937"), 2))
        font = QFont("Segoe UI", 28, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"{self.percentage:.1f}%")

        # Draw "Used" label below percentage
        painter.setPen(QPen(QColor("#6b7280"), 1))
        label_font = QFont("Segoe UI", 12, QFont.Weight.Medium)
        painter.setFont(label_font)
        label_rect = self.rect()
        label_rect.setTop(label_rect.center().y() + 20)
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, "USED")


class DiskCard(QFrame):
    """Modern card widget for displaying disk information."""
    
    def __init__(self, title: str, icon: str, parent=None):
        """Initialize disk card."""
        super().__init__(parent)
        self.title = title
        self.icon = icon
        self.value_label = None
        self.subtitle_label = None
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the modern card UI."""
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff, stop:1 #fafbfc);
                border: 1px solid #e5e7eb;
                border-radius: 12px;
                padding: 24px;
                margin: 0px;
            }
            QFrame:hover {
                border-color: #3b82f6;
                box-shadow: 0 4px 12px rgba(59, 130, 246, 0.15);
                transform: translateY(-2px);
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Icon with modern styling
        icon_label = QLabel(self.icon)
        icon_font = QFont("Segoe UI", 28)
        icon_label.setFont(icon_font)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("margin: 0px 0px 8px 0px;")
        layout.addWidget(icon_label)

        # Title with modern typography
        title_label = QLabel(self.title)
        title_font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            color: #374151;
            margin: 0px 0px 8px 0px;
            letter-spacing: 0.1px;
        """)
        layout.addWidget(title_label)

        # Value with enhanced styling
        self.value_label = QLabel("0 GB")
        value_font = QFont("Segoe UI", 22, QFont.Weight.Bold)
        self.value_label.setFont(value_font)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setStyleSheet("""
            color: #1f2937;
            margin: 0px 0px 4px 0px;
            letter-spacing: -0.2px;
        """)
        layout.addWidget(self.value_label)

        # Subtitle with subtle styling
        self.subtitle_label = QLabel("")
        subtitle_font = QFont("Segoe UI", 11, QFont.Weight.Medium)
        self.subtitle_label.setFont(subtitle_font)
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setStyleSheet("""
            color: #6b7280;
            margin: 0px;
            letter-spacing: 0.1px;
        """)
        layout.addWidget(self.subtitle_label)
    
    def update_value(self, value: str, subtitle: str = ""):
        """Update the card value and subtitle."""
        self.value_label.setText(value)
        self.subtitle_label.setText(subtitle)


class DiskView(BaseView):
    """Completely redesigned modern disk usage monitoring view."""

    _instance_count = 0

    def __init__(self, parent=None):
        """Initialize the new disk view."""
        # Track instances BEFORE calling super() since init_ui() will be called
        DiskView._instance_count += 1
        self._instance_id = DiskView._instance_count

        # Enable historical features by default (must be set before super() call)
        self.enable_historical = True

        # Set refresh interval
        self.refresh_interval = 5000  # 5 seconds default

        # Initialize ALL component references to None BEFORE calling super()
        # This is critical because super().__init__() will call init_ui() which needs these to be defined

        # Service
        self.disk_service = None

        # New UI components
        self.circular_progress = None
        self.used_card = None
        self.free_card = None
        self.total_card = None
        self.usage_card = None  # New usage percentage card
        self.read_card = None
        self.write_card = None
        self.partitions_container = None
        self.partition_count_label = None
        self._ui_ready = False

        # Historical data components
        self.historical_chart = None
        self.alerts_widget = None
        self.historical_table = None
        self.summary_stats = None
        self.device_filter = None
        self.tab_widget = None

        # Data refresh timers
        self.historical_refresh_timer = QTimer()
        self.historical_refresh_timer.timeout.connect(self._refresh_historical_data)
        self.historical_refresh_timer.start(300000)  # Refresh every 5 minutes

        # NOW call super().__init__() which will call init_ui() and create the actual widgets
        super().__init__("💾 Disk Usage Monitor", parent)

        self.logger.info(f"🔍 DiskView instance #{self._instance_id} created successfully")

        # Service will be initialized after UI is ready

    def init_ui(self) -> None:
        """Initialize the modern redesigned disk view UI with improved topology."""
        try:
            instance_id = getattr(self, '_instance_id', 'unknown')
            self.logger.info(f"🎨 Instance #{instance_id}: Starting init_ui() - Creating modern redesigned disk usage UI...")

            # Set sophisticated background with subtle gradient
            self.setStyleSheet("""
                QWidget {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                        stop:0 #fafbfc, stop:0.5 #f5f7fa, stop:1 #e8ecf0);
                    font-family: 'Segoe UI', 'San Francisco', 'Helvetica Neue', Arial, sans-serif;
                }
            """)

            # Create main scroll area with modern styling
            scroll_area = QScrollArea()
            scroll_area.setWidgetResizable(True)
            scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            scroll_area.setStyleSheet("""
                QScrollArea {
                    border: none;
                    background: transparent;
                }
                QScrollBar:vertical {
                    background: rgba(0, 0, 0, 0.05);
                    width: 8px;
                    border-radius: 4px;
                }
                QScrollBar::handle:vertical {
                    background: rgba(0, 0, 0, 0.2);
                    border-radius: 4px;
                    min-height: 20px;
                }
                QScrollBar::handle:vertical:hover {
                    background: rgba(0, 0, 0, 0.3);
                }
            """)

            # Main content widget with improved spacing
            content_widget = QWidget()
            main_layout = QVBoxLayout(content_widget)
            main_layout.setSpacing(24)  # Increased spacing for better visual separation
            main_layout.setContentsMargins(24, 24, 24, 24)  # Consistent margins

            # Create sections with modern visual hierarchy
            self._create_modern_header_section(main_layout)
            self._create_primary_dashboard_section(main_layout)

            # Create tabbed interface for different views
            self._create_tabbed_interface(main_layout)

            # Create action panel at bottom
            self._create_action_panel_section(main_layout)

            # Add flexible space at bottom
            main_layout.addStretch(1)

            # Set scroll area content
            scroll_area.setWidget(content_widget)

            # Add scroll area to main layout
            self.content_layout.addWidget(scroll_area)

            self.logger.info("✨ Modern redesigned disk usage UI created successfully!")

            # Mark UI as fully ready
            self._ui_ready = True
            self.logger.info("✨ Disk usage UI initialized successfully")

            # Now that UI is fully initialized, setup service and load data
            self._setup_service()
            self._connect_signals()

        except Exception as e:
            self.logger.error(f"❌ Error creating modern disk UI: {e}")
            import traceback
            traceback.print_exc()

    def _create_modern_header_section(self, layout: QVBoxLayout):
        """Create a modern, clean header section with improved typography."""
        header_frame = QFrame()
        header_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0.3,
                    stop:0 #4f46e5, stop:0.6 #7c3aed, stop:1 #db2777);
                border-radius: 16px;
                padding: 32px 40px;
                margin: 0px;
                border: none;
                box-shadow: 0 8px 32px rgba(79, 70, 229, 0.15);
            }
        """)

        header_layout = QHBoxLayout(header_frame)
        header_layout.setSpacing(32)

        # Left side - Modern title hierarchy
        title_section = QVBoxLayout()
        title_section.setSpacing(8)

        # Main title with modern typography
        title_label = QLabel("💾 Disk Usage Monitor")
        title_font = QFont("Segoe UI", 32, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("""
            color: white;
            margin: 0px;
            letter-spacing: -0.5px;
            line-height: 1.2;
        """)
        title_section.addWidget(title_label)

        # Subtitle with better contrast
        subtitle_label = QLabel("Real-time storage analytics and monitoring")
        subtitle_font = QFont("Segoe UI", 15, QFont.Weight.Normal)
        subtitle_label.setFont(subtitle_font)
        subtitle_label.setStyleSheet("""
            color: rgba(255, 255, 255, 0.85);
            margin: 0px;
            letter-spacing: 0.2px;
        """)
        title_section.addWidget(subtitle_label)

        header_layout.addLayout(title_section)
        header_layout.addStretch(1)

        # Right side - Modern status indicator
        status_container = QFrame()
        status_container.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 12px;
                padding: 16px 20px;
                backdrop-filter: blur(10px);
            }
        """)

        status_layout = QVBoxLayout(status_container)
        status_layout.setSpacing(4)
        status_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        status_icon = QLabel("🟢")
        status_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_icon.setStyleSheet("font-size: 20px; margin: 0px;")
        status_layout.addWidget(status_icon)

        status_text = QLabel("LIVE")
        status_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_text.setStyleSheet("""
            color: white;
            font-weight: 600;
            font-size: 11px;
            letter-spacing: 1px;
            margin: 0px;
        """)
        status_layout.addWidget(status_text)

        header_layout.addWidget(status_container)
        layout.addWidget(header_frame)

    def _create_primary_dashboard_section(self, layout: QVBoxLayout):
        """Create the primary dashboard section with prominent circular progress."""
        # Main dashboard container with modern card design
        dashboard_frame = QFrame()
        dashboard_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 20px;
                padding: 40px;
                margin: 0px;
                border: none;
                box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
            }
        """)

        # Use vertical layout for better visual hierarchy
        dashboard_layout = QVBoxLayout(dashboard_frame)
        dashboard_layout.setSpacing(32)

        # Section title
        section_title = QLabel("Storage Overview")
        section_title.setStyleSheet("""
            font-size: 24px;
            font-weight: 700;
            color: #1f2937;
            margin: 0px 0px 16px 0px;
            letter-spacing: -0.3px;
        """)
        dashboard_layout.addWidget(section_title)

        # Primary content area with circular progress prominently displayed
        primary_content = QHBoxLayout()
        primary_content.setSpacing(40)

        # Left side - Prominent circular progress
        progress_container = QFrame()
        progress_container.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #fafbfc, stop:1 #f3f4f6);
                border-radius: 16px;
                padding: 32px;
                border: 1px solid #e5e7eb;
            }
        """)
        progress_container.setMinimumWidth(320)
        progress_container.setMaximumWidth(320)

        progress_layout = QVBoxLayout(progress_container)
        progress_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        progress_layout.setSpacing(16)

        # Title for circular progress with better typography
        progress_title = QLabel("Total Disk Usage")
        progress_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        progress_title.setStyleSheet("""
            font-size: 18px;
            font-weight: 600;
            color: #374151;
            margin: 0px;
            letter-spacing: 0.1px;
        """)
        progress_layout.addWidget(progress_title)

        # Circular progress widget (make it larger and more prominent)
        self.circular_progress = CircularProgressWidget()
        self.circular_progress.setMinimumSize(240, 240)
        self.circular_progress.setMaximumSize(240, 240)
        progress_layout.addWidget(self.circular_progress)

        instance_id = getattr(self, '_instance_id', 'unknown')
        self.logger.info(f"✅ Circular progress widget created in instance #{instance_id}: {self.circular_progress}")

        primary_content.addWidget(progress_container)

        # Right side - 4 responsive horizontal cards
        cards_container = QVBoxLayout()
        cards_container.setSpacing(24)

        # Create 2-column grid layout for cards with better spacing
        cards_layout = QGridLayout()
        cards_layout.setSpacing(16)  # Increased spacing for larger cards

        # Create 4 storage overview cards with simple design
        self.used_card = self._create_simple_card("Used Space", "🔴")
        self.free_card = self._create_simple_card("Free Space", "🟢")
        self.total_card = self._create_simple_card("Total Capacity", "💾")
        self.usage_card = self._create_simple_card("Usage Percentage", "📊")

        # Store strong references to prevent garbage collection
        self._card_references = [self.used_card, self.free_card, self.total_card, self.usage_card]

        # Add cards to 2-column grid layout (2x2 grid)
        # Row 0: Used, Free
        cards_layout.addWidget(self.used_card, 0, 0)
        cards_layout.addWidget(self.free_card, 0, 1)
        # Row 1: Total, Usage
        cards_layout.addWidget(self.total_card, 1, 0)
        cards_layout.addWidget(self.usage_card, 1, 1)

        cards_container.addLayout(cards_layout)

        # Create I/O performance cards here so they're available globally
        self.read_card = DiskCard("Read Operations", "📖")
        self.write_card = DiskCard("Write Operations", "✏️")

        # Add I/O cards to strong references
        self._card_references.extend([self.read_card, self.write_card])

        # Cards created successfully

        primary_content.addLayout(cards_container)
        dashboard_layout.addLayout(primary_content)

        # Add partitions section directly to the main dashboard
        partitions_section_title = QLabel("Disk Partitions")
        partitions_section_title.setStyleSheet("""
            font-size: 20px;
            font-weight: 700;
            color: #1f2937;
            margin: 24px 0px 16px 0px;
            letter-spacing: -0.3px;
        """)
        dashboard_layout.addWidget(partitions_section_title)

        # Create partition count label
        self.partition_count_label = QLabel("Loading...")
        self.partition_count_label.setStyleSheet("""
            color: #6b7280;
            font-size: 14px;
            font-weight: 500;
            padding: 6px 12px;
            background: #f3f4f6;
            border-radius: 8px;
            margin: 0px 0px 16px 0px;
        """)
        dashboard_layout.addWidget(self.partition_count_label)

        # Create partitions container
        self.partitions_container = QVBoxLayout()
        self.partitions_container.setSpacing(12)
        dashboard_layout.addLayout(self.partitions_container)

        instance_id = getattr(self, '_instance_id', 'unknown')
        self.logger.info(f"✅ Partitions container initialized in instance #{instance_id}: {self.partitions_container}")

        # Store a backup reference to ensure it doesn't get lost
        self._partitions_layout_backup = self.partitions_container

        layout.addWidget(dashboard_frame)

    def _create_responsive_card(self, title: str, icon: str, accent_color: str) -> QFrame:
        """Create a responsive card widget for storage metrics."""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff, stop:1 #f8fafc);
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                padding: 12px;
                margin: 0px;
                min-width: 140px;
                max-width: 200px;
            }}
            QFrame:hover {{
                border-color: {accent_color};
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff, stop:1 #f1f5f9);
            }}
        """)

        # Set size policy for responsiveness - use Preferred to respect CSS max-width
        from PyQt6.QtWidgets import QSizePolicy
        card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        # Set explicit size constraints - reduced for more compact cards
        card.setMinimumWidth(140)
        card.setMaximumWidth(200)
        card.setMinimumHeight(90)
        card.setMaximumHeight(110)

        layout = QVBoxLayout(card)
        layout.setSpacing(4)
        layout.setContentsMargins(8, 8, 8, 8)

        # Header with icon and title
        header_layout = QHBoxLayout()
        header_layout.setSpacing(4)

        # Icon
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"""
            font-size: 16px;
            color: {accent_color};
            margin: 0px;
        """)
        header_layout.addWidget(icon_label)

        # Title
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                font-weight: bold;
                color: black;
                background-color: transparent;
                border: none;
            }
        """)
        header_layout.addWidget(title_label)
        header_layout.addStretch(1)

        layout.addLayout(header_layout)

        # Main value with better initial display and enhanced visibility
        value_label = QLabel("Loading...")
        value_label.setStyleSheet(f"""
            QLabel {{
                font-size: 18px;
                font-weight: bold;
                color: black;
                background-color: transparent;
                border: none;
                padding: 2px;
            }}
        """)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(value_label)

        # Subtitle with initial placeholder and better contrast
        subtitle_label = QLabel("Please wait")
        subtitle_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                font-weight: normal;
                color: gray;
                background-color: transparent;
                border: none;
                padding: 1px;
            }
        """)
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle_label)

        # Store references to labels for updates
        card.value_label = value_label
        card.subtitle_label = subtitle_label
        card.accent_color = accent_color

        # Add debugging information
        card.setObjectName(f"responsive_card_{title.replace(' ', '_').lower()}")

        # Explicitly set visibility to ensure cards are visible
        card.setVisible(True)
        value_label.setVisible(True)
        subtitle_label.setVisible(True)
        icon_label.setVisible(True)
        title_label.setVisible(True)

        return card

    def _create_simple_card(self, title: str, icon: str) -> QFrame:
        """Create a simple, working card with better sizing."""
        card = QFrame()
        card.setFixedSize(240, 200)  # Increased size: width 160→200, height 100→140

        # SIMPLE styling that actually works
        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 12px;
                padding: 12px;
            }
        """)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 12, 12)  # Increased margins
        layout.setSpacing(8)  # Increased spacing

        # Title - simple and visible
        title_label = QLabel(f"{icon} {title}")
        title_label.setStyleSheet("font-size: 11px; color: #666; font-weight: bold;")
        layout.addWidget(title_label)

        # Add some space
        layout.addStretch(1)

        # Value - large and visible
        value_label = QLabel("--")
        value_label.setStyleSheet("font-size: 22px; color: black; font-weight: bold;")  # Increased font size
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(value_label)

        # Subtitle - small and visible
        subtitle_label = QLabel("Loading")
        subtitle_label.setStyleSheet("font-size: 10px; color: #888;")  # Slightly larger
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle_label)

        # Add some space at bottom
        layout.addStretch(1)

        # Store references
        card.value_label = value_label
        card.subtitle_label = subtitle_label
        card.title_label = title_label

        return card

    def _debug_card_visibility(self):
        """Debug method to check card visibility and dimensions."""
        cards = [
            ("Used Card", self.used_card),
            ("Free Card", self.free_card),
            ("Total Card", self.total_card),
            ("Usage Card", self.usage_card)
        ]

        self.logger.info("🔍 DEBUGGING CARD VISIBILITY:")
        for name, card in cards:
            if card is None:
                self.logger.warning(f"❌ {name}: Card is None")
                continue

            # Check basic properties
            visible = card.isVisible()
            enabled = card.isEnabled()
            size = card.size()
            pos = card.pos()
            geometry = card.geometry()
            parent = card.parent()

            self.logger.info(f"📊 {name}:")
            self.logger.info(f"   - Visible: {visible}")
            self.logger.info(f"   - Enabled: {enabled}")
            self.logger.info(f"   - Size: {size.width()}x{size.height()}")
            self.logger.info(f"   - Position: ({pos.x()}, {pos.y()})")
            self.logger.info(f"   - Geometry: {geometry.x()}, {geometry.y()}, {geometry.width()}, {geometry.height()}")
            self.logger.info(f"   - Has Parent: {parent is not None}")
            self.logger.info(f"   - Object Name: {card.objectName()}")

            # Check parent hierarchy visibility
            current_widget = card
            level = 0
            while current_widget and level < 5:
                parent_widget = current_widget.parent()
                if parent_widget:
                    parent_visible = parent_widget.isVisible()
                    parent_name = parent_widget.objectName() or str(type(parent_widget).__name__)
                    self.logger.info(f"   - Parent Level {level}: {parent_name} (visible: {parent_visible})")
                    current_widget = parent_widget
                    level += 1
                else:
                    break

            # Check if labels exist and have text
            if hasattr(card, 'value_label') and card.value_label:
                value_text = card.value_label.text()
                value_visible = card.value_label.isVisible()
                value_size = card.value_label.size()
                self.logger.info(f"   - Value Label: '{value_text}' (visible: {value_visible}, size: {value_size.width()}x{value_size.height()})")
            else:
                self.logger.warning(f"   - ❌ Value label missing or None")

            if hasattr(card, 'subtitle_label') and card.subtitle_label:
                subtitle_text = card.subtitle_label.text()
                subtitle_visible = card.subtitle_label.isVisible()
                subtitle_size = card.subtitle_label.size()
                self.logger.info(f"   - Subtitle Label: '{subtitle_text}' (visible: {subtitle_visible}, size: {subtitle_size.width()}x{subtitle_size.height()})")
            else:
                self.logger.warning(f"   - ❌ Subtitle label missing or None")

    def _debug_view_visibility(self):
        """Debug method to check if the entire view is visible."""
        self.logger.info("🔍 DEBUGGING VIEW VISIBILITY:")
        self.logger.info(f"   - DiskView visible: {self.isVisible()}")
        self.logger.info(f"   - DiskView enabled: {self.isEnabled()}")
        self.logger.info(f"   - DiskView size: {self.size().width()}x{self.size().height()}")

        # Check if this is the current view in the stack
        try:
            from ui.views.base_view import view_manager
            current_view = view_manager.get_current_view()
            is_current = current_view is self
            self.logger.info(f"   - Is current view: {is_current}")
            if current_view:
                self.logger.info(f"   - Current view type: {type(current_view).__name__}")
        except Exception as e:
            self.logger.warning(f"   - Could not check current view: {e}")

    def _verify_component_integrity(self, context: str = "unknown"):
        """Verify that all UI components are still valid."""
        # Check if any components are None when they shouldn't be
        if hasattr(self, '_ui_ready') and self._ui_ready:
            none_components = []
            if self.circular_progress is None:
                none_components.append("circular_progress")
            if self.used_card is None:
                none_components.append("used_card")
            if self.free_card is None:
                none_components.append("free_card")
            if self.total_card is None:
                none_components.append("total_card")
            if hasattr(self, 'usage_card') and self.usage_card is None:
                none_components.append("usage_card")
            if self.partitions_container is None:
                none_components.append("partitions_container")

            if none_components:
                self.logger.error(f"❌ Components became None after UI ready: {none_components}")

    def _create_tabbed_interface(self, layout: QVBoxLayout):
        """Create tabbed interface for different data views."""
        # Create tab widget with modern styling
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: none;
                background: white;
                border-radius: 12px;
                margin-top: 8px;
            }
            QTabBar::tab {
                background: #f8f9fa;
                border: 1px solid #dee2e6;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 12px 24px;
                margin-right: 2px;
                font-weight: 600;
                color: #495057;
            }
            QTabBar::tab:selected {
                background: white;
                color: #007bff;
                border-color: #007bff;
                border-bottom: 2px solid white;
            }
            QTabBar::tab:hover {
                background: #e9ecef;
            }
        """)

        # Real-time Overview Tab
        self._create_realtime_tab()

        # Historical Data Tab
        if self.enable_historical:
            self._create_historical_tab()

        # Alerts Tab
        self._create_alerts_tab()

        # Reports Tab
        if self.enable_historical:
            self._create_reports_tab()

        layout.addWidget(self.tab_widget)

    def _create_realtime_tab(self):
        """Create real-time data tab."""
        realtime_widget = QWidget()
        realtime_layout = QVBoxLayout(realtime_widget)
        realtime_layout.setContentsMargins(20, 20, 20, 20)
        realtime_layout.setSpacing(20)

        # Add existing secondary info and partitions sections
        # Note: Don't recreate components, just create the UI layout
        self._create_secondary_info_section_for_tab(realtime_layout)
        self._create_partitions_overview_section_for_tab(realtime_layout)

        self.tab_widget.addTab(realtime_widget, "📊 Real-time")

    def _create_historical_tab(self):
        """Create historical data tab."""
        historical_widget = QWidget()
        historical_layout = QVBoxLayout(historical_widget)
        historical_layout.setContentsMargins(20, 20, 20, 20)
        historical_layout.setSpacing(20)

        # Device filter section
        filter_frame = QFrame()
        filter_frame.setStyleSheet("""
            QFrame {
                background: #f8f9fa;
                border-radius: 8px;
                padding: 16px;
                border: 1px solid #dee2e6;
            }
        """)
        filter_layout = QHBoxLayout(filter_frame)

        filter_layout.addWidget(QLabel("Device:"))
        self.device_filter = QComboBox()
        self.device_filter.addItem("All Devices")
        self.device_filter.currentTextChanged.connect(self._on_device_filter_changed)
        filter_layout.addWidget(self.device_filter)
        filter_layout.addStretch()

        historical_layout.addWidget(filter_frame)

        # Historical chart
        self.historical_chart = DiskUsageChart()
        self.historical_chart.time_selector.range_changed.connect(self._on_time_range_changed)
        historical_layout.addWidget(self.historical_chart)

        # Summary statistics
        self.summary_stats = SummaryStatsWidget()
        historical_layout.addWidget(self.summary_stats)

        self.tab_widget.addTab(historical_widget, "📈 Historical")

    def _create_alerts_tab(self):
        """Create alerts tab."""
        alerts_widget = QWidget()
        alerts_layout = QVBoxLayout(alerts_widget)
        alerts_layout.setContentsMargins(20, 20, 20, 20)
        alerts_layout.setSpacing(20)

        # Alerts widget
        self.alerts_widget = AlertsWidget()
        alerts_layout.addWidget(self.alerts_widget)

        # Alert settings
        settings_frame = QGroupBox("Alert Settings")
        settings_layout = QGridLayout(settings_frame)

        settings_layout.addWidget(QLabel("Warning Threshold:"), 0, 0)
        self.warning_threshold = QComboBox()
        self.warning_threshold.addItems(["80%", "85%", "90%", "95%"])
        self.warning_threshold.setCurrentText("85%")
        settings_layout.addWidget(self.warning_threshold, 0, 1)

        settings_layout.addWidget(QLabel("Critical Threshold:"), 1, 0)
        self.critical_threshold = QComboBox()
        self.critical_threshold.addItems(["90%", "95%", "98%", "99%"])
        self.critical_threshold.setCurrentText("95%")
        settings_layout.addWidget(self.critical_threshold, 1, 1)

        self.enable_notifications = QCheckBox("Enable Desktop Notifications")
        self.enable_notifications.setChecked(True)
        settings_layout.addWidget(self.enable_notifications, 2, 0, 1, 2)

        alerts_layout.addWidget(settings_frame)
        alerts_layout.addStretch()

        self.tab_widget.addTab(alerts_widget, "🚨 Alerts")

    def _create_reports_tab(self):
        """Create reports tab."""
        reports_widget = QWidget()
        reports_layout = QVBoxLayout(reports_widget)
        reports_layout.setContentsMargins(20, 20, 20, 20)
        reports_layout.setSpacing(20)

        # Export controls
        export_frame = QGroupBox("Data Export")
        export_layout = QGridLayout(export_frame)

        export_layout.addWidget(QLabel("Export Format:"), 0, 0)
        self.export_format = QComboBox()
        self.export_format.addItems(["CSV", "JSON", "Excel"])
        export_layout.addWidget(self.export_format, 0, 1)

        export_layout.addWidget(QLabel("Date Range:"), 1, 0)
        self.export_range = QComboBox()
        self.export_range.addItems(["Last 24 Hours", "Last Week", "Last Month", "Last 3 Months"])
        export_layout.addWidget(self.export_range, 1, 1)

        self.export_btn = QPushButton("Export Data")
        self.export_btn.clicked.connect(self._open_export_dialog)
        export_layout.addWidget(self.export_btn, 2, 0, 1, 2)

        self.quick_export_btn = QPushButton("Quick Export CSV")
        self.quick_export_btn.clicked.connect(self._quick_export_csv)
        export_layout.addWidget(self.quick_export_btn, 3, 0, 1, 2)

        reports_layout.addWidget(export_frame)

        # Historical data table
        self.historical_table = HistoricalDataTable()
        reports_layout.addWidget(self.historical_table)

        self.tab_widget.addTab(reports_widget, "📋 Reports")

    def _create_secondary_info_section(self, layout: QVBoxLayout):
        """Create secondary information section for I/O performance metrics."""
        perf_frame = QFrame()
        perf_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 16px;
                padding: 32px;
                margin: 0px;
                border: none;
                box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
            }
        """)

        perf_layout = QVBoxLayout(perf_frame)
        perf_layout.setSpacing(24)

        # Modern section title with icon
        title_container = QHBoxLayout()
        title_container.setSpacing(12)

        title_icon = QLabel("⚡")
        title_icon.setStyleSheet("""
            font-size: 20px;
            color: #f59e0b;
            margin: 0px;
        """)
        title_container.addWidget(title_icon)

        title_label = QLabel("I/O Performance")
        title_font = QFont("Segoe UI", 20, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("""
            color: #1f2937;
            margin: 0px;
            letter-spacing: -0.2px;
        """)
        title_container.addWidget(title_label)
        title_container.addStretch(1)

        perf_layout.addLayout(title_container)

        # Performance cards in horizontal layout with better spacing
        cards_container = QHBoxLayout()
        cards_container.setSpacing(24)

        # Use existing performance cards (created in main dashboard)
        if hasattr(self, 'read_card') and self.read_card:
            cards_container.addWidget(self.read_card)
        if hasattr(self, 'write_card') and self.write_card:
            cards_container.addWidget(self.write_card)

        # Add some stretch to prevent cards from being too wide
        cards_container.addStretch(1)

        perf_layout.addLayout(cards_container)
        layout.addWidget(perf_frame)

    def _create_secondary_info_section_for_tab(self, layout: QVBoxLayout):
        """Create secondary information section for tab (shows info about existing components)."""
        perf_frame = QFrame()
        perf_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 16px;
                padding: 32px;
                margin: 0px;
                border: none;
                box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
            }
        """)

        perf_layout = QVBoxLayout(perf_frame)
        perf_layout.setSpacing(24)

        # Modern section title with icon
        title_container = QHBoxLayout()
        title_container.setSpacing(12)

        title_icon = QLabel("⚡")
        title_icon.setStyleSheet("""
            font-size: 20px;
            color: #f59e0b;
            margin: 0px;
        """)
        title_container.addWidget(title_icon)

        title_label = QLabel("I/O Performance")
        title_font = QFont("Segoe UI", 20, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("""
            color: #1f2937;
            margin: 0px;
            letter-spacing: -0.2px;
        """)
        title_container.addWidget(title_label)
        title_container.addStretch(1)

        perf_layout.addLayout(title_container)

        # Info message about I/O performance cards being in main dashboard
        info_label = QLabel("I/O Performance metrics are displayed in the main dashboard above.")
        info_label.setStyleSheet("""
            color: #6b7280;
            font-size: 14px;
            font-style: italic;
            padding: 20px;
            text-align: center;
        """)
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        perf_layout.addWidget(info_label)

        layout.addWidget(perf_frame)

    def _create_partitions_overview_section(self, layout: QVBoxLayout):
        """Create the partitions overview section with modern design."""
        partitions_frame = QFrame()
        partitions_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 16px;
                padding: 32px;
                margin: 0px;
                border: none;
                box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
            }
        """)

        partitions_layout = QVBoxLayout(partitions_frame)
        partitions_layout.setSpacing(24)

        # Modern section title with better visual hierarchy
        title_container = QHBoxLayout()
        title_container.setSpacing(12)

        title_icon = QLabel("📊")
        title_icon.setStyleSheet("""
            font-size: 20px;
            color: #3b82f6;
            margin: 0px;
        """)
        title_container.addWidget(title_icon)

        title_label = QLabel("Disk Partitions")
        title_font = QFont("Segoe UI", 20, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("""
            color: #1f2937;
            margin: 0px;
            letter-spacing: -0.2px;
        """)
        title_container.addWidget(title_label)
        title_container.addStretch(1)

        # Use existing partition count indicator (created in main dashboard)
        if hasattr(self, 'partition_count_label') and self.partition_count_label:
            title_container.addWidget(self.partition_count_label)

        partitions_layout.addLayout(title_container)

        # Use existing partitions container (created in main dashboard)
        if hasattr(self, 'partitions_container') and self.partitions_container:
            partitions_layout.addLayout(self.partitions_container)

        layout.addWidget(partitions_frame)

    def _create_partitions_overview_section_for_tab(self, layout: QVBoxLayout):
        """Create the partitions overview section for tab (shows info about existing components)."""
        partitions_frame = QFrame()
        partitions_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 16px;
                padding: 32px;
                margin: 0px;
                border: none;
                box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
            }
        """)

        partitions_layout = QVBoxLayout(partitions_frame)
        partitions_layout.setSpacing(24)

        # Modern section title with better visual hierarchy
        title_container = QHBoxLayout()
        title_container.setSpacing(12)

        title_icon = QLabel("📊")
        title_icon.setStyleSheet("""
            font-size: 20px;
            color: #3b82f6;
            margin: 0px;
        """)
        title_container.addWidget(title_icon)

        title_label = QLabel("Disk Partitions")
        title_font = QFont("Segoe UI", 20, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("""
            color: #1f2937;
            margin: 0px;
            letter-spacing: -0.2px;
        """)
        title_container.addWidget(title_label)
        title_container.addStretch(1)

        partitions_layout.addLayout(title_container)

        # Info message about partitions being in main dashboard
        info_label = QLabel("Detailed partition information is displayed in the main dashboard above.")
        info_label.setStyleSheet("""
            color: #6b7280;
            font-size: 14px;
            font-style: italic;
            padding: 20px;
            text-align: center;
        """)
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        partitions_layout.addWidget(info_label)

        layout.addWidget(partitions_frame)

    def _create_action_panel_section(self, layout: QVBoxLayout):
        """Create the action panel section with modern controls."""
        control_frame = QFrame()
        control_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0.2,
                    stop:0 #06b6d4, stop:0.7 #0891b2, stop:1 #0e7490);
                border-radius: 16px;
                padding: 24px 32px;
                margin: 0px;
                border: none;
                box-shadow: 0 4px 16px rgba(6, 182, 212, 0.2);
            }
        """)

        control_layout = QHBoxLayout(control_frame)
        control_layout.setSpacing(24)

        # Modern refresh button
        refresh_btn = QPushButton("🔄 Refresh Data")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.95);
                color: #0f172a;
                border: none;
                padding: 14px 28px;
                border-radius: 12px;
                font-weight: 600;
                font-size: 14px;
                letter-spacing: 0.3px;
            }
            QPushButton:hover {
                background: white;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
                transform: translateY(-1px);
            }
            QPushButton:pressed {
                background: rgba(255, 255, 255, 0.9);
                transform: translateY(0px);
            }
        """)
        refresh_btn.clicked.connect(self._refresh_data)
        control_layout.addWidget(refresh_btn)

        control_layout.addStretch(1)

        # Modern auto-refresh status indicator
        auto_refresh_container = QFrame()
        auto_refresh_container.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 12px;
                padding: 12px 20px;
            }
        """)

        auto_refresh_layout = QHBoxLayout(auto_refresh_container)
        auto_refresh_layout.setSpacing(8)
        auto_refresh_layout.setContentsMargins(0, 0, 0, 0)

        status_icon = QLabel("🔄")
        status_icon.setStyleSheet("font-size: 16px; margin: 0px;")
        auto_refresh_layout.addWidget(status_icon)

        auto_refresh_label = QLabel("Auto-refresh: ON")
        auto_refresh_label.setStyleSheet("""
            color: white;
            font-weight: 600;
            font-size: 13px;
            letter-spacing: 0.2px;
            margin: 0px;
        """)
        auto_refresh_layout.addWidget(auto_refresh_label)

        control_layout.addWidget(auto_refresh_container)
        layout.addWidget(control_frame)

    def _setup_service(self) -> None:
        """Setup the disk service with enhanced features if available."""
        try:
            # Check if we should use enhanced features
            if self.enable_historical:
                self._setup_enhanced_service()
            else:
                self._setup_basic_service()

        except Exception as e:
            self.logger.error(f"Error setting up disk service: {e}")
            # Fallback to basic service
            self._setup_basic_service()

    def _setup_enhanced_service(self) -> None:
        """Setup enhanced disk service with database support."""
        try:
            # Try to get existing enhanced service first
            existing_service = service_manager.get_service("disk")

            if existing_service and hasattr(existing_service, 'enable_database'):
                # Use existing enhanced service
                self.disk_service = existing_service
                self.logger.info("Using existing enhanced DiskService instance")
            else:
                # Create enhanced disk service with database support
                self.logger.info("Creating new enhanced DiskService instance")
                self.disk_service = DiskService(
                    refresh_interval=self.refresh_interval,
                    enable_database=True,
                    collection_interval=300  # 5 minutes
                )
                service_manager.register_service("disk", self.disk_service)

            # Connect to enhanced signals if available
            if hasattr(self.disk_service, 'data_updated'):
                self.disk_service.data_updated.connect(self._on_service_data_updated)

            if hasattr(self.disk_service, 'alert_triggered'):
                self.disk_service.alert_triggered.connect(self._on_alert_triggered)

            # Start service
            if hasattr(self.disk_service, 'start'):
                self.disk_service.start()
                self.logger.info("Enhanced disk service started successfully")

            # Test the service
            test_data = self.disk_service.get_data()
            self.logger.info(f"Enhanced DiskService test: found {len(test_data.get('partitions', []))} partitions")

            # Schedule initial data update
            QTimer.singleShot(500, lambda: self._load_initial_data_if_main(test_data))

            # Update device filter and load historical data
            QTimer.singleShot(1000, self._update_device_filter)
            QTimer.singleShot(2000, self._refresh_historical_data)

        except Exception as e:
            self.logger.error(f"Failed to setup enhanced disk service: {e}")
            # Fallback to basic service
            self._setup_basic_service()

    def _setup_basic_service(self) -> None:
        """Setup basic disk service (original implementation)."""
        try:
            self.disk_service = service_manager.get_service("disk")
            if not self.disk_service:
                self.logger.info("Creating new basic DiskService instance")
                self.disk_service = DiskService()
                service_manager.register_service("disk", self.disk_service)
            else:
                self.logger.info("Using existing basic DiskService instance")

            # Start service if it has a start method (full service)
            if hasattr(self.disk_service, 'start'):
                self.disk_service.start()
                self.logger.info("Basic DiskService started successfully")
            else:
                self.logger.info("Using simple DiskService (no start method)")

            # Test the service immediately
            test_data = self.disk_service.get_data()
            self.logger.info(f"Basic DiskService test: found {len(test_data.get('partitions', []))} partitions")

            # Schedule initial data update, but only if this is the main window's DiskView
            self.logger.info("🔄 Scheduling initial disk data load...")
            QTimer.singleShot(500, lambda: self._load_initial_data_if_main(test_data))

            # If using simple service, set up timer for periodic updates
            if not hasattr(self.disk_service, 'start'):
                self.logger.info("Setting up timer for simple disk service")
                self._setup_simple_service_timer()

        except Exception as e:
            self.logger.error(f"Error setting up basic disk service: {e}")

    def _load_initial_data_if_main(self, test_data: Dict[str, Any]) -> None:
        """Load initial data only if this is the main DiskView instance."""
        instance_id = getattr(self, '_instance_id', 'unknown')

        # Check if this instance is registered with the view manager
        try:
            from ui.views.base_view import view_manager
            registered_disk_view = view_manager.get_view("disk")
            is_main_instance = registered_disk_view is self
        except:
            # If view manager is not available, assume this is the main instance
            is_main_instance = True

        if is_main_instance:
            self.logger.info(f"🔄 Loading initial disk data in MAIN instance #{instance_id}...")
            # Ensure UI is marked as ready for the main instance
            self._ui_ready = True
            self.update_data(test_data)
        else:
            self.logger.info(f"🚫 Skipping data load in non-main instance #{instance_id}")

    def _load_initial_data(self, test_data: Dict[str, Any]) -> None:
        """Load initial data after UI is fully ready."""
        instance_id = getattr(self, '_instance_id', 'unknown')
        self.logger.info(f"🔄 Loading initial disk data in instance #{instance_id}...")
        self.update_data(test_data)

    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.disk_service and hasattr(self.disk_service, 'data_updated'):
            # Full service with signals
            self.disk_service.data_updated.connect(self.update_data)
            if hasattr(self.disk_service, 'error_occurred'):
                self.disk_service.error_occurred.connect(self.show_error)
            self.logger.info("Connected to full DiskService signals")
        else:
            self.logger.info("Using simple DiskService (timer-based updates)")

    def _setup_simple_service_timer(self) -> None:
        """Setup timer for simple disk service updates."""
        self._simple_timer = QTimer()
        self._simple_timer.timeout.connect(self._update_simple_service)
        self._simple_timer.start(5000)  # Update every 5 seconds

    def _update_simple_service(self) -> None:
        """Update data from simple disk service."""
        if self.disk_service:
            try:
                data = self.disk_service.get_data()
                self.update_data(data)
            except Exception as e:
                self.logger.error(f"Error updating simple disk service: {e}")

    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new disk data."""
        instance_id = getattr(self, '_instance_id', 'unknown')

        if not data:
            self.logger.warning(f"Instance #{instance_id}: No data received for disk view update")
            return

        # Check if UI is ready
        if not getattr(self, '_ui_ready', False):
            self.logger.warning(f"Instance #{instance_id}: UI not ready yet, skipping data update")
            return

        self.logger.info(f"🔄 Instance #{instance_id}: Updating disk UI with data: {len(data.get('partitions', []))} partitions")

        # Check for errors in the data
        if 'error' in data:
            error_msg = data['error']
            self.logger.error(f"Instance #{instance_id}: Error in disk data: {error_msg}")
            return

        # Update all components
        self.logger.info(f"Instance #{instance_id}: Updating dashboard...")
        self._update_dashboard(data)

        self.logger.info(f"Instance #{instance_id}: Updating performance...")
        self._update_performance(data.get('io_stats', {}))

        self.logger.info(f"Instance #{instance_id}: Updating partitions...")
        self._update_partitions(data.get('partitions', []))

        self.logger.info(f"Instance #{instance_id}: Data update completed successfully")

    def _update_dashboard(self, data: Dict[str, Any]) -> None:
        """Update the main dashboard section."""
        instance_id = getattr(self, '_instance_id', 'unknown')

        # Verify component integrity before update
        self._verify_component_integrity("before dashboard update")

        # Ensure disk service is available
        if not self.disk_service:
            self.logger.warning("No disk service available for dashboard update, attempting to setup service")
            self._setup_service()
            if not self.disk_service:
                self.logger.error("Failed to setup disk service, cannot update dashboard")
                return

        try:
            total_usage = self.disk_service.get_total_disk_usage()
            self.logger.info(f"Got total usage data: {total_usage}")

            if 'error' in total_usage:
                self.logger.error(f"Error in total usage: {total_usage['error']}")
                return

            # Update circular progress
            percent = total_usage.get('total_percent', 0)
            if self.circular_progress:
                self.circular_progress.set_percentage(percent)
                self.logger.info(f"Updated circular progress: {percent:.1f}%")
            else:
                self.logger.warning("Circular progress widget not available")

            # Update responsive cards
            used_gb = total_usage.get('total_used_gb', 0)
            free_gb = total_usage.get('total_free_gb', 0)
            total_gb = total_usage.get('total_size_gb', 0)

            # Update Used Space Card
            if self.used_card and hasattr(self.used_card, 'value_label'):
                self.used_card.value_label.setText(f"{used_gb:.1f} GB")
                self.used_card.subtitle_label.setText(f"{percent:.1f}% of total")
                # Ensure card is visible
                self.used_card.setVisible(True)
                self.logger.info(f"✅ Updated used card: {used_gb:.1f} GB (text: '{self.used_card.value_label.text()}')")
            else:
                self.logger.warning(f"❌ Used card not available: card={self.used_card}, has_value_label={hasattr(self.used_card, 'value_label') if self.used_card else False}")

            # Update Free Space Card
            if self.free_card and hasattr(self.free_card, 'value_label'):
                self.free_card.value_label.setText(f"{free_gb:.1f} GB")
                self.free_card.subtitle_label.setText(f"{100-percent:.1f}% available")
                # Ensure card is visible
                self.free_card.setVisible(True)
                self.logger.info(f"✅ Updated free card: {free_gb:.1f} GB (text: '{self.free_card.value_label.text()}')")
            else:
                self.logger.warning(f"❌ Free card not available: card={self.free_card}, has_value_label={hasattr(self.free_card, 'value_label') if self.free_card else False}")

            # Update Total Capacity Card
            if self.total_card and hasattr(self.total_card, 'value_label'):
                self.total_card.value_label.setText(f"{total_gb:.1f} GB")
                self.total_card.subtitle_label.setText("Total capacity")
                # Ensure card is visible
                self.total_card.setVisible(True)
                self.logger.info(f"✅ Updated total card: {total_gb:.1f} GB (text: '{self.total_card.value_label.text()}')")
            else:
                self.logger.warning(f"❌ Total card not available: card={self.total_card}, has_value_label={hasattr(self.total_card, 'value_label') if self.total_card else False}")

            # Update Usage Percentage Card with color coding
            if self.usage_card and hasattr(self.usage_card, 'value_label'):
                self.usage_card.value_label.setText(f"{percent:.1f}%")

                # Update color based on usage threshold
                if percent >= 90:
                    status_text = "Critical"
                    color = "#dc2626"
                elif percent >= 75:
                    status_text = "Warning"
                    color = "#f59e0b"
                elif percent >= 50:
                    status_text = "Moderate"
                    color = "#eab308"
                else:
                    status_text = "Good"
                    color = "#059669"

                self.usage_card.subtitle_label.setText(status_text)

                # Ensure card is visible
                self.usage_card.setVisible(True)

                # Keep simple styling that actually works
                self.usage_card.setStyleSheet(f"""
                    QFrame {{
                        background-color: white;
                        border: 2px solid {color};
                        border-radius: 8px;
                        padding: 8px;
                    }}
                """)

                self.logger.info(f"✅ Updated usage card: {percent:.1f}% ({status_text}) (text: '{self.usage_card.value_label.text()}')")
            else:
                self.logger.warning(f"❌ Usage card not available: card={self.usage_card}, has_value_label={hasattr(self.usage_card, 'value_label') if self.usage_card else False}")

            self.logger.info(f"Dashboard updated successfully: {used_gb:.1f}GB used, {free_gb:.1f}GB free, {total_gb:.1f}GB total")

            # Force refresh all cards to ensure visibility
            for card_name, card in [("Used", self.used_card), ("Free", self.free_card), ("Total", self.total_card), ("Usage", self.usage_card)]:
                if card:
                    card.update()
                    card.repaint()
                    if hasattr(card, 'value_label') and card.value_label:
                        card.value_label.update()
                        card.value_label.repaint()



        except Exception as e:
            self.logger.error(f"Error updating dashboard: {e}")
            import traceback
            traceback.print_exc()

    def _update_performance(self, io_stats: Dict[str, Any]) -> None:
        """Update the I/O performance section."""
        try:
            if io_stats:
                # Read statistics
                read_count = io_stats.get('read_count', 0)
                read_mb = io_stats.get('read_mb', 0)

                # Write statistics
                write_count = io_stats.get('write_count', 0)
                write_mb = io_stats.get('write_mb', 0)

                # Update cards
                if self.read_card:
                    self.read_card.update_value(f"{read_count:,}", f"{read_mb:.1f} MB read")
                if self.write_card:
                    self.write_card.update_value(f"{write_count:,}", f"{write_mb:.1f} MB written")
            else:
                # No I/O data available
                if self.read_card:
                    self.read_card.update_value("N/A", "No data")
                if self.write_card:
                    self.write_card.update_value("N/A", "No data")

        except Exception as e:
            self.logger.error(f"Error updating performance: {e}")

    def _update_partitions(self, partitions: List[Dict[str, Any]]) -> None:
        """Update the partitions section with modern design."""
        try:
            # Check if partitions container is initialized
            if not hasattr(self, 'partitions_container') or self.partitions_container is None:
                instance_id = getattr(self, '_instance_id', 'unknown')
                self.logger.warning(f"Instance #{instance_id}: Partitions container not initialized yet (hasattr: {hasattr(self, 'partitions_container')}, value: {getattr(self, 'partitions_container', None)})")

                # Try to use backup reference
                if hasattr(self, '_partitions_layout_backup') and self._partitions_layout_backup:
                    self.logger.info(f"Instance #{instance_id}: Using backup partitions container reference")
                    self.partitions_container = self._partitions_layout_backup
                else:
                    # Try to reinitialize the UI if it's not ready
                    if not self._ui_ready:
                        self.logger.info("UI not ready, deferring partition update")
                        return
                    else:
                        self.logger.error("UI is ready but partitions container is None - this is a bug!")
                        return

            self.logger.info(f"✅ Updating partitions: {len(partitions)} partitions found")

            # Update partition count indicator
            if hasattr(self, 'partition_count_label') and self.partition_count_label:
                count_text = f"{len(partitions)} partition{'s' if len(partitions) != 1 else ''}"
                self.partition_count_label.setText(count_text)

            # Clear existing partition widgets
            while self.partitions_container.count():
                child = self.partitions_container.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

            # Add new partition widgets with modern styling
            for partition in partitions:
                partition_widget = self._create_modern_partition_widget(partition)
                self.partitions_container.addWidget(partition_widget)

        except Exception as e:
            self.logger.error(f"Error updating partitions: {e}")
            import traceback
            traceback.print_exc()

    def _create_modern_partition_widget(self, partition: Dict[str, Any]) -> QFrame:
        """Create a modern widget for a single partition with improved design."""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff, stop:1 #fafbfc);
                border: 1px solid #e5e7eb;
                border-radius: 12px;
                padding: 20px;
                margin: 0px;
            }
            QFrame:hover {
                border-color: #3b82f6;
                box-shadow: 0 2px 8px rgba(59, 130, 246, 0.1);
            }
        """)

        layout = QHBoxLayout(frame)
        layout.setSpacing(20)

        # Left side - Partition info with better typography
        info_layout = QVBoxLayout()
        info_layout.setSpacing(8)

        # Device and mount point with modern styling
        device_text = f"{partition.get('device', 'Unknown')} → {partition.get('mountpoint', 'Unknown')}"
        device_label = QLabel(f"📁 {device_text}")
        device_label.setStyleSheet("""
            font-weight: 600;
            font-size: 15px;
            color: #1f2937;
            margin: 0px;
            letter-spacing: 0.1px;
        """)
        info_layout.addWidget(device_label)

        # File system with subtle styling
        fs_label = QLabel(f"File System: {partition.get('fstype', 'Unknown')}")
        fs_label.setStyleSheet("""
            color: #6b7280;
            font-size: 13px;
            font-weight: 500;
            margin: 0px;
        """)
        info_layout.addWidget(fs_label)

        layout.addLayout(info_layout)
        layout.addStretch(1)

        # Right side - Usage info with modern design
        usage_container = QFrame()
        usage_container.setStyleSheet("""
            QFrame {
                background: #f9fafb;
                border: 1px solid #f3f4f6;
                border-radius: 8px;
                padding: 12px 16px;
                margin: 0px;
            }
        """)

        usage_layout = QVBoxLayout(usage_container)
        usage_layout.setSpacing(4)
        usage_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Usage percentage with color coding
        percent = partition.get('percent', 0)
        if percent >= 90:
            color = "#dc2626"  # Red for critical
        elif percent >= 75:
            color = "#f59e0b"  # Orange for warning
        else:
            color = "#059669"  # Green for normal

        usage_label = QLabel(f"{percent:.1f}%")
        usage_label.setStyleSheet(f"""
            font-weight: 700;
            font-size: 18px;
            color: {color};
            margin: 0px;
        """)
        usage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        usage_layout.addWidget(usage_label)

        # Size info with better formatting
        used_gb = partition.get('used_gb', 0)
        total_gb = partition.get('total_gb', 0)
        size_label = QLabel(f"{used_gb:.1f} / {total_gb:.1f} GB")
        size_label.setStyleSheet("""
            color: #6b7280;
            font-size: 12px;
            font-weight: 500;
            margin: 0px;
        """)
        size_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        usage_layout.addWidget(size_label)

        layout.addWidget(usage_container)
        return frame

    def _refresh_data(self) -> None:
        """Refresh disk data."""
        if self.disk_service:
            if hasattr(self.disk_service, 'refresh_now'):
                self.disk_service.refresh_now()
            else:
                # Simple service - manually update
                self._update_simple_service()
            self.logger.info("🔄 Disk data refreshed")

    def force_update_with_data(self, data: Dict[str, Any]) -> None:
        """Force update the view with data, marking UI as ready if needed."""
        instance_id = getattr(self, '_instance_id', 'unknown')
        self.logger.info(f"🔧 Force updating instance #{instance_id} with data")

        # Check if UI components are available
        if not self.circular_progress or not self.used_card or not hasattr(self, 'usage_card'):
            self.logger.warning(f"Instance #{instance_id}: UI components not available, reinitializing UI...")
            # Reinitialize UI if components are missing
            self.init_ui()

        # Ensure UI is marked as ready
        self._ui_ready = True

        # Ensure disk service is available
        if not self.disk_service:
            self._setup_service()

        # Force update
        self.update_data(data)

    # Historical data methods

    def _on_device_filter_changed(self, device_text: str):
        """Handle device filter change."""
        self._refresh_historical_data()

    def _on_time_range_changed(self, range_type: str, value: int):
        """Handle time range change."""
        self._refresh_historical_data()

    def _refresh_historical_data(self):
        """Refresh historical data displays."""
        if not self.enable_historical or not self.disk_service:
            return

        try:
            # Get selected device filter
            device_path = None
            if self.device_filter and self.device_filter.currentText() != "All Devices":
                device_path = self.device_filter.currentText()

            # Get time range
            if self.historical_chart:
                range_type, value = self.historical_chart.time_selector.get_current_range()

                # Get historical data
                if range_type == "hours":
                    historical_data = self.disk_service.get_historical_data(value, device_path)
                else:  # days
                    historical_data = self.disk_service.get_usage_trends(value, device_path)

                # Update chart
                if historical_data:
                    chart_data = []
                    for record in historical_data:
                        timestamp_str = record.get('timestamp') or record.get('hour_timestamp')
                        if timestamp_str:
                            try:
                                timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                                usage_percent = record.get('usage_percent') or record.get('avg_usage_percent', 0)
                                chart_data.append((timestamp, usage_percent))
                            except:
                                continue

                    self.historical_chart.set_data(chart_data, device_path)
                else:
                    self.historical_chart.clear_data()

                # Update summary stats
                if self.summary_stats:
                    self.summary_stats.update_stats(historical_data)

                # Update historical table
                if self.historical_table:
                    self.historical_table.set_data(historical_data[:100])  # Limit to 100 records

            # Update alerts
            if self.alerts_widget:
                alerts = self.disk_service.get_current_alerts()
                self.alerts_widget.set_alerts(alerts)

        except Exception as e:
            self.logger.error(f"Failed to refresh historical data: {e}")

    def _update_device_filter(self):
        """Update device filter options."""
        if not self.device_filter or not self.disk_service:
            return

        try:
            # Get current partitions
            data = self.disk_service.get_data()
            devices = set()

            for partition in data.get('partitions', []):
                device = partition.get('device', '')
                if device:
                    devices.add(device)

            # Update filter options
            current_selection = self.device_filter.currentText()
            self.device_filter.clear()
            self.device_filter.addItem("All Devices")

            for device in sorted(devices):
                self.device_filter.addItem(device)

            # Restore selection if possible
            index = self.device_filter.findText(current_selection)
            if index >= 0:
                self.device_filter.setCurrentIndex(index)

        except Exception as e:
            self.logger.error(f"Failed to update device filter: {e}")

    def _open_export_dialog(self):
        """Open the export dialog."""
        try:
            from ui.dialogs.export_dialog import ExportDialog
            from services.export_service import ExportService

            # Create export service with database
            export_service = ExportService(self.disk_service.database if self.disk_service else None)

            # Open export dialog
            dialog = ExportDialog(export_service, self)
            dialog.exec()

        except Exception as e:
            self.logger.error(f"Failed to open export dialog: {e}")
            QMessageBox.critical(self, "Export Error", f"Failed to open export dialog: {e}")

    def _quick_export_csv(self):
        """Quick export to CSV format."""
        try:
            from services.export_service import ExportService, ExportRequest, ExportFormat, ReportType

            if not self.disk_service or not self.disk_service.database:
                QMessageBox.warning(self, "Export Error", "Database not available for export")
                return

            # Get save location
            default_filename = f"topdeck_usage_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Export to CSV", default_filename, "CSV Files (*.csv)"
            )

            if not file_path:
                return

            # Create export request for last 24 hours
            now = datetime.now()
            start_date = now - timedelta(hours=24)

            request = ExportRequest(
                format=ExportFormat.CSV,
                report_type=ReportType.DETAILED_HISTORY,
                start_date=start_date,
                end_date=now,
                output_path=os.path.dirname(file_path),
                filename=os.path.basename(file_path)
            )

            # Create export service and export
            export_service = ExportService(self.disk_service.database)
            result = export_service.export_data(request)

            if result['success']:
                QMessageBox.information(
                    self, "Export Complete",
                    f"Data exported successfully to:\n{result['file_path']}\n\n"
                    f"Records: {result['record_count']:,}"
                )
            else:
                QMessageBox.critical(
                    self, "Export Failed",
                    f"Export failed: {result.get('error', 'Unknown error')}"
                )

        except Exception as e:
            self.logger.error(f"Quick export failed: {e}")
            QMessageBox.critical(self, "Export Error", f"Quick export failed: {e}")

    def _on_service_data_updated(self, data: Dict[str, Any]):
        """Handle real-time data updates from service."""
        try:
            # Update real-time displays
            self.update_data(data)

            # Update device filter if needed
            self._update_device_filter()

        except Exception as e:
            self.logger.error(f"Failed to handle service data update: {e}")

    def _on_alert_triggered(self, alert: Dict[str, Any]):
        """Handle alert notifications."""
        try:
            self.logger.warning(f"Disk usage alert: {alert.get('message', 'Unknown alert')}")

            # Show desktop notification if enabled
            if hasattr(self, 'enable_notifications') and self.enable_notifications.isChecked():
                # In a real implementation, you'd show a system notification
                pass

        except Exception as e:
            self.logger.error(f"Failed to handle alert: {e}")
