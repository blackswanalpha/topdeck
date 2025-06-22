# TopDeck - Linux Desktop System Monitor

<div align="center">
  <img src="img/topdeck_logo.png" alt="TopDeck Logo" width="120" height="120">

  **A comprehensive Linux desktop system monitoring application built with PyQt6**

  [![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
  [![PyQt6](https://img.shields.io/badge/PyQt6-6.5+-green.svg)](https://pypi.org/project/PyQt6/)
  [![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
  [![Platform](https://img.shields.io/badge/Platform-Linux-orange.svg)](https://www.linux.org/)

  [Features](#features) • [Installation](#installation) • [Usage](#usage) • [Documentation](#documentation) • [Contributing](#contributing)
</div>

---

## 🚀 Overview

TopDeck is a modern, feature-rich system monitoring application designed specifically for Linux desktop environments. It provides real-time monitoring of system resources, productivity tools, and an extensible plugin architecture, all wrapped in a clean and intuitive PyQt6 interface.

### 🎯 Key Highlights

- **Real-time System Monitoring**: CPU, memory, disk, network, sensors, and power management
- **Modern UI Design**: Clean, responsive interface with customizable themes and layouts
- **Productivity Suite**: Integrated notes system, file explorer, and device manager
- **Extensible Architecture**: Plugin framework for unlimited customization
- **Professional Quality**: Comprehensive error handling, logging, and testing

## ✨ Features

### 📊 System Monitoring
- **Disk Usage Monitoring**: Visual charts with historical data storage and trend analysis
- **Process Management**: Advanced task manager with CPU/memory usage tracking
- **Network Monitoring**: Real-time bandwidth monitoring with interface statistics
- **Hardware Sensors**: Temperature, fan speed, and voltage monitoring (requires lm-sensors)
- **Power Management**: Battery status, power profiles, and energy consumption tracking
- **System Overview**: Comprehensive dashboard with customizable widgets

### 🛠️ Productivity Tools
- **Notes System**: Rich-text notes with SQLite database storage and export capabilities
- **File Explorer**: Integrated file browser with preview functionality
- **Device Manager**: Hardware device information and management
- **Quick Actions**: Customizable command shortcuts for frequent tasks

### 🔧 Advanced Features
- **Plugin Framework**: Extensible architecture supporting third-party plugins
- **Alerts & Notifications**: Configurable threshold-based alerts with multiple notification channels
- **Data Persistence**: SQLite database for historical data and user preferences
- **Export Capabilities**: Generate reports in multiple formats (JSON, CSV, PDF)
- **Customizable Interface**: Multiple themes, layouts, and UI configurations
- **Splash Screen**: Professional animated startup screen with progress indicators

## 📋 System Requirements

### Minimum Requirements
- **Operating System**: Linux (Ubuntu 20.04+, Fedora 35+, openSUSE Leap 15.4+, or equivalent)
- **Python**: 3.8 or higher
- **Memory**: 512 MB RAM
- **Storage**: 100 MB available space
- **Display**: 1024x768 resolution

### Recommended Requirements
- **Python**: 3.10 or higher
- **Memory**: 1 GB RAM
- **Storage**: 500 MB available space
- **Display**: 1920x1080 resolution
- **Additional**: lm-sensors package for hardware monitoring

### Dependencies
- **PyQt6** (6.5.0+): GUI framework
- **psutil** (5.9.0+): System and process utilities
- **SQLAlchemy** (2.0.0+): Database ORM
- **pluggy** (1.0.0+): Plugin framework
- **pyudev** (0.24.0+): Device monitoring (optional)
- **notify2** (0.3.1+): Desktop notifications (optional)

## 🚀 Installation

### Option 1: Package Installation (Recommended)

Download and install the latest package for your distribution:

#### Ubuntu/Debian (.deb package)
```bash
# Download the latest .deb package
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck_1.0.0_amd64.deb

# Install the package
sudo dpkg -i topdeck_1.0.0_amd64.deb

# Install dependencies if needed
sudo apt-get install -f
```

#### Fedora/RHEL (.rpm package)
```bash
# Download the latest .rpm package
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0-1.x86_64.rpm

# Install the package
sudo rpm -i topdeck-1.0.0-1.x86_64.rpm

# Or using dnf
sudo dnf install topdeck-1.0.0-1.x86_64.rpm
```

#### Universal (.tar.gz package)
```bash
# Download the latest .tar.gz package
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-1.0.0.tar.gz

# Extract and install
tar -xzf topdeck-1.0.0.tar.gz
cd topdeck-1.0.0
sudo ./install.sh
```

### Option 2: Quick Install Script

Download and run the automated installation script:

```bash
# Download and run the installation script
curl -fsSL https://raw.githubusercontent.com/blackswanalpha/topdeck/main/install.sh | bash

# Or download first, then run
wget https://raw.githubusercontent.com/blackswanalpha/topdeck/main/install.sh
chmod +x install.sh
./install.sh
```

### Option 3: From Source

```bash
# Clone the repository
git clone https://github.com/blackswanalpha/topdeck.git
cd topdeck

# Install dependencies
pip install -r requirements.txt

# Install the application
pip install -e .

# Run post-installation configuration
topdeck config --setup
```

### Post-Installation Configuration

After installation, TopDeck provides a comprehensive configuration system:

#### Automatic Setup (Recommended)
```bash
# Run the interactive setup wizard
topdeck setup

# Or run automated configuration
topdeck config --auto-setup
```

#### Manual Configuration
```bash
# Check system status and requirements
topdeck status

# Run configuration utility
topdeck config

# Validate configuration
topdeck validate
```

#### Hardware Detection and Optimization
TopDeck automatically detects your hardware and optimizes settings:

```bash
# View detected hardware
topdeck config --hardware-info

# Setup hardware monitoring (sensors, GPU, etc.)
topdeck config --setup-hardware

# Configure system integration
topdeck config --setup-services
```

### System Integration

TopDeck integrates deeply with your Linux system:

1. **Service Installation**: Automatic systemd service setup for background monitoring
2. **Desktop Integration**: Menu entries, autostart, and system tray integration
3. **Hardware Access**: Proper permissions for sensor and hardware monitoring
4. **Theme Synchronization**: Automatic theme matching with your desktop environment

### Verification

Verify your installation with these tested commands:

```bash
# Check version and basic functionality
topdeck --version
# Expected output: TopDeck 1.0.0

# Check system status
topdeck status
# Shows TopDeck GUI status, configuration, services, and hardware

# Run system validation
topdeck validate

# View configuration status
topdeck config --status

# Test the GUI application (launches the interface)
topdeck

# Get help for any command
topdeck --help
topdeck config --help
topdeck setup --help
```

## 🎮 Usage

### Starting TopDeck

```bash
# Start the GUI application (default command)
topdeck

# Start the GUI application explicitly
topdeck launch

# Start with specific options
topdeck launch --minimized     # Start minimized to system tray
topdeck launch --background    # Start in background mode

# Show version information
topdeck --version

# Show comprehensive help
topdeck --help

# Show help for specific commands
topdeck launch --help
topdeck config --help
```

### Comprehensive Command Line Interface

TopDeck provides a powerful CLI system with multiple utilities:

#### Main Commands

```bash
# Launch the main GUI application (default)
topdeck

# Launch the GUI application explicitly
topdeck launch

# Launch with specific options
topdeck launch --minimized     # Start minimized to system tray
topdeck launch --background    # Start in background mode

# Run first-time setup wizard
topdeck setup

# Access configuration management
topdeck config

# Run system validation
topdeck validate

# Show system status
topdeck status

# Show version and help
topdeck --version
topdeck --help
```

#### Configuration Management

```bash
# Show current configuration
topdeck config show

# Set configuration values
topdeck config set monitoring.update_interval 1000
topdeck config set ui.theme dark

# Backup and restore
topdeck config backup create
topdeck config backup list
topdeck config backup restore backup_20231201

# Template management
topdeck config template list
topdeck config template apply "Gaming Setup"

# Import/export configuration
topdeck config export config.json
topdeck config import config.json

# Reset to defaults
topdeck config reset
```

#### System Setup and Validation

```bash
# Run automated system setup
topdeck config --auto-setup

# Setup specific components
topdeck config --setup-hardware
topdeck config --setup-services
topdeck config --setup-desktop

# Hardware detection
topdeck config --hardware-info
topdeck config --detect-sensors

# System validation
topdeck validate --comprehensive
topdeck validate --integration-tests
topdeck validate --report
```

#### Advanced CLI Tools

TopDeck includes specialized CLI utilities:

```bash
# Configuration CLI (advanced management)
topdeck-config-cli show
topdeck-config-cli set monitoring update_interval 1000

# Setup wizard (GUI-based first-run setup)
topdeck-setup-wizard

# Configuration GUI (visual configuration editor)
topdeck-config-gui

# System validator (comprehensive testing)
topdeck-config-validator --validation-only
topdeck-config-validator --integration-only
```

### Configuration System

TopDeck features a comprehensive configuration management system:

#### File Locations
- **User config**: `~/.config/topdeck/config.json`
- **User data**: `~/.local/share/topdeck/`
- **Cache and logs**: `~/.cache/topdeck/`
- **System scripts**: `~/.config/topdeck/scripts/`
- **Templates**: `~/.local/share/topdeck/templates/`
- **Backups**: `~/.local/share/topdeck/backups/`

#### Configuration Features
- **Automatic Validation**: All configuration changes are validated
- **Backup System**: Automatic backups before changes
- **Template Management**: Save and apply configuration templates
- **Migration Support**: Automatic configuration migration between versions
- **Import/Export**: Share configurations between systems
- **Hardware Detection**: Automatic optimization based on detected hardware

### Screenshots

<div align="center">
  <img src="docs/screenshots/main-dashboard.png" alt="Main Dashboard" width="600">
  <p><em>Main Dashboard with System Overview</em></p>

  <img src="docs/screenshots/disk-usage.png" alt="Disk Usage" width="600">
  <p><em>Disk Usage Monitoring with Historical Charts</em></p>
</div>

## 🔧 Troubleshooting

### Common Installation Issues

#### Package Installation Problems
```bash
# If .deb installation fails
sudo apt-get update
sudo apt-get install -f

# If .rpm installation fails
sudo dnf check
sudo dnf install python3-pyqt6

# Missing dependencies
sudo apt install python3-pip python3-venv  # Ubuntu/Debian
sudo dnf install python3-pip python3-virtualenv  # Fedora
```

#### Permission Issues
```bash
# Fix hardware access permissions
sudo usermod -a -G plugdev $USER
sudo usermod -a -G dialout $USER

# Reload groups (or log out/in)
newgrp plugdev

# Fix configuration directory permissions
sudo chown -R $USER:$USER ~/.config/topdeck
sudo chown -R $USER:$USER ~/.local/share/topdeck
```

#### Hardware Detection Issues
```bash
# Install and configure lm-sensors
sudo apt install lm-sensors  # Ubuntu/Debian
sudo dnf install lm_sensors  # Fedora

# Run sensor detection
sudo sensors-detect

# Test sensor access
sensors

# For GPU monitoring (NVIDIA)
sudo apt install nvidia-ml-py3

# Validate hardware detection
topdeck config --hardware-info
```

### Configuration Issues

#### Configuration Validation Errors
```bash
# Check configuration status
topdeck config --status

# Validate current configuration
topdeck validate

# Reset to defaults if corrupted
topdeck config reset

# Restore from backup
topdeck config backup list
topdeck config backup restore <backup-name>
```

#### Service Integration Problems
```bash
# Check systemd service status
systemctl --user status topdeck

# Reload systemd configuration
systemctl --user daemon-reload

# Enable/start service manually
systemctl --user enable topdeck.service
systemctl --user start topdeck.service

# Check service logs
journalctl --user -u topdeck -f
```

#### Desktop Integration Issues
```bash
# Reinstall desktop integration
topdeck config --setup-desktop

# Check desktop entry
ls ~/.local/share/applications/topdeck.desktop

# Verify autostart
ls ~/.config/autostart/topdeck.desktop

# Update desktop database
update-desktop-database ~/.local/share/applications
```

### Runtime Issues

#### Application Won't Start
```bash
# Check for missing dependencies
topdeck --version

# Check system requirements and status
topdeck status

# Validate installation
topdeck validate --comprehensive

# Test CLI functionality
topdeck --help
```

#### CLI Attribute Errors (Fixed in v1.0.0)
If you encounter `'Namespace' object has no attribute 'minimized'` or similar errors:

```bash
# This issue was resolved in TopDeck v1.0.0
# Update to the latest version:
topdeck --version  # Should show 1.0.0 or higher

# If you still see this error, reinstall TopDeck:
# 1. Uninstall current version
# 2. Download and install latest package
# 3. Verify with: topdeck --version
```

**Note**: This error occurred in earlier versions when the CLI dispatcher tried to access command-specific arguments that weren't available for all subcommands. The issue has been resolved with proper attribute checking.

#### Performance Issues
```bash
# Check system resources
topdeck status

# Reduce update frequency
topdeck config set monitoring.update_interval 5000

# Disable animations
topdeck config set ui.enable_animations false

# Disable resource-intensive features
topdeck config set monitoring.enable_sensors false
```

#### Database Issues
```bash
# Check database status
ls ~/.local/share/topdeck/databases/

# Reinitialize databases
topdeck config --reset-databases

# Check database permissions
chmod 644 ~/.local/share/topdeck/databases/*.db
```

### Getting Help

If you encounter issues not covered here:

1. **Check the logs**:
   ```bash
   tail -f ~/.cache/topdeck/logs/topdeck.log
   ```

2. **Run comprehensive validation**:
   ```bash
   topdeck validate --report
   ```

3. **Gather system information**:
   ```bash
   topdeck config --system-info > system-info.txt
   ```

4. **Report the issue** on [GitHub Issues](https://github.com/blackswanalpha/topdeck/issues) with:
   - System information
   - Error logs
   - Steps to reproduce
   - Expected vs actual behavior

## 📚 Documentation

- **[Complete Overview](docs/TOPDECK_COMPLETE_OVERVIEW.md)**: Comprehensive feature documentation
- **[Architecture Guide](docs/FOUNDATION_ARCHITECTURE.md)**: Technical architecture details
- **[Configuration Guide](docs/CONFIGURATION.md)**: Detailed configuration documentation
- **[Plugin Development](docs/PLUGIN_FRAMEWORK.md)**: Creating custom plugins
- **[API Reference](docs/api/)**: Complete API documentation
- **[User Guide](docs/user-guide/)**: Step-by-step usage instructions
- **[Troubleshooting](docs/TROUBLESHOOTING.md)**: Extended troubleshooting guide

## 🧪 Development

### Setting Up Development Environment

```bash
# Clone the repository
git clone https://github.com/blackswanalpha/topdeck.git
cd topdeck

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Linux/macOS

# Install development dependencies
pip install -r requirements.txt
pip install -e ".[dev]"

# Run tests
pytest

# Run with development settings
python src/main.py --debug
```

### Project Structure

```
TopDeck/
├── src/                          # Source code
│   ├── main.py                   # Application entry point
│   ├── core/                     # Core framework
│   │   ├── config_manager.py     # Configuration management
│   │   ├── logger.py             # Logging system
│   │   ├── service_manager.py    # Service lifecycle management
│   │   └── plugin_manager.py     # Plugin framework
│   ├── services/                 # Monitoring services
│   │   ├── disk_service.py       # Disk usage monitoring
│   │   ├── process_service.py    # Process management
│   │   ├── network_service.py    # Network monitoring
│   │   ├── sensor_service.py     # Hardware sensors
│   │   ├── power_service.py      # Power management
│   │   ├── notes_service.py      # Notes system
│   │   └── alert_service.py      # Alerts and notifications
│   ├── ui/                       # User interface
│   │   ├── main_window.py        # Main application window
│   │   ├── splash_screen.py      # Startup splash screen
│   │   ├── views/                # Feature-specific views
│   │   └── components/           # Reusable UI components
│   ├── models/                   # Data models
│   │   ├── database.py           # Database configuration
│   │   └── notes.py              # Notes data model
│   ├── config/                   # Configuration system
│   │   ├── topdeck_config.py     # Main configuration utility
│   │   ├── config_manager.py     # Configuration management
│   │   ├── config_cli.py         # CLI configuration interface
│   │   ├── config_gui.py         # GUI configuration interface
│   │   ├── config_validator.py   # Configuration validation
│   │   ├── setup_wizard.py       # First-run setup wizard
│   │   ├── hardware_setup.py     # Hardware detection and setup
│   │   ├── system_integration.py # System service integration
│   │   ├── system_scripts.py     # Integration script management
│   │   └── maintenance.py        # System maintenance tasks
│   └── resources/                # Assets and resources
│       ├── styles/               # CSS stylesheets
│       └── icons/                # Application icons
├── docs/                         # Documentation
├── tests/                        # Test suite
├── packaging/                    # Package building scripts
│   ├── deb/                      # Debian package configuration
│   ├── rpm/                      # RPM package configuration
│   └── scripts/                  # Installation and build scripts
├── topdeck                       # Main CLI dispatcher
├── topdeck-config               # Configuration utility
├── topdeck-config-cli           # CLI configuration interface
├── topdeck-config-gui           # GUI configuration interface
├── topdeck-setup-wizard         # First-run setup wizard
├── topdeck-config-validator     # Configuration validator
├── install.sh                   # Installation script
├── requirements.txt             # Python dependencies
├── setup.py                     # Package setup
├── pyproject.toml               # Modern Python packaging
└── README.md                    # This file
```

### Architecture Overview

TopDeck follows a modular, service-oriented architecture:

- **Core Layer**: Configuration, logging, service management, and plugin framework
- **Service Layer**: Independent monitoring services with standardized interfaces
- **UI Layer**: PyQt6-based interface with responsive design
- **Data Layer**: SQLite database with SQLAlchemy ORM
- **Plugin Layer**: Extensible architecture for third-party components

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test categories
pytest tests/test_services.py
pytest tests/test_ui.py

# Run tests with verbose output
pytest -v
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

### Building Packages

```bash
# Build all packages
python build_packages.py

# Build specific package type
python build_packages.py --type deb
python build_packages.py --type rpm
python build_packages.py --type tar.gz
```

## 🤝 Contributing

We welcome contributions from the community! Here's how you can help:

### Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally
3. **Create a feature branch** from `main`
4. **Make your changes** with appropriate tests
5. **Submit a pull request** with a clear description

### Contribution Guidelines

- **Code Style**: Follow PEP 8 and use Black for formatting
- **Testing**: Add tests for new features and bug fixes
- **Documentation**: Update documentation for user-facing changes
- **Commit Messages**: Use clear, descriptive commit messages
- **Pull Requests**: Include a detailed description of changes

### Development Workflow

```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Make changes and test
# ... your development work ...

# Run tests and quality checks
pytest
black src/ tests/
flake8 src/ tests/

# Commit changes
git add .
git commit -m "Add: your feature description"

# Push and create pull request
git push origin feature/your-feature-name
```

### Reporting Issues

- **Bug Reports**: Use the bug report template with detailed reproduction steps
- **Feature Requests**: Describe the use case and expected behavior
- **Security Issues**: Report privately to the maintainers

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **PyQt6**: For the excellent GUI framework
- **psutil**: For comprehensive system monitoring capabilities
- **SQLAlchemy**: For robust database ORM
- **Linux Community**: For the open-source ecosystem that makes this possible

## 📞 Support

- **Documentation**: [docs/](docs/)
- **Issues**: [GitHub Issues](https://github.com/blackswanalpha/topdeck/issues)
- **Discussions**: [GitHub Discussions](https://github.com/blackswanalpha/topdeck/discussions)
- **Website**: [TopDeck Project Site](https://blackswanalpha.github.io/topdeck)

## 🗺️ Roadmap

### Current Version (1.0.0)
- ✅ Complete system monitoring suite
- ✅ Modern PyQt6 interface
- ✅ Plugin framework
- ✅ Notes and productivity tools

### Upcoming Features
- 🔄 Web-based remote monitoring
- 🔄 Mobile companion app
- 🔄 Advanced analytics and ML insights
- 🔄 Cloud synchronization
- 🔄 Multi-system management

---

<div align="center">
  <p>Made with ❤️ for the Linux community</p>
  <p>
    <a href="https://github.com/blackswanalpha/topdeck">GitHub</a> •
    <a href="https://blackswanalpha.github.io/topdeck">Website</a> •
    <a href="docs/">Documentation</a>
  </p>
</div>
