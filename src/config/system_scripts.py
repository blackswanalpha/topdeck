#!/usr/bin/env python3
"""
TopDeck System Integration Scripts
Scripts for network monitoring, power management, notifications, and desktop theme integration
"""

import os
import sys
import subprocess
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)

class NetworkMonitoringScript:
    """Network monitoring integration script"""

    def __init__(self):
        self.config_dir = Path.home() / '.config' / 'topdeck'
        self.script_dir = self.config_dir / 'scripts'
        self.script_dir.mkdir(parents=True, exist_ok=True)

    def create_network_monitoring_script(self) -> bool:
        """Create network monitoring script"""
        script_content = '''#!/bin/bash
# TopDeck Network Monitoring Script
# Monitors network interfaces and reports status

TOPDECK_CONFIG_DIR="$HOME/.config/topdeck"
NETWORK_LOG="$HOME/.cache/topdeck/logs/network.log"
NETWORK_DATA="$HOME/.local/share/topdeck/data/network.json"

# Ensure directories exist
mkdir -p "$(dirname "$NETWORK_LOG")"
mkdir -p "$(dirname "$NETWORK_DATA")"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$NETWORK_LOG"
}

# Function to get network interface statistics
get_interface_stats() {
    local interface="$1"
    local stats_file="/sys/class/net/$interface/statistics"

    if [ -d "$stats_file" ]; then
        local rx_bytes=$(cat "$stats_file/rx_bytes" 2>/dev/null || echo "0")
        local tx_bytes=$(cat "$stats_file/tx_bytes" 2>/dev/null || echo "0")
        local rx_packets=$(cat "$stats_file/rx_packets" 2>/dev/null || echo "0")
        local tx_packets=$(cat "$stats_file/tx_packets" 2>/dev/null || echo "0")
        local rx_errors=$(cat "$stats_file/rx_errors" 2>/dev/null || echo "0")
        local tx_errors=$(cat "$stats_file/tx_errors" 2>/dev/null || echo "0")

        echo "{\\"interface\\": \\"$interface\\", \\"rx_bytes\\": $rx_bytes, \\"tx_bytes\\": $tx_bytes, \\"rx_packets\\": $rx_packets, \\"tx_packets\\": $tx_packets, \\"rx_errors\\": $rx_errors, \\"tx_errors\\": $tx_errors, \\"timestamp\\": \\"$(date -Iseconds)\\"}"
    fi
}

# Function to check network connectivity
check_connectivity() {
    local target="${1:-8.8.8.8}"
    if ping -c 1 -W 2 "$target" >/dev/null 2>&1; then
        echo "true"
    else
        echo "false"
    fi
}

# Function to get wireless signal strength
get_wireless_signal() {
    local interface="$1"
    if [ -f "/proc/net/wireless" ]; then
        local signal=$(awk -v iface="$interface:" '$1 == iface {print $4}' /proc/net/wireless | sed 's/\\.//')
        if [ -n "$signal" ]; then
            echo "$signal"
        else
            echo "0"
        fi
    else
        echo "0"
    fi
}

# Main monitoring function
monitor_network() {
    log_message "Starting network monitoring"

    # Get list of active network interfaces (excluding loopback)
    local interfaces=$(ls /sys/class/net/ | grep -v lo)
    local network_data="{\\"timestamp\\": \\"$(date -Iseconds)\\", \\"interfaces\\": ["
    local first=true

    for interface in $interfaces; do
        # Check if interface is up
        if [ -f "/sys/class/net/$interface/operstate" ]; then
            local state=$(cat "/sys/class/net/$interface/operstate")
            if [ "$state" = "up" ]; then
                if [ "$first" = false ]; then
                    network_data="$network_data,"
                fi
                first=false

                local stats=$(get_interface_stats "$interface")
                local connectivity=$(check_connectivity)

                # Check if it's a wireless interface
                local signal="null"
                if [ -d "/sys/class/net/$interface/wireless" ]; then
                    signal=$(get_wireless_signal "$interface")
                fi

                # Get IP address
                local ip_addr=$(ip addr show "$interface" | grep "inet " | awk '{print $2}' | cut -d/ -f1 | head -n1)
                [ -z "$ip_addr" ] && ip_addr="null" || ip_addr="\\"$ip_addr\\""

                network_data="$network_data{
                    \\"name\\": \\"$interface\\",
                    \\"state\\": \\"$state\\",
                    \\"ip_address\\": $ip_addr,
                    \\"signal_strength\\": $signal,
                    \\"connectivity\\": $connectivity,
                    \\"stats\\": $stats
                }"
            fi
        fi
    done

    network_data="$network_data]}"

    # Save network data
    echo "$network_data" > "$NETWORK_DATA"

    log_message "Network monitoring completed"
}

# Run monitoring
case "${1:-monitor}" in
    "monitor")
        monitor_network
        ;;
    "continuous")
        while true; do
            monitor_network
            sleep "${2:-5}"
        done
        ;;
    "test")
        echo "Testing network monitoring..."
        monitor_network
        if [ -f "$NETWORK_DATA" ]; then
            echo "Network data saved to: $NETWORK_DATA"
            cat "$NETWORK_DATA"
        else
            echo "Failed to create network data file"
            exit 1
        fi
        ;;
    *)
        echo "Usage: $0 {monitor|continuous [interval]|test}"
        exit 1
        ;;
esac
'''

        try:
            script_file = self.script_dir / 'network_monitor.sh'
            with open(script_file, 'w') as f:
                f.write(script_content)

            # Make script executable
            script_file.chmod(0o755)

            logger.info(f"Network monitoring script created: {script_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to create network monitoring script: {e}")
            return False

class PowerManagementScript:
    """Power management integration script"""

    def __init__(self):
        self.config_dir = Path.home() / '.config' / 'topdeck'
        self.script_dir = self.config_dir / 'scripts'
        self.script_dir.mkdir(parents=True, exist_ok=True)

    def create_power_management_script(self) -> bool:
        """Create power management script"""
        script_content = '''#!/bin/bash
# TopDeck Power Management Script
# Manages power profiles and battery monitoring

TOPDECK_CONFIG_DIR="$HOME/.config/topdeck"
POWER_LOG="$HOME/.cache/topdeck/logs/power.log"
POWER_DATA="$HOME/.local/share/topdeck/data/power.json"

# Ensure directories exist
mkdir -p "$(dirname "$POWER_LOG")"
mkdir -p "$(dirname "$POWER_DATA")"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$POWER_LOG"
}

# Function to get battery information
get_battery_info() {
    local battery_data="{\\"batteries\\": ["
    local first=true

    for battery in /sys/class/power_supply/BAT*; do
        if [ -d "$battery" ]; then
            if [ "$first" = false ]; then
                battery_data="$battery_data,"
            fi
            first=false

            local name=$(basename "$battery")
            local capacity=$(cat "$battery/capacity" 2>/dev/null || echo "0")
            local status=$(cat "$battery/status" 2>/dev/null || echo "Unknown")
            local voltage=$(cat "$battery/voltage_now" 2>/dev/null || echo "0")
            local current=$(cat "$battery/current_now" 2>/dev/null || echo "0")
            local energy_full=$(cat "$battery/energy_full" 2>/dev/null || echo "0")
            local energy_now=$(cat "$battery/energy_now" 2>/dev/null || echo "0")
            local manufacturer=$(cat "$battery/manufacturer" 2>/dev/null || echo "Unknown")
            local model=$(cat "$battery/model_name" 2>/dev/null || echo "Unknown")

            battery_data="$battery_data{
                \\"name\\": \\"$name\\",
                \\"capacity\\": $capacity,
                \\"status\\": \\"$status\\",
                \\"voltage\\": $voltage,
                \\"current\\": $current,
                \\"energy_full\\": $energy_full,
                \\"energy_now\\": $energy_now,
                \\"manufacturer\\": \\"$manufacturer\\",
                \\"model\\": \\"$model\\"
            }"
        fi
    done

    battery_data="$battery_data]}"
    echo "$battery_data"
}

# Function to get AC adapter information
get_ac_info() {
    local ac_data="{\\"adapters\\": ["
    local first=true

    for adapter in /sys/class/power_supply/A{C,DP}*; do
        if [ -d "$adapter" ]; then
            if [ "$first" = false ]; then
                ac_data="$ac_data,"
            fi
            first=false

            local name=$(basename "$adapter")
            local online=$(cat "$adapter/online" 2>/dev/null || echo "0")

            ac_data="$ac_data{
                \\"name\\": \\"$name\\",
                \\"online\\": $([ "$online" = "1" ] && echo "true" || echo "false")
            }"
        fi
    done

    ac_data="$ac_data]}"
    echo "$ac_data"
}

# Function to get CPU governor information
get_cpu_governor() {
    local governor_data="{\\"governors\\": ["
    local first=true

    for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
        if [ -f "$cpu" ]; then
            if [ "$first" = false ]; then
                governor_data="$governor_data,"
            fi
            first=false

            local cpu_num=$(echo "$cpu" | grep -o 'cpu[0-9]*' | sed 's/cpu//')
            local current_governor=$(cat "$cpu" 2>/dev/null || echo "unknown")
            local available_file=$(dirname "$cpu")/scaling_available_governors
            local available_governors=""

            if [ -f "$available_file" ]; then
                available_governors=$(cat "$available_file" 2>/dev/null || echo "")
            fi

            governor_data="$governor_data{
                \\"cpu\\": $cpu_num,
                \\"current\\": \\"$current_governor\\",
                \\"available\\": \\"$available_governors\\"

class NotificationScript:
    """Desktop notification integration script"""

    def __init__(self):
        self.config_dir = Path.home() / '.config' / 'topdeck'
        self.script_dir = self.config_dir / 'scripts'
        self.script_dir.mkdir(parents=True, exist_ok=True)

    def create_notification_script(self) -> bool:
        """Create notification management script"""
        script_content = '''#!/bin/bash
# TopDeck Notification Script
# Handles desktop notifications and alerts

TOPDECK_CONFIG_DIR="$HOME/.config/topdeck"
NOTIFICATION_LOG="$HOME/.cache/topdeck/logs/notifications.log"
SOUND_DIR="$HOME/.local/share/topdeck/sounds"

# Ensure directories exist
mkdir -p "$(dirname "$NOTIFICATION_LOG")"
mkdir -p "$SOUND_DIR"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$NOTIFICATION_LOG"
}

# Function to send desktop notification
send_notification() {
    local title="$1"
    local message="$2"
    local urgency="${3:-normal}"
    local icon="${4:-dialog-information}"
    local timeout="${5:-5000}"

    log_message "Sending notification: $title - $message"

    # Try different notification methods
    if command -v notify-send >/dev/null 2>&1; then
        notify-send -u "$urgency" -i "$icon" -t "$timeout" "$title" "$message"
    elif command -v kdialog >/dev/null 2>&1; then
        kdialog --title "$title" --passivepopup "$message" "$((timeout/1000))"
    elif command -v zenity >/dev/null 2>&1; then
        zenity --notification --text="$title: $message" --timeout="$((timeout/1000))"
    else
        log_message "No notification system available"
        return 1
    fi

    return 0
}

# Function to play alert sound
play_alert_sound() {
    local sound_type="${1:-default}"
    local sound_file=""

    case "$sound_type" in
        "warning")
            sound_file="$SOUND_DIR/warning.wav"
            ;;
        "critical")
            sound_file="$SOUND_DIR/critical.wav"
            ;;
        "info")
            sound_file="$SOUND_DIR/info.wav"
            ;;
        *)
            sound_file="$SOUND_DIR/default.wav"
            ;;
    esac

    # Try to play sound with different players
    if [ -f "$sound_file" ]; then
        if command -v paplay >/dev/null 2>&1; then
            paplay "$sound_file" 2>/dev/null &
        elif command -v aplay >/dev/null 2>&1; then
            aplay "$sound_file" 2>/dev/null &
        elif command -v play >/dev/null 2>&1; then
            play "$sound_file" 2>/dev/null &
        else
            log_message "No audio player available for sound alerts"
        fi
    else
        # Use system beep as fallback
        if command -v beep >/dev/null 2>&1; then
            case "$sound_type" in
                "warning")
                    beep -f 800 -l 200 2>/dev/null &
                    ;;
                "critical")
                    beep -f 1000 -l 100 -r 3 2>/dev/null &
                    ;;
                *)
                    beep -f 600 -l 150 2>/dev/null &
                    ;;
            esac
        fi
    fi
}

# Function to send system alert
send_alert() {
    local level="$1"
    local title="$2"
    local message="$3"
    local enable_sound="${4:-true}"

    local urgency="normal"
    local icon="dialog-information"
    local sound_type="default"

    case "$level" in
        "warning")
            urgency="normal"
            icon="dialog-warning"
            sound_type="warning"
            ;;
        "critical")
            urgency="critical"
            icon="dialog-error"
            sound_type="critical"
            ;;
        "info")
            urgency="low"
            icon="dialog-information"
            sound_type="info"
            ;;
    esac

    # Send desktop notification
    send_notification "$title" "$message" "$urgency" "$icon"

    # Play sound if enabled
    if [ "$enable_sound" = "true" ]; then
        play_alert_sound "$sound_type"
    fi

    log_message "Alert sent: [$level] $title - $message"
}

# Function to create default sound files
create_default_sounds() {
    log_message "Creating default sound files"

    # Create simple beep sounds using sox if available
    if command -v sox >/dev/null 2>&1; then
        # Default notification sound
        sox -n "$SOUND_DIR/default.wav" synth 0.1 sine 600 2>/dev/null || true

        # Warning sound
        sox -n "$SOUND_DIR/warning.wav" synth 0.2 sine 800 2>/dev/null || true

        # Critical alert sound
        sox -n "$SOUND_DIR/critical.wav" synth 0.1 sine 1000 : synth 0.1 sine 1200 : synth 0.1 sine 1000 2>/dev/null || true

        # Info sound
        sox -n "$SOUND_DIR/info.wav" synth 0.15 sine 500 2>/dev/null || true

        log_message "Default sound files created"
    else
        log_message "sox not available, skipping sound file creation"
    fi
}

# Function to test notification system
test_notifications() {
    echo "Testing TopDeck notification system..."

    send_alert "info" "TopDeck Test" "This is a test information notification" "true"
    sleep 2

    send_alert "warning" "TopDeck Test" "This is a test warning notification" "true"
    sleep 2

    send_alert "critical" "TopDeck Test" "This is a test critical notification" "true"

    echo "Notification test completed. Check your desktop for notifications."
}

# Main function
case "${1:-help}" in
    "send")
        if [ $# -lt 3 ]; then
            echo "Usage: $0 send <title> <message> [urgency] [icon] [timeout]"
            exit 1
        fi
        send_notification "$2" "$3" "$4" "$5" "$6"
        ;;
    "alert")
        if [ $# -lt 4 ]; then
            echo "Usage: $0 alert <level> <title> <message> [enable_sound]"
            exit 1
        fi
        send_alert "$2" "$3" "$4" "$5"
        ;;
    "sound")
        play_alert_sound "$2"
        ;;
    "create-sounds")
        create_default_sounds
        ;;
    "test")
        test_notifications
        ;;
    *)
        echo "TopDeck Notification Script"
        echo "Usage: $0 {send|alert|sound|create-sounds|test}"
        echo ""
        echo "Commands:"
        echo "  send <title> <message> [urgency] [icon] [timeout]"
        echo "  alert <level> <title> <message> [enable_sound]"
        echo "  sound [type]"
        echo "  create-sounds"
        echo "  test"
        exit 1
        ;;
esac
'''

        try:
            script_file = self.script_dir / 'notifications.sh'
            with open(script_file, 'w') as f:
                f.write(script_content)

            # Make script executable
            script_file.chmod(0o755)

            logger.info(f"Notification script created: {script_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to create notification script: {e}")
            return False

class DesktopThemeScript:
    """Desktop theme integration script"""

    def __init__(self):
        self.config_dir = Path.home() / '.config' / 'topdeck'
        self.script_dir = self.config_dir / 'scripts'
        self.themes_dir = self.config_dir / 'themes'
        self.script_dir.mkdir(parents=True, exist_ok=True)
        self.themes_dir.mkdir(parents=True, exist_ok=True)

    def create_theme_integration_script(self) -> bool:
        """Create desktop theme integration script"""
        script_content = '''#!/bin/bash
# TopDeck Desktop Theme Integration Script
# Manages theme synchronization with desktop environment

TOPDECK_CONFIG_DIR="$HOME/.config/topdeck"
THEME_LOG="$HOME/.cache/topdeck/logs/theme.log"
THEME_CONFIG="$TOPDECK_CONFIG_DIR/theme.json"

# Ensure directories exist
mkdir -p "$(dirname "$THEME_LOG")"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$THEME_LOG"
}

# Function to detect desktop environment
detect_desktop_environment() {
    if [ -n "$XDG_CURRENT_DESKTOP" ]; then
        echo "$XDG_CURRENT_DESKTOP" | tr '[:upper:]' '[:lower:]'
    elif [ -n "$DESKTOP_SESSION" ]; then
        echo "$DESKTOP_SESSION" | tr '[:upper:]' '[:lower:]'
    elif [ -n "$KDE_FULL_SESSION" ]; then
        echo "kde"
    elif [ -n "$GNOME_DESKTOP_SESSION_ID" ]; then
        echo "gnome"
    else
        echo "unknown"
    fi
}

# Function to get system theme
get_system_theme() {
    local desktop_env=$(detect_desktop_environment)
    local theme="unknown"

    case "$desktop_env" in
        "gnome"|"ubuntu")
            if command -v gsettings >/dev/null 2>&1; then
                local gtk_theme=$(gsettings get org.gnome.desktop.interface gtk-theme 2>/dev/null | tr -d "'")
                local prefer_dark=$(gsettings get org.gnome.desktop.interface color-scheme 2>/dev/null | grep -q "prefer-dark" && echo "true" || echo "false")

                if [ "$prefer_dark" = "true" ] || echo "$gtk_theme" | grep -qi "dark"; then
                    theme="dark"
                else
                    theme="light"
                fi
            fi
            ;;
        "kde")
            if command -v kreadconfig5 >/dev/null 2>&1; then
                local color_scheme=$(kreadconfig5 --file kdeglobals --group General --key ColorScheme 2>/dev/null)
                if echo "$color_scheme" | grep -qi "dark"; then
                    theme="dark"
                else
                    theme="light"
                fi
            fi
            ;;
        "xfce")
            if command -v xfconf-query >/dev/null 2>&1; then
                local gtk_theme=$(xfconf-query -c xsettings -p /Net/ThemeName 2>/dev/null)
                if echo "$gtk_theme" | grep -qi "dark"; then
                    theme="dark"
                else
                    theme="light"
                fi
            fi
            ;;
    esac

    echo "$theme"
}

# Function to set TopDeck theme
set_topdeck_theme() {
    local theme="$1"

    if [ ! -f "$THEME_CONFIG" ]; then
        echo '{"theme": "modern"}' > "$THEME_CONFIG"
    fi

    # Update theme in configuration
    if command -v jq >/dev/null 2>&1; then
        local temp_file=$(mktemp)
        jq ".theme = \\"$theme\\"" "$THEME_CONFIG" > "$temp_file" && mv "$temp_file" "$THEME_CONFIG"
    else
        # Fallback without jq
        echo "{\\"theme\\": \\"$theme\\"}" > "$THEME_CONFIG"
    fi

    log_message "TopDeck theme set to: $theme"
}

# Function to sync with system theme
sync_with_system() {
    local system_theme=$(get_system_theme)
    local desktop_env=$(detect_desktop_environment)

    log_message "Detected desktop environment: $desktop_env"
    log_message "Detected system theme: $system_theme"

    if [ "$system_theme" != "unknown" ]; then
        set_topdeck_theme "$system_theme"

        # Send notification to TopDeck if it's running
        if pgrep -f "topdeck" >/dev/null; then
            # Signal TopDeck to reload theme
            pkill -SIGUSR1 -f "topdeck" 2>/dev/null || true
        fi

        echo "Theme synchronized: $system_theme"
    else
        log_message "Could not detect system theme"
        echo "Could not detect system theme"
        return 1
    fi
}

# Function to monitor theme changes
monitor_theme_changes() {
    local desktop_env=$(detect_desktop_environment)
    local last_theme=""

    log_message "Starting theme monitoring for $desktop_env"

    while true; do
        local current_theme=$(get_system_theme)

        if [ "$current_theme" != "$last_theme" ] && [ "$current_theme" != "unknown" ]; then
            log_message "Theme change detected: $last_theme -> $current_theme"
            set_topdeck_theme "$current_theme"

            # Notify TopDeck of theme change
            if pgrep -f "topdeck" >/dev/null; then
                pkill -SIGUSR1 -f "topdeck" 2>/dev/null || true
            fi

            last_theme="$current_theme"
        fi

        sleep 5
    done
}

# Function to create theme watcher service
create_theme_watcher() {
    local service_file="$HOME/.config/systemd/user/topdeck-theme-watcher.service"
    local script_path="$TOPDECK_CONFIG_DIR/scripts/theme_integration.sh"

    mkdir -p "$(dirname "$service_file")"

    cat > "$service_file" << EOF
[Unit]
Description=TopDeck Theme Watcher
After=graphical-session.target

[Service]
Type=simple
ExecStart=$script_path monitor
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF

    # Reload systemd and enable service
    systemctl --user daemon-reload
    systemctl --user enable topdeck-theme-watcher.service

    log_message "Theme watcher service created and enabled"
    echo "Theme watcher service created: $service_file"
}

# Function to test theme detection
test_theme_detection() {
    echo "Testing TopDeck theme detection..."
    echo "Desktop Environment: $(detect_desktop_environment)"
    echo "System Theme: $(get_system_theme)"

    if [ -f "$THEME_CONFIG" ]; then
        echo "Current TopDeck Theme Config:"
        cat "$THEME_CONFIG"
    else
        echo "No TopDeck theme configuration found"
    fi
}

# Main function
case "${1:-help}" in
    "sync")
        sync_with_system
        ;;
    "monitor")
        monitor_theme_changes
        ;;
    "set")
        if [ -z "$2" ]; then
            echo "Usage: $0 set <theme>"
            exit 1
        fi
        set_topdeck_theme "$2"
        ;;
    "get")
        get_system_theme
        ;;
    "create-watcher")
        create_theme_watcher
        ;;
    "test")
        test_theme_detection
        ;;
    *)
        echo "TopDeck Theme Integration Script"
        echo "Usage: $0 {sync|monitor|set|get|create-watcher|test}"
        echo ""
        echo "Commands:"
        echo "  sync              - Sync TopDeck theme with system theme"
        echo "  monitor           - Monitor system theme changes"
        echo "  set <theme>       - Set TopDeck theme manually"
        echo "  get               - Get current system theme"
        echo "  create-watcher    - Create systemd service for theme monitoring"
        echo "  test              - Test theme detection"
        exit 1
        ;;
esac
'''

        try:
            script_file = self.script_dir / 'theme_integration.sh'
            with open(script_file, 'w') as f:
                f.write(script_content)

            # Make script executable
            script_file.chmod(0o755)

            logger.info(f"Theme integration script created: {script_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to create theme integration script: {e}")
            return False


class SystemScriptManager:
    """Main manager for all system integration scripts"""

    def __init__(self):
        self.network_script = NetworkMonitoringScript()
        self.power_script = PowerManagementScript()
        self.notification_script = NotificationScript()
        self.theme_script = DesktopThemeScript()

    def create_all_scripts(self) -> bool:
        """Create all system integration scripts"""
        logger.info("🔧 Creating system integration scripts...")

        success = True

        scripts = [
            ("Network monitoring", self.network_script.create_network_monitoring_script),
            ("Power management", self.power_script.create_power_management_script),
            ("Notifications", self.notification_script.create_notification_script),
            ("Theme integration", self.theme_script.create_theme_integration_script)
        ]

        for script_name, script_func in scripts:
            try:
                if script_func():
                    logger.info(f"✅ {script_name} script created")
                else:
                    logger.error(f"❌ Failed to create {script_name} script")
                    success = False
            except Exception as e:
                logger.error(f"❌ Error creating {script_name} script: {e}")
                success = False

        if success:
            logger.info("🎉 All system integration scripts created successfully")
        else:
            logger.warning("⚠️ Some system integration scripts failed to create")

        return success

    def test_all_scripts(self) -> bool:
        """Test all created scripts"""
        logger.info("🧪 Testing system integration scripts...")

        script_dir = Path.home() / '.config' / 'topdeck' / 'scripts'

        scripts_to_test = [
            ('network_monitor.sh', 'test'),
            ('power_manager.sh', 'test'),
            ('notifications.sh', 'test'),
            ('theme_integration.sh', 'test')
        ]

        success = True

        for script_name, test_arg in scripts_to_test:
            script_path = script_dir / script_name

            if script_path.exists():
                try:
                    result = subprocess.run([str(script_path), test_arg],
                                          capture_output=True, text=True, timeout=10)

                    if result.returncode == 0:
                        logger.info(f"✅ {script_name} test passed")
                    else:
                        logger.warning(f"⚠️ {script_name} test failed: {result.stderr}")
                        success = False

                except subprocess.TimeoutExpired:
                    logger.warning(f"⚠️ {script_name} test timed out")
                    success = False
                except Exception as e:
                    logger.error(f"❌ Error testing {script_name}: {e}")
                    success = False
            else:
                logger.error(f"❌ Script {script_name} not found")
                success = False

        return success


def main():
    """Main entry point for system scripts creation"""
    import argparse

    parser = argparse.ArgumentParser(description="TopDeck System Integration Scripts Manager")
    parser.add_argument('--create', action='store_true', help='Create all system scripts')
    parser.add_argument('--test', action='store_true', help='Test all system scripts')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')

    args = parser.parse_args()

    # Setup logging
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)

    manager = SystemScriptManager()

    if args.create:
        success = manager.create_all_scripts()
        sys.exit(0 if success else 1)
    elif args.test:
        success = manager.test_all_scripts()
        sys.exit(0 if success else 1)
    else:
        # Default: create all scripts
        success = manager.create_all_scripts()
        sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

    governor_data="$governor_data]}"
    echo "$governor_data"
}

# Function to set power profile
set_power_profile() {
    local profile="$1"

    case "$profile" in
        "performance")
            log_message "Setting performance power profile"
            # Set CPU governor to performance
            for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
                if [ -f "$cpu" ] && [ -w "$cpu" ]; then
                    echo "performance" > "$cpu" 2>/dev/null || true
                fi
            done
            ;;
        "powersave")
            log_message "Setting power save profile"
            # Set CPU governor to powersave
            for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
                if [ -f "$cpu" ] && [ -w "$cpu" ]; then
                    echo "powersave" > "$cpu" 2>/dev/null || true
                fi
            done
            ;;
        "balanced")
            log_message "Setting balanced power profile"
            # Set CPU governor to ondemand or schedutil
            for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
                if [ -f "$cpu" ] && [ -w "$cpu" ]; then
                    if grep -q "ondemand" "$(dirname "$cpu")/scaling_available_governors" 2>/dev/null; then
                        echo "ondemand" > "$cpu" 2>/dev/null || true
                    elif grep -q "schedutil" "$(dirname "$cpu")/scaling_available_governors" 2>/dev/null; then
                        echo "schedutil" > "$cpu" 2>/dev/null || true
                    fi
                fi
            done
            ;;
        *)
            log_message "Unknown power profile: $profile"
            return 1
            ;;
    esac

    # Try to use powerprofilesctl if available
    if command -v powerprofilesctl >/dev/null 2>&1; then
        powerprofilesctl set "$profile" 2>/dev/null || true
    fi

    return 0
}

# Function to monitor power status
monitor_power() {
    log_message "Starting power monitoring"

    local battery_info=$(get_battery_info)
    local ac_info=$(get_ac_info)
    local governor_info=$(get_cpu_governor)

    local power_data="{
        \\"timestamp\\": \\"$(date -Iseconds)\\",
        \\"battery\\": $battery_info,
        \\"ac\\": $ac_info,
        \\"cpu\\": $governor_info
    }"

    # Save power data
    echo "$power_data" > "$POWER_DATA"

    log_message "Power monitoring completed"
}

# Main function
case "${1:-monitor}" in
    "monitor")
        monitor_power
        ;;
    "set-profile")
        if [ -z "$2" ]; then
            echo "Usage: $0 set-profile {performance|powersave|balanced}"
            exit 1
        fi
        set_power_profile "$2"
        ;;
    "continuous")
        while true; do
            monitor_power
            sleep "${2:-10}"
        done
        ;;
    "test")
        echo "Testing power monitoring..."
        monitor_power
        if [ -f "$POWER_DATA" ]; then
            echo "Power data saved to: $POWER_DATA"
            cat "$POWER_DATA"
        else
            echo "Failed to create power data file"
            exit 1
        fi
        ;;
    *)
        echo "Usage: $0 {monitor|set-profile <profile>|continuous [interval]|test}"
        exit 1
        ;;
esac
'''

        try:
            script_file = self.script_dir / 'power_manager.sh'
            with open(script_file, 'w') as f:
                f.write(script_content)

            # Make script executable
            script_file.chmod(0o755)

            logger.info(f"Power management script created: {script_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to create power management script: {e}")
            return False
