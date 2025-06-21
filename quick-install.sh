#!/bin/bash
# TopDeck Quick Installation Script
# Simple pip-based installation for users with Python already set up

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                TopDeck Quick Installer                      ║"
echo "║            Linux Desktop System Monitor                     ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is required but not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
print_info "Using Python $PYTHON_VERSION"

# Check pip
if ! command -v pip3 &> /dev/null && ! python3 -m pip --version &> /dev/null; then
    print_error "pip is required but not installed"
    exit 1
fi

# Install TopDeck
print_info "Installing TopDeck from GitHub..."

# Create temporary directory
TEMP_DIR=$(mktemp -d)
cd "$TEMP_DIR"

# Download and install
if curl -L -o topdeck.tar.gz "https://github.com/blackswanalpha/topdeck/archive/refs/heads/main.tar.gz"; then
    tar -xzf topdeck.tar.gz
    cd topdeck-main
    
    print_info "Installing dependencies..."
    python3 -m pip install --user -r requirements.txt
    
    print_info "Installing TopDeck..."
    python3 -m pip install --user .
    
    print_success "TopDeck installed successfully!"
    
    # Cleanup
    cd /
    rm -rf "$TEMP_DIR"
    
    echo
    print_info "You can now run TopDeck with: topdeck"
    print_info "Make sure ~/.local/bin is in your PATH"
    
else
    print_error "Failed to download TopDeck"
    exit 1
fi
