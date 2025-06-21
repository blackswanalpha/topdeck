#!/usr/bin/env python3
"""
Simple disk usage test without complex imports.
"""

import psutil

def test_basic_disk_usage():
    """Test basic disk usage functionality."""
    print("Testing basic disk usage...")
    
    try:
        # Get all partitions
        partitions = psutil.disk_partitions()
        print(f"Found {len(partitions)} partitions")
        
        valid_partitions = []
        total_size = 0
        total_used = 0
        total_free = 0
        
        for partition in partitions:
            try:
                # Skip special filesystems
                if partition.fstype in ['tmpfs', 'devtmpfs', 'squashfs', 'overlay', 'proc', 'sysfs', 'devpts']:
                    print(f"Skipping special filesystem: {partition.mountpoint} ({partition.fstype})")
                    continue
                
                # Get usage
                usage = psutil.disk_usage(partition.mountpoint)
                
                # Skip zero-size partitions
                if usage.total == 0:
                    print(f"Skipping zero-size partition: {partition.mountpoint}")
                    continue
                
                percent = (usage.used / usage.total) * 100
                size_gb = usage.total / (1024**3)
                used_gb = usage.used / (1024**3)
                free_gb = usage.free / (1024**3)
                
                print(f"✓ {partition.device} -> {partition.mountpoint}")
                print(f"  {percent:.1f}% used ({used_gb:.1f}GB of {size_gb:.1f}GB)")
                
                valid_partitions.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total': usage.total,
                    'used': usage.used,
                    'free': usage.free,
                    'percent': percent
                })
                
                total_size += usage.total
                total_used += usage.used
                total_free += usage.free
                
            except (PermissionError, OSError) as e:
                print(f"Cannot access {partition.mountpoint}: {e}")
                continue
        
        print(f"\nSummary:")
        print(f"Valid partitions: {len(valid_partitions)}")
        
        if total_size > 0:
            total_percent = (total_used / total_size) * 100
            total_size_gb = total_size / (1024**3)
            total_used_gb = total_used / (1024**3)
            total_free_gb = total_free / (1024**3)
            
            print(f"Total usage: {total_percent:.1f}%")
            print(f"Total space: {total_size_gb:.1f}GB")
            print(f"Used space: {total_used_gb:.1f}GB")
            print(f"Free space: {total_free_gb:.1f}GB")
        else:
            print("No valid disk usage data found")
        
        return len(valid_partitions) > 0
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_io_stats():
    """Test disk I/O statistics."""
    print("\nTesting disk I/O statistics...")
    
    try:
        io_stats = psutil.disk_io_counters()
        if io_stats:
            print(f"✓ Read operations: {io_stats.read_count:,}")
            print(f"✓ Write operations: {io_stats.write_count:,}")
            print(f"✓ Data read: {io_stats.read_bytes / (1024**2):.1f}MB")
            print(f"✓ Data written: {io_stats.write_bytes / (1024**2):.1f}MB")
            return True
        else:
            print("No I/O statistics available")
            return False
    except Exception as e:
        print(f"Error getting I/O stats: {e}")
        return False

def main():
    """Run the tests."""
    print("Simple Disk Usage Test")
    print("=" * 30)
    
    success = True
    
    if not test_basic_disk_usage():
        success = False
    
    if not test_io_stats():
        success = False
    
    print("\n" + "=" * 30)
    if success:
        print("✓ Basic disk functionality works!")
    else:
        print("✗ Some disk functionality issues detected")
    
    return 0 if success else 1

if __name__ == "__main__":
    import sys
    sys.exit(main())
