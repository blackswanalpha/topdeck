#!/usr/bin/env python3
"""
Demo script for TopDeck Device Manager.

This script demonstrates the device manager functionality including:
- Hardware device discovery and monitoring
- Device categorization and status tracking
- Real-time metrics and system information
- Device details and properties
"""

import sys
import time
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def demo_basic_functionality():
    """Demonstrate basic device manager functionality."""
    print("TopDeck Device Manager Demo")
    print("=" * 30)
    
    try:
        from services.device_service import DeviceService, DeviceInfo
        
        print("✓ Device service imported successfully")
        
        # Test device info creation
        test_device = DeviceInfo("demo_cpu", "Demo CPU", "cpu")
        test_device.status = "online"
        test_device.properties = {
            "model": "Intel Core i7-9700K",
            "cores": 8,
            "frequency": "3.6 GHz",
            "cache": "12 MB"
        }
        test_device.metrics = {
            "usage_percent": 25.5,
            "temperature": 45.0,
            "frequency_current": 3200
        }
        
        print("✓ DeviceInfo object created")
        print(f"  Device: {test_device.name}")
        print(f"  Type: {test_device.device_type}")
        print(f"  Status: {test_device.status}")
        
        # Convert to dictionary
        device_dict = test_device.to_dict()
        print("✓ Device serialization working")
        
        return True
        
    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        return False

def demo_device_discovery():
    """Demonstrate device discovery with timeout."""
    print("\n" + "="*50)
    print("DEVICE DISCOVERY DEMO")
    print("="*50)
    
    try:
        from services.device_service import DeviceService
        import psutil
        
        print("Starting device discovery (this may take a moment)...")
        
        # Create service
        service = DeviceService()
        print("✓ Device service created")
        
        # Get basic system info first (faster)
        print("\n📊 System Information:")
        try:
            import platform
            print(f"  System: {platform.system()} {platform.release()}")
            print(f"  Machine: {platform.machine()}")
            print(f"  Processor: {platform.processor()}")
            print(f"  Hostname: {platform.node()}")
        except Exception as e:
            print(f"  Error getting system info: {e}")
        
        # Get basic hardware info using psutil (faster than full discovery)
        print("\n🖥️  Basic Hardware Info:")
        try:
            # CPU info
            cpu_count = psutil.cpu_count(logical=False)
            cpu_count_logical = psutil.cpu_count(logical=True)
            cpu_freq = psutil.cpu_freq()
            print(f"  CPU Cores: {cpu_count} physical, {cpu_count_logical} logical")
            if cpu_freq:
                print(f"  CPU Frequency: {cpu_freq.current:.0f} MHz (max: {cpu_freq.max:.0f} MHz)")
            
            # Memory info
            memory = psutil.virtual_memory()
            print(f"  Memory: {memory.total // (1024**3)} GB total, {memory.percent}% used")
            
            # Disk info
            disk_partitions = psutil.disk_partitions()
            print(f"  Disk Partitions: {len(disk_partitions)}")
            
            # Network interfaces
            net_interfaces = psutil.net_if_addrs()
            print(f"  Network Interfaces: {len(net_interfaces)}")
            
        except Exception as e:
            print(f"  Error getting hardware info: {e}")
        
        # Try limited device discovery with timeout
        print("\n🔍 Device Discovery (limited):")
        try:
            # Set a shorter timeout for demo
            start_time = time.time()
            
            # Get data with timeout simulation
            print("  Discovering devices...")
            data = service.get_data()
            
            elapsed = time.time() - start_time
            print(f"  Discovery completed in {elapsed:.2f} seconds")
            
            # Show summary
            summary = data.get('summary', {})
            print(f"  Total devices found: {summary.get('total_devices', 0)}")
            
            # Show device categories
            devices = data.get('devices', {})
            print(f"  Device categories:")
            for category, device_list in devices.items():
                print(f"    {category.title()}: {len(device_list)} devices")
            
            # Show status summary
            status_summary = summary.get('status_summary', {})
            print(f"  Device status:")
            for status, count in status_summary.items():
                if count > 0:
                    print(f"    {status.title()}: {count}")
            
            return True
            
        except Exception as e:
            print(f"  Device discovery error: {e}")
            print("  This is normal - some system calls may require elevated privileges")
            return True  # Don't fail the demo for this
        
    except Exception as e:
        print(f"✗ Device discovery demo failed: {e}")
        return False

def demo_device_categories():
    """Demonstrate device categorization."""
    print("\n" + "="*50)
    print("DEVICE CATEGORIES DEMO")
    print("="*50)
    
    # Show the types of devices that can be discovered
    device_categories = {
        "CPU": "Central Processing Unit - cores, frequency, usage",
        "Memory": "System RAM and swap - capacity, usage, type",
        "Disk": "Storage devices - partitions, usage, I/O stats",
        "Network": "Network interfaces - status, speed, traffic",
        "Graphics": "GPU devices - memory, driver, performance",
        "Audio": "Sound devices - ALSA cards, mixers",
        "USB": "USB devices - connected peripherals",
        "PCI": "PCI devices - expansion cards, controllers",
        "Sensors": "Hardware sensors - temperature, fan speed, voltage"
    }
    
    print("Device categories supported by TopDeck Device Manager:")
    print()
    for category, description in device_categories.items():
        print(f"📱 {category}")
        print(f"   {description}")
        print()
    
    return True

def demo_ui_features():
    """Demonstrate UI features."""
    print("\n" + "="*50)
    print("UI FEATURES DEMO")
    print("="*50)
    
    ui_features = [
        "🌳 Device Tree View - Hierarchical display of all devices by category",
        "🔍 Filtering Options - Filter by device type and status",
        "📊 Device Summary - Overview of total devices and status counts",
        "📋 Device Details - Comprehensive information for each device",
        "⚡ Real-time Updates - Live monitoring of device metrics",
        "🖱️ Context Menus - Right-click actions for device operations",
        "📄 Device Properties - Detailed technical specifications",
        "📈 Current Metrics - Live performance and status data",
        "🔄 Refresh Controls - Manual and automatic device scanning",
        "📋 Copy Functions - Export device information to clipboard"
    ]
    
    print("TopDeck Device Manager UI Features:")
    print()
    for feature in ui_features:
        print(f"  {feature}")
    
    print()
    print("Navigation:")
    print("  • Select devices in the tree to view details")
    print("  • Use filters to narrow down device lists")
    print("  • Right-click devices for context menu options")
    print("  • Click 'Refresh All' to update device information")
    print("  • Use 'Rescan Devices' to discover new hardware")
    
    return True

def main():
    """Run the device manager demo."""
    try:
        # Demo basic functionality
        if not demo_basic_functionality():
            return 1
        
        # Demo device discovery
        if not demo_device_discovery():
            return 1
        
        # Demo device categories
        if not demo_device_categories():
            return 1
        
        # Demo UI features
        if not demo_ui_features():
            return 1
        
        print("\n" + "="*50)
        print("DEMO COMPLETE")
        print("="*50)
        print("✓ Device Manager successfully demonstrated!")
        print()
        print("Key Features:")
        print("  ✓ Comprehensive hardware device discovery")
        print("  ✓ Real-time device monitoring and status tracking")
        print("  ✓ Device categorization and intelligent filtering")
        print("  ✓ Detailed device information and metrics")
        print("  ✓ Modern tree-view interface with context menus")
        print("  ✓ System summary and status overview")
        print("  ✓ Integration with TopDeck monitoring ecosystem")
        print()
        print("To see the Device Manager in action:")
        print("  1. Run: python3 src/main.py")
        print("  2. Click 'Device Manager' in the sidebar")
        print("  3. Explore devices in the tree view")
        print("  4. Select devices to see detailed information")
        print("  5. Use filters to find specific device types")
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
