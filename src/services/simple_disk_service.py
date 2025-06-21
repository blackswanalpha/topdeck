"""Simple disk usage monitoring service without complex dependencies."""

import psutil
import logging
from typing import Dict, List, Any

class SimpleDiskService:
    """Simple disk service for monitoring disk usage."""
    
    def __init__(self, refresh_interval: int = 5000):
        """Initialize disk service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        self.logger = logging.getLogger(self.__class__.__name__)
        self.refresh_interval = refresh_interval
    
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
