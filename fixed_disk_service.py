#!/usr/bin/env python3
"""
Fixed disk service that works without complex dependencies.
"""

import psutil
from typing import Dict, List, Any

class FixedDiskService:
    """Fixed disk service for monitoring disk usage."""
    
    def __init__(self, refresh_interval: int = 5000):
        """Initialize disk service."""
        self.refresh_interval = refresh_interval
    
    def get_data(self) -> Dict[str, Any]:
        """Get current disk usage data."""
        partitions = []
        
        try:
            # Get all disk partitions
            all_partitions = psutil.disk_partitions()
            
            for partition in all_partitions:
                try:
                    # Skip special filesystems
                    if partition.fstype in ['tmpfs', 'devtmpfs', 'squashfs', 'overlay', 'proc', 'sysfs', 'devpts']:
                        continue
                    
                    # Get usage statistics
                    usage = psutil.disk_usage(partition.mountpoint)
                    
                    # Skip if total size is 0
                    if usage.total == 0:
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
                    
                except (PermissionError, OSError):
                    continue
                except Exception:
                    continue
                    
        except Exception as e:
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
            else:
                io_stats = {}
        except Exception:
            io_stats = {}
        
        return {
            'partitions': partitions,
            'io_stats': io_stats,
            'total_partitions': len(partitions)
        }
    
    def get_total_disk_usage(self) -> Dict[str, Any]:
        """Get total disk usage across all partitions."""
        try:
            data = self.get_data()
            total_size = 0
            total_used = 0
            total_free = 0
            
            partitions = data.get('partitions', [])
            
            for partition in partitions:
                total_size += partition.get('total', 0)
                total_used += partition.get('used', 0)
                total_free += partition.get('free', 0)
            
            if total_size == 0:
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
            return {
                'total_size': total_size,
                'total_used': total_used,
                'total_free': total_free,
                'total_percent': total_percent,
                'total_size_gb': round(total_size / (1024**3), 2),
                'total_used_gb': round(total_used / (1024**3), 2),
                'total_free_gb': round(total_free / (1024**3), 2)
            }
            
        except Exception as e:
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

def test_fixed_service():
    """Test the fixed disk service."""
    print("Testing Fixed Disk Service")
    print("=" * 40)
    
    service = FixedDiskService()
    
    # Test get_data
    print("1. Testing get_data()...")
    data = service.get_data()
    
    if 'error' in data:
        print(f"✗ Error in get_data: {data['error']}")
        return False
    
    partitions = data.get('partitions', [])
    print(f"✓ Found {len(partitions)} valid partitions")
    
    for i, partition in enumerate(partitions[:3]):  # Show first 3
        print(f"  {i+1}. {partition['device']} -> {partition['mountpoint']}")
        print(f"      {partition['percent']:.1f}% used ({partition['used_gb']:.1f}GB of {partition['total_gb']:.1f}GB)")
    
    # Test I/O stats
    io_stats = data.get('io_stats', {})
    if io_stats:
        print(f"✓ I/O stats: {io_stats.get('read_mb', 0):.1f}MB read, {io_stats.get('write_mb', 0):.1f}MB written")
    else:
        print("⚠ No I/O statistics available")
    
    # Test total usage
    print("\n2. Testing get_total_disk_usage()...")
    total_usage = service.get_total_disk_usage()
    
    if 'error' in total_usage:
        print(f"✗ Error in total usage: {total_usage['error']}")
        return False
    
    print(f"✓ Total disk usage: {total_usage['total_percent']:.1f}%")
    print(f"✓ Total space: {total_usage['total_size_gb']:.1f}GB")
    print(f"✓ Used space: {total_usage['total_used_gb']:.1f}GB")
    print(f"✓ Free space: {total_usage['total_free_gb']:.1f}GB")
    
    # Create visual representation
    print("\n3. Visual representation:")
    percent = total_usage['total_percent']
    bar_width = 50
    filled = int((percent / 100) * bar_width)
    bar = "█" * filled + "░" * (bar_width - filled)
    print(f"   [{bar}] {percent:.1f}%")
    
    print("\n" + "=" * 40)
    print("✓ Fixed disk service works perfectly!")
    return True

if __name__ == "__main__":
    import sys
    success = test_fixed_service()
    sys.exit(0 if success else 1)
