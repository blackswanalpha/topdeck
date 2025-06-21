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

### Option 1: Quick Install (Recommended)

Download and run the installation script:

```bash
# Download the latest release
wget https://github.com/blackswanalpha/topdeck/releases/latest/download/topdeck-install.sh

# Make executable and run
chmod +x topdeck-install.sh
./topdeck-install.sh
```

### Option 2: Package Installation

Download the latest `.tar.gz` package from [Releases](https://github.com/blackswanalpha/topdeck/releases):

```bash
# Extract the package
tar -xzf topdeck-1.0.0.tar.gz
cd topdeck-1.0.0

# Install using pip
pip install .

# Or install system-wide
sudo pip install .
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
```

### Post-Installation Setup

1. **Install optional system packages** (for enhanced functionality):
   ```bash
   # Ubuntu/Debian
   sudo apt install lm-sensors

   # Fedora/RHEL
   sudo dnf install lm_sensors

   # openSUSE
   sudo zypper install sensors
   ```

2. **Initialize sensors** (if installed):
   ```bash
   sudo sensors-detect
   ```

3. **Verify installation**:
   ```bash
   topdeck --version
   ```

## 🎮 Usage

### Starting TopDeck

```bash
# Start the GUI application
topdeck

# Start with debug logging
topdeck --debug

# Start minimized to system tray
topdeck --minimized

# Show help
topdeck --help
```

### Command Line Interface

TopDeck also provides a CLI for automation and scripting:

```bash
# Export system information
topdeck-cli --export json --output system-info.json

# Monitor specific metrics
topdeck-cli --monitor cpu,memory --interval 5

# Generate reports
topdeck-cli --report disk-usage --format pdf
```

### Configuration

TopDeck stores configuration in standard Linux locations:

- **User config**: `~/.config/topdeck/config.json`
- **System config**: `/etc/topdeck/config.json`
- **User data**: `~/.local/share/topdeck/`
- **Logs**: `~/.cache/topdeck/logs/`

### Screenshots

<div align="center">
  <img src="docs/screenshots/main-dashboard.png" alt="Main Dashboard" width="600">
  <p><em>Main Dashboard with System Overview</em></p>

  <img src="docs/screenshots/disk-usage.png" alt="Disk Usage" width="600">
  <p><em>Disk Usage Monitoring with Historical Charts</em></p>
</div>

## 📚 Documentation

- **[Complete Overview](docs/TOPDECK_COMPLETE_OVERVIEW.md)**: Comprehensive feature documentation
- **[Architecture Guide](docs/FOUNDATION_ARCHITECTURE.md)**: Technical architecture details
- **[Plugin Development](docs/PLUGIN_FRAMEWORK.md)**: Creating custom plugins
- **[API Reference](docs/api/)**: Complete API documentation
- **[User Guide](docs/user-guide/)**: Step-by-step usage instructions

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
│   └── resources/                # Assets and resources
│       ├── styles/               # CSS stylesheets
│       └── icons/                # Application icons
├── docs/                         # Documentation
├── tests/                        # Test suite
├── config/                       # Configuration files
├── packaging/                    # Package building scripts
├── requirements.txt              # Python dependencies
├── setup.py                      # Package setup
└── README.md                     # This file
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
