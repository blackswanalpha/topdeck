"""Power management and battery monitoring service."""

import psutil
import subprocess
import os
from typing import Dict, List, Any, Optional

from services.base_service import BaseService


class PowerService(BaseService):
    """Service for monitoring power and battery status."""
    
    def __init__(self, refresh_interval: int = 10000):
        """Initialize power service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        self._power_profiles_available = self._check_power_profiles()
    
    def _check_power_profiles(self) -> bool:
        """Check if power-profiles-daemon is available.
        
        Returns:
            True if power profiles are available, False otherwise
        """
        try:
            result = subprocess.run(['powerprofilesctl', 'list'], 
                                  capture_output=True, check=True, timeout=5)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            self.logger.info("power-profiles-daemon not available")
            return False
    
    def get_data(self) -> Dict[str, Any]:
        """Get current power and battery data.
        
        Returns:
            Dictionary containing power information
        """
        power_data = {
            'battery': {},
            'power_profiles': {},
            'ac_adapter': {},
            'power_consumption': {},
            'thermal_state': {},
            'system_power': {}
        }
        
        # Get battery information
        self._get_battery_data(power_data)
        
        # Get power profiles information
        if self._power_profiles_available:
            self._get_power_profiles_data(power_data)
        
        # Get AC adapter information
        self._get_ac_adapter_data(power_data)
        
        # Get power consumption estimates
        self._get_power_consumption_data(power_data)
        
        # Get thermal state
        self._get_thermal_state_data(power_data)
        
        # Get system power information
        self._get_system_power_data(power_data)
        
        return power_data
    
    def _get_battery_data(self, power_data: Dict[str, Any]) -> None:
        """Get battery information.
        
        Args:
            power_data: Dictionary to store power data
        """
        try:
            battery = psutil.sensors_battery()
            
            if battery:
                # Calculate time remaining in human readable format
                time_left_str = "Unknown"
                if battery.secsleft != psutil.POWER_TIME_UNLIMITED and battery.secsleft > 0:
                    hours = battery.secsleft // 3600
                    minutes = (battery.secsleft % 3600) // 60
                    time_left_str = f"{hours}h {minutes}m"
                elif battery.power_plugged:
                    time_left_str = "Charging" if battery.percent < 100 else "Fully Charged"
                
                power_data['battery'] = {
                    'present': True,
                    'percent': battery.percent,
                    'power_plugged': battery.power_plugged,
                    'time_left_seconds': battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None,
                    'time_left_formatted': time_left_str,
                    'status': self._get_battery_status(battery.percent, battery.power_plugged),
                    'health': self._estimate_battery_health(battery.percent, battery.power_plugged)
                }
                
                # Try to get additional battery information from /sys/class/power_supply/
                self._get_extended_battery_info(power_data['battery'])
            else:
                power_data['battery'] = {
                    'present': False,
                    'percent': None,
                    'power_plugged': None,
                    'time_left_seconds': None,
                    'time_left_formatted': "No battery",
                    'status': 'No battery detected',
                    'health': 'N/A'
                }
                
        except Exception as e:
            self.logger.error(f"Error getting battery data: {e}")
            power_data['battery'] = {
                'present': False,
                'error': str(e)
            }
    
    def _get_extended_battery_info(self, battery_data: Dict[str, Any]) -> None:
        """Get extended battery information from sysfs.
        
        Args:
            battery_data: Battery data dictionary to update
        """
        try:
            battery_path = "/sys/class/power_supply/BAT0"  # Most common path
            if not os.path.exists(battery_path):
                # Try alternative paths
                for i in range(5):
                    alt_path = f"/sys/class/power_supply/BAT{i}"
                    if os.path.exists(alt_path):
                        battery_path = alt_path
                        break
                else:
                    return  # No battery found
            
            # Read various battery properties
            properties = {
                'technology': 'technology',
                'manufacturer': 'manufacturer',
                'model_name': 'model_name',
                'serial_number': 'serial_number',
                'cycle_count': 'cycle_count',
                'energy_full': 'energy_full',
                'energy_full_design': 'energy_full_design',
                'energy_now': 'energy_now',
                'power_now': 'power_now',
                'voltage_now': 'voltage_now',
                'current_now': 'current_now'
            }
            
            for key, filename in properties.items():
                try:
                    file_path = os.path.join(battery_path, filename)
                    if os.path.exists(file_path):
                        with open(file_path, 'r') as f:
                            value = f.read().strip()
                            
                            # Convert numeric values
                            if key in ['cycle_count', 'energy_full', 'energy_full_design', 
                                     'energy_now', 'power_now', 'voltage_now', 'current_now']:
                                try:
                                    battery_data[key] = int(value)
                                except ValueError:
                                    battery_data[key] = value
                            else:
                                battery_data[key] = value
                except Exception:
                    continue  # Skip if can't read this property
            
            # Calculate battery wear if we have the data
            if 'energy_full' in battery_data and 'energy_full_design' in battery_data:
                if battery_data['energy_full_design'] > 0:
                    wear_percent = (1 - battery_data['energy_full'] / battery_data['energy_full_design']) * 100
                    battery_data['wear_percent'] = max(0, min(100, wear_percent))
                    
        except Exception as e:
            self.logger.debug(f"Could not get extended battery info: {e}")
    
    def _get_power_profiles_data(self, power_data: Dict[str, Any]) -> None:
        """Get power profiles information.
        
        Args:
            power_data: Dictionary to store power data
        """
        try:
            # Get current profile
            result = subprocess.run(['powerprofilesctl', 'get'], 
                                  capture_output=True, text=True, timeout=5)
            current_profile = result.stdout.strip() if result.returncode == 0 else "unknown"
            
            # Get available profiles
            result = subprocess.run(['powerprofilesctl', 'list'], 
                                  capture_output=True, text=True, timeout=5)
            
            profiles = []
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    line = line.strip()
                    if line and ':' in line:
                        profile_name = line.split(':')[0].strip()
                        if profile_name:
                            profiles.append(profile_name)
            
            power_data['power_profiles'] = {
                'available': True,
                'current': current_profile,
                'profiles': profiles,
                'supported_profiles': ['power-saver', 'balanced', 'performance']
            }
            
        except Exception as e:
            self.logger.error(f"Error getting power profiles: {e}")
            power_data['power_profiles'] = {
                'available': False,
                'error': str(e)
            }
    
    def _get_ac_adapter_data(self, power_data: Dict[str, Any]) -> None:
        """Get AC adapter information.
        
        Args:
            power_data: Dictionary to store power data
        """
        try:
            # Check for AC adapter in /sys/class/power_supply/
            ac_adapters = []
            power_supply_path = "/sys/class/power_supply"
            
            if os.path.exists(power_supply_path):
                for item in os.listdir(power_supply_path):
                    item_path = os.path.join(power_supply_path, item)
                    type_file = os.path.join(item_path, "type")
                    
                    if os.path.exists(type_file):
                        with open(type_file, 'r') as f:
                            if f.read().strip() == "Mains":
                                # This is an AC adapter
                                online_file = os.path.join(item_path, "online")
                                if os.path.exists(online_file):
                                    with open(online_file, 'r') as f:
                                        online = f.read().strip() == "1"
                                        ac_adapters.append({
                                            'name': item,
                                            'online': online
                                        })
            
            power_data['ac_adapter'] = {
                'adapters': ac_adapters,
                'any_connected': any(adapter['online'] for adapter in ac_adapters)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting AC adapter data: {e}")
            power_data['ac_adapter'] = {'error': str(e)}
    
    def _get_power_consumption_data(self, power_data: Dict[str, Any]) -> None:
        """Get power consumption estimates.
        
        Args:
            power_data: Dictionary to store power data
        """
        try:
            consumption_data = {
                'cpu_usage': psutil.cpu_percent(),
                'memory_usage': psutil.virtual_memory().percent,
                'estimated_consumption': 'Unknown'
            }
            
            # Simple power consumption estimate based on CPU usage
            cpu_usage = consumption_data['cpu_usage']
            if cpu_usage < 20:
                consumption_data['estimated_consumption'] = 'Low'
            elif cpu_usage < 60:
                consumption_data['estimated_consumption'] = 'Medium'
            else:
                consumption_data['estimated_consumption'] = 'High'
            
            power_data['power_consumption'] = consumption_data
            
        except Exception as e:
            self.logger.error(f"Error getting power consumption data: {e}")
            power_data['power_consumption'] = {'error': str(e)}
    
    def _get_thermal_state_data(self, power_data: Dict[str, Any]) -> None:
        """Get thermal state information.
        
        Args:
            power_data: Dictionary to store power data
        """
        try:
            # Get temperature information
            temps = psutil.sensors_temperatures()
            
            thermal_data = {
                'max_temp': 0,
                'avg_temp': 0,
                'thermal_state': 'Normal'
            }
            
            all_temps = []
            for sensor_temps in temps.values():
                for temp in sensor_temps:
                    all_temps.append(temp.current)
            
            if all_temps:
                thermal_data['max_temp'] = max(all_temps)
                thermal_data['avg_temp'] = sum(all_temps) / len(all_temps)
                
                # Determine thermal state
                max_temp = thermal_data['max_temp']
                if max_temp >= 85:
                    thermal_data['thermal_state'] = 'Critical'
                elif max_temp >= 75:
                    thermal_data['thermal_state'] = 'Hot'
                elif max_temp >= 65:
                    thermal_data['thermal_state'] = 'Warm'
                else:
                    thermal_data['thermal_state'] = 'Normal'
            
            power_data['thermal_state'] = thermal_data
            
        except Exception as e:
            self.logger.error(f"Error getting thermal state: {e}")
            power_data['thermal_state'] = {'error': str(e)}
    
    def _get_system_power_data(self, power_data: Dict[str, Any]) -> None:
        """Get system power information.
        
        Args:
            power_data: Dictionary to store power data
        """
        try:
            # Get boot time and uptime
            boot_time = psutil.boot_time()
            uptime_seconds = psutil.time.time() - boot_time
            
            # Format uptime
            days = int(uptime_seconds // 86400)
            hours = int((uptime_seconds % 86400) // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            
            uptime_str = f"{days}d {hours}h {minutes}m"
            
            power_data['system_power'] = {
                'uptime_seconds': uptime_seconds,
                'uptime_formatted': uptime_str,
                'boot_time': boot_time
            }
            
        except Exception as e:
            self.logger.error(f"Error getting system power data: {e}")
            power_data['system_power'] = {'error': str(e)}
    
    def _get_battery_status(self, percent: float, plugged: bool) -> str:
        """Get battery status string.
        
        Args:
            percent: Battery percentage
            plugged: Whether power is plugged in
            
        Returns:
            Status string
        """
        if plugged:
            if percent >= 99:
                return 'Fully Charged'
            else:
                return 'Charging'
        else:
            if percent <= 5:
                return 'Critical'
            elif percent <= 15:
                return 'Low'
            elif percent <= 30:
                return 'Medium'
            else:
                return 'Good'
    
    def _estimate_battery_health(self, percent: float, plugged: bool) -> str:
        """Estimate battery health.
        
        Args:
            percent: Battery percentage
            plugged: Whether power is plugged in
            
        Returns:
            Health estimate string
        """
        # This is a simple estimation - real health would require more data
        if plugged and percent < 80:
            return 'Good'
        elif not plugged and percent > 90:
            return 'Excellent'
        else:
            return 'Good'
    
    def set_power_profile(self, profile: str) -> bool:
        """Set power profile.
        
        Args:
            profile: Profile name to set
            
        Returns:
            True if successful, False otherwise
        """
        if not self._power_profiles_available:
            self.logger.error("Power profiles not available")
            return False
        
        try:
            result = subprocess.run(['powerprofilesctl', 'set', profile], 
                                  capture_output=True, timeout=10)
            
            if result.returncode == 0:
                self.logger.info(f"Power profile set to: {profile}")
                return True
            else:
                self.logger.error(f"Failed to set power profile: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error setting power profile: {e}")
            return False
    
    def get_available_profiles(self) -> List[str]:
        """Get list of available power profiles.
        
        Returns:
            List of available profile names
        """
        data = self.get_data()
        profiles_data = data.get('power_profiles', {})
        return profiles_data.get('profiles', [])
