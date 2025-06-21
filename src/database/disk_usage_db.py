"""SQLite database management for disk usage monitoring."""

import sqlite3
import os
import platform
import sys
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from pathlib import Path
import json
import threading
from contextlib import contextmanager

from core.logger import get_logger
from core.config_manager import config
from .models import DiskUsageRecord, PartitionInfo, IOStats, SystemMetadata


class DiskUsageDatabase:
    """SQLite database manager for disk usage monitoring."""
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file. If None, uses default location.
        """
        self.logger = get_logger(self.__class__.__name__)
        
        # Determine database path
        if db_path is None:
            db_dir = config.get('database.directory', os.path.expanduser('~/.topdeck/data'))
            os.makedirs(db_dir, exist_ok=True)
            db_path = os.path.join(db_dir, 'disk_usage.db')
        
        self.db_path = db_path
        self._lock = threading.Lock()
        
        # Initialize database
        self._initialize_database()
        
        # Get system metadata
        self.hostname = platform.node()
        self.system_metadata = self._get_system_metadata()
        
        self.logger.info(f"DiskUsageDatabase initialized: {self.db_path}")
    
    def _initialize_database(self) -> None:
        """Initialize database with schema."""
        try:
            # Read schema file
            schema_path = Path(__file__).parent / 'schema.sql'
            with open(schema_path, 'r') as f:
                schema_sql = f.read()
            
            # Execute schema
            with self._get_connection() as conn:
                conn.executescript(schema_sql)
                conn.commit()
            
            self.logger.info("Database schema initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with proper locking."""
        with self._lock:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.row_factory = sqlite3.Row
            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys = ON")
            # Enable WAL mode for better concurrency
            conn.execute("PRAGMA journal_mode = WAL")
            try:
                yield conn
            finally:
                conn.close()
    
    def _get_system_metadata(self) -> SystemMetadata:
        """Get or create system metadata."""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    "SELECT * FROM system_metadata WHERE hostname = ?",
                    (self.hostname,)
                )
                row = cursor.fetchone()
                
                if row:
                    return SystemMetadata(
                        hostname=row['hostname'],
                        collection_interval=row['collection_interval'],
                        os_type=row['os_type'],
                        os_version=row['os_version'],
                        python_version=row['python_version'],
                        topdeck_version=row['topdeck_version']
                    )
                else:
                    # Create new system metadata
                    metadata = SystemMetadata(
                        hostname=self.hostname,
                        collection_interval=config.get('disk_monitoring.collection_interval', 300),
                        os_type=platform.system(),
                        os_version=platform.release(),
                        python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
                    )
                    
                    conn.execute("""
                        INSERT OR REPLACE INTO system_metadata 
                        (hostname, collection_interval, os_type, os_version, python_version, topdeck_version)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        metadata.hostname,
                        metadata.collection_interval,
                        metadata.os_type,
                        metadata.os_version,
                        metadata.python_version,
                        metadata.topdeck_version
                    ))
                    conn.commit()
                    
                    return metadata
                    
        except Exception as e:
            self.logger.error(f"Failed to get system metadata: {e}")
            # Return default metadata
            return SystemMetadata(
                hostname=self.hostname,
                collection_interval=300,
                os_type=platform.system(),
                os_version=platform.release(),
                python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
            )
    
    def get_or_create_partition(self, device_path: str, mount_point: str, filesystem_type: str) -> int:
        """Get or create partition record and return its ID.
        
        Args:
            device_path: Device path (e.g., /dev/sda1)
            mount_point: Mount point (e.g., /)
            filesystem_type: Filesystem type (e.g., ext4)
            
        Returns:
            Partition ID
        """
        try:
            with self._get_connection() as conn:
                # Try to get existing partition
                cursor = conn.execute(
                    "SELECT id FROM partitions WHERE device_path = ? AND mount_point = ?",
                    (device_path, mount_point)
                )
                row = cursor.fetchone()
                
                if row:
                    # Update last_seen and ensure it's active
                    conn.execute("""
                        UPDATE partitions 
                        SET last_seen = CURRENT_TIMESTAMP, is_active = 1, filesystem_type = ?
                        WHERE id = ?
                    """, (filesystem_type, row['id']))
                    conn.commit()
                    return row['id']
                else:
                    # Create new partition
                    cursor = conn.execute("""
                        INSERT INTO partitions (device_path, mount_point, filesystem_type)
                        VALUES (?, ?, ?)
                    """, (device_path, mount_point, filesystem_type))
                    conn.commit()
                    return cursor.lastrowid
                    
        except Exception as e:
            self.logger.error(f"Failed to get/create partition: {e}")
            raise

    def store_disk_usage(self, partition_info: PartitionInfo, io_stats: Optional[IOStats] = None) -> bool:
        """Store disk usage data.

        Args:
            partition_info: Partition usage information
            io_stats: Optional I/O statistics

        Returns:
            True if stored successfully, False otherwise
        """
        try:
            # Get or create partition
            partition_id = self.get_or_create_partition(
                partition_info.device_path,
                partition_info.mount_point,
                partition_info.filesystem_type
            )

            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO disk_usage_history (
                        timestamp, hostname, partition_id, device_path, mount_point, filesystem_type,
                        total_bytes, used_bytes, free_bytes, usage_percent,
                        read_count, write_count, read_bytes, write_bytes, read_time_ms, write_time_ms,
                        collection_interval
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    datetime.now(),
                    self.hostname,
                    partition_id,
                    partition_info.device_path,
                    partition_info.mount_point,
                    partition_info.filesystem_type,
                    partition_info.total_bytes,
                    partition_info.used_bytes,
                    partition_info.free_bytes,
                    partition_info.usage_percent,
                    io_stats.read_count if io_stats else None,
                    io_stats.write_count if io_stats else None,
                    io_stats.read_bytes if io_stats else None,
                    io_stats.write_bytes if io_stats else None,
                    io_stats.read_time_ms if io_stats else None,
                    io_stats.write_time_ms if io_stats else None,
                    self.system_metadata.collection_interval
                ))
                conn.commit()

            return True

        except Exception as e:
            self.logger.error(f"Failed to store disk usage data: {e}")
            return False

    def get_recent_usage(self, hours: int = 24, device_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get recent disk usage data.

        Args:
            hours: Number of hours to look back
            device_path: Optional device path filter

        Returns:
            List of usage records
        """
        try:
            since = datetime.now() - timedelta(hours=hours)

            query = """
                SELECT * FROM disk_usage_history
                WHERE timestamp >= ? AND hostname = ?
            """
            params = [since, self.hostname]

            if device_path:
                query += " AND device_path = ?"
                params.append(device_path)

            query += " ORDER BY timestamp DESC"

            with self._get_connection() as conn:
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()

                return [dict(row) for row in rows]

        except Exception as e:
            self.logger.error(f"Failed to get recent usage data: {e}")
            return []

    def get_usage_trends(self, days: int = 7, device_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get usage trends using hourly aggregated data.

        Args:
            days: Number of days to look back
            device_path: Optional device path filter

        Returns:
            List of hourly aggregated records
        """
        try:
            since = datetime.now() - timedelta(days=days)

            query = """
                SELECT * FROM disk_usage_hourly
                WHERE hour_timestamp >= ? AND hostname = ?
            """
            params = [since, self.hostname]

            if device_path:
                query += " AND device_path = ?"
                params.append(device_path)

            query += " ORDER BY hour_timestamp DESC"

            with self._get_connection() as conn:
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()

                return [dict(row) for row in rows]

        except Exception as e:
            self.logger.error(f"Failed to get usage trends: {e}")
            return []

    def aggregate_hourly_data(self, target_hour: Optional[datetime] = None) -> bool:
        """Aggregate detailed data into hourly summaries.

        Args:
            target_hour: Specific hour to aggregate. If None, aggregates the previous hour.

        Returns:
            True if aggregation was successful
        """
        try:
            if target_hour is None:
                # Aggregate the previous complete hour
                now = datetime.now()
                target_hour = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)

            hour_start = target_hour
            hour_end = hour_start + timedelta(hours=1)

            with self._get_connection() as conn:
                # Get all partitions that have data in this hour
                cursor = conn.execute("""
                    SELECT DISTINCT partition_id, device_path, mount_point
                    FROM disk_usage_history
                    WHERE timestamp >= ? AND timestamp < ? AND hostname = ?
                """, (hour_start, hour_end, self.hostname))

                partitions = cursor.fetchall()

                for partition in partitions:
                    partition_id = partition['partition_id']
                    device_path = partition['device_path']
                    mount_point = partition['mount_point']

                    # Calculate aggregated statistics for this partition and hour
                    cursor = conn.execute("""
                        SELECT
                            COUNT(*) as sample_count,
                            AVG(usage_percent) as avg_usage_percent,
                            MIN(usage_percent) as min_usage_percent,
                            MAX(usage_percent) as max_usage_percent,
                            AVG(total_bytes) as avg_total_bytes,
                            AVG(used_bytes) as avg_used_bytes,
                            AVG(free_bytes) as avg_free_bytes,
                            SUM(read_count) as total_read_count,
                            SUM(write_count) as total_write_count,
                            SUM(read_bytes) as total_read_bytes,
                            SUM(write_bytes) as total_write_bytes,
                            AVG(read_time_ms) as avg_read_time_ms,
                            AVG(write_time_ms) as avg_write_time_ms
                        FROM disk_usage_history
                        WHERE timestamp >= ? AND timestamp < ?
                        AND hostname = ? AND partition_id = ?
                    """, (hour_start, hour_end, self.hostname, partition_id))

                    stats = cursor.fetchone()

                    if stats and stats['sample_count'] > 0:
                        # Insert or update hourly aggregation
                        conn.execute("""
                            INSERT OR REPLACE INTO disk_usage_hourly (
                                hour_timestamp, hostname, partition_id, device_path, mount_point,
                                avg_usage_percent, min_usage_percent, max_usage_percent,
                                avg_total_bytes, avg_used_bytes, avg_free_bytes,
                                total_read_count, total_write_count, total_read_bytes, total_write_bytes,
                                avg_read_time_ms, avg_write_time_ms, sample_count
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            hour_start,
                            self.hostname,
                            partition_id,
                            device_path,
                            mount_point,
                            stats['avg_usage_percent'],
                            stats['min_usage_percent'],
                            stats['max_usage_percent'],
                            int(stats['avg_total_bytes']),
                            int(stats['avg_used_bytes']),
                            int(stats['avg_free_bytes']),
                            stats['total_read_count'],
                            stats['total_write_count'],
                            stats['total_read_bytes'],
                            stats['total_write_bytes'],
                            stats['avg_read_time_ms'],
                            stats['avg_write_time_ms'],
                            stats['sample_count']
                        ))

                conn.commit()
                self.logger.info(f"Aggregated hourly data for {hour_start}")
                return True

        except Exception as e:
            self.logger.error(f"Failed to aggregate hourly data: {e}")
            return False

    def cleanup_old_data(self) -> bool:
        """Clean up old data according to retention policies.

        Retention policy:
        - Detailed data: 30 days
        - Hourly aggregated data: 1 year

        Returns:
            True if cleanup was successful
        """
        try:
            now = datetime.now()
            detailed_cutoff = now - timedelta(days=30)
            hourly_cutoff = now - timedelta(days=365)

            with self._get_connection() as conn:
                # Clean up old detailed data
                cursor = conn.execute(
                    "DELETE FROM disk_usage_history WHERE created_at < ?",
                    (detailed_cutoff,)
                )
                detailed_deleted = cursor.rowcount

                # Clean up old hourly data
                cursor = conn.execute(
                    "DELETE FROM disk_usage_hourly WHERE created_at < ?",
                    (hourly_cutoff,)
                )
                hourly_deleted = cursor.rowcount

                conn.commit()

                self.logger.info(f"Cleaned up {detailed_deleted} detailed records and {hourly_deleted} hourly records")
                return True

        except Exception as e:
            self.logger.error(f"Failed to cleanup old data: {e}")
            return False

    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics.

        Returns:
            Dictionary with database statistics
        """
        try:
            with self._get_connection() as conn:
                # Get record counts
                cursor = conn.execute("SELECT COUNT(*) as count FROM disk_usage_history")
                detailed_count = cursor.fetchone()['count']

                cursor = conn.execute("SELECT COUNT(*) as count FROM disk_usage_hourly")
                hourly_count = cursor.fetchone()['count']

                cursor = conn.execute("SELECT COUNT(*) as count FROM partitions WHERE is_active = 1")
                active_partitions = cursor.fetchone()['count']

                # Get date ranges
                cursor = conn.execute("SELECT MIN(timestamp) as min_date, MAX(timestamp) as max_date FROM disk_usage_history")
                date_range = cursor.fetchone()

                # Get database file size
                db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0

                return {
                    'database_path': self.db_path,
                    'database_size_bytes': db_size,
                    'database_size_mb': round(db_size / (1024 * 1024), 2),
                    'detailed_records': detailed_count,
                    'hourly_records': hourly_count,
                    'active_partitions': active_partitions,
                    'earliest_record': date_range['min_date'],
                    'latest_record': date_range['max_date'],
                    'hostname': self.hostname
                }

        except Exception as e:
            self.logger.error(f"Failed to get database stats: {e}")
            return {}

    def get_partition_list(self) -> List[Dict[str, Any]]:
        """Get list of all known partitions.

        Returns:
            List of partition information
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT
                        id, device_path, mount_point, filesystem_type,
                        first_seen, last_seen, is_active
                    FROM partitions
                    ORDER BY device_path, mount_point
                """)

                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            self.logger.error(f"Failed to get partition list: {e}")
            return []

    def get_usage_alerts(self, threshold_percent: float = 90.0) -> List[Dict[str, Any]]:
        """Get current usage alerts for partitions exceeding threshold.

        Args:
            threshold_percent: Usage percentage threshold for alerts

        Returns:
            List of alert information
        """
        try:
            # Get latest usage for each partition
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT
                        h1.device_path,
                        h1.mount_point,
                        h1.filesystem_type,
                        h1.usage_percent,
                        h1.used_bytes,
                        h1.total_bytes,
                        h1.timestamp
                    FROM disk_usage_history h1
                    INNER JOIN (
                        SELECT device_path, mount_point, MAX(timestamp) as max_timestamp
                        FROM disk_usage_history
                        WHERE hostname = ?
                        GROUP BY device_path, mount_point
                    ) h2 ON h1.device_path = h2.device_path
                        AND h1.mount_point = h2.mount_point
                        AND h1.timestamp = h2.max_timestamp
                    WHERE h1.usage_percent >= ?
                    ORDER BY h1.usage_percent DESC
                """, (self.hostname, threshold_percent))

                alerts = []
                for row in cursor.fetchall():
                    alerts.append({
                        'device_path': row['device_path'],
                        'mount_point': row['mount_point'],
                        'filesystem_type': row['filesystem_type'],
                        'usage_percent': row['usage_percent'],
                        'used_gb': round(row['used_bytes'] / (1024**3), 2),
                        'total_gb': round(row['total_bytes'] / (1024**3), 2),
                        'timestamp': row['timestamp'],
                        'severity': 'critical' if row['usage_percent'] >= 95 else 'warning'
                    })

                return alerts

        except Exception as e:
            self.logger.error(f"Failed to get usage alerts: {e}")
            return []

    def export_data(self, start_date: datetime, end_date: datetime,
                   device_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Export disk usage data for a date range.

        Args:
            start_date: Start date for export
            end_date: End date for export
            device_path: Optional device path filter

        Returns:
            List of usage records for export
        """
        try:
            query = """
                SELECT
                    timestamp, device_path, mount_point, filesystem_type,
                    total_bytes, used_bytes, free_bytes, usage_percent,
                    read_count, write_count, read_bytes, write_bytes
                FROM disk_usage_history
                WHERE timestamp >= ? AND timestamp <= ? AND hostname = ?
            """
            params = [start_date, end_date, self.hostname]

            if device_path:
                query += " AND device_path = ?"
                params.append(device_path)

            query += " ORDER BY timestamp, device_path"

            with self._get_connection() as conn:
                cursor = conn.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            self.logger.error(f"Failed to export data: {e}")
            return []
