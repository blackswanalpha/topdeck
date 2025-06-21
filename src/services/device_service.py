"""Device manager service for hardware monitoring and management."""

import os
import re
import subprocess
import platform
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

import psutil

from services.base_service import BaseService


class DeviceInfo:
    """Device information container."""
    
    def __init__(self, device_id: str, name: str, device_type: str):
        """Initialize device info.
        
        Args:
            device_id: Unique device identifier
            name: Human-readable device name
            device_type: Type of device (cpu, memory, disk, network, etc.)
        """
        self.device_id = device_id
        self.name = name
        self.device_type = device_type
        self.status = "unknown"
        self.properties = {}
        self.metrics = {}
        self.last_updated = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "device_id": self.device_id,
            "name": self.name,
            "device_type": self.device_type,
            "status": self.status,
            "properties": self.properties,
            "metrics": self.metrics,
            "last_updated": self.last_updated.isoformat()
        }


class DeviceService(BaseService):
    """Service for device management and hardware monitoring."""
    
    def __init__(self, refresh_interval: int = 5000):
        """Initialize device service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        self.devices = {}
        self._lscpu_available = self._check_command_available("lscpu")
        self._lsblk_available = self._check_command_available("lsblk")
        self._lspci_available = self._check_command_available("lspci")
        self._lsusb_available = self._check_command_available("lsusb")
        self._dmidecode_available = self._check_command_available("dmidecode")
        
    def get_data(self) -> Dict[str, Any]:
        """Get current device data.
        
        Returns:
            Dictionary containing device information
        """
        # Refresh device information
        self._discover_devices()
        
        # Organize devices by category
        devices_by_category = {}
        device_summary = {
            "total_devices": len(self.devices),
            "categories": {},
            "status_summary": {"online": 0, "offline": 0, "warning": 0, "error": 0, "unknown": 0}
        }
        
        for device in self.devices.values():
            category = device.device_type
            if category not in devices_by_category:
                devices_by_category[category] = []
            devices_by_category[category].append(device.to_dict())
            
            # Update category count
            device_summary["categories"][category] = device_summary["categories"].get(category, 0) + 1
            
            # Update status summary
            status = device.status
            device_summary["status_summary"][status] = device_summary["status_summary"].get(status, 0) + 1
        
        return {
            "devices": devices_by_category,
            "summary": device_summary,
            "system_info": self._get_system_info(),
            "last_scan": datetime.now().isoformat()
        }
    
    def _discover_devices(self) -> None:
        """Discover and update device information."""
        # Clear existing devices
        self.devices.clear()
        
        # Discover different types of devices
        self._discover_cpu_devices()
        self._discover_memory_devices()
        self._discover_disk_devices()
        self._discover_network_devices()
        self._discover_pci_devices()
        self._discover_usb_devices()
        self._discover_audio_devices()
        self._discover_graphics_devices()
        self._discover_sensors()
        
    def _discover_cpu_devices(self) -> None:
        """Discover CPU devices."""
        try:
            cpu_info = self._get_cpu_info()
            
            device = DeviceInfo("cpu_0", cpu_info.get("model_name", "Unknown CPU"), "cpu")
            device.status = "online"
            device.properties = {
                "model": cpu_info.get("model_name", "Unknown"),
                "vendor": cpu_info.get("vendor_id", "Unknown"),
                "architecture": platform.machine(),
                "cores_physical": psutil.cpu_count(logical=False),
                "cores_logical": psutil.cpu_count(logical=True),
                "frequency_max": cpu_info.get("cpu_max_freq", "Unknown"),
                "cache_size": cpu_info.get("cache_size", "Unknown"),
                "flags": cpu_info.get("flags", [])
            }
            device.metrics = {
                "usage_percent": psutil.cpu_percent(),
                "frequency_current": psutil.cpu_freq().current if psutil.cpu_freq() else None,
                "load_average": os.getloadavg() if hasattr(os, 'getloadavg') else None
            }
            
            self.devices[device.device_id] = device
            
        except Exception as e:
            self.logger.error(f"Error discovering CPU devices: {e}")
    
    def _discover_memory_devices(self) -> None:
        """Discover memory devices."""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Main memory
            device = DeviceInfo("memory_0", "System Memory", "memory")
            device.status = "online"
            device.properties = {
                "total_gb": round(memory.total / (1024**3), 2),
                "type": "RAM",
                "slots_info": self._get_memory_slots_info()
            }
            device.metrics = {
                "used_gb": round(memory.used / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "usage_percent": memory.percent,
                "cached_gb": round(memory.cached / (1024**3), 2) if hasattr(memory, 'cached') else None,
                "buffers_gb": round(memory.buffers / (1024**3), 2) if hasattr(memory, 'buffers') else None
            }
            self.devices[device.device_id] = device
            
            # Swap memory
            if swap.total > 0:
                swap_device = DeviceInfo("swap_0", "Swap Memory", "memory")
                swap_device.status = "online"
                swap_device.properties = {
                    "total_gb": round(swap.total / (1024**3), 2),
                    "type": "SWAP"
                }
                swap_device.metrics = {
                    "used_gb": round(swap.used / (1024**3), 2),
                    "free_gb": round(swap.free / (1024**3), 2),
                    "usage_percent": swap.percent
                }
                self.devices[swap_device.device_id] = swap_device
                
        except Exception as e:
            self.logger.error(f"Error discovering memory devices: {e}")
    
    def _discover_disk_devices(self) -> None:
        """Discover disk devices."""
        try:
            # Get disk partitions
            partitions = psutil.disk_partitions()
            disk_devices = {}
            
            for i, partition in enumerate(partitions):
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    
                    device_id = f"disk_{i}"
                    device = DeviceInfo(device_id, f"Disk {partition.device}", "disk")
                    device.status = "online"
                    device.properties = {
                        "device_path": partition.device,
                        "mountpoint": partition.mountpoint,
                        "filesystem": partition.fstype,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "mount_options": getattr(partition, 'opts', 'Unknown')
                    }
                    device.metrics = {
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "usage_percent": round((usage.used / usage.total) * 100, 1) if usage.total > 0 else 0
                    }
                    
                    self.devices[device_id] = device
                    
                except (PermissionError, OSError):
                    # Skip inaccessible partitions
                    continue
            
            # Add disk I/O information
            try:
                disk_io = psutil.disk_io_counters()
                if disk_io:
                    io_device = DeviceInfo("disk_io", "Disk I/O Controller", "disk")
                    io_device.status = "online"
                    io_device.properties = {
                        "type": "I/O Controller"
                    }
                    io_device.metrics = {
                        "read_count": disk_io.read_count,
                        "write_count": disk_io.write_count,
                        "read_mb": round(disk_io.read_bytes / (1024**2), 2),
                        "write_mb": round(disk_io.write_bytes / (1024**2), 2),
                        "read_time_ms": disk_io.read_time,
                        "write_time_ms": disk_io.write_time
                    }
                    self.devices[io_device.device_id] = io_device
            except Exception:
                pass
                
        except Exception as e:
            self.logger.error(f"Error discovering disk devices: {e}")
    
    def _discover_network_devices(self) -> None:
        """Discover network devices."""
        try:
            interfaces = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
            
            for i, (interface_name, addresses) in enumerate(interfaces.items()):
                device_id = f"network_{i}"
                device = DeviceInfo(device_id, f"Network {interface_name}", "network")
                
                # Get interface status
                if interface_name in stats:
                    stat = stats[interface_name]
                    device.status = "online" if stat.isup else "offline"
                    device.properties = {
                        "interface_name": interface_name,
                        "speed_mbps": stat.speed if stat.speed > 0 else "Unknown",
                        "mtu": stat.mtu,
                        "duplex": str(stat.duplex),
                        "addresses": [{"family": addr.family.name, "address": addr.address, 
                                     "netmask": addr.netmask, "broadcast": addr.broadcast} 
                                    for addr in addresses]
                    }
                else:
                    device.status = "unknown"
                    device.properties = {
                        "interface_name": interface_name,
                        "addresses": [{"family": addr.family.name, "address": addr.address} 
                                    for addr in addresses]
                    }
                
                # Get network I/O stats
                try:
                    io_counters = psutil.net_io_counters(pernic=True)
                    if interface_name in io_counters:
                        counter = io_counters[interface_name]
                        device.metrics = {
                            "bytes_sent": counter.bytes_sent,
                            "bytes_recv": counter.bytes_recv,
                            "packets_sent": counter.packets_sent,
                            "packets_recv": counter.packets_recv,
                            "errors_in": counter.errin,
                            "errors_out": counter.errout,
                            "drops_in": counter.dropin,
                            "drops_out": counter.dropout
                        }
                except Exception:
                    device.metrics = {}
                
                self.devices[device_id] = device
                
        except Exception as e:
            self.logger.error(f"Error discovering network devices: {e}")
    
    def _discover_pci_devices(self) -> None:
        """Discover PCI devices using lspci."""
        if not self._lspci_available:
            return
        
        try:
            result = subprocess.run(['lspci', '-v'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                self._parse_lspci_output(result.stdout)
        except Exception as e:
            self.logger.error(f"Error discovering PCI devices: {e}")
    
    def _discover_usb_devices(self) -> None:
        """Discover USB devices using lsusb."""
        if not self._lsusb_available:
            return
        
        try:
            result = subprocess.run(['lsusb'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                self._parse_lsusb_output(result.stdout)
        except Exception as e:
            self.logger.error(f"Error discovering USB devices: {e}")
    
    def _discover_audio_devices(self) -> None:
        """Discover audio devices."""
        try:
            # Check for ALSA devices
            alsa_devices = Path("/proc/asound/cards")
            if alsa_devices.exists():
                content = alsa_devices.read_text()
                for i, line in enumerate(content.strip().split('\n')):
                    if line.strip():
                        device_id = f"audio_{i}"
                        device = DeviceInfo(device_id, f"Audio Device {i}", "audio")
                        device.status = "online"
                        device.properties = {
                            "info": line.strip(),
                            "type": "ALSA"
                        }
                        self.devices[device_id] = device
        except Exception as e:
            self.logger.error(f"Error discovering audio devices: {e}")
    
    def _discover_graphics_devices(self) -> None:
        """Discover graphics devices."""
        try:
            # Try to get GPU information from various sources
            gpu_info = self._get_gpu_info()
            
            for i, gpu in enumerate(gpu_info):
                device_id = f"gpu_{i}"
                device = DeviceInfo(device_id, gpu.get("name", f"Graphics Device {i}"), "graphics")
                device.status = "online"
                device.properties = gpu
                self.devices[device_id] = device
                
        except Exception as e:
            self.logger.error(f"Error discovering graphics devices: {e}")
    
    def _discover_sensors(self) -> None:
        """Discover sensor devices."""
        try:
            # Temperature sensors
            temps = psutil.sensors_temperatures()
            for sensor_name, temp_list in temps.items():
                for i, temp in enumerate(temp_list):
                    device_id = f"sensor_temp_{sensor_name}_{i}"
                    device = DeviceInfo(device_id, f"Temperature Sensor {temp.label or sensor_name}", "sensor")
                    device.status = "online"
                    device.properties = {
                        "sensor_type": "temperature",
                        "sensor_name": sensor_name,
                        "label": temp.label,
                        "high_threshold": temp.high,
                        "critical_threshold": temp.critical
                    }
                    device.metrics = {
                        "current_temp": temp.current,
                        "status": "critical" if temp.critical and temp.current >= temp.critical 
                                else "warning" if temp.high and temp.current >= temp.high 
                                else "normal"
                    }
                    self.devices[device_id] = device
            
            # Fan sensors
            fans = psutil.sensors_fans()
            for fan_name, fan_list in fans.items():
                for i, fan in enumerate(fan_list):
                    device_id = f"sensor_fan_{fan_name}_{i}"
                    device = DeviceInfo(device_id, f"Fan {fan.label or fan_name}", "sensor")
                    device.status = "online" if fan.current > 0 else "warning"
                    device.properties = {
                        "sensor_type": "fan",
                        "sensor_name": fan_name,
                        "label": fan.label
                    }
                    device.metrics = {
                        "current_rpm": fan.current
                    }
                    self.devices[device_id] = device
                    
        except Exception as e:
            self.logger.error(f"Error discovering sensor devices: {e}")

    def _check_command_available(self, command: str) -> bool:
        """Check if a command is available in the system.

        Args:
            command: Command to check

        Returns:
            True if command is available, False otherwise
        """
        try:
            subprocess.run([command, '--version'], capture_output=True, timeout=5)
            return True
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
            return False

    def _get_cpu_info(self) -> Dict[str, Any]:
        """Get detailed CPU information."""
        cpu_info = {}

        try:
            # Try to get info from /proc/cpuinfo
            with open('/proc/cpuinfo', 'r') as f:
                for line in f:
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()

                        if key == 'model name':
                            cpu_info['model_name'] = value
                        elif key == 'vendor_id':
                            cpu_info['vendor_id'] = value
                        elif key == 'cache size':
                            cpu_info['cache_size'] = value
                        elif key == 'flags':
                            cpu_info['flags'] = value.split()
                        elif key == 'cpu MHz':
                            cpu_info['cpu_freq'] = float(value)
        except Exception:
            pass

        # Try lscpu if available
        if self._lscpu_available:
            try:
                result = subprocess.run(['lscpu'], capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    for line in result.stdout.split('\n'):
                        if ':' in line:
                            key, value = line.split(':', 1)
                            key = key.strip()
                            value = value.strip()

                            if 'Model name' in key:
                                cpu_info['model_name'] = value
                            elif 'Vendor ID' in key:
                                cpu_info['vendor_id'] = value
                            elif 'CPU max MHz' in key:
                                cpu_info['cpu_max_freq'] = value
            except Exception:
                pass

        return cpu_info

    def _get_memory_slots_info(self) -> List[Dict[str, Any]]:
        """Get memory slot information using dmidecode."""
        slots_info = []

        if not self._dmidecode_available:
            return slots_info

        try:
            result = subprocess.run(['dmidecode', '-t', 'memory'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                # Parse dmidecode output for memory information
                current_slot = {}
                for line in result.stdout.split('\n'):
                    line = line.strip()
                    if line.startswith('Memory Device'):
                        if current_slot:
                            slots_info.append(current_slot)
                        current_slot = {}
                    elif ':' in line and current_slot is not None:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()

                        if key in ['Size', 'Type', 'Speed', 'Manufacturer', 'Part Number']:
                            current_slot[key.lower().replace(' ', '_')] = value

                if current_slot:
                    slots_info.append(current_slot)
        except Exception:
            pass

        return slots_info

    def _parse_lspci_output(self, output: str) -> None:
        """Parse lspci output to discover PCI devices."""
        current_device = None
        device_counter = 0

        for line in output.split('\n'):
            line = line.strip()

            # New device line
            if re.match(r'^[0-9a-f]{2}:[0-9a-f]{2}\.[0-9a-f]', line):
                if current_device:
                    self.devices[current_device.device_id] = current_device

                parts = line.split(' ', 1)
                if len(parts) >= 2:
                    device_id = f"pci_{device_counter}"
                    device_name = parts[1]
                    current_device = DeviceInfo(device_id, device_name, "pci")
                    current_device.status = "online"
                    current_device.properties = {
                        "pci_address": parts[0],
                        "description": device_name
                    }
                    device_counter += 1

            # Device details
            elif current_device and line:
                if line.startswith('Subsystem:'):
                    current_device.properties['subsystem'] = line.replace('Subsystem:', '').strip()
                elif line.startswith('Kernel driver in use:'):
                    current_device.properties['driver'] = line.replace('Kernel driver in use:', '').strip()

        # Add the last device
        if current_device:
            self.devices[current_device.device_id] = current_device

    def _parse_lsusb_output(self, output: str) -> None:
        """Parse lsusb output to discover USB devices."""
        device_counter = 0

        for line in output.split('\n'):
            line = line.strip()
            if line and line.startswith('Bus'):
                parts = line.split(' ')
                if len(parts) >= 6:
                    device_id = f"usb_{device_counter}"
                    device_name = ' '.join(parts[6:]) if len(parts) > 6 else "USB Device"

                    device = DeviceInfo(device_id, device_name, "usb")
                    device.status = "online"
                    device.properties = {
                        "bus": parts[1],
                        "device": parts[3].rstrip(':'),
                        "vendor_id": parts[5].split(':')[0],
                        "product_id": parts[5].split(':')[1] if ':' in parts[5] else "Unknown"
                    }

                    self.devices[device_id] = device
                    device_counter += 1

    def _get_gpu_info(self) -> List[Dict[str, Any]]:
        """Get GPU information."""
        gpu_info = []

        try:
            # Try nvidia-smi for NVIDIA GPUs
            result = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version',
                                   '--format=csv,noheader,nounits'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                for line in result.stdout.strip().split('\n'):
                    if line.strip():
                        parts = [p.strip() for p in line.split(',')]
                        if len(parts) >= 3:
                            gpu_info.append({
                                "name": parts[0],
                                "memory_total_mb": parts[1],
                                "driver_version": parts[2],
                                "vendor": "NVIDIA"
                            })
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        # If no NVIDIA GPUs found, try to get info from other sources
        if not gpu_info:
            try:
                # Try to get info from /sys/class/drm
                drm_path = Path("/sys/class/drm")
                if drm_path.exists():
                    for card_dir in drm_path.glob("card*"):
                        if card_dir.is_dir():
                            try:
                                # Try to read device info
                                device_path = card_dir / "device"
                                if device_path.exists():
                                    gpu_info.append({
                                        "name": f"Graphics Card {card_dir.name}",
                                        "device_path": str(device_path),
                                        "vendor": "Unknown"
                                    })
                            except Exception:
                                continue
            except Exception:
                pass

        return gpu_info

    def _get_system_info(self) -> Dict[str, Any]:
        """Get general system information."""
        try:
            return {
                "hostname": platform.node(),
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "architecture": platform.architecture(),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(),
                "uptime_seconds": int(datetime.now().timestamp() - psutil.boot_time())
            }
        except Exception as e:
            self.logger.error(f"Error getting system info: {e}")
            return {}

    def get_device_details(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information for a specific device.

        Args:
            device_id: Device identifier

        Returns:
            Detailed device information or None if not found
        """
        if device_id in self.devices:
            device = self.devices[device_id]
            details = device.to_dict()

            # Add additional details based on device type
            if device.device_type == "cpu":
                details["additional_metrics"] = self._get_cpu_additional_metrics()
            elif device.device_type == "memory":
                details["additional_metrics"] = self._get_memory_additional_metrics()
            elif device.device_type == "disk":
                details["additional_metrics"] = self._get_disk_additional_metrics(device_id)
            elif device.device_type == "network":
                details["additional_metrics"] = self._get_network_additional_metrics(device.properties.get("interface_name"))

            return details

        return None

    def _get_cpu_additional_metrics(self) -> Dict[str, Any]:
        """Get additional CPU metrics."""
        try:
            return {
                "per_cpu_usage": psutil.cpu_percent(percpu=True),
                "cpu_times": psutil.cpu_times()._asdict(),
                "cpu_stats": psutil.cpu_stats()._asdict() if hasattr(psutil, 'cpu_stats') else {},
                "load_average_1m": os.getloadavg()[0] if hasattr(os, 'getloadavg') else None,
                "load_average_5m": os.getloadavg()[1] if hasattr(os, 'getloadavg') else None,
                "load_average_15m": os.getloadavg()[2] if hasattr(os, 'getloadavg') else None
            }
        except Exception:
            return {}

    def _get_memory_additional_metrics(self) -> Dict[str, Any]:
        """Get additional memory metrics."""
        try:
            memory = psutil.virtual_memory()
            return {
                "shared_gb": round(memory.shared / (1024**3), 2) if hasattr(memory, 'shared') else None,
                "slab_gb": round(memory.slab / (1024**3), 2) if hasattr(memory, 'slab') else None,
                "wired_gb": round(memory.wired / (1024**3), 2) if hasattr(memory, 'wired') else None
            }
        except Exception:
            return {}

    def _get_disk_additional_metrics(self, device_id: str) -> Dict[str, Any]:
        """Get additional disk metrics."""
        try:
            if device_id == "disk_io":
                disk_io = psutil.disk_io_counters(perdisk=True)
                return {"per_disk_io": {disk: stats._asdict() for disk, stats in disk_io.items()}}
            return {}
        except Exception:
            return {}

    def _get_network_additional_metrics(self, interface_name: str) -> Dict[str, Any]:
        """Get additional network metrics."""
        try:
            if interface_name:
                connections = psutil.net_connections()
                interface_connections = [conn for conn in connections
                                       if hasattr(conn, 'laddr') and conn.laddr]
                return {
                    "active_connections": len(interface_connections),
                    "connection_states": {}
                }
            return {}
        except Exception:
            return {}
