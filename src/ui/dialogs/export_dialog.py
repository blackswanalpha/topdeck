"""Export dialog for generating disk usage reports."""

import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
                            QLabel, QComboBox, QDateTimeEdit, QCheckBox,
                            QPushButton, QFileDialog, QMessageBox, QProgressBar,
                            QTextEdit, QGroupBox, QLineEdit, QSpinBox)
from PyQt6.QtCore import Qt, QDateTime, QThread, pyqtSignal
from PyQt6.QtGui import QFont

from core.logger import get_logger
from services.export_service import ExportService, ExportRequest, ExportFormat, ReportType


class ExportWorker(QThread):
    """Worker thread for export operations."""
    
    progress_updated = pyqtSignal(int)
    status_updated = pyqtSignal(str)
    export_completed = pyqtSignal(dict)
    export_failed = pyqtSignal(str)
    
    def __init__(self, export_service: ExportService, request: ExportRequest):
        super().__init__()
        self.export_service = export_service
        self.request = request
        self.logger = get_logger(self.__class__.__name__)
    
    def run(self):
        """Run export operation."""
        try:
            self.status_updated.emit("Preparing export...")
            self.progress_updated.emit(10)
            
            self.status_updated.emit("Retrieving data...")
            self.progress_updated.emit(30)
            
            # Perform export
            result = self.export_service.export_data(self.request)
            
            self.progress_updated.emit(90)
            self.status_updated.emit("Finalizing...")
            
            self.progress_updated.emit(100)
            
            if result['success']:
                self.status_updated.emit("Export completed successfully")
                self.export_completed.emit(result)
            else:
                self.export_failed.emit(result.get('error', 'Unknown error'))
                
        except Exception as e:
            self.logger.error(f"Export worker failed: {e}")
            self.export_failed.emit(str(e))


class ExportDialog(QDialog):
    """Dialog for configuring and executing data exports."""
    
    def __init__(self, export_service: ExportService, parent=None):
        super().__init__(parent)
        self.export_service = export_service
        self.logger = get_logger(self.__class__.__name__)
        self.export_worker = None
        
        self.setWindowTitle("Export Disk Usage Data")
        self.setModal(True)
        self.resize(500, 600)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize export dialog UI."""
        layout = QVBoxLayout(self)
        
        # Report configuration
        config_group = QGroupBox("Report Configuration")
        config_layout = QFormLayout(config_group)
        
        # Report type
        self.report_type_combo = QComboBox()
        report_types = [
            ("Detailed History", ReportType.DETAILED_HISTORY),
            ("Usage Summary", ReportType.USAGE_SUMMARY),
            ("Trend Analysis", ReportType.TREND_ANALYSIS),
            ("System Overview", ReportType.SYSTEM_OVERVIEW),
            ("Alert History", ReportType.ALERT_HISTORY)
        ]
        
        for display_name, report_type in report_types:
            self.report_type_combo.addItem(display_name, report_type)
        
        config_layout.addRow("Report Type:", self.report_type_combo)
        
        # Export format
        self.format_combo = QComboBox()
        formats = [
            ("CSV", ExportFormat.CSV),
            ("JSON", ExportFormat.JSON),
            ("Excel", ExportFormat.EXCEL),
            ("HTML", ExportFormat.HTML)
        ]
        
        for display_name, export_format in formats:
            self.format_combo.addItem(display_name, export_format)
        
        config_layout.addRow("Format:", self.format_combo)
        
        layout.addWidget(config_group)
        
        # Date range
        date_group = QGroupBox("Date Range")
        date_layout = QFormLayout(date_group)
        
        # Quick date range selector
        self.quick_range_combo = QComboBox()
        self.quick_range_combo.addItems([
            "Custom Range",
            "Last 24 Hours",
            "Last 3 Days", 
            "Last Week",
            "Last Month",
            "Last 3 Months",
            "Last Year"
        ])
        self.quick_range_combo.currentTextChanged.connect(self.on_quick_range_changed)
        date_layout.addRow("Quick Select:", self.quick_range_combo)
        
        # Start date
        self.start_date = QDateTimeEdit()
        self.start_date.setDateTime(QDateTime.currentDateTime().addDays(-7))
        self.start_date.setCalendarPopup(True)
        date_layout.addRow("Start Date:", self.start_date)
        
        # End date
        self.end_date = QDateTimeEdit()
        self.end_date.setDateTime(QDateTime.currentDateTime())
        self.end_date.setCalendarPopup(True)
        date_layout.addRow("End Date:", self.end_date)
        
        layout.addWidget(date_group)
        
        # Filters
        filter_group = QGroupBox("Filters")
        filter_layout = QFormLayout(filter_group)
        
        # Device filter
        self.device_filter = QComboBox()
        self.device_filter.setEditable(True)
        self.device_filter.addItem("All Devices")
        filter_layout.addRow("Device:", self.device_filter)
        
        layout.addWidget(filter_group)
        
        # Options
        options_group = QGroupBox("Options")
        options_layout = QVBoxLayout(options_group)
        
        self.include_io_stats = QCheckBox("Include I/O statistics")
        self.include_io_stats.setChecked(True)
        options_layout.addWidget(self.include_io_stats)
        
        self.include_metadata = QCheckBox("Include metadata")
        self.include_metadata.setChecked(True)
        options_layout.addWidget(self.include_metadata)
        
        layout.addWidget(options_group)
        
        # Output settings
        output_group = QGroupBox("Output")
        output_layout = QFormLayout(output_group)
        
        # Output directory
        output_dir_layout = QHBoxLayout()
        self.output_dir = QLineEdit()
        self.output_dir.setPlaceholderText("Default: ~/Downloads/TopDeck_Reports")
        output_dir_layout.addWidget(self.output_dir)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_output_directory)
        output_dir_layout.addWidget(browse_btn)
        
        output_layout.addRow("Directory:", output_dir_layout)
        
        # Custom filename
        self.custom_filename = QLineEdit()
        self.custom_filename.setPlaceholderText("Auto-generated filename")
        output_layout.addRow("Filename:", self.custom_filename)
        
        layout.addWidget(output_group)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("")
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.preview_btn = QPushButton("Preview")
        self.preview_btn.clicked.connect(self.preview_export)
        button_layout.addWidget(self.preview_btn)
        
        button_layout.addStretch()
        
        self.export_btn = QPushButton("Export")
        self.export_btn.clicked.connect(self.start_export)
        button_layout.addWidget(self.export_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        # Load available devices
        self.load_available_devices()
    
    def on_quick_range_changed(self, range_text: str):
        """Handle quick range selection change."""
        if range_text == "Custom Range":
            return
        
        now = QDateTime.currentDateTime()
        
        if range_text == "Last 24 Hours":
            start = now.addDays(-1)
        elif range_text == "Last 3 Days":
            start = now.addDays(-3)
        elif range_text == "Last Week":
            start = now.addDays(-7)
        elif range_text == "Last Month":
            start = now.addMonths(-1)
        elif range_text == "Last 3 Months":
            start = now.addMonths(-3)
        elif range_text == "Last Year":
            start = now.addYears(-1)
        else:
            return
        
        self.start_date.setDateTime(start)
        self.end_date.setDateTime(now)
    
    def browse_output_directory(self):
        """Browse for output directory."""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Output Directory", self.output_dir.text()
        )
        if directory:
            self.output_dir.setText(directory)
    
    def load_available_devices(self):
        """Load available devices for filtering."""
        try:
            # This would typically come from the database or disk service
            # For now, just add a placeholder
            self.device_filter.addItem("/dev/sda1")
            self.device_filter.addItem("/dev/sda2")
            
        except Exception as e:
            self.logger.error(f"Failed to load available devices: {e}")
    
    def create_export_request(self) -> ExportRequest:
        """Create export request from UI settings."""
        # Get selected values
        report_type = self.report_type_combo.currentData()
        export_format = self.format_combo.currentData()
        
        start_date = self.start_date.dateTime().toPython()
        end_date = self.end_date.dateTime().toPython()
        
        device_filter = None
        if self.device_filter.currentText() != "All Devices":
            device_filter = self.device_filter.currentText()
        
        output_path = self.output_dir.text() if self.output_dir.text() else None
        filename = self.custom_filename.text() if self.custom_filename.text() else None
        
        return ExportRequest(
            format=export_format,
            report_type=report_type,
            start_date=start_date,
            end_date=end_date,
            device_filter=device_filter,
            include_io_stats=self.include_io_stats.isChecked(),
            include_metadata=self.include_metadata.isChecked(),
            output_path=output_path,
            filename=filename
        )
    
    def preview_export(self):
        """Preview export data."""
        try:
            request = self.create_export_request()
            
            # Get a small sample of data for preview
            preview_data = self.export_service._get_report_data(request)
            
            if not preview_data:
                QMessageBox.information(self, "Preview", "No data available for the specified criteria.")
                return
            
            # Show preview dialog
            preview_dialog = ExportPreviewDialog(preview_data[:10], self)  # Show first 10 records
            preview_dialog.exec()
            
        except Exception as e:
            self.logger.error(f"Preview failed: {e}")
            QMessageBox.critical(self, "Preview Error", f"Failed to generate preview: {e}")
    
    def start_export(self):
        """Start export operation."""
        try:
            # Validate inputs
            if self.start_date.dateTime() >= self.end_date.dateTime():
                QMessageBox.warning(self, "Invalid Date Range", "Start date must be before end date.")
                return
            
            request = self.create_export_request()
            
            # Disable UI during export
            self.export_btn.setEnabled(False)
            self.preview_btn.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.status_label.setVisible(True)
            
            # Start export worker
            self.export_worker = ExportWorker(self.export_service, request)
            self.export_worker.progress_updated.connect(self.progress_bar.setValue)
            self.export_worker.status_updated.connect(self.status_label.setText)
            self.export_worker.export_completed.connect(self.on_export_completed)
            self.export_worker.export_failed.connect(self.on_export_failed)
            self.export_worker.start()
            
        except Exception as e:
            self.logger.error(f"Failed to start export: {e}")
            QMessageBox.critical(self, "Export Error", f"Failed to start export: {e}")
            self.reset_ui()
    
    def on_export_completed(self, result: Dict[str, Any]):
        """Handle export completion."""
        self.reset_ui()
        
        file_path = result.get('file_path', '')
        record_count = result.get('record_count', 0)
        file_size = result.get('file_size', 0)
        
        message = f"Export completed successfully!\n\n"
        message += f"File: {file_path}\n"
        message += f"Records: {record_count:,}\n"
        message += f"Size: {file_size:,} bytes"
        
        reply = QMessageBox.information(
            self, "Export Complete", message,
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Open
        )
        
        if reply == QMessageBox.StandardButton.Open:
            # Open file location
            import subprocess
            import platform
            
            if platform.system() == "Windows":
                subprocess.run(["explorer", "/select,", file_path])
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", "-R", file_path])
            else:  # Linux
                subprocess.run(["xdg-open", os.path.dirname(file_path)])
        
        self.accept()
    
    def on_export_failed(self, error: str):
        """Handle export failure."""
        self.reset_ui()
        QMessageBox.critical(self, "Export Failed", f"Export failed: {error}")
    
    def reset_ui(self):
        """Reset UI to normal state."""
        self.export_btn.setEnabled(True)
        self.preview_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.status_label.setVisible(False)


class ExportPreviewDialog(QDialog):
    """Dialog for previewing export data."""
    
    def __init__(self, data, parent=None):
        super().__init__(parent)
        self.data = data
        
        self.setWindowTitle("Export Preview")
        self.setModal(True)
        self.resize(700, 400)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize preview dialog UI."""
        layout = QVBoxLayout(self)
        
        # Info label
        info_label = QLabel(f"Preview of first {len(self.data)} records:")
        info_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(info_label)
        
        # Preview text
        preview_text = QTextEdit()
        preview_text.setReadOnly(True)
        preview_text.setFont(QFont("Courier", 9))
        
        # Format data for preview
        if self.data:
            import json
            preview_content = json.dumps(self.data, indent=2, default=str)
            preview_text.setPlainText(preview_content)
        else:
            preview_text.setPlainText("No data to preview")
        
        layout.addWidget(preview_text)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
