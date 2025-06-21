"""Disk usage monitoring service with database integration."""

import psutil
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from PyQt6.QtCore import QTimer, QObject, pyqtSignal

# Simple fallback logger
class SimpleLogger:
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass

# Simple base service for fallback
class SimpleBaseService:
    def __init__(self, refresh_interval=5000):
        self.logger = SimpleLogger()
        self.refresh_interval = refresh_interval
        self._is_running = False

    def start(self):
        """Start the service."""
        self._is_running = True
        self.logger.info(f"Starting {self.__class__.__name__}")

    def stop(self):
        """Stop the service."""
        self._is_running = False
        self.logger.info(f"Stopping {self.__class__.__name__}")

    def is_running(self):
        """Check if service is running."""
        return self._is_running

    def refresh_now(self):
        """Force refresh (placeholder)."""
        pass

    def get_last_data(self):
        """Get last data (placeholder)."""
        return None

class DiskService(SimpleBaseService, QObject):
    """Enhanced service for monitoring disk usage and partitions with database integration."""

    # Signals for real-time updates
    data_updated = pyqtSignal(dict)
    alert_triggered = pyqtSignal(dict)

    def __init__(self, refresh_interval: int = 5000, enable_database: bool = True,
                 collection_interval: int = 300):
        """Initialize enhanced disk service.

        Args:
            refresh_interval: UI refresh interval in milliseconds
            enable_database: Whether to enable database storage
            collection_interval: Database collection interval in seconds (default: 5 minutes)
        """
        SimpleBaseService.__init__(self, refresh_interval)
        QObject.__init__(self)

        self.enable_database = enable_database
        self.collection_interval = collection_interval
        self.database = None
        self._collection_thread = None
        self._stop_collection = threading.Event()
        self._last_collection = None
        self._alert_thresholds = {
            'warning': 85.0,  # 85% usage warning
            'critical': 95.0  # 95% usage critical
        }

        # Initialize alert service integration
        self.alert_service = None
        self._init_alert_service()

        # Initialize database if enabled
        if self.enable_database:
            self._initialize_database()

        # Start background collection
        self._start_background_collection()

    def _init_alert_service(self) -> None:
        """Initialize alert service integration."""
        try:
            from services.alert_service import alert_service
            self.alert_service = alert_service

            # Set initial thresholds
            self.alert_service.set_thresholds(
                self._alert_thresholds['warning'],
                self._alert_thresholds['critical']
            )

            self.logger.info("Alert service integration initialized")
        except ImportError:
            self.logger.warning("Alert service not available")
            self.alert_service = None
        except Exception as e:
            self.logger.error(f"Failed to initialize alert service: {e}")
            self.alert_service = None

    def _initialize_database(self) -> None:
        """Initialize database connection."""
        try:
            from database.disk_usage_db import DiskUsageDatabase
            self.database = DiskUsageDatabase()
            self.logger.info("Database initialized successfully")
        except ImportError:
            self.logger.warning("Database module not available, running without database")
            self.enable_database = False
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            self.enable_database = False

    def _start_background_collection(self) -> None:
        """Start background data collection thread."""
        if not self.enable_database:
            return

        self._stop_collection.clear()
        self._collection_thread = threading.Thread(
            target=self._collection_worker,
            daemon=True,
            name="DiskDataCollector"
        )
        self._collection_thread.start()
        self.logger.info(f"Started background data collection (interval: {self.collection_interval}s)")

    def _collection_worker(self) -> None:
        """Background worker for periodic data collection."""
        while not self._stop_collection.is_set():
            try:
                # Collect and store data
                self._collect_and_store_data()

                # Wait for next collection interval
                self._stop_collection.wait(self.collection_interval)

            except Exception as e:
                self.logger.error(f"Error in collection worker: {e}")
                # Wait a bit before retrying
                self._stop_collection.wait(60)

    def _collect_and_store_data(self) -> None:
        """Collect current data and store to database."""
        if not self.database:
            return

        try:
            # Get current disk data
            data = self.get_data()

            if 'error' in data:
                self.logger.warning(f"Skipping data collection due to error: {data['error']}")
                return

            # Store each partition's data
            for partition in data.get('partitions', []):
                # Convert to database models
                from database.models import PartitionInfo, IOStats

                partition_info = PartitionInfo(
                    device_path=partition['device'],
                    mount_point=partition['mountpoint'],
                    filesystem_type=partition['fstype'],
                    total_bytes=partition['total'],
                    used_bytes=partition['used'],
                    free_bytes=partition['free'],
                    usage_percent=partition['percent']
                )

                # Convert I/O stats if available
                io_stats = None
                if data.get('io_stats'):
                    io_data = data['io_stats']
                    io_stats = IOStats(
                        read_count=io_data.get('read_count', 0),
                        write_count=io_data.get('write_count', 0),
                        read_bytes=io_data.get('read_bytes', 0),
                        write_bytes=io_data.get('write_bytes', 0),
                        read_time_ms=io_data.get('read_time', 0),
                        write_time_ms=io_data.get('write_time', 0)
                    )

                # Store to database
                success = self.database.store_disk_usage(partition_info, io_stats)
                if success:
                    self.logger.debug(f"Stored data for {partition['device']}")

                # Check for alerts
                self._check_usage_alerts(partition)

            self._last_collection = datetime.now()

            # Emit signal for real-time updates
            self.data_updated.emit(data)

        except Exception as e:
            self.logger.error(f"Failed to collect and store data: {e}")

    def _check_usage_alerts(self, partition: Dict[str, Any]) -> None:
        """Check if partition usage exceeds alert thresholds."""
        if not self.alert_service:
            return

        try:
            usage_percent = partition.get('percent', 0)
            device_path = partition.get('device', 'Unknown')
            mount_point = partition.get('mountpoint', 'Unknown')

            # Use alert service to check and create alerts
            alert = self.alert_service.check_disk_usage(device_path, mount_point, usage_percent)

            if alert:
                # Emit signal for backward compatibility
                alert_data = alert.to_dict()
                self.alert_triggered.emit(alert_data)

        except Exception as e:
            self.logger.error(f"Failed to check usage alerts: {e}")

    def stop(self) -> None:
        """Stop the service and background collection."""
        super().stop()

        # Stop background collection
        if self._collection_thread and self._collection_thread.is_alive():
            self._stop_collection.set()
            self._collection_thread.join(timeout=5)
            self.logger.info("Background data collection stopped")

    def get_data(self) -> Dict[str, Any]:
        """Get current disk usage data.

        Returns:
            Dictionary containing disk usage information
        """
        partitions = []

        try:
            # Get all disk partitions
            all_partitions = psutil.disk_partitions()
            self.logger.debug(f"Found {len(all_partitions)} disk partitions")

            for partition in all_partitions:
                try:
                    # Skip special filesystems that don't have meaningful usage stats
                    if partition.fstype in ['tmpfs', 'devtmpfs', 'squashfs', 'overlay', 'proc', 'sysfs', 'devpts']:
                        self.logger.debug(f"Skipping special filesystem: {partition.mountpoint} ({partition.fstype})")
                        continue

                    # Get usage statistics for this partition
                    usage = psutil.disk_usage(partition.mountpoint)

                    # Skip if total size is 0 (empty or virtual partitions)
                    if usage.total == 0:
                        self.logger.debug(f"Skipping zero-size partition: {partition.mountpoint}")
                        continue

                    partition_info = {
                        'device': partition.device,
                        'mountpoint': partition.mountpoint,
                        'fstype': partition.fstype,
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': round((usage.used / usage.total) * 100, 1) if usage.total > 0 else 0,
                        'total_gb': round(usage.total / (1024**3), 2),
                        'used_gb': round(usage.used / (1024**3), 2),
                        'free_gb': round(usage.free / (1024**3), 2)
                    }
                    partitions.append(partition_info)
                    self.logger.debug(f"Added partition: {partition.device} -> {partition.mountpoint} ({partition_info['percent']:.1f}% used)")

                except PermissionError:
                    # This can happen on Windows or with special partitions
                    self.logger.warning(f"Permission denied accessing {partition.mountpoint}")
                    continue
                except OSError as e:
                    # Handle cases where mountpoint is not accessible
                    self.logger.warning(f"OS error accessing {partition.mountpoint}: {e}")
                    continue
                except Exception as e:
                    self.logger.error(f"Error getting usage for {partition.mountpoint}: {e}")
                    continue

        except Exception as e:
            self.logger.error(f"Error getting disk partitions: {e}")
            # Return empty data on error
            return {
                'partitions': [],
                'io_stats': {},
                'total_partitions': 0,
                'error': str(e)
            }
        
        # Get disk I/O statistics
        try:
            disk_io = psutil.disk_io_counters()
            if disk_io:
                io_stats = {
                    'read_count': disk_io.read_count,
                    'write_count': disk_io.write_count,
                    'read_bytes': disk_io.read_bytes,
                    'write_bytes': disk_io.write_bytes,
                    'read_time': disk_io.read_time,
                    'write_time': disk_io.write_time,
                    'read_mb': round(disk_io.read_bytes / (1024**2), 2),
                    'write_mb': round(disk_io.write_bytes / (1024**2), 2)
                }
                self.logger.debug(f"I/O stats: {io_stats['read_mb']:.1f}MB read, {io_stats['write_mb']:.1f}MB written")
            else:
                io_stats = {}
                self.logger.debug("No disk I/O statistics available")
        except Exception as e:
            self.logger.error(f"Error getting disk I/O stats: {e}")
            io_stats = {}

        result = {
            'partitions': partitions,
            'io_stats': io_stats,
            'total_partitions': len(partitions)
        }

        self.logger.debug(f"Returning disk data with {len(partitions)} partitions")
        return result
    
    def get_partition_by_mountpoint(self, mountpoint: str) -> Dict[str, Any]:
        """Get specific partition information by mountpoint.
        
        Args:
            mountpoint: Mount point path
            
        Returns:
            Partition information dictionary or empty dict if not found
        """
        data = self.get_data()
        for partition in data['partitions']:
            if partition['mountpoint'] == mountpoint:
                return partition
        return {}
    
    def get_total_disk_usage(self) -> Dict[str, Any]:
        """Get total disk usage across all partitions.

        Returns:
            Dictionary with total usage statistics
        """
        try:
            data = self.get_data()
            total_size = 0
            total_used = 0
            total_free = 0

            partitions = data.get('partitions', [])
            self.logger.debug(f"Calculating total usage from {len(partitions)} partitions")

            for partition in partitions:
                total_size += partition.get('total', 0)
                total_used += partition.get('used', 0)
                total_free += partition.get('free', 0)

            if total_size == 0:
                self.logger.warning("Total disk size is 0, no valid partitions found")
                return {
                    'total_size': 0,
                    'total_used': 0,
                    'total_free': 0,
                    'total_percent': 0,
                    'total_size_gb': 0,
                    'total_used_gb': 0,
                    'total_free_gb': 0,
                    'error': 'No valid partitions found'
                }

            total_percent = round((total_used / total_size) * 100, 1)
            result = {
                'total_size': total_size,
                'total_used': total_used,
                'total_free': total_free,
                'total_percent': total_percent,
                'total_size_gb': round(total_size / (1024**3), 2),
                'total_used_gb': round(total_used / (1024**3), 2),
                'total_free_gb': round(total_free / (1024**3), 2)
            }

            self.logger.debug(f"Total disk usage: {total_percent:.1f}% ({result['total_used_gb']:.1f}GB used of {result['total_size_gb']:.1f}GB)")
            return result

        except Exception as e:
            self.logger.error(f"Error calculating total disk usage: {e}")
            return {
                'total_size': 0,
                'total_used': 0,
                'total_free': 0,
                'total_percent': 0,
                'total_size_gb': 0,
                'total_used_gb': 0,
                'total_free_gb': 0,
                'error': str(e)
            }

    # New methods for database integration

    def get_historical_data(self, hours: int = 24, device_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get historical disk usage data.

        Args:
            hours: Number of hours to look back
            device_path: Optional device path filter

        Returns:
            List of historical usage records
        """
        if not self.database:
            self.logger.warning("Database not available for historical data")
            return []

        try:
            return self.database.get_recent_usage(hours, device_path)
        except Exception as e:
            self.logger.error(f"Failed to get historical data: {e}")
            return []

    def get_usage_trends(self, days: int = 7, device_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get usage trends using hourly aggregated data.

        Args:
            days: Number of days to look back
            device_path: Optional device path filter

        Returns:
            List of hourly aggregated records
        """
        if not self.database:
            self.logger.warning("Database not available for trend data")
            return []

        try:
            return self.database.get_usage_trends(days, device_path)
        except Exception as e:
            self.logger.error(f"Failed to get usage trends: {e}")
            return []

    def get_current_alerts(self, threshold_percent: float = 90.0) -> List[Dict[str, Any]]:
        """Get current usage alerts.

        Args:
            threshold_percent: Usage percentage threshold for alerts

        Returns:
            List of current alerts
        """
        if not self.database:
            # Fallback to real-time check
            alerts = []
            try:
                data = self.get_data()
                for partition in data.get('partitions', []):
                    if partition.get('percent', 0) >= threshold_percent:
                        alerts.append({
                            'device_path': partition['device'],
                            'mount_point': partition['mountpoint'],
                            'filesystem_type': partition['fstype'],
                            'usage_percent': partition['percent'],
                            'used_gb': partition['used_gb'],
                            'total_gb': partition['total_gb'],
                            'timestamp': datetime.now().isoformat(),
                            'severity': 'critical' if partition['percent'] >= 95 else 'warning'
                        })
                return alerts
            except Exception as e:
                self.logger.error(f"Failed to get real-time alerts: {e}")
                return []

        try:
            return self.database.get_usage_alerts(threshold_percent)
        except Exception as e:
            self.logger.error(f"Failed to get current alerts: {e}")
            return []

    def export_usage_data(self, start_date: datetime, end_date: datetime,
                         device_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Export disk usage data for a date range.

        Args:
            start_date: Start date for export
            end_date: End date for export
            device_path: Optional device path filter

        Returns:
            List of usage records for export
        """
        if not self.database:
            self.logger.warning("Database not available for data export")
            return []

        try:
            return self.database.export_data(start_date, end_date, device_path)
        except Exception as e:
            self.logger.error(f"Failed to export data: {e}")
            return []

    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics.

        Returns:
            Dictionary with database statistics
        """
        if not self.database:
            return {'error': 'Database not available'}

        try:
            stats = self.database.get_database_stats()
            stats['last_collection'] = self._last_collection.isoformat() if self._last_collection else None
            stats['collection_interval'] = self.collection_interval
            stats['database_enabled'] = self.enable_database
            return stats
        except Exception as e:
            self.logger.error(f"Failed to get database stats: {e}")
            return {'error': str(e)}

    def force_data_collection(self) -> bool:
        """Force immediate data collection and storage.

        Returns:
            True if collection was successful
        """
        if not self.enable_database:
            self.logger.warning("Database not enabled for data collection")
            return False

        try:
            self._collect_and_store_data()
            return True
        except Exception as e:
            self.logger.error(f"Failed to force data collection: {e}")
            return False

    def set_alert_thresholds(self, warning: float = 85.0, critical: float = 95.0) -> None:
        """Set alert thresholds for disk usage.

        Args:
            warning: Warning threshold percentage
            critical: Critical threshold percentage
        """
        self._alert_thresholds['warning'] = warning
        self._alert_thresholds['critical'] = critical

        # Update alert service thresholds
        if self.alert_service:
            self.alert_service.set_thresholds(warning, critical)

        self.logger.info(f"Alert thresholds updated: warning={warning}%, critical={critical}%")

    def get_partition_history(self, device_path: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get historical data for a specific partition.

        Args:
            device_path: Device path to get history for
            hours: Number of hours to look back

        Returns:
            List of historical records for the partition
        """
        return self.get_historical_data(hours, device_path)

    def cleanup_database(self) -> bool:
        """Clean up old database records according to retention policy.

        Returns:
            True if cleanup was successful
        """
        if not self.database:
            self.logger.warning("Database not available for cleanup")
            return False

        try:
            # Run cleanup
            success = self.database.cleanup_old_data()
            if success:
                # Also run hourly aggregation for the previous hour
                self.database.aggregate_hourly_data()
            return success
        except Exception as e:
            self.logger.error(f"Failed to cleanup database: {e}")
            return False

    # Alert management methods

    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get list of active alerts.

        Returns:
            List of active alert dictionaries
        """
        if not self.alert_service:
            return []

        try:
            return self.alert_service.get_active_alerts()
        except Exception as e:
            self.logger.error(f"Failed to get active alerts: {e}")
            return []

    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert.

        Args:
            alert_id: ID of alert to acknowledge

        Returns:
            True if alert was acknowledged successfully
        """
        if not self.alert_service:
            return False

        try:
            return self.alert_service.acknowledge_alert(alert_id)
        except Exception as e:
            self.logger.error(f"Failed to acknowledge alert: {e}")
            return False

    def dismiss_alert(self, alert_id: str) -> bool:
        """Dismiss an alert.

        Args:
            alert_id: ID of alert to dismiss

        Returns:
            True if alert was dismissed successfully
        """
        if not self.alert_service:
            return False

        try:
            return self.alert_service.dismiss_alert(alert_id)
        except Exception as e:
            self.logger.error(f"Failed to dismiss alert: {e}")
            return False

    def clear_all_alerts(self) -> int:
        """Clear all active alerts.

        Returns:
            Number of alerts cleared
        """
        if not self.alert_service:
            return 0

        try:
            return self.alert_service.clear_all_alerts()
        except Exception as e:
            self.logger.error(f"Failed to clear all alerts: {e}")
            return 0

    def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert statistics.

        Returns:
            Dictionary with alert statistics
        """
        if not self.alert_service:
            return {}

        try:
            return self.alert_service.get_alert_statistics()
        except Exception as e:
            self.logger.error(f"Failed to get alert statistics: {e}")
            return {}

    def create_custom_alert(self, title: str, message: str, level: str = 'info') -> bool:
        """Create a custom alert.

        Args:
            title: Alert title
            message: Alert message
            level: Alert level ('info', 'warning', 'critical')

        Returns:
            True if alert was created successfully
        """
        if not self.alert_service:
            return False

        try:
            from services.alert_service import AlertType, AlertLevel

            alert_level = AlertLevel.INFO
            if level == 'warning':
                alert_level = AlertLevel.WARNING
            elif level == 'critical':
                alert_level = AlertLevel.CRITICAL

            self.alert_service.create_custom_alert(
                AlertType.SERVICE_ERROR,
                alert_level,
                title,
                message
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to create custom alert: {e}")
            return False
