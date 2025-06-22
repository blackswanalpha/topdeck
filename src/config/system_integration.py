#!/usr/bin/env python3
"""
TopDeck System Integration Module
Handles system-level integration including services, autostart, and desktop environment setup
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class SystemIntegrator:
    """Handles system-level integration for TopDeck"""
    
    def __init__(self, user: str, home_dir: Path):
        self.user = user
        self.home_dir = home_dir
        self.desktop_env = self._detect_desktop_environment()
        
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
    
    def create_systemd_services(self) -> bool:
        """Create systemd service files for TopDeck"""
        logger.info("🔧 Creating systemd services...")
        
        success = True
        
        # User service for GUI mode
        if not self._create_user_service():
            success = False
        
        # System service for background monitoring (optional)
        if not self._create_system_service():
            success = False
        
        # Timer service for periodic tasks
        if not self._create_timer_service():
            success = False
        
        return success
    
    def _create_user_service(self) -> bool:
        """Create user systemd service"""
        service_content = f"""[Unit]
Description=TopDeck System Monitor (User Session)
After=graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
ExecStart={sys.executable} -c "import sys; sys.path.insert(0, '{Path(__file__).parent.parent}'); from main import main; main()" --background
ExecReload=/bin/kill -HUP $MAINPID
Restart=on-failure
RestartSec=5
Environment=DISPLAY=:0
Environment=HOME={self.home_dir}
Environment=XDG_RUNTIME_DIR=/run/user/%i

# Resource limits
MemoryMax=512M
CPUQuota=50%

[Install]
WantedBy=default.target
"""
        
        service_dir = self.home_dir / '.config' / 'systemd' / 'user'
        service_dir.mkdir(parents=True, exist_ok=True)
        service_file = service_dir / 'topdeck.service'
        
        try:
            with open(service_file, 'w') as f:
                f.write(service_content)
            
            logger.info("✅ User service created")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create user service: {e}")
            return False
    
    def _create_system_service(self) -> bool:
        """Create system-wide systemd service (requires sudo)"""
        service_content = f"""[Unit]
Description=TopDeck System Monitor (System-wide)
After=multi-user.target
Wants=multi-user.target

[Service]
Type=simple
User={self.user}
Group={self.user}
ExecStart={sys.executable} -c "import sys; sys.path.insert(0, '{Path(__file__).parent.parent}'); from main import main; main()" --daemon
ExecReload=/bin/kill -HUP $MAINPID
Restart=on-failure
RestartSec=10
WorkingDirectory={self.home_dir}
Environment=HOME={self.home_dir}

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths={self.home_dir}/.local/share/topdeck {self.home_dir}/.cache/topdeck

# Resource limits
MemoryMax=256M
CPUQuota=25%

[Install]
WantedBy=multi-user.target
"""
        
        try:
            # Write to temporary file first
            temp_file = '/tmp/topdeck-system.service'
            with open(temp_file, 'w') as f:
                f.write(service_content)
            
            # Try to install system service (requires sudo)
            result = subprocess.run(['sudo', '-n', 'true'], capture_output=True)
            if result.returncode == 0:
                subprocess.run(['sudo', 'cp', temp_file, '/etc/systemd/system/topdeck.service'], check=True)
                subprocess.run(['sudo', 'systemctl', 'daemon-reload'], check=True)
                logger.info("✅ System service created")
                return True
            else:
                logger.warning("⚠️ Cannot create system service - no sudo access")
                return False
        except Exception as e:
            logger.error(f"❌ Failed to create system service: {e}")
            return False
        finally:
            # Cleanup temp file
            if os.path.exists('/tmp/topdeck-system.service'):
                os.unlink('/tmp/topdeck-system.service')
    
    def _create_timer_service(self) -> bool:
        """Create systemd timer for periodic tasks"""
        timer_content = """[Unit]
Description=TopDeck Maintenance Timer
Requires=topdeck-maintenance.service

[Timer]
OnCalendar=daily
Persistent=true

[Install]
WantedBy=timers.target
"""
        
        maintenance_service_content = f"""[Unit]
Description=TopDeck Maintenance Tasks
After=topdeck.service

[Service]
Type=oneshot
ExecStart={sys.executable} -c "import sys; sys.path.insert(0, '{Path(__file__).parent.parent}'); from config.maintenance import run_maintenance; run_maintenance()"
User={self.user}
Environment=HOME={self.home_dir}
"""
        
        service_dir = self.home_dir / '.config' / 'systemd' / 'user'
        
        try:
            # Create timer file
            timer_file = service_dir / 'topdeck-maintenance.timer'
            with open(timer_file, 'w') as f:
                f.write(timer_content)
            
            # Create maintenance service file
            maintenance_file = service_dir / 'topdeck-maintenance.service'
            with open(maintenance_file, 'w') as f:
                f.write(maintenance_service_content)
            
            logger.info("✅ Timer service created")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create timer service: {e}")
            return False
    
    def setup_desktop_environment_integration(self) -> bool:
        """Setup desktop environment specific integration"""
        logger.info(f"🖥️ Setting up {self.desktop_env} integration...")
        
        success = True
        
        if self.desktop_env in ['gnome', 'ubuntu']:
            success &= self._setup_gnome_integration()
        elif self.desktop_env == 'kde':
            success &= self._setup_kde_integration()
        elif self.desktop_env == 'xfce':
            success &= self._setup_xfce_integration()
        else:
            logger.info("ℹ️ Using generic desktop integration")
            success &= self._setup_generic_integration()
        
        return success
    
    def _setup_gnome_integration(self) -> bool:
        """Setup GNOME-specific integration"""
        try:
            # GNOME Shell extension (if we had one)
            # For now, just setup standard integration
            
            # Setup GNOME autostart
            autostart_content = f"""[Desktop Entry]
Type=Application
Name=TopDeck System Monitor
Comment=System monitoring and performance analysis
Exec=topdeck --minimized
Icon=topdeck
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=10
"""
            
            autostart_dir = self.home_dir / '.config' / 'autostart'
            autostart_dir.mkdir(exist_ok=True)
            
            autostart_file = autostart_dir / 'topdeck.desktop'
            with open(autostart_file, 'w') as f:
                f.write(autostart_content)
            
            # Setup GNOME settings schema (if we had custom settings)
            logger.info("✅ GNOME integration setup")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to setup GNOME integration: {e}")
            return False
    
    def _setup_kde_integration(self) -> bool:
        """Setup KDE-specific integration"""
        try:
            # KDE autostart
            autostart_content = f"""[Desktop Entry]
Type=Application
Name=TopDeck System Monitor
Comment=System monitoring and performance analysis
Exec=topdeck --minimized
Icon=topdeck
Hidden=false
NoDisplay=false
X-KDE-autostart-after=panel
X-KDE-StartupNotify=false
"""
            
            autostart_dir = self.home_dir / '.config' / 'autostart'
            autostart_dir.mkdir(exist_ok=True)
            
            autostart_file = autostart_dir / 'topdeck.desktop'
            with open(autostart_file, 'w') as f:
                f.write(autostart_content)
            
            # KDE system tray integration
            logger.info("✅ KDE integration setup")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to setup KDE integration: {e}")
            return False
    
    def _setup_xfce_integration(self) -> bool:
        """Setup XFCE-specific integration"""
        try:
            # XFCE autostart
            autostart_content = f"""[Desktop Entry]
Type=Application
Name=TopDeck System Monitor
Comment=System monitoring and performance analysis
Exec=topdeck --minimized
Icon=topdeck
Hidden=false
NoDisplay=false
"""
            
            autostart_dir = self.home_dir / '.config' / 'autostart'
            autostart_dir.mkdir(exist_ok=True)
            
            autostart_file = autostart_dir / 'topdeck.desktop'
            with open(autostart_file, 'w') as f:
                f.write(autostart_content)
            
            logger.info("✅ XFCE integration setup")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to setup XFCE integration: {e}")
            return False
    
    def _setup_generic_integration(self) -> bool:
        """Setup generic desktop integration"""
        try:
            # Generic autostart
            autostart_content = f"""[Desktop Entry]
Type=Application
Name=TopDeck System Monitor
Comment=System monitoring and performance analysis
Exec=topdeck --minimized
Icon=topdeck
Hidden=false
NoDisplay=false
"""
            
            autostart_dir = self.home_dir / '.config' / 'autostart'
            autostart_dir.mkdir(exist_ok=True)
            
            autostart_file = autostart_dir / 'topdeck.desktop'
            with open(autostart_file, 'w') as f:
                f.write(autostart_content)
            
            logger.info("✅ Generic desktop integration setup")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to setup generic integration: {e}")
            return False
    
    def enable_services(self) -> bool:
        """Enable and start TopDeck services"""
        logger.info("🚀 Enabling TopDeck services...")
        
        success = True
        
        try:
            # Reload systemd
            subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True)
            
            # Enable user service
            subprocess.run(['systemctl', '--user', 'enable', 'topdeck.service'], check=True)
            
            # Enable timer
            subprocess.run(['systemctl', '--user', 'enable', 'topdeck-maintenance.timer'], check=True)
            subprocess.run(['systemctl', '--user', 'start', 'topdeck-maintenance.timer'], check=True)
            
            logger.info("✅ Services enabled")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to enable services: {e}")
            return False
    
    def create_launcher_scripts(self) -> bool:
        """Create convenient launcher scripts"""
        logger.info("📝 Creating launcher scripts...")
        
        scripts = {
            'topdeck-start': self._create_start_script(),
            'topdeck-stop': self._create_stop_script(),
            'topdeck-restart': self._create_restart_script(),
            'topdeck-status': self._create_status_script()
        }
        
        script_dir = self.home_dir / '.local' / 'bin'
        script_dir.mkdir(parents=True, exist_ok=True)
        
        success = True
        for script_name, script_content in scripts.items():
            try:
                script_file = script_dir / script_name
                with open(script_file, 'w') as f:
                    f.write(script_content)
                script_file.chmod(0o755)
                logger.debug(f"Created script: {script_file}")
            except Exception as e:
                logger.error(f"❌ Failed to create script {script_name}: {e}")
                success = False
        
        if success:
            logger.info("✅ Launcher scripts created")
        
        return success
    
    def _create_start_script(self) -> str:
        return f"""#!/bin/bash
# TopDeck Start Script
echo "Starting TopDeck..."
systemctl --user start topdeck.service
echo "TopDeck started. Check status with: topdeck-status"
"""
    
    def _create_stop_script(self) -> str:
        return f"""#!/bin/bash
# TopDeck Stop Script
echo "Stopping TopDeck..."
systemctl --user stop topdeck.service
echo "TopDeck stopped."
"""
    
    def _create_restart_script(self) -> str:
        return f"""#!/bin/bash
# TopDeck Restart Script
echo "Restarting TopDeck..."
systemctl --user restart topdeck.service
echo "TopDeck restarted. Check status with: topdeck-status"
"""
    
    def _create_status_script(self) -> str:
        return f"""#!/bin/bash
# TopDeck Status Script
echo "TopDeck Service Status:"
echo "======================"
systemctl --user status topdeck.service --no-pager
echo ""
echo "TopDeck Timer Status:"
echo "===================="
systemctl --user status topdeck-maintenance.timer --no-pager
"""
