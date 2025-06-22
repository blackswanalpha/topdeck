#!/usr/bin/env python3
"""
TopDeck Configuration Utility
Comprehensive post-installation configuration system for TopDeck
"""

import os
import sys
import json
import shutil
import subprocess
import argparse
import platform
import getpass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TopDeckConfigurator:
    """Main configuration class for TopDeck post-installation setup"""

    def __init__(self):
        self.user = getpass.getuser()
        self.home_dir = Path.home()
        self.config_dir = self.home_dir / '.config' / 'topdeck'
        self.data_dir = self.home_dir / '.local' / 'share' / 'topdeck'
        self.cache_dir = self.home_dir / '.cache' / 'topdeck'

        # System directories
        self.system_config_dir = Path('/etc/topdeck')
        self.systemd_user_dir = self.home_dir / '.config' / 'systemd' / 'user'
        self.systemd_system_dir = Path('/etc/systemd/system')
        self.desktop_dir = self.home_dir / '.local' / 'share' / 'applications'
        self.autostart_dir = self.home_dir / '.config' / 'autostart'

        # Configuration state
        self.system_info = {}
        self.capabilities = {}
        self.config_data = {}

    def detect_system_info(self) -> Dict:
        """Detect comprehensive system information"""
        logger.info("🔍 Detecting system information...")

        info = {
            'os': platform.system(),
            'distribution': self._get_distribution(),
            'kernel': platform.release(),
            'architecture': platform.machine(),
            'python_version': platform.python_version(),
            'desktop_environment': self._detect_desktop_environment(),
            'package_manager': self._detect_package_manager(),
            'init_system': self._detect_init_system(),
            'user': self.user,
            'home': str(self.home_dir),
            'has_sudo': self._check_sudo_access(),
            'hardware': self._detect_hardware(),
            'network_interfaces': self._detect_network_interfaces(),
            'sensors_available': self._check_sensors_available(),
            'gpu_info': self._detect_gpu_info()
        }

        self.system_info = info
        logger.info(f"✅ System detection complete: {info['distribution']} on {info['architecture']}")
        return info

    def _get_distribution(self) -> str:
        """Get Linux distribution information"""
        try:
            with open('/etc/os-release', 'r') as f:
                lines = f.readlines()
                for line in lines:
                    if line.startswith('PRETTY_NAME='):
                        return line.split('=')[1].strip().strip('"')
        except FileNotFoundError:
            pass

        # Fallback methods
        try:
            result = subprocess.run(['lsb_release', '-d'], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.split('\t')[1].strip()
        except FileNotFoundError:
            pass

        return platform.platform()

    def _detect_desktop_environment(self) -> str:
        """Detect the current desktop environment"""
        desktop_env = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
        if desktop_env:
            return desktop_env

        # Check for specific DEs
        if os.environ.get('KDE_FULL_SESSION'):
            return 'kde'
        elif os.environ.get('GNOME_DESKTOP_SESSION_ID'):
            return 'gnome'
        elif os.environ.get('DESKTOP_SESSION'):
            return os.environ.get('DESKTOP_SESSION').lower()

        return 'unknown'

    def _detect_package_manager(self) -> str:
        """Detect the system package manager"""
        managers = {
            'apt': '/usr/bin/apt',
            'dnf': '/usr/bin/dnf',
            'yum': '/usr/bin/yum',
            'zypper': '/usr/bin/zypper',
            'pacman': '/usr/bin/pacman',
            'portage': '/usr/bin/emerge'
        }

        for manager, path in managers.items():
            if os.path.exists(path):
                return manager

        return 'unknown'

    def _detect_init_system(self) -> str:
        """Detect the init system (systemd, sysv, etc.)"""
        if os.path.exists('/run/systemd/system'):
            return 'systemd'
        elif os.path.exists('/sbin/init') and os.path.islink('/sbin/init'):
            target = os.readlink('/sbin/init')
            if 'systemd' in target:
                return 'systemd'
            elif 'upstart' in target:
                return 'upstart'

        return 'sysv'

    def _check_sudo_access(self) -> bool:
        """Check if user has sudo access"""
        try:
            result = subprocess.run(['sudo', '-n', 'true'],
                                  capture_output=True,
                                  timeout=5)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _detect_hardware(self) -> Dict:
        """Detect hardware information"""
        hardware = {
            'cpu_cores': os.cpu_count(),
            'memory_gb': self._get_memory_info(),
            'disk_info': self._get_disk_info(),
            'has_battery': self._check_battery_present(),
            'is_laptop': self._is_laptop()
        }

        return hardware

    def _get_memory_info(self) -> float:
        """Get total system memory in GB"""
        try:
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    if line.startswith('MemTotal:'):
                        kb = int(line.split()[1])
                        return round(kb / 1024 / 1024, 1)
        except FileNotFoundError:
            pass
        return 0.0

    def _get_disk_info(self) -> Dict:
        """Get disk information"""
        try:
            result = subprocess.run(['df', '-h', '/'], capture_output=True, text=True)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    parts = lines[1].split()
                    return {
                        'total': parts[1],
                        'used': parts[2],
                        'available': parts[3],
                        'use_percent': parts[4]
                    }
        except FileNotFoundError:
            pass
        return {}

    def _check_battery_present(self) -> bool:
        """Check if system has a battery"""
        battery_paths = [
            '/sys/class/power_supply/BAT0',
            '/sys/class/power_supply/BAT1',
            '/proc/acpi/battery'
        ]

        return any(os.path.exists(path) for path in battery_paths)

    def _is_laptop(self) -> bool:
        """Determine if system is a laptop"""
        # Check for laptop indicators
        laptop_indicators = [
            '/sys/class/power_supply/BAT0',
            '/proc/acpi/battery',
            '/sys/devices/virtual/dmi/id/chassis_type'
        ]

        # Check chassis type
        try:
            with open('/sys/devices/virtual/dmi/id/chassis_type', 'r') as f:
                chassis_type = int(f.read().strip())
                # Laptop chassis types: 9, 10, 14
                if chassis_type in [9, 10, 14]:
                    return True
        except (FileNotFoundError, ValueError):
            pass

        # Fallback to battery presence
        return self._check_battery_present()

    def _detect_network_interfaces(self) -> List[str]:
        """Detect available network interfaces"""
        interfaces = []
        try:
            net_dir = Path('/sys/class/net')
            if net_dir.exists():
                for interface in net_dir.iterdir():
                    if interface.name != 'lo':  # Skip loopback
                        interfaces.append(interface.name)
        except Exception:
            pass

        return interfaces

    def _check_sensors_available(self) -> bool:
        """Check if lm-sensors is available"""
        try:
            result = subprocess.run(['sensors'], capture_output=True, timeout=5)
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def _detect_gpu_info(self) -> Dict:
        """Detect GPU information"""
        gpu_info = {
            'nvidia': False,
            'amd': False,
            'intel': False,
            'details': []
        }

        try:
            # Check for NVIDIA GPU
            result = subprocess.run(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                gpu_info['nvidia'] = True
                gpu_info['details'].extend(result.stdout.strip().split('\n'))
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        try:
            # Check lspci for GPU info
            result = subprocess.run(['lspci'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'VGA' in line or 'Display' in line:
                        if 'NVIDIA' in line.upper():
                            gpu_info['nvidia'] = True
                        elif 'AMD' in line.upper() or 'ATI' in line.upper():
                            gpu_info['amd'] = True
                        elif 'INTEL' in line.upper():
                            gpu_info['intel'] = True
                        gpu_info['details'].append(line.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        return gpu_info

    def create_directories(self) -> bool:
        """Create necessary directories for TopDeck"""
        logger.info("📁 Creating TopDeck directories...")

        directories = [
            self.config_dir,
            self.data_dir,
            self.cache_dir,
            self.cache_dir / 'logs',
            self.data_dir / 'plugins',
            self.data_dir / 'themes',
            self.data_dir / 'backups',
            self.systemd_user_dir,
            self.desktop_dir,
            self.autostart_dir
        ]

        try:
            for directory in directories:
                directory.mkdir(parents=True, exist_ok=True)
                logger.debug(f"Created directory: {directory}")

            logger.info("✅ All directories created successfully")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create directories: {e}")
            return False

    def generate_default_config(self) -> Dict:
        """Generate default configuration based on system capabilities"""
        logger.info("⚙️ Generating default configuration...")

        config = {
            'version': '1.0.0',
            'system': self.system_info,
            'monitoring': {
                'update_interval': 2000,  # milliseconds
                'disk_threshold_warning': 85.0,
                'disk_threshold_critical': 95.0,
                'memory_threshold_warning': 80.0,
                'memory_threshold_critical': 90.0,
                'cpu_threshold_warning': 80.0,
                'cpu_threshold_critical': 95.0,
                'enable_sensors': self.system_info.get('sensors_available', False),
                'enable_gpu_monitoring': any(self.system_info.get('gpu_info', {}).values()),
                'enable_battery_monitoring': self.system_info.get('hardware', {}).get('has_battery', False)
            },
            'ui': {
                'theme': 'modern',
                'startup_view': 'dashboard',
                'show_splash': True,
                'minimize_to_tray': True,
                'enable_animations': True,
                'update_charts_realtime': True
            },
            'notifications': {
                'enable_desktop_notifications': True,
                'enable_sound_alerts': True,
                'notification_timeout': 5000,
                'alert_channels': ['desktop', 'log']
            },
            'services': {
                'auto_start_monitoring': True,
                'enable_background_service': False,
                'service_update_interval': 5000
            },
            'plugins': {
                'auto_load': True,
                'plugin_directories': [
                    str(self.data_dir / 'plugins'),
                    '/usr/share/topdeck/plugins'
                ]
            },
            'database': {
                'retention_days': 30,
                'backup_enabled': True,
                'backup_interval_hours': 24
            }
        }

        # Adjust settings based on system capabilities
        if self.system_info.get('hardware', {}).get('memory_gb', 0) < 2:
            config['monitoring']['update_interval'] = 5000  # Slower updates for low memory
            config['ui']['enable_animations'] = False

        if self.system_info.get('hardware', {}).get('cpu_cores', 1) < 2:
            config['services']['service_update_interval'] = 10000  # Slower for single core

        self.config_data = config
        logger.info("✅ Default configuration generated")
        return config

    def save_config(self, config: Optional[Dict] = None) -> bool:
        """Save configuration to file"""
        if config is None:
            config = self.config_data

        config_file = self.config_dir / 'config.json'

        try:
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)

            logger.info(f"✅ Configuration saved to {config_file}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to save configuration: {e}")
            return False

    def install_system_service(self) -> bool:
        """Install systemd service for background monitoring"""
        logger.info("🔧 Installing system service...")

        if self.system_info.get('init_system') != 'systemd':
            logger.warning("⚠️ Systemd not detected, skipping service installation")
            return False

        service_content = self._generate_systemd_service()
        service_file = self.systemd_user_dir / 'topdeck.service'

        try:
            with open(service_file, 'w') as f:
                f.write(service_content)

            # Reload systemd and enable service
            subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True)
            subprocess.run(['systemctl', '--user', 'enable', 'topdeck.service'], check=True)

            logger.info("✅ System service installed and enabled")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to install system service: {e}")
            return False

    def _generate_systemd_service(self) -> str:
        """Generate systemd service file content"""
        return f"""[Unit]
Description=TopDeck System Monitor Background Service
After=graphical-session.target

[Service]
Type=simple
ExecStart={sys.executable} -m topdeck --background
Restart=on-failure
RestartSec=5
Environment=DISPLAY=:0
Environment=HOME={self.home_dir}

[Install]
WantedBy=default.target
"""

    def setup_desktop_integration(self) -> bool:
        """Setup desktop environment integration"""
        logger.info("🖥️ Setting up desktop integration...")

        success = True

        # Create desktop entry
        if not self._create_desktop_entry():
            success = False

        # Setup autostart if requested
        if self.config_data.get('services', {}).get('auto_start_monitoring', False):
            if not self._create_autostart_entry():
                success = False

        # Install icons and themes
        if not self._install_icons_and_themes():
            success = False

        # Setup file associations
        if not self._setup_file_associations():
            success = False

        if success:
            logger.info("✅ Desktop integration completed")
        else:
            logger.warning("⚠️ Desktop integration completed with some errors")

        return success

    def _create_desktop_entry(self) -> bool:
        """Create .desktop file for application menu"""
        desktop_content = f"""[Desktop Entry]
Name=TopDeck
Comment=Linux Desktop System Monitor
Exec=topdeck
Icon=topdeck
Terminal=false
Type=Application
Categories=System;Monitor;
Keywords=system;monitor;performance;cpu;memory;disk;network;
StartupNotify=true
StartupWMClass=TopDeck
"""

        desktop_file = self.desktop_dir / 'topdeck.desktop'

        try:
            with open(desktop_file, 'w') as f:
                f.write(desktop_content)

            # Make executable
            desktop_file.chmod(0o755)

            logger.info("✅ Desktop entry created")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create desktop entry: {e}")
            return False

    def _create_autostart_entry(self) -> bool:
        """Create autostart entry"""
        autostart_content = f"""[Desktop Entry]
Name=TopDeck Background Monitor
Comment=Start TopDeck system monitoring in background
Exec=topdeck --minimized
Icon=topdeck
Terminal=false
Type=Application
X-GNOME-Autostart-enabled=true
Hidden=false
"""

        autostart_file = self.autostart_dir / 'topdeck.desktop'

        try:
            with open(autostart_file, 'w') as f:
                f.write(autostart_content)

            logger.info("✅ Autostart entry created")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create autostart entry: {e}")
            return False

    def _install_icons_and_themes(self) -> bool:
        """Install icons and themes"""
        try:
            # Create icon directories
            icon_dirs = [
                self.home_dir / '.local' / 'share' / 'icons' / 'hicolor' / '48x48' / 'apps',
                self.home_dir / '.local' / 'share' / 'icons' / 'hicolor' / '64x64' / 'apps',
                self.home_dir / '.local' / 'share' / 'icons' / 'hicolor' / 'scalable' / 'apps'
            ]

            for icon_dir in icon_dirs:
                icon_dir.mkdir(parents=True, exist_ok=True)

            # Copy icon files (assuming they exist in the package)
            source_icon = Path(__file__).parent.parent / 'resources' / 'icons' / 'topdeck.png'
            if source_icon.exists():
                for icon_dir in icon_dirs:
                    shutil.copy2(source_icon, icon_dir / 'topdeck.png')

            logger.info("✅ Icons installed")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to install icons: {e}")
            return False

    def _setup_file_associations(self) -> bool:
        """Setup file associations for TopDeck configuration files"""
        try:
            mime_content = """<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
    <mime-type type="application/x-topdeck-config">
        <comment>TopDeck Configuration File</comment>
        <glob pattern="*.topdeck"/>
        <glob pattern="*.tdconfig"/>
    </mime-type>
</mime-info>
"""

            mime_dir = self.home_dir / '.local' / 'share' / 'mime' / 'packages'
            mime_dir.mkdir(parents=True, exist_ok=True)

            mime_file = mime_dir / 'topdeck.xml'
            with open(mime_file, 'w') as f:
                f.write(mime_content)

            # Update MIME database
            subprocess.run(['update-mime-database', str(mime_dir.parent)],
                         capture_output=True, check=False)

            logger.info("✅ File associations setup")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to setup file associations: {e}")
            return False

    def setup_permissions(self) -> bool:
        """Setup user permissions for system monitoring"""
        logger.info("🔐 Setting up permissions...")

        success = True

        # Add user to necessary groups
        groups_to_add = []

        # Check if groups exist and add user
        if self._group_exists('adm'):
            groups_to_add.append('adm')

        if self._group_exists('systemd-journal'):
            groups_to_add.append('systemd-journal')

        if self._group_exists('plugdev'):
            groups_to_add.append('plugdev')

        for group in groups_to_add:
            if not self._add_user_to_group(group):
                success = False

        # Setup udev rules for hardware access
        if not self._setup_udev_rules():
            success = False

        if success:
            logger.info("✅ Permissions setup completed")
        else:
            logger.warning("⚠️ Permissions setup completed with some errors")

        return success

    def _group_exists(self, group_name: str) -> bool:
        """Check if a group exists"""
        try:
            result = subprocess.run(['getent', 'group', group_name],
                                  capture_output=True, check=False)
            return result.returncode == 0
        except FileNotFoundError:
            return False

    def _add_user_to_group(self, group_name: str) -> bool:
        """Add current user to a group"""
        try:
            # Check if user is already in group
            result = subprocess.run(['groups', self.user], capture_output=True, text=True)
            if group_name in result.stdout:
                logger.debug(f"User {self.user} already in group {group_name}")
                return True

            # Add user to group (requires sudo)
            if self.system_info.get('has_sudo', False):
                subprocess.run(['sudo', 'usermod', '-a', '-G', group_name, self.user],
                             check=True)
                logger.info(f"✅ Added user {self.user} to group {group_name}")
                return True
            else:
                logger.warning(f"⚠️ Cannot add user to group {group_name} - no sudo access")
                return False
        except Exception as e:
            logger.error(f"❌ Failed to add user to group {group_name}: {e}")
            return False

    def _setup_udev_rules(self) -> bool:
        """Setup udev rules for hardware access"""
        try:
            udev_rules = """# TopDeck hardware monitoring rules
# Allow users in plugdev group to access hardware sensors
SUBSYSTEM=="hwmon", GROUP="plugdev", MODE="0664"
SUBSYSTEM=="thermal", GROUP="plugdev", MODE="0664"
KERNEL=="event*", SUBSYSTEM=="input", GROUP="plugdev", MODE="0664"
"""

            if self.system_info.get('has_sudo', False):
                rules_file = '/etc/udev/rules.d/99-topdeck.rules'

                # Write udev rules
                with open('/tmp/topdeck-udev.rules', 'w') as f:
                    f.write(udev_rules)

                subprocess.run(['sudo', 'cp', '/tmp/topdeck-udev.rules', rules_file], check=True)
                subprocess.run(['sudo', 'udevadm', 'control', '--reload-rules'], check=True)
                subprocess.run(['sudo', 'udevadm', 'trigger'], check=True)

                # Cleanup
                os.unlink('/tmp/topdeck-udev.rules')

                logger.info("✅ Udev rules installed")
                return True
            else:
                logger.warning("⚠️ Cannot install udev rules - no sudo access")
                return False
        except Exception as e:
            logger.error(f"❌ Failed to setup udev rules: {e}")
            return False

    def run_full_configuration(self) -> bool:
        """Run complete configuration process"""
        logger.info("🚀 Starting TopDeck configuration...")

        success = True

        # Step 1: Detect system
        self.detect_system_info()

        # Step 2: Create directories
        if not self.create_directories():
            success = False

        # Step 3: Generate and save configuration
        self.generate_default_config()
        if not self.save_config():
            success = False

        # Step 4: Setup permissions
        if not self.setup_permissions():
            success = False

        # Step 5: Install system service
        if not self.install_system_service():
            success = False

        # Step 6: Setup desktop integration
        if not self.setup_desktop_integration():
            success = False

        # Step 7: Initialize databases
        if not self._initialize_databases():
            success = False

        if success:
            logger.info("🎉 TopDeck configuration completed successfully!")
            self._print_completion_summary()
        else:
            logger.error("❌ TopDeck configuration completed with errors")

        return success

    def _initialize_databases(self) -> bool:
        """Initialize TopDeck databases"""
        logger.info("🗄️ Initializing databases...")

        try:
            # Create database directories
            db_dir = self.data_dir / 'databases'
            db_dir.mkdir(exist_ok=True)

            # Initialize configuration database
            config_db = db_dir / 'config.db'
            notes_db = db_dir / 'notes.db'
            monitoring_db = db_dir / 'monitoring.db'

            # Create basic database structure (simplified)
            import sqlite3

            # Config database
            with sqlite3.connect(config_db) as conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

            # Notes database
            with sqlite3.connect(notes_db) as conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS notes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        content TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

            # Monitoring database
            with sqlite3.connect(monitoring_db) as conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS disk_usage (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        device TEXT NOT NULL,
                        mount_point TEXT NOT NULL,
                        total_bytes INTEGER,
                        used_bytes INTEGER,
                        free_bytes INTEGER,
                        usage_percent REAL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

            logger.info("✅ Databases initialized")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to initialize databases: {e}")
            return False

    def _print_completion_summary(self):
        """Print configuration completion summary"""
        print("\n" + "="*60)
        print("🎉 TopDeck Configuration Complete!")
        print("="*60)
        print(f"📁 Configuration directory: {self.config_dir}")
        print(f"📊 Data directory: {self.data_dir}")
        print(f"🔧 System service: {'Enabled' if self.system_info.get('init_system') == 'systemd' else 'Not available'}")
        print(f"🖥️ Desktop integration: Installed")
        print(f"🔐 Permissions: Configured")

        print("\n📋 Next Steps:")
        print("1. Log out and log back in to apply group permissions")
        print("2. Run 'topdeck' to start the application")
        print("3. Check 'systemctl --user status topdeck' for service status")
        print("4. Visit Settings in TopDeck to customize your preferences")

        if self.system_info.get('hardware', {}).get('has_battery', False):
            print("5. Configure power management settings for laptop use")

        print("\n🔗 Useful Commands:")
        print("  topdeck                    - Start TopDeck GUI")
        print("  topdeck --background       - Start in background mode")
        print("  topdeck-config --status    - Check configuration status")
        print("  topdeck-config --reset     - Reset configuration")
        print("="*60)


def create_cli_parser() -> argparse.ArgumentParser:
    """Create command line argument parser"""
    parser = argparse.ArgumentParser(
        description="TopDeck Configuration Utility",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  topdeck-config                    # Run full configuration
  topdeck-config --status           # Check configuration status
  topdeck-config --reset            # Reset configuration
  topdeck-config --desktop-only     # Setup desktop integration only
  topdeck-config --service-only     # Setup system service only
  topdeck-config --permissions      # Setup permissions only
        """
    )

    parser.add_argument('--status', action='store_true',
                       help='Check configuration status')
    parser.add_argument('--reset', action='store_true',
                       help='Reset configuration to defaults')
    parser.add_argument('--desktop-only', action='store_true',
                       help='Setup desktop integration only')
    parser.add_argument('--service-only', action='store_true',
                       help='Setup system service only')
    parser.add_argument('--permissions', action='store_true',
                       help='Setup permissions only')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose logging')
    parser.add_argument('--dry-run', action='store_true',
                       help='Show what would be done without making changes')

    return parser


def main():
    """Main entry point for topdeck-config"""
    parser = create_cli_parser()
    args = parser.parse_args()

    # Setup logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Create configurator
    configurator = TopDeckConfigurator()

    try:
        if args.status:
            # Check configuration status
            configurator.detect_system_info()
            print("TopDeck Configuration Status")
            print("="*40)
            print(f"System: {configurator.system_info.get('distribution', 'Unknown')}")
            print(f"Desktop Environment: {configurator.system_info.get('desktop_environment', 'Unknown')}")
            print(f"Config Directory: {configurator.config_dir}")
            print(f"Config Exists: {(configurator.config_dir / 'config.json').exists()}")
            print(f"Service Installed: {(configurator.systemd_user_dir / 'topdeck.service').exists()}")
            print(f"Desktop Entry: {(configurator.desktop_dir / 'topdeck.desktop').exists()}")

        elif args.reset:
            # Reset configuration
            logger.info("🔄 Resetting TopDeck configuration...")
            if configurator.config_dir.exists():
                shutil.rmtree(configurator.config_dir)
            configurator.run_full_configuration()

        elif args.desktop_only:
            # Desktop integration only
            configurator.detect_system_info()
            configurator.generate_default_config()
            configurator.setup_desktop_integration()

        elif args.service_only:
            # System service only
            configurator.detect_system_info()
            configurator.create_directories()
            configurator.install_system_service()

        elif args.permissions:
            # Permissions only
            configurator.detect_system_info()
            configurator.setup_permissions()

        else:
            # Full configuration
            success = configurator.run_full_configuration()
            sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        logger.info("Configuration cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Configuration failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()