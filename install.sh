#!/bin/bash
# TopDeck Installation Script
# Supports Ubuntu/Debian, Fedora/RHEL, openSUSE, and Arch Linux

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
TOPDECK_VERSION="1.0.0"
TOPDECK_URL="https://github.com/blackswanalpha/topdeck"
INSTALL_DIR="/opt/topdeck"
DESKTOP_FILE="/usr/share/applications/topdeck.desktop"
ICON_FILE="/usr/share/pixmaps/topdeck.png"

# Functions
print_header() {
    echo -e "${BLUE}"
    echo "╔══════════════════════════════════════════════════════════════╗"
    echo "║                    TopDeck Installer                        ║"
    echo "║              Linux Desktop System Monitor                   ║"
    echo "║                     Version $TOPDECK_VERSION                        ║"
    echo "╚══════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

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

detect_distro() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        DISTRO=$ID
        VERSION=$VERSION_ID
    elif [ -f /etc/redhat-release ]; then
        DISTRO="rhel"
    elif [ -f /etc/debian_version ]; then
        DISTRO="debian"
    else
        DISTRO="unknown"
    fi
    
    print_info "Detected distribution: $DISTRO $VERSION"
}

check_root() {
    if [ "$EUID" -eq 0 ]; then
        print_error "Please do not run this script as root"
        print_info "The script will ask for sudo permissions when needed"
        exit 1
    fi
}

check_python() {
    print_info "Checking Python installation..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
        PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
        PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)
        
        if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
            print_success "Python $PYTHON_VERSION found"
            PYTHON_CMD="python3"
        else
            print_error "Python 3.8+ required, found $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 not found"
        exit 1
    fi
}

install_system_dependencies() {
    print_info "Installing system dependencies..."
    
    case $DISTRO in
        ubuntu|debian)
            sudo apt update
            sudo apt install -y python3-pip python3-venv python3-dev \
                               qt6-base-dev python3-pyqt6 \
                               lm-sensors python3-psutil \
                               git curl wget
            ;;
        fedora)
            sudo dnf install -y python3-pip python3-virtualenv python3-devel \
                               qt6-qtbase-devel python3-qt6 \
                               lm_sensors python3-psutil \
                               git curl wget
            ;;
        rhel|centos)
            sudo yum install -y python3-pip python3-virtualenv python3-devel \
                               qt6-qtbase-devel \
                               lm_sensors python3-psutil \
                               git curl wget
            ;;
        opensuse|opensuse-leap|opensuse-tumbleweed)
            sudo zypper install -y python3-pip python3-virtualenv python3-devel \
                                  libqt6-qtbase-devel python3-qt6 \
                                  sensors python3-psutil \
                                  git curl wget
            ;;
        arch|manjaro)
            sudo pacman -S --noconfirm python-pip python-virtualenv \
                                       qt6-base python-pyqt6 \
                                       lm_sensors python-psutil \
                                       git curl wget
            ;;
        *)
            print_warning "Unsupported distribution: $DISTRO"
            print_info "Please install the following packages manually:"
            print_info "- Python 3.8+"
            print_info "- PyQt6"
            print_info "- lm-sensors"
            print_info "- psutil"
            ;;
    esac
}

download_topdeck() {
    print_info "Downloading TopDeck..."
    
    TEMP_DIR=$(mktemp -d)
    cd "$TEMP_DIR"
    
    # Try to download the latest release
    if curl -s "https://api.github.com/repos/blackswanalpha/topdeck/releases/latest" | grep -q "tag_name"; then
        LATEST_VERSION=$(curl -s "https://api.github.com/repos/blackswanalpha/topdeck/releases/latest" | grep "tag_name" | cut -d'"' -f4)
        DOWNLOAD_URL="https://github.com/blackswanalpha/topdeck/archive/refs/tags/$LATEST_VERSION.tar.gz"
        print_info "Downloading version $LATEST_VERSION"
    else
        DOWNLOAD_URL="https://github.com/blackswanalpha/topdeck/archive/refs/heads/main.tar.gz"
        print_info "Downloading latest development version"
    fi
    
    if ! curl -L -o topdeck.tar.gz "$DOWNLOAD_URL"; then
        print_error "Failed to download TopDeck"
        exit 1
    fi
    
    tar -xzf topdeck.tar.gz
    TOPDECK_DIR=$(find . -name "topdeck-*" -type d | head -1)
    
    if [ -z "$TOPDECK_DIR" ]; then
        print_error "Failed to extract TopDeck"
        exit 1
    fi
    
    cd "$TOPDECK_DIR"
    TOPDECK_SOURCE_DIR=$(pwd)
}

install_topdeck() {
    print_info "Installing TopDeck..."
    
    cd "$TOPDECK_SOURCE_DIR"
    
    # Install Python dependencies
    $PYTHON_CMD -m pip install --user -r requirements.txt
    
    # Install TopDeck
    $PYTHON_CMD -m pip install --user .
    
    print_success "TopDeck installed successfully"
}

setup_desktop_integration() {
    print_info "Setting up desktop integration..."
    
    # Create desktop file
    sudo tee "$DESKTOP_FILE" > /dev/null << EOF
[Desktop Entry]
Name=TopDeck
Comment=Linux Desktop System Monitor
Exec=topdeck
Icon=topdeck
Terminal=false
Type=Application
Categories=System;Monitor;
Keywords=system;monitor;performance;cpu;memory;disk;network;
StartupNotify=true
EOF

    # Copy icon if available
    if [ -f "$TOPDECK_SOURCE_DIR/img/topdeck_logo.png" ]; then
        sudo cp "$TOPDECK_SOURCE_DIR/img/topdeck_logo.png" "$ICON_FILE"
    fi
    
    # Update desktop database
    if command -v update-desktop-database &> /dev/null; then
        sudo update-desktop-database /usr/share/applications/
    fi
    
    print_success "Desktop integration configured"
}

setup_sensors() {
    print_info "Setting up hardware sensors..."
    
    if command -v sensors-detect &> /dev/null; then
        print_info "Running sensors-detect (this may take a moment)..."
        echo "yes" | sudo sensors-detect > /dev/null 2>&1 || true
        print_success "Sensors configured"
    else
        print_warning "sensors-detect not found, hardware monitoring may be limited"
    fi
}

cleanup() {
    print_info "Cleaning up temporary files..."
    if [ -n "$TEMP_DIR" ] && [ -d "$TEMP_DIR" ]; then
        rm -rf "$TEMP_DIR"
    fi
}

main() {
    print_header
    
    # Trap cleanup on exit
    trap cleanup EXIT
    
    check_root
    detect_distro
    check_python
    install_system_dependencies
    download_topdeck
    install_topdeck
    setup_desktop_integration
    setup_sensors
    
    print_success "TopDeck installation completed!"
    echo
    print_info "You can now start TopDeck by:"
    print_info "1. Running 'topdeck' in terminal"
    print_info "2. Finding 'TopDeck' in your application menu"
    echo
    print_info "For more information, visit: $TOPDECK_URL"
}

# Run main function
main "$@"
