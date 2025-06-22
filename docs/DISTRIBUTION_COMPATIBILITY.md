# TopDeck Distribution Compatibility Guide

This guide provides detailed information about TopDeck compatibility with major Linux distributions, installation methods, and distribution-specific considerations.

## 📋 Supported Distributions

### ✅ Fully Tested and Supported

#### Ubuntu
- **Versions**: 20.04 LTS, 22.04 LTS, 23.04, 23.10
- **Package**: `.deb` package available
- **Installation**: 
  ```bash
  wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck_1.0.0_amd64.deb
  sudo dpkg -i topdeck_1.0.0_amd64.deb
  sudo apt-get install -f  # Install dependencies if needed
  ```
- **Dependencies**: `python3-pyqt6`, `python3-psutil`, `lm-sensors`
- **Notes**: Full desktop integration with GNOME and Unity

#### Debian
- **Versions**: 11 (Bullseye), 12 (Bookworm)
- **Package**: `.deb` package available
- **Installation**: Same as Ubuntu
- **Dependencies**: Same as Ubuntu
- **Notes**: Excellent compatibility with all Debian desktop environments

#### Fedora
- **Versions**: 37, 38, 39
- **Package**: `.rpm` package available
- **Installation**:
  ```bash
  wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0-1.x86_64.rpm
  sudo dnf install topdeck-1.0.0-1.x86_64.rpm
  ```
- **Dependencies**: `python3-pyqt6`, `python3-psutil`, `lm_sensors`
- **Notes**: Native integration with GNOME and KDE

#### RHEL/CentOS
- **Versions**: 8, 9
- **Package**: `.rpm` package available
- **Installation**: Same as Fedora (use `yum` on older versions)
- **Dependencies**: May require EPEL repository for some packages
- **Notes**: Enterprise-ready with full systemd integration

#### openSUSE
- **Versions**: Leap 15.4+, Tumbleweed
- **Package**: `.rpm` package available
- **Installation**:
  ```bash
  wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0-1.x86_64.rpm
  sudo zypper install topdeck-1.0.0-1.x86_64.rpm
  ```
- **Dependencies**: `python3-qt6`, `python3-psutil`, `sensors`
- **Notes**: Excellent KDE Plasma integration

#### Arch Linux
- **Versions**: Current rolling release
- **Package**: Universal `.tar.gz` package
- **Installation**:
  ```bash
  # Using universal installer
  curl -fsSL https://raw.githubusercontent.com/blackswanalpha/topdeck/main/install.sh | bash
  
  # Or manual installation
  wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0.tar.gz
  tar -xzf topdeck-1.0.0.tar.gz
  cd topdeck-1.0.0
  sudo ./install.sh
  ```
- **Dependencies**: `python-pyqt6`, `python-psutil`, `lm_sensors`
- **Notes**: Install dependencies with `pacman -S python-pyqt6 python-psutil lm_sensors`

#### Manjaro
- **Versions**: Current stable release
- **Package**: Universal `.tar.gz` package
- **Installation**: Same as Arch Linux
- **Dependencies**: Same as Arch Linux
- **Notes**: Full compatibility with all Manjaro desktop environments

### 🔶 Compatible (Community Tested)

#### Linux Mint
- **Versions**: 20.x, 21.x
- **Package**: `.deb` package (Ubuntu-based)
- **Installation**: Same as Ubuntu
- **Notes**: Excellent Cinnamon desktop integration

#### Pop!_OS
- **Versions**: 20.04, 22.04
- **Package**: `.deb` package (Ubuntu-based)
- **Installation**: Same as Ubuntu
- **Notes**: Full GNOME integration with Pop Shell support

#### Elementary OS
- **Versions**: 6.x, 7.x
- **Package**: `.deb` package (Ubuntu-based)
- **Installation**: Same as Ubuntu
- **Notes**: Integrates well with Pantheon desktop

#### Zorin OS
- **Versions**: 16.x, 17.x
- **Package**: `.deb` package (Ubuntu-based)
- **Installation**: Same as Ubuntu
- **Notes**: Compatible with Zorin desktop customizations

#### MX Linux
- **Versions**: 21.x, 23.x
- **Package**: `.deb` package (Debian-based)
- **Installation**: Same as Debian
- **Notes**: Works well with XFCE and KDE variants

#### Solus
- **Versions**: Current release
- **Package**: Universal `.tar.gz` package
- **Installation**: Use universal installer
- **Dependencies**: Install via `eopkg`: `sudo eopkg install python3-qt6 python3-psutil`
- **Notes**: Budgie desktop integration

### 🔶 Should Work (Untested)

#### CentOS Stream
- **Package**: `.rpm` package
- **Installation**: Same as RHEL
- **Notes**: Should work like RHEL 9

#### Rocky Linux
- **Package**: `.rpm` package
- **Installation**: Same as RHEL
- **Notes**: RHEL-compatible

#### AlmaLinux
- **Package**: `.rpm` package
- **Installation**: Same as RHEL
- **Notes**: RHEL-compatible

#### Gentoo
- **Package**: Universal `.tar.gz` package
- **Installation**: Manual compilation may be required
- **Notes**: Ensure PyQt6 and dependencies are compiled with Qt6 support

#### Void Linux
- **Package**: Universal `.tar.gz` package
- **Installation**: Use universal installer
- **Dependencies**: `python3-PyQt6`, `python3-psutil`

## 🏗️ Installation Methods by Distribution

### Package Manager Installation

#### APT-based (Ubuntu, Debian, Mint, etc.)
```bash
# Download and install .deb package
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck_1.0.0_amd64.deb
sudo dpkg -i topdeck_1.0.0_amd64.deb
sudo apt-get install -f

# Install optional dependencies
sudo apt install lm-sensors python3-psutil
```

#### DNF/YUM-based (Fedora, RHEL, CentOS)
```bash
# Download and install .rpm package
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0-1.x86_64.rpm
sudo dnf install topdeck-1.0.0-1.x86_64.rpm

# Install optional dependencies
sudo dnf install lm_sensors python3-psutil
```

#### Zypper-based (openSUSE)
```bash
# Download and install .rpm package
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0-1.x86_64.rpm
sudo zypper install topdeck-1.0.0-1.x86_64.rpm

# Install optional dependencies
sudo zypper install sensors python3-psutil
```

#### Pacman-based (Arch, Manjaro)
```bash
# Install dependencies first
sudo pacman -S python-pyqt6 python-psutil lm_sensors

# Use universal installer
curl -fsSL https://raw.githubusercontent.com/blackswanalpha/topdeck/main/install.sh | bash
```

### Universal Installation

For distributions without specific packages:

```bash
# Automated installation
curl -fsSL https://raw.githubusercontent.com/blackswanalpha/topdeck/main/install.sh | bash

# Manual installation
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0.tar.gz
tar -xzf topdeck-1.0.0.tar.gz
cd topdeck-1.0.0
sudo ./install.sh
```

## 🖥️ Desktop Environment Compatibility

### GNOME
- **Status**: ✅ Fully Supported
- **Features**: System tray, notifications, theme integration
- **Autostart**: Automatic desktop session integration
- **Notes**: Works with GNOME Shell extensions

### KDE Plasma
- **Status**: ✅ Fully Supported
- **Features**: System tray, notifications, theme integration
- **Autostart**: KDE autostart integration
- **Notes**: Native Qt6 application, excellent integration

### XFCE
- **Status**: ✅ Fully Supported
- **Features**: System tray, notifications, theme integration
- **Autostart**: XFCE session autostart
- **Notes**: Lightweight and efficient

### MATE
- **Status**: ✅ Supported
- **Features**: System tray, notifications
- **Autostart**: MATE session integration
- **Notes**: Traditional desktop experience

### Cinnamon
- **Status**: ✅ Supported
- **Features**: System tray, notifications, theme integration
- **Autostart**: Cinnamon session integration
- **Notes**: Excellent Linux Mint integration

### LXQt
- **Status**: ✅ Supported
- **Features**: System tray, notifications
- **Autostart**: LXQt session integration
- **Notes**: Lightweight Qt-based desktop

### Budgie
- **Status**: 🔶 Compatible
- **Features**: System tray, notifications
- **Autostart**: Budgie session integration
- **Notes**: Modern desktop environment

### i3/Sway
- **Status**: 🔶 Compatible
- **Features**: Window management, notifications
- **Autostart**: Manual configuration required
- **Notes**: Tiling window manager support

## 🔧 Distribution-Specific Configuration

### Ubuntu/Debian
```bash
# Post-installation setup
topdeck setup

# Add user to hardware access groups
sudo usermod -a -G plugdev $USER

# Enable sensors (if not auto-detected)
sudo sensors-detect
```

### Fedora/RHEL
```bash
# Post-installation setup
topdeck setup

# SELinux considerations (if enabled)
sudo setsebool -P allow_execheap 1

# Enable sensors
sudo sensors-detect
```

### Arch Linux
```bash
# Post-installation setup
topdeck setup

# Enable sensors service
sudo systemctl enable lm_sensors
sudo sensors-detect
```

### openSUSE
```bash
# Post-installation setup
topdeck setup

# Enable sensors
sudo sensors-detect
sudo systemctl enable sensord
```

## 🐛 Distribution-Specific Issues

### Known Issues

#### Ubuntu 20.04
- **Issue**: PyQt6 may not be available in default repositories
- **Solution**: Use PPA or install via pip: `pip3 install PyQt6`

#### RHEL 8
- **Issue**: Some Python packages require EPEL
- **Solution**: Enable EPEL: `sudo dnf install epel-release`

#### Arch Linux
- **Issue**: Rolling release may have newer dependencies
- **Solution**: Use AUR packages or universal installer

### Troubleshooting

#### Missing Dependencies
```bash
# Check missing dependencies
topdeck validate

# Install missing packages (distribution-specific)
# Ubuntu/Debian
sudo apt install python3-pyqt6 python3-psutil lm-sensors

# Fedora/RHEL
sudo dnf install python3-pyqt6 python3-psutil lm_sensors

# Arch Linux
sudo pacman -S python-pyqt6 python-psutil lm_sensors
```

#### Permission Issues
```bash
# Fix hardware access permissions
sudo usermod -a -G plugdev $USER
sudo usermod -a -G dialout $USER

# Reload groups (or log out/in)
newgrp plugdev
```

#### Service Issues
```bash
# Check service status
systemctl --user status topdeck

# Restart service
systemctl --user restart topdeck

# Check logs
journalctl --user -u topdeck -f
```

### CLI Verification and Troubleshooting

#### ✅ Verified Working Commands (v1.0.0+)
All these commands have been tested and verified to work correctly:

```bash
# Basic verification
topdeck --version          # Expected: TopDeck 1.0.0
topdeck --help             # Shows comprehensive help
topdeck status             # Shows system status

# Main functionality
topdeck                    # Launch GUI (default command)
topdeck launch             # Launch GUI explicitly
topdeck launch --minimized # Start minimized
topdeck launch --background # Start in background

# Configuration and setup
topdeck config             # Configuration management
topdeck config --status    # Show configuration status
topdeck setup              # Run setup wizard
topdeck validate           # System validation

# All utilities working
topdeck-config --help      # Configuration utility
topdeck-config-cli --help  # CLI configuration
topdeck-setup-wizard       # Setup wizard
```

#### 🔧 CLI Fixes (v1.0.0)
**Fixed**: `'Namespace' object has no attribute 'minimized'` error

- **Issue**: CLI dispatcher tried to access command-specific arguments that weren't available for all subcommands
- **Solution**: Added proper `hasattr()` checks throughout the CLI dispatcher
- **Status**: ✅ Completely resolved in v1.0.0

If you encounter this error:
1. Verify version: `topdeck --version` (should be 1.0.0+)
2. Reinstall if needed using latest package
3. Test with: `topdeck --help`

#### Installation Verification
After installing TopDeck on any distribution:

```bash
# Step 1: Verify CLI is available
which topdeck              # Should show path to topdeck command

# Step 2: Test basic functionality
topdeck --version          # Should show: TopDeck 1.0.0
topdeck --help             # Should show help without errors

# Step 3: Check system status
topdeck status             # Should show system information

# Step 4: Validate installation
topdeck validate           # Should run validation checks
```

## 📞 Support

For distribution-specific issues:

1. **Check the troubleshooting section** in this document
2. **Run system validation**: `topdeck validate --comprehensive`
3. **Check logs**: `tail -f ~/.cache/topdeck/logs/topdeck.log`
4. **Report issues**: [GitHub Issues](https://github.com/blackswanalpha/topdeck/issues)

Include the following information when reporting issues:
- Distribution name and version
- Desktop environment
- Installation method used
- Error messages and logs
- Output of `topdeck validate --report`
