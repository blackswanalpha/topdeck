"""Data export and reporting service for disk usage monitoring."""

import csv
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from core.logger import get_logger


class ExportFormat(Enum):
    """Supported export formats."""
    CSV = "csv"
    JSON = "json"
    EXCEL = "excel"
    HTML = "html"


class ReportType(Enum):
    """Types of reports."""
    USAGE_SUMMARY = "usage_summary"
    DETAILED_HISTORY = "detailed_history"
    TREND_ANALYSIS = "trend_analysis"
    ALERT_HISTORY = "alert_history"
    SYSTEM_OVERVIEW = "system_overview"


@dataclass
class ExportRequest:
    """Export request configuration."""
    format: ExportFormat
    report_type: ReportType
    start_date: datetime
    end_date: datetime
    device_filter: Optional[str] = None
    include_io_stats: bool = True
    include_metadata: bool = True
    output_path: Optional[str] = None
    filename: Optional[str] = None


class ExportService:
    """Service for exporting disk usage data and generating reports."""
    
    def __init__(self, database=None):
        """Initialize export service.
        
        Args:
            database: Database instance for data retrieval
        """
        self.logger = get_logger(self.__class__.__name__)
        self.database = database
        
        # Default output directory
        self.default_output_dir = Path.home() / "Downloads" / "TopDeck_Reports"
        self.default_output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info("ExportService initialized")
    
    def export_data(self, request: ExportRequest) -> Dict[str, Any]:
        """Export data according to the request.
        
        Args:
            request: Export request configuration
            
        Returns:
            Dictionary with export results
        """
        try:
            self.logger.info(f"Starting export: {request.report_type.value} in {request.format.value} format")
            
            # Get data based on report type
            data = self._get_report_data(request)
            
            if not data:
                return {
                    'success': False,
                    'error': 'No data available for the specified criteria',
                    'file_path': None
                }
            
            # Generate filename if not provided
            if not request.filename:
                request.filename = self._generate_filename(request)
            
            # Determine output path
            if not request.output_path:
                request.output_path = str(self.default_output_dir)
            
            # Ensure output directory exists
            Path(request.output_path).mkdir(parents=True, exist_ok=True)
            
            # Full file path
            file_path = Path(request.output_path) / request.filename
            
            # Export based on format
            if request.format == ExportFormat.CSV:
                success = self._export_csv(data, file_path, request)
            elif request.format == ExportFormat.JSON:
                success = self._export_json(data, file_path, request)
            elif request.format == ExportFormat.EXCEL:
                success = self._export_excel(data, file_path, request)
            elif request.format == ExportFormat.HTML:
                success = self._export_html(data, file_path, request)
            else:
                return {
                    'success': False,
                    'error': f'Unsupported export format: {request.format.value}',
                    'file_path': None
                }
            
            if success:
                self.logger.info(f"Export completed successfully: {file_path}")
                return {
                    'success': True,
                    'file_path': str(file_path),
                    'record_count': len(data),
                    'file_size': file_path.stat().st_size if file_path.exists() else 0
                }
            else:
                return {
                    'success': False,
                    'error': 'Export failed during file generation',
                    'file_path': None
                }
                
        except Exception as e:
            self.logger.error(f"Export failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'file_path': None
            }
    
    def _get_report_data(self, request: ExportRequest) -> List[Dict[str, Any]]:
        """Get data for the specified report type.
        
        Args:
            request: Export request configuration
            
        Returns:
            List of data records
        """
        if not self.database:
            self.logger.warning("No database available for data export")
            return []
        
        try:
            if request.report_type == ReportType.DETAILED_HISTORY:
                return self.database.export_data(
                    request.start_date, 
                    request.end_date, 
                    request.device_filter
                )
            
            elif request.report_type == ReportType.USAGE_SUMMARY:
                return self._generate_usage_summary(request)
            
            elif request.report_type == ReportType.TREND_ANALYSIS:
                return self._generate_trend_analysis(request)
            
            elif request.report_type == ReportType.ALERT_HISTORY:
                return self._get_alert_history(request)
            
            elif request.report_type == ReportType.SYSTEM_OVERVIEW:
                return self._generate_system_overview(request)
            
            else:
                self.logger.error(f"Unsupported report type: {request.report_type.value}")
                return []
                
        except Exception as e:
            self.logger.error(f"Failed to get report data: {e}")
            return []
    
    def _generate_usage_summary(self, request: ExportRequest) -> List[Dict[str, Any]]:
        """Generate usage summary report.

        Args:
            request: Export request configuration

        Returns:
            List of summary records
        """
        try:
            # Try to get hourly aggregated data first
            data = self.database.get_usage_trends(
                (request.end_date - request.start_date).days,
                request.device_filter
            )

            # If no hourly data, fall back to detailed data
            if not data:
                data = self.database.export_data(
                    request.start_date,
                    request.end_date,
                    request.device_filter
                )

            if not data:
                return []
            
            # Group by device and calculate summary statistics
            device_summaries = {}
            
            for record in data:
                device = record.get('device_path', 'Unknown')
                mount_point = record.get('mount_point', 'Unknown')
                key = f"{device}:{mount_point}"

                if key not in device_summaries:
                    device_summaries[key] = {
                        'device_path': device,
                        'mount_point': mount_point,
                        'filesystem_type': record.get('filesystem_type', 'Unknown'),
                        'avg_usage_percent': [],
                        'max_usage_percent': 0,
                        'min_usage_percent': 100,
                        'avg_total_gb': 0,
                        'sample_count': 0
                    }

                summary = device_summaries[key]

                # Handle both hourly aggregated and detailed data
                if 'avg_usage_percent' in record:
                    # Hourly aggregated data
                    usage_percent = record.get('avg_usage_percent', 0)
                    total_bytes = record.get('avg_total_bytes', 0)
                else:
                    # Detailed data
                    usage_percent = record.get('usage_percent', 0)
                    total_bytes = record.get('total_bytes', 0)

                summary['avg_usage_percent'].append(usage_percent)
                summary['max_usage_percent'] = max(summary['max_usage_percent'], usage_percent)
                summary['min_usage_percent'] = min(summary['min_usage_percent'], usage_percent)
                summary['avg_total_gb'] = total_bytes / (1024**3) if total_bytes else 0
                summary['sample_count'] += 1
            
            # Calculate final averages
            summaries = []
            for key, summary in device_summaries.items():
                if summary['avg_usage_percent']:
                    summary['avg_usage_percent'] = sum(summary['avg_usage_percent']) / len(summary['avg_usage_percent'])
                else:
                    summary['avg_usage_percent'] = 0
                
                summary['period_start'] = request.start_date.isoformat()
                summary['period_end'] = request.end_date.isoformat()
                summaries.append(summary)
            
            return summaries
            
        except Exception as e:
            self.logger.error(f"Failed to generate usage summary: {e}")
            return []
    
    def _generate_trend_analysis(self, request: ExportRequest) -> List[Dict[str, Any]]:
        """Generate trend analysis report.
        
        Args:
            request: Export request configuration
            
        Returns:
            List of trend analysis records
        """
        try:
            # Get hourly data for trend analysis
            data = self.database.get_usage_trends(
                (request.end_date - request.start_date).days,
                request.device_filter
            )
            
            if not data:
                return []
            
            # Group by device and analyze trends
            device_trends = {}
            
            for record in data:
                device = record.get('device_path', 'Unknown')
                mount_point = record.get('mount_point', 'Unknown')
                key = f"{device}:{mount_point}"
                
                if key not in device_trends:
                    device_trends[key] = {
                        'device_path': device,
                        'mount_point': mount_point,
                        'data_points': []
                    }
                
                device_trends[key]['data_points'].append({
                    'timestamp': record.get('hour_timestamp'),
                    'usage_percent': record.get('avg_usage_percent', 0),
                    'total_gb': record.get('avg_total_bytes', 0) / (1024**3),
                    'used_gb': record.get('avg_used_bytes', 0) / (1024**3)
                })
            
            # Calculate trends
            trends = []
            for key, device_data in device_trends.items():
                if len(device_data['data_points']) < 2:
                    continue
                
                # Sort by timestamp
                device_data['data_points'].sort(key=lambda x: x['timestamp'])
                
                # Calculate trend
                first_usage = device_data['data_points'][0]['usage_percent']
                last_usage = device_data['data_points'][-1]['usage_percent']
                usage_change = last_usage - first_usage
                
                # Calculate average daily change
                time_span_days = (request.end_date - request.start_date).days
                daily_change = usage_change / time_span_days if time_span_days > 0 else 0
                
                trend_data = {
                    'device_path': device_data['device_path'],
                    'mount_point': device_data['mount_point'],
                    'start_usage_percent': first_usage,
                    'end_usage_percent': last_usage,
                    'usage_change_percent': usage_change,
                    'daily_change_percent': daily_change,
                    'trend_direction': 'increasing' if usage_change > 0 else 'decreasing' if usage_change < 0 else 'stable',
                    'data_points_count': len(device_data['data_points']),
                    'period_start': request.start_date.isoformat(),
                    'period_end': request.end_date.isoformat()
                }
                
                trends.append(trend_data)
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Failed to generate trend analysis: {e}")
            return []
    
    def _get_alert_history(self, request: ExportRequest) -> List[Dict[str, Any]]:
        """Get alert history for the specified period.
        
        Args:
            request: Export request configuration
            
        Returns:
            List of alert records
        """
        try:
            # This would typically come from an alert history table
            # For now, return empty list as alert history storage is not implemented
            self.logger.info("Alert history export not yet implemented")
            return []
            
        except Exception as e:
            self.logger.error(f"Failed to get alert history: {e}")
            return []
    
    def _generate_system_overview(self, request: ExportRequest) -> List[Dict[str, Any]]:
        """Generate system overview report.
        
        Args:
            request: Export request configuration
            
        Returns:
            List of system overview records
        """
        try:
            # Get database statistics
            db_stats = self.database.get_database_stats() if self.database else {}
            
            # Get partition list
            partitions = self.database.get_partition_list() if self.database else []
            
            # Create system overview
            overview = {
                'report_generated': datetime.now().isoformat(),
                'period_start': request.start_date.isoformat(),
                'period_end': request.end_date.isoformat(),
                'database_stats': db_stats,
                'total_partitions': len(partitions),
                'active_partitions': len([p for p in partitions if p.get('is_active', False)]),
                'partitions': partitions
            }
            
            return [overview]
            
        except Exception as e:
            self.logger.error(f"Failed to generate system overview: {e}")
            return []
    
    def _generate_filename(self, request: ExportRequest) -> str:
        """Generate filename for export.
        
        Args:
            request: Export request configuration
            
        Returns:
            Generated filename
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        device_suffix = f"_{request.device_filter.replace('/', '_')}" if request.device_filter else ""
        
        filename = f"topdeck_{request.report_type.value}{device_suffix}_{timestamp}.{request.format.value}"
        return filename

    def _export_csv(self, data: List[Dict[str, Any]], file_path: Path, request: ExportRequest) -> bool:
        """Export data to CSV format.

        Args:
            data: Data to export
            file_path: Output file path
            request: Export request configuration

        Returns:
            True if export was successful
        """
        try:
            if not data:
                return False

            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                # Get all possible field names
                fieldnames = set()
                for record in data:
                    fieldnames.update(record.keys())

                fieldnames = sorted(list(fieldnames))

                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()

                for record in data:
                    # Convert complex objects to strings
                    clean_record = {}
                    for key, value in record.items():
                        if isinstance(value, (dict, list)):
                            clean_record[key] = json.dumps(value)
                        else:
                            clean_record[key] = value

                    writer.writerow(clean_record)

            return True

        except Exception as e:
            self.logger.error(f"Failed to export CSV: {e}")
            return False

    def _export_json(self, data: List[Dict[str, Any]], file_path: Path, request: ExportRequest) -> bool:
        """Export data to JSON format.

        Args:
            data: Data to export
            file_path: Output file path
            request: Export request configuration

        Returns:
            True if export was successful
        """
        try:
            export_data = {
                'metadata': {
                    'export_timestamp': datetime.now().isoformat(),
                    'report_type': request.report_type.value,
                    'period_start': request.start_date.isoformat(),
                    'period_end': request.end_date.isoformat(),
                    'device_filter': request.device_filter,
                    'record_count': len(data),
                    'generated_by': 'TopDeck Disk Usage Monitor'
                },
                'data': data
            }

            with open(file_path, 'w', encoding='utf-8') as jsonfile:
                json.dump(export_data, jsonfile, indent=2, default=str)

            return True

        except Exception as e:
            self.logger.error(f"Failed to export JSON: {e}")
            return False

    def _export_excel(self, data: List[Dict[str, Any]], file_path: Path, request: ExportRequest) -> bool:
        """Export data to Excel format.

        Args:
            data: Data to export
            file_path: Output file path
            request: Export request configuration

        Returns:
            True if export was successful
        """
        try:
            # Try to import openpyxl for Excel export
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, PatternFill, Alignment
                from openpyxl.utils.dataframe import dataframe_to_rows
            except ImportError:
                self.logger.error("openpyxl not available for Excel export")
                return False

            if not data:
                return False

            wb = Workbook()
            ws = wb.active
            ws.title = request.report_type.value.replace('_', ' ').title()

            # Add metadata
            ws['A1'] = 'TopDeck Disk Usage Report'
            ws['A1'].font = Font(bold=True, size=14)

            ws['A2'] = f'Report Type: {request.report_type.value.replace("_", " ").title()}'
            ws['A3'] = f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
            ws['A4'] = f'Period: {request.start_date.strftime("%Y-%m-%d")} to {request.end_date.strftime("%Y-%m-%d")}'

            if request.device_filter:
                ws['A5'] = f'Device Filter: {request.device_filter}'
                start_row = 7
            else:
                start_row = 6

            # Add headers
            if data:
                headers = list(data[0].keys())
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=start_row, column=col, value=header.replace('_', ' ').title())
                    cell.font = Font(bold=True)
                    cell.fill = PatternFill(start_color='CCCCCC', end_color='CCCCCC', fill_type='solid')

                # Add data
                for row_idx, record in enumerate(data, start_row + 1):
                    for col_idx, header in enumerate(headers, 1):
                        value = record.get(header, '')
                        if isinstance(value, (dict, list)):
                            value = json.dumps(value)
                        ws.cell(row=row_idx, column=col_idx, value=value)

                # Auto-adjust column widths
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width

            wb.save(file_path)
            return True

        except Exception as e:
            self.logger.error(f"Failed to export Excel: {e}")
            return False

    def _export_html(self, data: List[Dict[str, Any]], file_path: Path, request: ExportRequest) -> bool:
        """Export data to HTML format.

        Args:
            data: Data to export
            file_path: Output file path
            request: Export request configuration

        Returns:
            True if export was successful
        """
        try:
            if not data:
                return False

            html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>TopDeck Disk Usage Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f8f9fa; padding: 20px; border-radius: 5px; margin-bottom: 20px; }}
        .metadata {{ margin-bottom: 10px; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; font-weight: bold; }}
        tr:nth-child(even) {{ background-color: #f9f9f9; }}
        .number {{ text-align: right; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>TopDeck Disk Usage Report</h1>
        <div class="metadata">
            <strong>Report Type:</strong> {request.report_type.value.replace('_', ' ').title()}<br>
            <strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br>
            <strong>Period:</strong> {request.start_date.strftime('%Y-%m-%d')} to {request.end_date.strftime('%Y-%m-%d')}<br>
            <strong>Records:</strong> {len(data)}
"""

            if request.device_filter:
                html_content += f"            <strong>Device Filter:</strong> {request.device_filter}<br>\n"

            html_content += """        </div>
    </div>

    <table>
        <thead>
            <tr>
"""

            # Add headers
            if data:
                headers = list(data[0].keys())
                for header in headers:
                    html_content += f"                <th>{header.replace('_', ' ').title()}</th>\n"

                html_content += """            </tr>
        </thead>
        <tbody>
"""

                # Add data rows
                for record in data:
                    html_content += "            <tr>\n"
                    for header in headers:
                        value = record.get(header, '')
                        if isinstance(value, (dict, list)):
                            value = json.dumps(value)

                        # Apply number class for numeric values
                        css_class = ""
                        if isinstance(value, (int, float)):
                            css_class = ' class="number"'

                        html_content += f"                <td{css_class}>{value}</td>\n"
                    html_content += "            </tr>\n"

            html_content += """        </tbody>
    </table>
</body>
</html>
"""

            with open(file_path, 'w', encoding='utf-8') as htmlfile:
                htmlfile.write(html_content)

            return True

        except Exception as e:
            self.logger.error(f"Failed to export HTML: {e}")
            return False

    def get_available_formats(self) -> List[str]:
        """Get list of available export formats.

        Returns:
            List of format names
        """
        return [fmt.value for fmt in ExportFormat]

    def get_available_report_types(self) -> List[str]:
        """Get list of available report types.

        Returns:
            List of report type names
        """
        return [rpt.value for rpt in ReportType]
