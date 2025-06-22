#!/bin/bash
# TopDeck Uninstallation Script
# Removes TopDeck and all associated files

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
INSTALL_DIRS=("/usr/local/share/topdeck" "/usr/share/topdeck" "/opt/topdeck")
BIN_DIRS=("/usr/local/bin" "/usr/bin")
COMMANDS=("topdeck" "topdeck-config" "topdeck-config-cli" "topdeck-config-gui" "topdeck-setup-wizard" "topdeck-config-validator")

# Functions
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

confirm_uninstall() {
    echo "TopDeck Uninstallation"
    echo "====================="
    echo ""
    print_warning "This will remove TopDeck and all associated system files."
    print_info "User data in home directories will be preserved."
    echo ""
    read -p "Are you sure you want to continue? (y/N): " -n 1 -r
    echo ""
    
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "Uninstallation cancelled."
        exit 0
    fi
}

stop_topdeck_processes() {
    print_info "Stopping TopDeck processes..."
    
    # Stop any running TopDeck GUI instances
    pkill -f "topdeck" >/dev/null 2>&1 || true
    
    # Stop user systemd services
    for user_home in /home/*; do
        if [ -d "$user_home" ]; then
            username=$(basename "$user_home")
            
            # Stop user service if running
            if systemctl --user -M "$username@" is-active topdeck >/dev/null 2>&1; then
                systemctl --user -M "$username@" stop topdeck >/dev/null 2>&1 || true
                systemctl --user -M "$username@" disable topdeck >/dev/null 2>&1 || true
                print_info "Stopped TopDeck service for user: $username"
            fi
        fi
    done
    
    # Stop system services
    for user_home in /home/*; do
        if [ -d "$user_home" ]; then
            username=$(basename "$user_home")
            
            if systemctl is-active "topdeck@$username" >/dev/null 2>&1; then
                systemctl stop "topdeck@$username" >/dev/null 2>&1 || true
                systemctl disable "topdeck@$username" >/dev/null 2>&1 || true
                print_info "Stopped system TopDeck service for user: $username"
            fi
        fi
    done
    
    print_success "TopDeck processes stopped"
}

remove_installation_files() {
    print_info "Removing installation files..."
    
    # Remove installation directories
    for install_dir in "${INSTALL_DIRS[@]}"; do
        if [ -d "$install_dir" ]; then
            if [ "$EUID" -eq 0 ]; then
                rm -rf "$install_dir"
            else
                sudo rm -rf "$install_dir"
            fi
            print_info "Removed: $install_dir"
        fi
    done
    
    # Remove command symlinks
    for bin_dir in "${BIN_DIRS[@]}"; do
        for command in "${COMMANDS[@]}"; do
            command_path="$bin_dir/$command"
            if [ -L "$command_path" ] || [ -f "$command_path" ]; then
                if [ "$EUID" -eq 0 ]; then
                    rm -f "$command_path"
                else
                    sudo rm -f "$command_path"
                fi
                print_info "Removed: $command_path"
            fi
        done
    done
    
    print_success "Installation files removed"
}

remove_system_integration() {
    print_info "Removing system integration..."
    
    # Remove desktop entry
    DESKTOP_FILE="/usr/share/applications/topdeck.desktop"
    if [ -f "$DESKTOP_FILE" ]; then
        if [ "$EUID" -eq 0 ]; then
            rm -f "$DESKTOP_FILE"
        else
            sudo rm -f "$DESKTOP_FILE"
        fi
        print_info "Removed desktop entry"
    fi
    
    # Remove systemd service files
    if [ -f "/etc/systemd/system/topdeck@.service" ]; then
        if [ "$EUID" -eq 0 ]; then
            rm -f "/etc/systemd/system/topdeck@.service"
            systemctl daemon-reload
        else
            sudo rm -f "/etc/systemd/system/topdeck@.service"
            sudo systemctl daemon-reload
        fi
        print_info "Removed systemd service files"
    fi
    
    # Remove udev rules
    if [ -f "/etc/udev/rules.d/99-topdeck.rules" ]; then
        if [ "$EUID" -eq 0 ]; then
            rm -f "/etc/udev/rules.d/99-topdeck.rules"
        else
            sudo rm -f "/etc/udev/rules.d/99-topdeck.rules"
        fi
        
        # Reload udev rules
        if command -v udevadm >/dev/null 2>&1; then
            if [ "$EUID" -eq 0 ]; then
                udevadm control --reload-rules >/dev/null 2>&1 || true
                udevadm trigger >/dev/null 2>&1 || true
            else
                sudo udevadm control --reload-rules >/dev/null 2>&1 || true
                sudo udevadm trigger >/dev/null 2>&1 || true
            fi
        fi
        print_info "Removed udev rules"
    fi
    
    # Remove system directories (only if empty)
    for dir in "/etc/topdeck" "/var/lib/topdeck" "/var/log/topdeck"; do
        if [ -d "$dir" ]; then
            if [ "$EUID" -eq 0 ]; then
                rmdir "$dir" 2>/dev/null || true
            else
                sudo rmdir "$dir" 2>/dev/null || true
            fi
        fi
    done
    
    # Update desktop database
    if command -v update-desktop-database >/dev/null 2>&1; then
        if [ "$EUID" -eq 0 ]; then
            update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
        else
            sudo update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
        fi
    fi
    
    # Update icon cache
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        if [ "$EUID" -eq 0 ]; then
            gtk-update-icon-cache -f -t /usr/share/icons/hicolor >/dev/null 2>&1 || true
        else
            sudo gtk-update-icon-cache -f -t /usr/share/icons/hicolor >/dev/null 2>&1 || true
        fi
    fi
    
    print_success "System integration removed"
}

show_user_data_info() {
    print_info "User data information:"
    echo ""
    print_warning "The following user data directories have been preserved:"
    echo "  - ~/.config/topdeck/ (configuration files)"
    echo "  - ~/.local/share/topdeck/ (user data and databases)"
    echo "  - ~/.cache/topdeck/ (cache and logs)"
    echo ""
    print_info "To completely remove all TopDeck data, manually delete these directories:"
    echo "  rm -rf ~/.config/topdeck"
    echo "  rm -rf ~/.local/share/topdeck"
    echo "  rm -rf ~/.cache/topdeck"
    echo ""
    print_warning "Note: This will permanently delete all your TopDeck settings, notes, and historical data."
}

main() {
    confirm_uninstall
    stop_topdeck_processes
    remove_installation_files
    remove_system_integration
    
    echo ""
    print_success "TopDeck has been successfully uninstalled!"
    echo ""
    show_user_data_info
    echo ""
    print_info "Thank you for using TopDeck!"
}

# Check if running as root for system-wide removal
if [ "$EUID" -ne 0 ]; then
    print_info "Running as user. Will use sudo for system file removal."
fi

# Run main function
main "$@"
