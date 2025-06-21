"""Hardware sensor monitoring service."""

import psutil
import subprocess
import re
from typing import Dict, List, Any, Optional

from services.base_service import BaseService


class SensorService(BaseService):
    """Service for monitoring hardware sensors (temperature, fan speeds, etc.)."""
    
    def __init__(self, refresh_interval: int = 3000):
        """Initialize sensor service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        self._sensors_available = self._check_sensors_availability()
    
    def _check_sensors_availability(self) -> bool:
        """Check if sensors command is available.
        
        Returns:
            True if sensors command is available, False otherwise
        """
        try:
            subprocess.run(['sensors', '--version'], 
                         capture_output=True, check=True, timeout=5)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            self.logger.warning("lm-sensors not available, using psutil only")
            return False
    
    def get_data(self) -> Dict[str, Any]:
        """Get current sensor data.
        
        Returns:
            Dictionary containing sensor information
        """
        sensors_data = {
            'temperatures': {},
            'fans': {},
            'voltages': {},
            'cpu_usage': {},
            'battery': {},
            'summary': {
                'max_temp': 0,
                'avg_temp': 0,
                'critical_temps': 0,
                'total_fans': 0,
                'working_fans': 0
            }
        }
        
        # Get temperature data
        self._get_temperature_data(sensors_data)
        
        # Get fan data (if sensors available)
        if self._sensors_available:
            self._get_lm_sensors_data(sensors_data)
        
        # Get CPU usage per core
        self._get_cpu_usage_data(sensors_data)
        
        # Get battery information
        self._get_battery_data(sensors_data)
        
        # Calculate summary statistics
        self._calculate_summary(sensors_data)
        
        return sensors_data
    
    def _get_temperature_data(self, sensors_data: Dict[str, Any]) -> None:
        """Get temperature data using psutil.
        
        Args:
            sensors_data: Dictionary to store sensor data
        """
        try:
            temps = psutil.sensors_temperatures()
            
            for sensor_name, temp_list in temps.items():
                sensor_temps = []
                
                for temp in temp_list:
                    temp_info = {
                        'label': temp.label or f"{sensor_name}_temp",
                        'current': temp.current,
                        'high': temp.high,
                        'critical': temp.critical,
                        'status': self._get_temp_status(temp.current, temp.high, temp.critical)
                    }
                    sensor_temps.append(temp_info)
                
                sensors_data['temperatures'][sensor_name] = sensor_temps
                
        except Exception as e:
            self.logger.error(f"Error getting temperature data: {e}")
    
    def _get_lm_sensors_data(self, sensors_data: Dict[str, Any]) -> None:
        """Get additional sensor data using lm-sensors.
        
        Args:
            sensors_data: Dictionary to store sensor data
        """
        try:
            result = subprocess.run(['sensors', '-A'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                self._parse_sensors_output(result.stdout, sensors_data)
                
        except Exception as e:
            self.logger.error(f"Error getting lm-sensors data: {e}")
    
    def _parse_sensors_output(self, output: str, sensors_data: Dict[str, Any]) -> None:
        """Parse lm-sensors output.
        
        Args:
            output: Raw sensors command output
            sensors_data: Dictionary to store parsed data
        """
        current_chip = None
        
        for line in output.split('\n'):
            line = line.strip()
            
            if not line or line.startswith('Adapter:'):
                continue
            
            # Check for chip name
            if ':' not in line and line and not line.startswith(' '):
                current_chip = line
                continue
            
            if not current_chip:
                continue
            
            # Parse fan data
            fan_match = re.match(r'fan(\d+):\s+(\d+)\s+RPM', line)
            if fan_match:
                fan_num = fan_match.group(1)
                rpm = int(fan_match.group(2))
                
                if current_chip not in sensors_data['fans']:
                    sensors_data['fans'][current_chip] = []
                
                sensors_data['fans'][current_chip].append({
                    'label': f"Fan {fan_num}",
                    'rpm': rpm,
                    'status': 'OK' if rpm > 0 else 'Stopped'
                })
            
            # Parse voltage data
            voltage_match = re.match(r'(\w+):\s+\+?([0-9.]+)\s+V', line)
            if voltage_match:
                label = voltage_match.group(1)
                voltage = float(voltage_match.group(2))
                
                if current_chip not in sensors_data['voltages']:
                    sensors_data['voltages'][current_chip] = []
                
                sensors_data['voltages'][current_chip].append({
                    'label': label,
                    'voltage': voltage,
                    'status': 'OK'  # Could add voltage range checking
                })
    
    def _get_cpu_usage_data(self, sensors_data: Dict[str, Any]) -> None:
        """Get CPU usage per core.
        
        Args:
            sensors_data: Dictionary to store sensor data
        """
        try:
            cpu_percents = psutil.cpu_percent(percpu=True)
            cpu_count = psutil.cpu_count()
            
            sensors_data['cpu_usage'] = {
                'per_core': [
                    {
                        'core': i,
                        'usage': percent,
                        'status': self._get_cpu_status(percent)
                    }
                    for i, percent in enumerate(cpu_percents)
                ],
                'average': sum(cpu_percents) / len(cpu_percents) if cpu_percents else 0,
                'core_count': cpu_count
            }
            
        except Exception as e:
            self.logger.error(f"Error getting CPU usage data: {e}")
    
    def _get_battery_data(self, sensors_data: Dict[str, Any]) -> None:
        """Get battery information.
        
        Args:
            sensors_data: Dictionary to store sensor data
        """
        try:
            battery = psutil.sensors_battery()
            
            if battery:
                sensors_data['battery'] = {
                    'percent': battery.percent,
                    'power_plugged': battery.power_plugged,
                    'time_left': battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None,
                    'status': self._get_battery_status(battery.percent, battery.power_plugged)
                }
            else:
                sensors_data['battery'] = {
                    'percent': None,
                    'power_plugged': None,
                    'time_left': None,
                    'status': 'No battery detected'
                }
                
        except Exception as e:
            self.logger.error(f"Error getting battery data: {e}")
            sensors_data['battery'] = {
                'percent': None,
                'power_plugged': None,
                'time_left': None,
                'status': 'Error reading battery'
            }
    
    def _calculate_summary(self, sensors_data: Dict[str, Any]) -> None:
        """Calculate summary statistics.
        
        Args:
            sensors_data: Dictionary containing all sensor data
        """
        summary = sensors_data['summary']
        
        # Temperature summary
        all_temps = []
        critical_count = 0
        
        for sensor_name, temp_list in sensors_data['temperatures'].items():
            for temp_info in temp_list:
                temp = temp_info['current']
                all_temps.append(temp)
                
                if temp_info['status'] in ['Critical', 'High']:
                    critical_count += 1
        
        if all_temps:
            summary['max_temp'] = max(all_temps)
            summary['avg_temp'] = sum(all_temps) / len(all_temps)
        
        summary['critical_temps'] = critical_count
        
        # Fan summary
        total_fans = 0
        working_fans = 0
        
        for chip_name, fan_list in sensors_data['fans'].items():
            for fan_info in fan_list:
                total_fans += 1
                if fan_info['rpm'] > 0:
                    working_fans += 1
        
        summary['total_fans'] = total_fans
        summary['working_fans'] = working_fans
    
    def _get_temp_status(self, current: float, high: Optional[float], critical: Optional[float]) -> str:
        """Get temperature status.
        
        Args:
            current: Current temperature
            high: High threshold
            critical: Critical threshold
            
        Returns:
            Status string
        """
        if critical and current >= critical:
            return 'Critical'
        elif high and current >= high:
            return 'High'
        elif current >= 80:  # Default high threshold
            return 'High'
        elif current >= 70:  # Default warning threshold
            return 'Warning'
        else:
            return 'OK'
    
    def _get_cpu_status(self, usage: float) -> str:
        """Get CPU usage status.
        
        Args:
            usage: CPU usage percentage
            
        Returns:
            Status string
        """
        if usage >= 90:
            return 'Critical'
        elif usage >= 75:
            return 'High'
        elif usage >= 50:
            return 'Moderate'
        else:
            return 'Low'
    
    def _get_battery_status(self, percent: float, plugged: bool) -> str:
        """Get battery status.
        
        Args:
            percent: Battery percentage
            plugged: Whether power is plugged in
            
        Returns:
            Status string
        """
        if plugged:
            if percent >= 95:
                return 'Fully Charged'
            else:
                return 'Charging'
        else:
            if percent <= 10:
                return 'Critical'
            elif percent <= 20:
                return 'Low'
            else:
                return 'Discharging'
    
    def get_sensor_history(self) -> Dict[str, Any]:
        """Get historical sensor data (placeholder for future implementation).

        Returns:
            Dictionary with historical data
        """
        # This could be implemented to store historical temperature/fan data
        return {
            'temperature_history': [],
            'fan_history': [],
            'cpu_history': []
        }

    def install_sensors_package(self) -> bool:
        """Attempt to install lm-sensors package.

        Returns:
            True if installation was successful, False otherwise
        """
        try:
            # This is a placeholder - in a real implementation, you might
            # want to prompt the user or provide instructions
            self.logger.info("To install lm-sensors: sudo apt-get install lm-sensors")
            return False
        except Exception as e:
            self.logger.error(f"Error checking sensors installation: {e}")
            return False
