#!/usr/bin/env python3
"""
TopDeck Hardware Detection and Setup Module
Handles automatic hardware detection, sensor configuration, and GPU monitoring setup
"""

import os
import sys
import subprocess
import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class HardwareDetector:
    """Comprehensive hardware detection and configuration"""

    def __init__(self):
        self.hardware_info = {}
        self.sensor_config = {}
        self.gpu_config = {}
        self.network_config = {}

    def detect_all_hardware(self) -> Dict:
        """Detect all hardware components"""
        logger.info("🔍 Detecting hardware components...")

        self.hardware_info = {
            'cpu': self._detect_cpu(),
            'memory': self._detect_memory(),
            'storage': self._detect_storage(),
            'network': self._detect_network_hardware(),
            'gpu': self._detect_gpu_detailed(),
            'sensors': self._detect_sensors(),
            'power': self._detect_power_management(),
            'usb': self._detect_usb_devices(),
            'audio': self._detect_audio_devices()
        }

        logger.info("✅ Hardware detection completed")
        return self.hardware_info

    def _detect_cpu(self) -> Dict:
        """Detect CPU information"""
        cpu_info = {
            'model': 'Unknown',
            'cores': os.cpu_count(),
            'threads': os.cpu_count(),
            'architecture': 'Unknown',
            'vendor': 'Unknown',
            'frequency': {},
            'cache': {},
            'features': []
        }

        try:
            with open('/proc/cpuinfo', 'r') as f:
                cpuinfo = f.read()

            # Extract CPU model
            model_match = re.search(r'model name\s*:\s*(.+)', cpuinfo)
            if model_match:
                cpu_info['model'] = model_match.group(1).strip()

            # Extract vendor
            vendor_match = re.search(r'vendor_id\s*:\s*(.+)', cpuinfo)
            if vendor_match:
                cpu_info['vendor'] = vendor_match.group(1).strip()

            # Extract features
            flags_match = re.search(r'flags\s*:\s*(.+)', cpuinfo)
            if flags_match:
                cpu_info['features'] = flags_match.group(1).strip().split()

            # Get frequency information
            try:
                with open('/proc/cpuinfo', 'r') as f:
                    for line in f:
                        if 'cpu MHz' in line:
                            freq = float(line.split(':')[1].strip())
                            cpu_info['frequency']['current'] = freq
                            break
            except:
                pass

            # Get cache information
            cache_dirs = Path('/sys/devices/system/cpu/cpu0/cache').glob('index*')
            for cache_dir in cache_dirs:
                try:
                    level_file = cache_dir / 'level'
                    size_file = cache_dir / 'size'
                    type_file = cache_dir / 'type'

                    if all(f.exists() for f in [level_file, size_file, type_file]):
                        level = level_file.read_text().strip()
                        size = size_file.read_text().strip()
                        cache_type = type_file.read_text().strip()

                        cpu_info['cache'][f'L{level}_{cache_type}'] = size
                except:
                    continue

        except Exception as e:
            logger.warning(f"CPU detection error: {e}")

        return cpu_info

    def _detect_memory(self) -> Dict:
        """Detect memory information"""
        memory_info = {
            'total_gb': 0,
            'type': 'Unknown',
            'speed': 'Unknown',
            'modules': []
        }

        try:
            # Get total memory
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    if line.startswith('MemTotal:'):
                        kb = int(line.split()[1])
                        memory_info['total_gb'] = round(kb / 1024 / 1024, 1)
                        break

            # Try to get detailed memory info from dmidecode
            try:
                result = subprocess.run(['sudo', 'dmidecode', '-t', 'memory'],
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    # Parse dmidecode output for memory modules
                    modules = []
                    current_module = {}

                    for line in result.stdout.split('\n'):
                        line = line.strip()
                        if 'Memory Device' in line:
                            if current_module:
                                modules.append(current_module)
                            current_module = {}
                        elif ':' in line:
                            key, value = line.split(':', 1)
                            key = key.strip()
                            value = value.strip()

                            if key == 'Size' and 'No Module Installed' not in value:
                                current_module['size'] = value
                            elif key == 'Type':
                                current_module['type'] = value
                            elif key == 'Speed':
                                current_module['speed'] = value

                    if current_module:
                        modules.append(current_module)

                    memory_info['modules'] = [m for m in modules if 'size' in m]

                    # Set overall type and speed from first module
                    if memory_info['modules']:
                        memory_info['type'] = memory_info['modules'][0].get('type', 'Unknown')
                        memory_info['speed'] = memory_info['modules'][0].get('speed', 'Unknown')

            except (subprocess.TimeoutExpired, FileNotFoundError):
                logger.debug("dmidecode not available or requires sudo")

        except Exception as e:
            logger.warning(f"Memory detection error: {e}")

        return memory_info

    def _detect_storage(self) -> Dict:
        """Detect storage devices"""
        storage_info = {
            'devices': [],
            'total_capacity': 0
        }

        try:
            # Get block devices
            result = subprocess.run(['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,MODEL'],
                                  capture_output=True, text=True)
            if result.returncode == 0:
                data = json.loads(result.stdout)

                for device in data.get('blockdevices', []):
                    if device.get('type') == 'disk':
                        device_info = {
                            'name': device.get('name'),
                            'size': device.get('size'),
                            'model': device.get('model', 'Unknown'),
                            'partitions': []
                        }

                        # Get partitions
                        for child in device.get('children', []):
                            partition_info = {
                                'name': child.get('name'),
                                'size': child.get('size'),
                                'mountpoint': child.get('mountpoint')
                            }
                            device_info['partitions'].append(partition_info)

                        storage_info['devices'].append(device_info)

            # Get additional device information
            for device in storage_info['devices']:
                device_path = f"/dev/{device['name']}"

                # Try to get SMART information
                try:
                    smart_result = subprocess.run(['smartctl', '-i', device_path],
                                                capture_output=True, text=True, timeout=5)
                    if smart_result.returncode == 0:
                        # Parse SMART output for device type (SSD/HDD)
                        if 'Solid State Device' in smart_result.stdout:
                            device['type'] = 'SSD'
                        elif 'device model' in smart_result.stdout.lower():
                            device['type'] = 'HDD'
                except (subprocess.TimeoutExpired, FileNotFoundError):
                    pass

        except Exception as e:
            logger.warning(f"Storage detection error: {e}")

        return storage_info

    def _detect_network_hardware(self) -> Dict:
        """Detect network hardware"""
        network_info = {
            'interfaces': [],
            'wireless_cards': [],
            'ethernet_cards': []
        }

        try:
            # Get network interfaces
            net_dir = Path('/sys/class/net')
            if net_dir.exists():
                for interface in net_dir.iterdir():
                    if interface.name == 'lo':  # Skip loopback
                        continue

                    interface_info = {
                        'name': interface.name,
                        'type': 'Unknown',
                        'driver': 'Unknown',
                        'speed': 'Unknown',
                        'mac': 'Unknown'
                    }

                    # Get interface type
                    type_file = interface / 'type'
                    if type_file.exists():
                        try:
                            type_num = int(type_file.read_text().strip())
                            if type_num == 1:
                                interface_info['type'] = 'Ethernet'
                            elif type_num == 801:
                                interface_info['type'] = 'Wireless'
                        except:
                            pass

                    # Get MAC address
                    address_file = interface / 'address'
                    if address_file.exists():
                        interface_info['mac'] = address_file.read_text().strip()

                    # Get driver information
                    driver_link = interface / 'device' / 'driver'
                    if driver_link.exists() and driver_link.is_symlink():
                        interface_info['driver'] = driver_link.readlink().name

                    network_info['interfaces'].append(interface_info)

                    # Categorize interfaces
                    if interface_info['type'] == 'Wireless':
                        network_info['wireless_cards'].append(interface_info)
                    elif interface_info['type'] == 'Ethernet':
                        network_info['ethernet_cards'].append(interface_info)

        except Exception as e:
            logger.warning(f"Network hardware detection error: {e}")

        return network_info

    def _detect_gpu_detailed(self) -> Dict:
        """Detect GPU information in detail"""
        gpu_info = {
            'nvidia': {'present': False, 'cards': []},
            'amd': {'present': False, 'cards': []},
            'intel': {'present': False, 'cards': []},
            'total_cards': 0
        }

        try:
            # Check lspci for GPU information
            result = subprocess.run(['lspci', '-v'], capture_output=True, text=True)
            if result.returncode == 0:
                current_gpu = None

                for line in result.stdout.split('\n'):
                    if 'VGA compatible controller' in line or 'Display controller' in line:
                        gpu_card = {
                            'name': line.split(': ', 1)[1] if ': ' in line else 'Unknown',
                            'driver': 'Unknown',
                            'memory': 'Unknown'
                        }

                        if 'NVIDIA' in line.upper():
                            gpu_info['nvidia']['present'] = True
                            gpu_info['nvidia']['cards'].append(gpu_card)
                        elif 'AMD' in line.upper() or 'ATI' in line.upper():
                            gpu_info['amd']['present'] = True
                            gpu_info['amd']['cards'].append(gpu_card)
                        elif 'INTEL' in line.upper():
                            gpu_info['intel']['present'] = True
                            gpu_info['intel']['cards'].append(gpu_card)

                        current_gpu = gpu_card
                        gpu_info['total_cards'] += 1

                    elif current_gpu and 'Kernel driver in use:' in line:
                        current_gpu['driver'] = line.split(': ')[1].strip()

        except Exception as e:
            logger.warning(f"GPU detection error: {e}")

        return gpu_info

    def _detect_sensors(self) -> Dict:
        """Detect hardware sensors"""
        sensor_info = {
            'lm_sensors_available': False,
            'temperature_sensors': [],
            'fan_sensors': [],
            'voltage_sensors': [],
            'power_sensors': []
        }

        try:
            # Check if lm-sensors is available
            result = subprocess.run(['sensors', '-A'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                sensor_info['lm_sensors_available'] = True

                # Parse sensors output
                current_chip = None
                for line in result.stdout.split('\n'):
                    line = line.strip()

                    if not line or line.startswith('Adapter:'):
                        continue

                    if not line.startswith(' ') and ':' not in line:
                        # This is a chip name
                        current_chip = line
                        continue

                    if ':' in line and current_chip:
                        sensor_name, sensor_value = line.split(':', 1)
                        sensor_name = sensor_name.strip()
                        sensor_value = sensor_value.strip()

                        sensor_entry = {
                            'chip': current_chip,
                            'name': sensor_name,
                            'value': sensor_value
                        }

                        # Categorize sensors
                        if 'temp' in sensor_name.lower() or '°C' in sensor_value:
                            sensor_info['temperature_sensors'].append(sensor_entry)
                        elif 'fan' in sensor_name.lower() or 'rpm' in sensor_value.lower():
                            sensor_info['fan_sensors'].append(sensor_entry)
                        elif 'in' in sensor_name.lower() or 'V' in sensor_value:
                            sensor_info['voltage_sensors'].append(sensor_entry)
                        elif 'power' in sensor_name.lower() or 'W' in sensor_value:
                            sensor_info['power_sensors'].append(sensor_entry)

            # Also check thermal zones
            thermal_dir = Path('/sys/class/thermal')
            if thermal_dir.exists():
                for thermal_zone in thermal_dir.glob('thermal_zone*'):
                    try:
                        type_file = thermal_zone / 'type'
                        temp_file = thermal_zone / 'temp'

                        if type_file.exists() and temp_file.exists():
                            zone_type = type_file.read_text().strip()
                            temp_raw = int(temp_file.read_text().strip())
                            temp_celsius = temp_raw / 1000

                            sensor_entry = {
                                'chip': 'thermal_zone',
                                'name': zone_type,
                                'value': f"{temp_celsius:.1f}°C"
                            }

                            # Avoid duplicates
                            if not any(s['name'] == zone_type for s in sensor_info['temperature_sensors']):
                                sensor_info['temperature_sensors'].append(sensor_entry)
                    except:
                        continue

        except (subprocess.TimeoutExpired, FileNotFoundError):
            logger.debug("lm-sensors not available")
        except Exception as e:
            logger.warning(f"Sensor detection error: {e}")

        return sensor_info

    def _detect_power_management(self) -> Dict:
        """Detect power management capabilities"""
        power_info = {
            'has_battery': False,
            'batteries': [],
            'ac_adapters': [],
            'power_profiles': [],
            'cpu_governors': []
        }

        try:
            # Check for batteries
            power_supply_dir = Path('/sys/class/power_supply')
            if power_supply_dir.exists():
                for supply in power_supply_dir.iterdir():
                    type_file = supply / 'type'
                    if type_file.exists():
                        supply_type = type_file.read_text().strip()

                        if supply_type == 'Battery':
                            power_info['has_battery'] = True

                            battery_info = {
                                'name': supply.name,
                                'manufacturer': 'Unknown',
                                'model': 'Unknown',
                                'capacity': 'Unknown',
                                'status': 'Unknown'
                            }

                            # Get battery details
                            for attr in ['manufacturer', 'model_name', 'capacity', 'status']:
                                attr_file = supply / attr
                                if attr_file.exists():
                                    try:
                                        value = attr_file.read_text().strip()
                                        if attr == 'model_name':
                                            battery_info['model'] = value
                                        else:
                                            battery_info[attr] = value
                                    except:
                                        pass

                            power_info['batteries'].append(battery_info)

                        elif supply_type in ['Mains', 'ADP1']:
                            ac_info = {
                                'name': supply.name,
                                'online': False
                            }

                            online_file = supply / 'online'
                            if online_file.exists():
                                try:
                                    ac_info['online'] = online_file.read_text().strip() == '1'
                                except:
                                    pass

                            power_info['ac_adapters'].append(ac_info)

            # Check CPU governors
            cpu_dir = Path('/sys/devices/system/cpu/cpu0/cpufreq')
            if cpu_dir.exists():
                governors_file = cpu_dir / 'scaling_available_governors'
                if governors_file.exists():
                    try:
                        governors = governors_file.read_text().strip().split()
                        power_info['cpu_governors'] = governors
                    except:
                        pass

            # Check for power profiles daemon
            try:
                result = subprocess.run(['powerprofilesctl', 'list'],
                                      capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    profiles = []
                    for line in result.stdout.split('\n'):
                        if line.strip() and not line.startswith(' '):
                            profile_name = line.split(':')[0].strip()
                            if profile_name:
                                profiles.append(profile_name)
                    power_info['power_profiles'] = profiles
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

        except Exception as e:
            logger.warning(f"Power management detection error: {e}")

        return power_info

    def _detect_usb_devices(self) -> List[Dict]:
        """Detect USB devices"""
        usb_devices = []

        try:
            result = subprocess.run(['lsusb'], capture_output=True, text=True)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if line.strip():
                        # Parse lsusb output
                        parts = line.split()
                        if len(parts) >= 6:
                            device_info = {
                                'bus': parts[1],
                                'device': parts[3].rstrip(':'),
                                'id': parts[5],
                                'description': ' '.join(parts[6:]) if len(parts) > 6 else 'Unknown'
                            }
                            usb_devices.append(device_info)
        except Exception as e:
            logger.warning(f"USB device detection error: {e}")

        return usb_devices

    def _detect_audio_devices(self) -> Dict:
        """Detect audio devices"""
        audio_info = {
            'cards': [],
            'pulse_available': False,
            'alsa_available': False
        }

        try:
            # Check ALSA cards
            cards_file = Path('/proc/asound/cards')
            if cards_file.exists():
                audio_info['alsa_available'] = True

                with open(cards_file, 'r') as f:
                    for line in f:
                        if line.strip() and not line.startswith(' '):
                            # Parse card line
                            parts = line.split(' - ', 1)
                            if len(parts) == 2:
                                card_id = parts[0].strip()
                                card_name = parts[1].strip()

                                audio_info['cards'].append({
                                    'id': card_id,
                                    'name': card_name
                                })

            # Check PulseAudio
            try:
                result = subprocess.run(['pulseaudio', '--check'],
                                      capture_output=True, timeout=2)
                audio_info['pulse_available'] = result.returncode == 0
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

        except Exception as e:
            logger.warning(f"Audio device detection error: {e}")

        return audio_info

    def setup_sensor_monitoring(self) -> bool:
        """Setup sensor monitoring configuration"""
        logger.info("🌡️ Setting up sensor monitoring...")

        try:
            # Check if sensors-detect needs to be run
            if not self.hardware_info.get('sensors', {}).get('lm_sensors_available', False):
                logger.info("Running sensors-detect...")

                # Try to run sensors-detect automatically
                try:
                    # Create a response file for sensors-detect
                    responses = "YES\n" * 20  # Answer YES to most questions

                    process = subprocess.Popen(['sudo', 'sensors-detect'],
                                             stdin=subprocess.PIPE,
                                             stdout=subprocess.PIPE,
                                             stderr=subprocess.PIPE,
                                             text=True)

                    stdout, stderr = process.communicate(input=responses, timeout=30)

                    if process.returncode == 0:
                        logger.info("✅ sensors-detect completed successfully")

                        # Reload sensor modules
                        subprocess.run(['sudo', 'modprobe', '-a'] +
                                     ['coretemp', 'k10temp', 'it87', 'nct6775'],
                                     capture_output=True)
                    else:
                        logger.warning("⚠️ sensors-detect completed with warnings")

                except subprocess.TimeoutExpired:
                    logger.warning("⚠️ sensors-detect timed out")
                except Exception as e:
                    logger.error(f"❌ sensors-detect failed: {e}")
                    return False

            # Create sensor configuration
            self._create_sensor_config()

            logger.info("✅ Sensor monitoring setup completed")
            return True

        except Exception as e:
            logger.error(f"❌ Sensor monitoring setup failed: {e}")
            return False

    def _create_sensor_config(self) -> bool:
        """Create sensor configuration file"""
        try:
            config_dir = Path.home() / '.config' / 'topdeck'
            config_dir.mkdir(parents=True, exist_ok=True)

            sensor_config = {
                'enabled': True,
                'update_interval': 2000,
                'temperature_sensors': [],
                'fan_sensors': [],
                'voltage_sensors': [],
                'thresholds': {
                    'temperature': {
                        'warning': 70,
                        'critical': 85
                    },
                    'fan': {
                        'warning': 500,  # RPM
                        'critical': 200
                    }
                }
            }

            # Add detected sensors to config
            sensors = self.hardware_info.get('sensors', {})

            for temp_sensor in sensors.get('temperature_sensors', []):
                sensor_config['temperature_sensors'].append({
                    'chip': temp_sensor['chip'],
                    'name': temp_sensor['name'],
                    'enabled': True,
                    'label': temp_sensor['name']
                })

            for fan_sensor in sensors.get('fan_sensors', []):
                sensor_config['fan_sensors'].append({
                    'chip': fan_sensor['chip'],
                    'name': fan_sensor['name'],
                    'enabled': True,
                    'label': fan_sensor['name']
                })

            # Save configuration
            config_file = config_dir / 'sensors.json'
            with open(config_file, 'w') as f:
                json.dump(sensor_config, f, indent=2)

            logger.info(f"Sensor configuration saved to {config_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to create sensor config: {e}")
            return False

    def setup_gpu_monitoring(self) -> bool:
        """Setup GPU monitoring configuration"""
        logger.info("🎮 Setting up GPU monitoring...")

        try:
            gpu_info = self.hardware_info.get('gpu', {})

            # Setup NVIDIA monitoring
            if gpu_info.get('nvidia', {}).get('present', False):
                self._setup_nvidia_monitoring()

            # Setup AMD monitoring
            if gpu_info.get('amd', {}).get('present', False):
                self._setup_amd_monitoring()

            # Setup Intel monitoring
            if gpu_info.get('intel', {}).get('present', False):
                self._setup_intel_monitoring()

            logger.info("✅ GPU monitoring setup completed")
            return True

        except Exception as e:
            logger.error(f"❌ GPU monitoring setup failed: {e}")
            return False

    def _setup_nvidia_monitoring(self) -> bool:
        """Setup NVIDIA GPU monitoring"""
        try:
            # Check if nvidia-ml-py is available
            try:
                import pynvml
                logger.info("NVIDIA ML library available")
            except ImportError:
                logger.warning("NVIDIA ML library not available, using nvidia-smi")

            # Create NVIDIA monitoring config
            nvidia_config = {
                'enabled': True,
                'update_interval': 2000,
                'metrics': [
                    'temperature',
                    'utilization',
                    'memory_usage',
                    'power_draw',
                    'fan_speed'
                ],
                'thresholds': {
                    'temperature': {'warning': 80, 'critical': 90},
                    'memory': {'warning': 80, 'critical': 95},
                    'power': {'warning': 90, 'critical': 100}
                }
            }

            config_dir = Path.home() / '.config' / 'topdeck'
            config_file = config_dir / 'nvidia.json'

            with open(config_file, 'w') as f:
                json.dump(nvidia_config, f, indent=2)

            logger.info("NVIDIA monitoring configuration created")
            return True

        except Exception as e:
            logger.error(f"NVIDIA monitoring setup failed: {e}")
            return False

    def _setup_amd_monitoring(self) -> bool:
        """Setup AMD GPU monitoring"""
        try:
            # AMD GPU monitoring typically uses sysfs
            amd_config = {
                'enabled': True,
                'update_interval': 2000,
                'sysfs_paths': [
                    '/sys/class/drm/card*/device/hwmon/hwmon*/temp*_input',
                    '/sys/class/drm/card*/device/hwmon/hwmon*/fan*_input',
                    '/sys/class/drm/card*/device/gpu_busy_percent'
                ],
                'thresholds': {
                    'temperature': {'warning': 80, 'critical': 90}
                }
            }

            config_dir = Path.home() / '.config' / 'topdeck'
            config_file = config_dir / 'amd.json'

            with open(config_file, 'w') as f:
                json.dump(amd_config, f, indent=2)

            logger.info("AMD monitoring configuration created")
            return True

        except Exception as e:
            logger.error(f"AMD monitoring setup failed: {e}")
            return False

    def _setup_intel_monitoring(self) -> bool:
        """Setup Intel GPU monitoring"""
        try:
            # Intel GPU monitoring
            intel_config = {
                'enabled': True,
                'update_interval': 2000,
                'sysfs_paths': [
                    '/sys/class/drm/card*/gt/gt*/freq*',
                    '/sys/class/drm/card*/device/hwmon/hwmon*/temp*_input'
                ],
                'thresholds': {
                    'temperature': {'warning': 75, 'critical': 85}
                }
            }

            config_dir = Path.home() / '.config' / 'topdeck'
            config_file = config_dir / 'intel.json'

            with open(config_file, 'w') as f:
                json.dump(intel_config, f, indent=2)

            logger.info("Intel monitoring configuration created")
            return True

        except Exception as e:
            logger.error(f"Intel monitoring setup failed: {e}")
            return False

    def generate_hardware_report(self) -> str:
        """Generate a comprehensive hardware report"""
        report = []
        report.append("=" * 60)
        report.append("TopDeck Hardware Detection Report")
        report.append("=" * 60)

        # CPU Information
        cpu = self.hardware_info.get('cpu', {})
        report.append(f"\n🖥️ CPU Information:")
        report.append(f"  Model: {cpu.get('model', 'Unknown')}")
        report.append(f"  Vendor: {cpu.get('vendor', 'Unknown')}")
        report.append(f"  Cores: {cpu.get('cores', 'Unknown')}")
        report.append(f"  Architecture: {cpu.get('architecture', 'Unknown')}")

        # Memory Information
        memory = self.hardware_info.get('memory', {})
        report.append(f"\n💾 Memory Information:")
        report.append(f"  Total: {memory.get('total_gb', 'Unknown')} GB")
        report.append(f"  Type: {memory.get('type', 'Unknown')}")
        report.append(f"  Speed: {memory.get('speed', 'Unknown')}")
        report.append(f"  Modules: {len(memory.get('modules', []))}")

        # GPU Information
        gpu = self.hardware_info.get('gpu', {})
        report.append(f"\n🎮 GPU Information:")
        report.append(f"  Total Cards: {gpu.get('total_cards', 0)}")

        if gpu.get('nvidia', {}).get('present'):
            report.append(f"  NVIDIA: {len(gpu['nvidia']['cards'])} card(s)")
            for card in gpu['nvidia']['cards']:
                report.append(f"    - {card.get('name', 'Unknown')}")

        if gpu.get('amd', {}).get('present'):
            report.append(f"  AMD: {len(gpu['amd']['cards'])} card(s)")
            for card in gpu['amd']['cards']:
                report.append(f"    - {card.get('name', 'Unknown')}")

        if gpu.get('intel', {}).get('present'):
            report.append(f"  Intel: {len(gpu['intel']['cards'])} card(s)")
            for card in gpu['intel']['cards']:
                report.append(f"    - {card.get('name', 'Unknown')}")

        # Storage Information
        storage = self.hardware_info.get('storage', {})
        report.append(f"\n💿 Storage Information:")
        report.append(f"  Devices: {len(storage.get('devices', []))}")
        for device in storage.get('devices', []):
            report.append(f"    - {device.get('name')}: {device.get('size')} ({device.get('model', 'Unknown')})")

        # Network Information
        network = self.hardware_info.get('network', {})
        report.append(f"\n🌐 Network Information:")
        report.append(f"  Interfaces: {len(network.get('interfaces', []))}")
        report.append(f"  Ethernet Cards: {len(network.get('ethernet_cards', []))}")
        report.append(f"  Wireless Cards: {len(network.get('wireless_cards', []))}")

        # Sensor Information
        sensors = self.hardware_info.get('sensors', {})
        report.append(f"\n🌡️ Sensor Information:")
        report.append(f"  lm-sensors Available: {sensors.get('lm_sensors_available', False)}")
        report.append(f"  Temperature Sensors: {len(sensors.get('temperature_sensors', []))}")
        report.append(f"  Fan Sensors: {len(sensors.get('fan_sensors', []))}")
        report.append(f"  Voltage Sensors: {len(sensors.get('voltage_sensors', []))}")

        # Power Information
        power = self.hardware_info.get('power', {})
        report.append(f"\n🔋 Power Information:")
        report.append(f"  Has Battery: {power.get('has_battery', False)}")
        report.append(f"  Batteries: {len(power.get('batteries', []))}")
        report.append(f"  AC Adapters: {len(power.get('ac_adapters', []))}")
        report.append(f"  CPU Governors: {', '.join(power.get('cpu_governors', []))}")

        report.append("\n" + "=" * 60)

        return "\n".join(report)
