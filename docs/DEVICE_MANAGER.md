# TopDeck Device Manager

The TopDeck Device Manager provides comprehensive hardware device discovery, monitoring, and management capabilities. It automatically detects and categorizes system hardware, providing real-time status monitoring and detailed device information.

## Features

### 🔍 Comprehensive Device Discovery
- **Automatic detection**: Discovers all system hardware automatically
- **Multi-source discovery**: Uses multiple system interfaces (psutil, lspci, lsusb, dmidecode)
- **Real-time scanning**: Continuous monitoring with configurable refresh intervals
- **Hot-plug detection**: Detects newly connected devices

### 📱 Device Categories
- **CPU**: Processors, cores, frequency, usage monitoring
- **Memory**: RAM, swap, memory slots, usage statistics
- **Disk**: Storage devices, partitions, I/O statistics
- **Network**: Network interfaces, traffic monitoring, connection status
- **Graphics**: GPU devices, memory, driver information
- **Audio**: Sound cards, ALSA devices, mixers
- **USB**: Connected USB devices and peripherals
- **PCI**: PCI/PCIe expansion cards and controllers
- **Sensors**: Temperature, fan speed, voltage monitoring

### 🌳 Modern Interface
- **Tree view**: Hierarchical device organization by category
- **Filtering**: Filter by device type and status
- **Real-time updates**: Live device status and metrics
- **Context menus**: Right-click actions for device operations
- **Detailed views**: Comprehensive device information panels

### 📊 Status Monitoring
- **Device status**: Online, offline, warning, error, unknown
- **Real-time metrics**: Performance data and sensor readings
- **System summary**: Overview of device counts and health
- **Status indicators**: Visual status representation with colors

## Architecture

### Device Service (`src/services/device_service.py`)

The core service handling device discovery and monitoring:

```python
class DeviceService(BaseService):
    """Service for device management and hardware monitoring."""
    
    def get_data() -> Dict[str, Any]
    def get_device_details(device_id: str) -> Optional[Dict[str, Any]]
    def _discover_devices() -> None
    def _discover_cpu_devices() -> None
    def _discover_memory_devices() -> None
    # ... other discovery methods
```

### Device Information (`DeviceInfo` class)

Container for device metadata and metrics:

```python
class DeviceInfo:
    """Device information container."""
    
    device_id: str          # Unique identifier
    name: str              # Human-readable name
    device_type: str       # Category (cpu, memory, disk, etc.)
    status: str            # Current status
    properties: Dict       # Static device properties
    metrics: Dict          # Dynamic metrics and measurements
    last_updated: datetime # Last update timestamp
```

### Device Manager View (`src/ui/views/device_manager_view.py`)

The main UI component with device tree and details panels:

- **Left Panel**: Device tree with filtering options
- **Right Panel**: Device details and system summary

## Device Categories

### 🖥️ CPU Devices
- **Properties**: Model, vendor, architecture, cores, cache, frequency
- **Metrics**: Usage percentage, current frequency, load average
- **Additional**: Per-core usage, CPU times, statistics

### 💾 Memory Devices
- **Properties**: Total capacity, type (RAM/SWAP), memory slots
- **Metrics**: Used/available memory, usage percentage, cached/buffered
- **Additional**: Memory slot information from dmidecode

### 💿 Disk Devices
- **Properties**: Device path, mount point, filesystem, capacity
- **Metrics**: Used/free space, usage percentage, I/O statistics
- **Additional**: Per-disk I/O counters, read/write performance

### 🌐 Network Devices
- **Properties**: Interface name, speed, MTU, duplex mode, addresses
- **Metrics**: Bytes sent/received, packets, errors, drops
- **Additional**: Active connections, connection states

### 🎮 Graphics Devices
- **Properties**: GPU name, memory, driver version, vendor
- **Metrics**: GPU utilization, memory usage (NVIDIA GPUs)
- **Additional**: Multiple GPU support, driver information

### 🔊 Audio Devices
- **Properties**: ALSA card information, device type
- **Metrics**: Active audio streams, mixer levels
- **Additional**: Audio device capabilities

### 🔌 USB Devices
- **Properties**: Vendor/Product ID, device description, bus/device numbers
- **Metrics**: Connection status, power consumption
- **Additional**: USB device tree, hub information

### 🔧 PCI Devices
- **Properties**: PCI address, device description, subsystem
- **Metrics**: Driver status, device capabilities
- **Additional**: Kernel driver information, device classes

### 🌡️ Sensor Devices
- **Properties**: Sensor type, thresholds, labels
- **Metrics**: Current readings (temperature, fan speed, voltage)
- **Additional**: Sensor status (normal, warning, critical)

## Configuration

### Service Configuration
```python
# Device service settings
refresh_interval = 5000   # 5 seconds
discovery_timeout = 30    # 30 seconds for full discovery
enable_pci_discovery = True
enable_usb_discovery = True
enable_sensor_discovery = True
```

### Discovery Tools
The service automatically detects and uses available system tools:
- **lscpu**: CPU information
- **lsblk**: Block device information
- **lspci**: PCI device enumeration
- **lsusb**: USB device enumeration
- **dmidecode**: Hardware information (requires root)
- **sensors**: Hardware sensor readings

## Usage Examples

### Basic Device Discovery
```python
from services.device_service import DeviceService

service = DeviceService()
data = service.get_data()

# Get device summary
summary = data['summary']
print(f"Total devices: {summary['total_devices']}")

# Get devices by category
devices = data['devices']
cpu_devices = devices.get('cpu', [])
memory_devices = devices.get('memory', [])
```

### Device Details
```python
# Get detailed information for a specific device
device_id = "cpu_0"
details = service.get_device_details(device_id)

if details:
    print(f"Device: {details['name']}")
    print(f"Status: {details['status']}")
    print(f"Properties: {details['properties']}")
    print(f"Metrics: {details['metrics']}")
```

### Device Filtering
```python
# Filter devices by status
online_devices = []
for category, device_list in data['devices'].items():
    for device in device_list:
        if device['status'] == 'online':
            online_devices.append(device)

# Filter by device type
network_devices = data['devices'].get('network', [])
active_interfaces = [d for d in network_devices if d['status'] == 'online']
```

## UI Features

### Device Tree Navigation
- **Hierarchical view**: Devices organized by category
- **Expandable categories**: Click to expand/collapse device groups
- **Status indicators**: Color-coded status display
- **Selection handling**: Click devices to view details

### Filtering Options
- **Device Type Filter**: Show specific device categories
- **Status Filter**: Filter by device status (online, offline, etc.)
- **Real-time filtering**: Instant results as filters change

### Context Menu Actions
- **Refresh Device**: Update specific device information
- **Show Details**: Open detailed device information dialog
- **Copy Device Info**: Copy device details to clipboard

### Device Details Panel
- **Device Information**: Name, type, status, last updated
- **Properties**: Static device characteristics
- **Current Metrics**: Real-time performance data
- **Action Buttons**: Refresh and detailed view options

## System Requirements

### Required Dependencies
- **psutil**: Core system information
- **PyQt6**: User interface framework

### Optional Dependencies
- **lm-sensors**: Hardware sensor monitoring
- **pciutils**: PCI device information (`lspci`)
- **usbutils**: USB device information (`lsusb`)
- **dmidecode**: Hardware information (requires root access)

### Permissions
- **Standard user**: Basic device information available
- **Root access**: Enhanced hardware details via dmidecode
- **Sensor access**: May require user in appropriate groups

## Performance Considerations

### Discovery Optimization
- **Lazy loading**: Devices discovered on-demand
- **Caching**: Recent device information cached
- **Timeout handling**: Prevents hanging on slow system calls
- **Background processing**: Non-blocking device discovery

### Memory Usage
- **Efficient storage**: Minimal memory footprint per device
- **Garbage collection**: Automatic cleanup of stale device data
- **Configurable limits**: Maximum device count limits

### Update Frequency
- **Configurable refresh**: Adjustable update intervals
- **Smart updates**: Only update changed devices
- **Manual refresh**: On-demand device scanning

## Troubleshooting

### Common Issues

1. **Missing Devices**
   - Check required tools are installed (`lspci`, `lsusb`, etc.)
   - Verify user permissions for device access
   - Try running with elevated privileges

2. **Slow Discovery**
   - Increase discovery timeout settings
   - Disable unnecessary discovery methods
   - Check system performance and load

3. **Sensor Information Missing**
   - Install `lm-sensors` package
   - Run `sensors-detect` to configure sensors
   - Check sensor module loading

### Debug Mode
Enable detailed logging for troubleshooting:
```python
import logging
logging.getLogger("DeviceService").setLevel(logging.DEBUG)
```

## Testing

Run device manager tests:
```bash
# Basic functionality test
python3 demo_device_manager.py

# Comprehensive test suite
python3 test_device_manager.py

# Full application test
python3 src/main.py
```
