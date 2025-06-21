"""Data management utilities for disk usage database."""

import sqlite3
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

from core.logger import get_logger
from .disk_usage_db import DiskUsageDatabase


@dataclass
class RetentionPolicy:
    """Data retention policy configuration."""
    detailed_days: int = 30  # Keep detailed data for 30 days
    hourly_days: int = 365   # Keep hourly aggregated data for 1 year
    cleanup_interval_hours: int = 24  # Run cleanup every 24 hours
    aggregation_interval_hours: int = 1  # Run aggregation every hour


class DataManager:
    """Manages data validation, retention, and maintenance tasks."""
    
    def __init__(self, database: DiskUsageDatabase, retention_policy: Optional[RetentionPolicy] = None):
        """Initialize data manager.
        
        Args:
            database: Database instance to manage
            retention_policy: Data retention policy configuration
        """
        self.database = database
        self.retention_policy = retention_policy or RetentionPolicy()
        self.logger = get_logger(self.__class__.__name__)
        
        self._maintenance_thread = None
        self._stop_maintenance = threading.Event()
        self._last_cleanup = None
        self._last_aggregation = None
        
        # Start maintenance thread
        self._start_maintenance_worker()
    
    def _start_maintenance_worker(self) -> None:
        """Start background maintenance worker."""
        self._stop_maintenance.clear()
        self._maintenance_thread = threading.Thread(
            target=self._maintenance_worker,
            daemon=True,
            name="DatabaseMaintenance"
        )
        self._maintenance_thread.start()
        self.logger.info("Started database maintenance worker")
    
    def _maintenance_worker(self) -> None:
        """Background worker for database maintenance tasks."""
        while not self._stop_maintenance.is_set():
            try:
                current_time = datetime.now()
                
                # Check if aggregation is needed (every hour)
                if (self._last_aggregation is None or 
                    current_time - self._last_aggregation >= timedelta(hours=self.retention_policy.aggregation_interval_hours)):
                    self._run_hourly_aggregation()
                    self._last_aggregation = current_time
                
                # Check if cleanup is needed (daily)
                if (self._last_cleanup is None or 
                    current_time - self._last_cleanup >= timedelta(hours=self.retention_policy.cleanup_interval_hours)):
                    self._run_data_cleanup()
                    self._last_cleanup = current_time
                
                # Wait before next check (check every 30 minutes)
                self._stop_maintenance.wait(1800)
                
            except Exception as e:
                self.logger.error(f"Error in maintenance worker: {e}")
                # Wait a bit before retrying
                self._stop_maintenance.wait(300)
    
    def _run_hourly_aggregation(self) -> None:
        """Run hourly data aggregation."""
        try:
            self.logger.info("Running hourly data aggregation")
            
            # Aggregate data for the previous hour
            success = self.database.aggregate_hourly_data()
            
            if success:
                self.logger.info("Hourly aggregation completed successfully")
            else:
                self.logger.warning("Hourly aggregation failed")
                
        except Exception as e:
            self.logger.error(f"Failed to run hourly aggregation: {e}")
    
    def _run_data_cleanup(self) -> None:
        """Run data cleanup according to retention policy."""
        try:
            self.logger.info("Running data cleanup")
            
            # Clean up old data
            success = self.database.cleanup_old_data()
            
            if success:
                self.logger.info("Data cleanup completed successfully")
            else:
                self.logger.warning("Data cleanup failed")
                
        except Exception as e:
            self.logger.error(f"Failed to run data cleanup: {e}")
    
    def validate_data_integrity(self) -> Dict[str, Any]:
        """Validate data integrity and consistency.
        
        Returns:
            Dictionary with validation results
        """
        try:
            results = {
                'valid': True,
                'errors': [],
                'warnings': [],
                'statistics': {}
            }
            
            with self.database._get_connection() as conn:
                # Check for orphaned records
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM disk_usage_history h
                    LEFT JOIN partitions p ON h.partition_id = p.id
                    WHERE p.id IS NULL
                """)
                orphaned_count = cursor.fetchone()[0]
                
                if orphaned_count > 0:
                    results['errors'].append(f"Found {orphaned_count} orphaned history records")
                    results['valid'] = False
                
                # Check for data consistency
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM disk_usage_history
                    WHERE used_bytes > total_bytes OR free_bytes > total_bytes
                """)
                inconsistent_count = cursor.fetchone()[0]
                
                if inconsistent_count > 0:
                    results['warnings'].append(f"Found {inconsistent_count} records with inconsistent usage data")
                
                # Check for duplicate entries
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM (
                        SELECT timestamp, hostname, partition_id, COUNT(*) as cnt
                        FROM disk_usage_history
                        GROUP BY timestamp, hostname, partition_id
                        HAVING cnt > 1
                    )
                """)
                duplicate_count = cursor.fetchone()[0]
                
                if duplicate_count > 0:
                    results['warnings'].append(f"Found {duplicate_count} duplicate timestamp entries")
                
                # Gather statistics
                cursor = conn.execute("SELECT COUNT(*) FROM disk_usage_history")
                results['statistics']['total_history_records'] = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(*) FROM disk_usage_hourly")
                results['statistics']['total_hourly_records'] = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(*) FROM partitions WHERE is_active = 1")
                results['statistics']['active_partitions'] = cursor.fetchone()[0]
                
                # Check date ranges
                cursor = conn.execute("""
                    SELECT MIN(timestamp) as earliest, MAX(timestamp) as latest
                    FROM disk_usage_history
                """)
                date_range = cursor.fetchone()
                if date_range['earliest']:
                    results['statistics']['data_range'] = {
                        'earliest': date_range['earliest'],
                        'latest': date_range['latest']
                    }
            
            return results
            
        except Exception as e:
            return {
                'valid': False,
                'errors': [f"Validation failed: {e}"],
                'warnings': [],
                'statistics': {}
            }
    
    def optimize_database(self) -> bool:
        """Optimize database performance.
        
        Returns:
            True if optimization was successful
        """
        try:
            self.logger.info("Starting database optimization")
            
            with self.database._get_connection() as conn:
                # Analyze tables for query optimization
                conn.execute("ANALYZE")
                
                # Vacuum database to reclaim space
                conn.execute("VACUUM")
                
                # Update table statistics
                conn.execute("PRAGMA optimize")
            
            self.logger.info("Database optimization completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Database optimization failed: {e}")
            return False
    
    def get_storage_statistics(self) -> Dict[str, Any]:
        """Get detailed storage statistics.
        
        Returns:
            Dictionary with storage statistics
        """
        try:
            stats = {}
            
            with self.database._get_connection() as conn:
                # Table sizes
                cursor = conn.execute("""
                    SELECT name, 
                           (SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=m.name) as table_count
                    FROM sqlite_master m WHERE type='table'
                """)
                
                for table_name in ['disk_usage_history', 'disk_usage_hourly', 'partitions', 'system_metadata']:
                    cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = cursor.fetchone()[0]
                    stats[f"{table_name}_count"] = count
                
                # Index usage statistics
                cursor = conn.execute("PRAGMA index_list('disk_usage_history')")
                indexes = cursor.fetchall()
                stats['indexes'] = len(indexes)
                
                # Database file size
                cursor = conn.execute("PRAGMA page_count")
                page_count = cursor.fetchone()[0]
                cursor = conn.execute("PRAGMA page_size")
                page_size = cursor.fetchone()[0]
                stats['database_size_bytes'] = page_count * page_size
                stats['database_size_mb'] = round(stats['database_size_bytes'] / (1024 * 1024), 2)
                
                # Free pages
                cursor = conn.execute("PRAGMA freelist_count")
                free_pages = cursor.fetchone()[0]
                stats['free_space_bytes'] = free_pages * page_size
                stats['free_space_mb'] = round(stats['free_space_bytes'] / (1024 * 1024), 2)
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get storage statistics: {e}")
            return {}
    
    def repair_database(self) -> bool:
        """Attempt to repair database issues.
        
        Returns:
            True if repair was successful
        """
        try:
            self.logger.info("Starting database repair")
            
            with self.database._get_connection() as conn:
                # Check database integrity
                cursor = conn.execute("PRAGMA integrity_check")
                integrity_results = cursor.fetchall()
                
                if len(integrity_results) == 1 and integrity_results[0][0] == 'ok':
                    self.logger.info("Database integrity check passed")
                else:
                    self.logger.warning(f"Database integrity issues found: {integrity_results}")
                
                # Remove orphaned records
                cursor = conn.execute("""
                    DELETE FROM disk_usage_history 
                    WHERE partition_id NOT IN (SELECT id FROM partitions)
                """)
                orphaned_removed = cursor.rowcount
                
                if orphaned_removed > 0:
                    self.logger.info(f"Removed {orphaned_removed} orphaned history records")
                
                # Fix inconsistent data
                cursor = conn.execute("""
                    UPDATE disk_usage_history 
                    SET usage_percent = ROUND((CAST(used_bytes AS REAL) / total_bytes) * 100, 1)
                    WHERE total_bytes > 0 AND (
                        usage_percent != ROUND((CAST(used_bytes AS REAL) / total_bytes) * 100, 1)
                        OR usage_percent IS NULL
                    )
                """)
                fixed_percentages = cursor.rowcount
                
                if fixed_percentages > 0:
                    self.logger.info(f"Fixed {fixed_percentages} inconsistent usage percentages")
                
                conn.commit()
            
            self.logger.info("Database repair completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Database repair failed: {e}")
            return False
    
    def stop(self) -> None:
        """Stop the data manager and maintenance worker."""
        if self._maintenance_thread and self._maintenance_thread.is_alive():
            self._stop_maintenance.set()
            self._maintenance_thread.join(timeout=5)
            self.logger.info("Database maintenance worker stopped")
