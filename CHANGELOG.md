# Changelog

All notable changes to TopDeck will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-01-15

### Added
- Complete system monitoring suite with real-time data collection
- Modern PyQt6 user interface with responsive design
- Disk usage monitoring with historical data storage and trend analysis
- Process management with advanced task manager functionality
- Network monitoring with real-time bandwidth tracking
- Hardware sensor monitoring (temperature, fan speed, voltage)
- Power management with battery status and energy consumption tracking
- Comprehensive notes system with SQLite database storage
- File explorer with integrated preview functionality
- Device manager for hardware information and management
- Quick actions system for customizable command shortcuts
- Plugin framework for extensible third-party components
- Alerts and notifications with configurable threshold-based rules
- Dashboard with customizable widgets and multiple layouts
- Settings management with hierarchical configuration system
- Professional splash screen with animated loading progress
- Export capabilities for reports in multiple formats (JSON, CSV, PDF)
- Comprehensive error handling and logging system
- Complete test suite with unit and integration tests
- Professional documentation and user guides
- **Comprehensive CLI System**: Unified command-line interface with all subcommands
- **Post-Installation Configuration**: Automated setup and configuration system
- **Package Distribution**: .deb, .rpm, and universal .tar.gz packages
- **Hardware Detection**: Automatic hardware detection and optimization
- **System Integration**: Desktop environment integration and systemd services

### Fixed
- **Critical CLI Fix**: Resolved `'Namespace' object has no attribute 'minimized'` error
  - **Issue**: CLI dispatcher tried to access command-specific arguments not available for all subcommands
  - **Root Cause**: Missing attribute checks in CLI argument parsing
  - **Solution**: Added proper `hasattr()` checks throughout CLI dispatcher
  - **Impact**: All CLI commands now work reliably without attribute errors
  - **Status**: ✅ Completely resolved in v1.0.0
- Enhanced CLI validation in package installation scripts
- Improved error handling in configuration management
- Fixed hardware detection edge cases
- Resolved desktop integration issues on various distributions

### Changed
- Updated README.md with accurate, tested CLI command examples
- Enhanced installation verification with comprehensive CLI testing
- Improved troubleshooting documentation with CLI fixes
- Updated landing page to showcase working CLI system
- Revised package post-installation scripts with CLI validation
- Enhanced universal installer with CLI verification steps

### Features
- **System Monitoring**: CPU, memory, disk, network, sensors, power, processes
- **Productivity Tools**: Notes, file explorer, device manager, quick actions
- **Advanced Features**: Plugin system, alerts, data persistence, export capabilities
- **Modern UI**: Clean interface with themes, layouts, and customization options
- **Professional Quality**: Robust error handling, logging, testing, and documentation

### Technical Details
- Built with PyQt6 for modern GUI framework
- Uses psutil for comprehensive system monitoring
- SQLAlchemy ORM for database operations
- Plugin framework with pluggy for extensibility
- Comprehensive configuration management system
- Service-oriented architecture with modular design
- Real-time data collection and processing
- Cross-platform compatibility (Linux focus)

### Installation
- Multiple installation methods: script, pip, package managers
- Support for Ubuntu/Debian, Fedora/RHEL, openSUSE, Arch Linux
- Automated dependency management and system setup
- Desktop integration with application menu and icons

### Documentation
- Complete user guide and API documentation
- Developer documentation for plugin creation
- Architecture guide for technical understanding
- Installation and configuration instructions
- Comprehensive CLI documentation with working examples
- Troubleshooting guide including CLI fixes

### CLI Commands Reference (✅ All Verified Working)

#### Main Commands
```bash
topdeck                    # Launch GUI application (default)
topdeck launch             # Launch GUI application explicitly
topdeck launch --minimized # Start minimized to system tray
topdeck launch --background # Start in background mode
topdeck --version          # Show version information
topdeck --help             # Show comprehensive help
topdeck config             # Configuration management
topdeck config --status    # Show configuration status
topdeck setup              # First-time setup wizard
topdeck validate           # System validation
topdeck status             # System status and health check
```

#### Configuration Utilities
```bash
topdeck-config             # Post-installation configuration
topdeck-config-cli         # CLI configuration interface
topdeck-config-gui         # GUI configuration editor
topdeck-setup-wizard       # Interactive setup wizard
topdeck-config-validator   # Configuration validation
```

#### Installation Verification
```bash
# Verify installation after package installation
topdeck --version          # Expected: TopDeck 1.0.0
topdeck status             # Shows comprehensive system status
topdeck --help             # Shows all available commands
```

## [Unreleased]

### Planned Features
- Web-based remote monitoring interface
- Mobile companion application
- Advanced analytics and machine learning insights
- Cloud synchronization capabilities
- Multi-system management dashboard
- Enhanced plugin marketplace
- Advanced reporting and visualization
- Performance optimization and caching
- Additional notification channels
- Extended hardware support
