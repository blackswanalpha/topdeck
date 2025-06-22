#!/bin/bash
# TopDeck Universal Installation Script
# Supports Ubuntu/Debian, Fedora/RHEL, Arch Linux, and generic installations

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
TOPDECK_VERSION="1.0.0"
INSTALL_DIR="/usr/local/share/topdeck"
BIN_DIR="/usr/local/bin"
GITHUB_REPO="blackswanalpha/topdeck"
TEMP_DIR="/tmp/topdeck-install"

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

detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$ID
        OS_VERSION=$VERSION_ID
    elif [ -f /etc/redhat-release ]; then
        OS="rhel"
    elif [ -f /etc/debian_version ]; then
        OS="debian"
    else
        OS="unknown"
    fi
    
    print_info "Detected OS: $OS"
}

check_requirements() {
    print_info "Checking system requirements..."
    
    # Check Python 3.8+
    if command -v python3 >/dev/null 2>&1; then
        PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
        print_info "Python version: $PYTHON_VERSION"
        
        if python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)"; then
            print_success "Python 3.8+ requirement met"
        else
            print_error "Python 3.8+ is required"
            exit 1
        fi
    else
        print_error "Python 3 is not installed"
        exit 1
    fi
    
    # Check if running as root
    if [ "$EUID" -eq 0 ]; then
        print_warning "Running as root. This will install system-wide."
        INSTALL_DIR="/usr/share/topdeck"
        BIN_DIR="/usr/bin"
    else
        print_info "Running as user. Will install to /usr/local (may require sudo)"
    fi
}

install_dependencies() {
    print_info "Installing dependencies..."
    
    case $OS in
        ubuntu|debian)
            print_info "Installing dependencies for Ubuntu/Debian..."
            
            # Update package list
            if [ "$EUID" -eq 0 ]; then
                apt-get update
                apt-get install -y python3-pyqt6 python3-pip python3-setuptools python3-venv
                apt-get install -y lm-sensors python3-psutil || print_warning "Optional packages not available"
            else
                sudo apt-get update
                sudo apt-get install -y python3-pyqt6 python3-pip python3-setuptools python3-venv
                sudo apt-get install -y lm-sensors python3-psutil || print_warning "Optional packages not available"
            fi
            ;;
            
        fedora|rhel|centos)
            print_info "Installing dependencies for Fedora/RHEL..."
            
            if [ "$EUID" -eq 0 ]; then
                dnf install -y python3-pyqt6 python3-pip python3-setuptools
                dnf install -y lm_sensors python3-psutil || print_warning "Optional packages not available"
            else
                sudo dnf install -y python3-pyqt6 python3-pip python3-setuptools
                sudo dnf install -y lm_sensors python3-psutil || print_warning "Optional packages not available"
            fi
            ;;
            
        arch|manjaro)
            print_info "Installing dependencies for Arch Linux..."
            
            if [ "$EUID" -eq 0 ]; then
                pacman -S --noconfirm python-pyqt6 python-pip python-setuptools
                pacman -S --noconfirm lm_sensors python-psutil || print_warning "Optional packages not available"
            else
                sudo pacman -S --noconfirm python-pyqt6 python-pip python-setuptools
                sudo pacman -S --noconfirm lm_sensors python-psutil || print_warning "Optional packages not available"
            fi
            ;;
            
        opensuse*)
            print_info "Installing dependencies for openSUSE..."
            
            if [ "$EUID" -eq 0 ]; then
                zypper install -y python3-qt6 python3-pip python3-setuptools
                zypper install -y sensors python3-psutil || print_warning "Optional packages not available"
            else
                sudo zypper install -y python3-qt6 python3-pip python3-setuptools
                sudo zypper install -y sensors python3-psutil || print_warning "Optional packages not available"
            fi
            ;;
            
        *)
            print_warning "Unknown distribution. Attempting generic installation..."
            print_info "Please ensure the following are installed:"
            print_info "  - Python 3.8+"
            print_info "  - PyQt6 for Python"
            print_info "  - pip and setuptools"
            print_info "  - lm-sensors (optional)"
            ;;
    esac
}

download_topdeck() {
    print_info "Downloading TopDeck..."
    
    # Create temporary directory
    rm -rf "$TEMP_DIR"
    mkdir -p "$TEMP_DIR"
    cd "$TEMP_DIR"
    
    # Download from GitHub
    if command -v wget >/dev/null 2>&1; then
        wget "https://github.com/$GITHUB_REPO/archive/refs/heads/main.tar.gz" -O topdeck.tar.gz
    elif command -v curl >/dev/null 2>&1; then
        curl -L "https://github.com/$GITHUB_REPO/archive/refs/heads/main.tar.gz" -o topdeck.tar.gz
    else
        print_error "Neither wget nor curl is available"
        exit 1
    fi
    
    # Extract
    tar -xzf topdeck.tar.gz
    cd topdeck-main || cd topdeck-*
    
    print_success "TopDeck downloaded successfully"
}

install_topdeck() {
    print_info "Installing TopDeck..."
    
    # Create installation directory
    if [ "$EUID" -eq 0 ]; then
        mkdir -p "$INSTALL_DIR"
        mkdir -p "$BIN_DIR"
    else
        sudo mkdir -p "$INSTALL_DIR"
        sudo mkdir -p "$BIN_DIR"
    fi
    
    # Copy files
    if [ "$EUID" -eq 0 ]; then
        cp -r src/ "$INSTALL_DIR/"
        cp -r packaging/ "$INSTALL_DIR/"
        
        # Install executables
        cp topdeck "$INSTALL_DIR/"
        cp topdeck-config "$INSTALL_DIR/"
        cp topdeck-config-cli "$INSTALL_DIR/"
        cp topdeck-config-gui "$INSTALL_DIR/"
        cp topdeck-setup-wizard "$INSTALL_DIR/"
        cp topdeck-config-validator "$INSTALL_DIR/"
        
        # Make executables
        chmod +x "$INSTALL_DIR"/topdeck*
        
        # Create symlinks
        ln -sf "$INSTALL_DIR/topdeck" "$BIN_DIR/topdeck"
        ln -sf "$INSTALL_DIR/topdeck-config" "$BIN_DIR/topdeck-config"
        ln -sf "$INSTALL_DIR/topdeck-config-cli" "$BIN_DIR/topdeck-config-cli"
        ln -sf "$INSTALL_DIR/topdeck-config-gui" "$BIN_DIR/topdeck-config-gui"
        ln -sf "$INSTALL_DIR/topdeck-setup-wizard" "$BIN_DIR/topdeck-setup-wizard"
        ln -sf "$INSTALL_DIR/topdeck-config-validator" "$BIN_DIR/topdeck-config-validator"
    else
        sudo cp -r src/ "$INSTALL_DIR/"
        sudo cp -r packaging/ "$INSTALL_DIR/"
        
        # Install executables
        sudo cp topdeck "$INSTALL_DIR/"
        sudo cp topdeck-config "$INSTALL_DIR/"
        sudo cp topdeck-config-cli "$INSTALL_DIR/"
        sudo cp topdeck-config-gui "$INSTALL_DIR/"
        sudo cp topdeck-setup-wizard "$INSTALL_DIR/"
        sudo cp topdeck-config-validator "$INSTALL_DIR/"
        
        # Make executables
        sudo chmod +x "$INSTALL_DIR"/topdeck*
        
        # Create symlinks
        sudo ln -sf "$INSTALL_DIR/topdeck" "$BIN_DIR/topdeck"
        sudo ln -sf "$INSTALL_DIR/topdeck-config" "$BIN_DIR/topdeck-config"
        sudo ln -sf "$INSTALL_DIR/topdeck-config-cli" "$BIN_DIR/topdeck-config-cli"
        sudo ln -sf "$INSTALL_DIR/topdeck-config-gui" "$BIN_DIR/topdeck-config-gui"
        sudo ln -sf "$INSTALL_DIR/topdeck-setup-wizard" "$BIN_DIR/topdeck-setup-wizard"
        sudo ln -sf "$INSTALL_DIR/topdeck-config-validator" "$BIN_DIR/topdeck-config-validator"
    fi
    
    print_success "TopDeck installed successfully"
}

setup_desktop_integration() {
    print_info "Setting up desktop integration..."
    
    # Create desktop entry
    DESKTOP_FILE="/usr/share/applications/topdeck.desktop"
    
    if [ "$EUID" -eq 0 ]; then
        cat > "$DESKTOP_FILE" << 'EOF'
[Desktop Entry]
Type=Application
Name=TopDeck
Comment=Linux Desktop System Monitor
Exec=topdeck
Icon=topdeck
Categories=System;Monitor;
StartupNotify=true
Terminal=false
EOF
    else
        sudo tee "$DESKTOP_FILE" > /dev/null << 'EOF'
[Desktop Entry]
Type=Application
Name=TopDeck
Comment=Linux Desktop System Monitor
Exec=topdeck
Icon=topdeck
Categories=System;Monitor;
StartupNotify=true
Terminal=false
EOF
    fi
    
    # Update desktop database
    if command -v update-desktop-database >/dev/null 2>&1; then
        if [ "$EUID" -eq 0 ]; then
            update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
        else
            sudo update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
        fi
    fi
    
    print_success "Desktop integration setup completed"
}

validate_cli_installation() {
    print_info "Validating CLI installation..."

    local validation_failed=false

    # Test main topdeck command
    if ! command -v topdeck >/dev/null 2>&1; then
        print_warning "'topdeck' command not found in PATH"
        validation_failed=true
    else
        # Test version command
        if ! topdeck --version >/dev/null 2>&1; then
            print_warning "'topdeck --version' failed"
            validation_failed=true
        fi

        # Test help command
        if ! topdeck --help >/dev/null 2>&1; then
            print_warning "'topdeck --help' failed"
            validation_failed=true
        fi

        # Test status command
        if ! topdeck status >/dev/null 2>&1; then
            print_warning "'topdeck status' failed"
            validation_failed=true
        fi
    fi

    # Test configuration utilities
    for cmd in topdeck-config topdeck-config-cli topdeck-setup-wizard; do
        if ! command -v "$cmd" >/dev/null 2>&1; then
            print_warning "'$cmd' command not found in PATH"
            validation_failed=true
        fi
    done

    if [ "$validation_failed" = true ]; then
        print_warning "Some CLI commands failed validation. You may need to:"
        echo "  - Log out and log back in to refresh your PATH"
        echo "  - Run 'hash -r' to refresh command cache"
        echo "  - Check that $BIN_DIR is in your PATH"
        echo "  - Run 'echo \$PATH' to verify PATH contents"
        return 1
    else
        print_success "CLI validation successful!"
        return 0
    fi
}

cleanup() {
    print_info "Cleaning up..."
    rm -rf "$TEMP_DIR"
}

main() {
    echo "TopDeck Installation Script"
    echo "=========================="
    echo ""
    
    detect_os
    check_requirements
    install_dependencies
    download_topdeck
    install_topdeck
    setup_desktop_integration

    echo ""
    print_info "Validating installation..."
    if validate_cli_installation; then
        cleanup

        echo ""
        print_success "TopDeck installation completed successfully!"
        echo ""
        echo "✅ Installation verified! All CLI commands are working."
        echo ""
        echo "Next steps:"
        echo "  1. Verify installation: topdeck --version"
        echo "  2. Check system status: topdeck status"
        echo "  3. Run setup wizard: topdeck setup"
        echo "  4. Add your user to the plugdev group (if available):"
        echo "     sudo usermod -a -G plugdev \$USER"
        echo "  5. Log out and log back in for group changes to take effect"
        echo "  6. Launch the application: topdeck"
        echo ""
        echo "For more information, visit: https://github.com/$GITHUB_REPO"
    else
        cleanup

        echo ""
        print_warning "TopDeck installation completed with warnings!"
        echo ""
        echo "Some CLI commands failed validation. Please:"
        echo "  1. Log out and log back in to refresh your PATH"
        echo "  2. Run 'hash -r' to refresh command cache"
        echo "  3. Verify PATH includes $BIN_DIR: echo \$PATH"
        echo "  4. Test manually: topdeck --version"
        echo ""
        echo "If issues persist, visit: https://github.com/$GITHUB_REPO/issues"
    fi
}

# Run main function
main "$@"
