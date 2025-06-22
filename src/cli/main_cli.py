#!/usr/bin/env python3
"""
TopDeck Main CLI Dispatcher
Unified command-line interface for all TopDeck functionality
"""

import sys
import os
import argparse
import subprocess
from pathlib import Path
from typing import List, Optional

# Version information
__version__ = "1.0.0"

class TopDeckCLI:
    """Main CLI dispatcher for TopDeck"""
    
    def __init__(self):
        self.script_dir = Path(__file__).parent.parent.parent
        self.src_dir = self.script_dir / 'src'
        
        # Add src to Python path
        sys.path.insert(0, str(self.src_dir))
    
    def create_parser(self) -> argparse.ArgumentParser:
        """Create the main argument parser"""
        parser = argparse.ArgumentParser(
            prog='topdeck',
            description='TopDeck - Linux Desktop System Monitor',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  topdeck                    # Launch the GUI application
  topdeck launch             # Launch the GUI application
  topdeck --version          # Show version information
  topdeck config             # Access configuration management
  topdeck setup              # Run first-time setup wizard
  topdeck validate           # Run system validation
  topdeck status             # Show system status

For more help on specific commands, use:
  topdeck <command> --help

Visit https://github.com/blackswanalpha/topdeck for documentation.
            """
        )
        
        # Global options
        parser.add_argument('--version', action='version', version=f'TopDeck {__version__}')
        parser.add_argument('--debug', action='store_true', help='Enable debug logging')
        parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose output')
        
        # Subcommands
        subparsers = parser.add_subparsers(dest='command', help='Available commands')
        
        # Launch command (default)
        launch_parser = subparsers.add_parser('launch', help='Launch the TopDeck GUI application')
        launch_parser.add_argument('--minimized', action='store_true', help='Start minimized to system tray')
        launch_parser.add_argument('--background', action='store_true', help='Start in background mode')
        
        # Config command
        config_parser = subparsers.add_parser('config', help='Configuration management')
        config_parser.add_argument('--status', action='store_true', help='Show configuration status')
        config_parser.add_argument('--auto-setup', action='store_true', help='Run automated setup')
        config_parser.add_argument('--setup-hardware', action='store_true', help='Setup hardware monitoring')
        config_parser.add_argument('--setup-services', action='store_true', help='Setup system services')
        config_parser.add_argument('--setup-desktop', action='store_true', help='Setup desktop integration')
        config_parser.add_argument('--hardware-info', action='store_true', help='Show hardware information')
        config_parser.add_argument('--system-info', action='store_true', help='Show system information')
        config_parser.add_argument('--test', action='store_true', help='Test configuration components')
        config_parser.add_argument('--reset-databases', action='store_true', help='Reset databases')
        
        # Setup command
        setup_parser = subparsers.add_parser('setup', help='Run first-time setup wizard')
        setup_parser.add_argument('--gui', action='store_true', help='Use GUI setup wizard')
        setup_parser.add_argument('--auto', action='store_true', help='Run automated setup')
        
        # Validate command
        validate_parser = subparsers.add_parser('validate', help='Run system validation')
        validate_parser.add_argument('--comprehensive', action='store_true', help='Run comprehensive validation')
        validate_parser.add_argument('--integration-tests', action='store_true', help='Run integration tests')
        validate_parser.add_argument('--report', action='store_true', help='Generate detailed report')
        
        # Status command
        status_parser = subparsers.add_parser('status', help='Show system status')
        status_parser.add_argument('--services', action='store_true', help='Show service status')
        status_parser.add_argument('--hardware', action='store_true', help='Show hardware status')
        status_parser.add_argument('--config', action='store_true', help='Show configuration status')
        
        return parser
    
    def launch_gui(self, args) -> int:
        """Launch the TopDeck GUI application"""
        try:
            main_script = self.src_dir / 'main.py'
            if not main_script.exists():
                print("Error: TopDeck main application not found")
                return 1

            cmd = [sys.executable, str(main_script)]

            if hasattr(args, 'debug') and args.debug:
                cmd.append('--debug')
            if hasattr(args, 'minimized') and args.minimized:
                cmd.append('--minimized')
            if hasattr(args, 'background') and args.background:
                cmd.append('--background')

            # Launch the GUI application
            result = subprocess.run(cmd)
            return result.returncode

        except Exception as e:
            print(f"Error launching TopDeck: {e}")
            return 1
    
    def run_config(self, args) -> int:
        """Run configuration management"""
        try:
            config_script = self.script_dir / 'topdeck-config'
            if not config_script.exists():
                print("Error: Configuration utility not found")
                return 1
            
            cmd = [str(config_script)]

            if hasattr(args, 'status') and args.status:
                cmd.append('--status')
            elif hasattr(args, 'auto_setup') and args.auto_setup:
                cmd.append('--auto-setup')
            elif hasattr(args, 'setup_hardware') and args.setup_hardware:
                cmd.append('--setup-hardware')
            elif hasattr(args, 'setup_services') and args.setup_services:
                cmd.append('--setup-services')
            elif hasattr(args, 'setup_desktop') and args.setup_desktop:
                cmd.append('--setup-desktop')
            elif hasattr(args, 'hardware_info') and args.hardware_info:
                cmd.append('--hardware-info')
            elif hasattr(args, 'system_info') and args.system_info:
                cmd.append('--system-info')
            elif hasattr(args, 'test') and args.test:
                cmd.append('--test')
            elif hasattr(args, 'reset_databases') and args.reset_databases:
                cmd.append('--reset-databases')
            else:
                # Default: show status
                cmd.append('--status')

            if hasattr(args, 'verbose') and args.verbose:
                cmd.append('--verbose')
            
            result = subprocess.run(cmd)
            return result.returncode
            
        except Exception as e:
            print(f"Error running configuration: {e}")
            return 1
    
    def run_setup(self, args) -> int:
        """Run setup wizard"""
        try:
            if hasattr(args, 'gui') and args.gui:
                setup_script = self.script_dir / 'topdeck-setup-wizard'
                if not setup_script.exists():
                    print("Error: Setup wizard not found")
                    return 1

                result = subprocess.run([str(setup_script)])
                return result.returncode
            else:
                # Use CLI setup
                config_script = self.script_dir / 'topdeck-config'
                if not config_script.exists():
                    print("Error: Configuration utility not found")
                    return 1

                cmd = [str(config_script)]
                if hasattr(args, 'auto') and args.auto:
                    cmd.append('--auto-setup')
                else:
                    cmd.append('--setup')

                result = subprocess.run(cmd)
                return result.returncode
                
        except Exception as e:
            print(f"Error running setup: {e}")
            return 1
    
    def run_validate(self, args) -> int:
        """Run system validation"""
        try:
            validator_script = self.script_dir / 'topdeck-config-validator'
            if not validator_script.exists():
                print("Error: Configuration validator not found")
                return 1
            
            cmd = [str(validator_script)]

            if hasattr(args, 'comprehensive') and args.comprehensive:
                cmd.append('--validation-only')
            elif hasattr(args, 'integration_tests') and args.integration_tests:
                cmd.append('--integration-only')

            if hasattr(args, 'report') and args.report:
                cmd.append('--report')

            if hasattr(args, 'verbose') and args.verbose:
                cmd.append('--verbose')
            
            result = subprocess.run(cmd)
            return result.returncode
            
        except Exception as e:
            print(f"Error running validation: {e}")
            return 1
    
    def show_status(self, args) -> int:
        """Show system status"""
        try:
            print("TopDeck System Status")
            print("=" * 40)
            
            # Check if TopDeck is running
            try:
                result = subprocess.run(['pgrep', '-f', 'topdeck'], capture_output=True)
                if result.returncode == 0:
                    print("✅ TopDeck GUI: Running")
                else:
                    print("❌ TopDeck GUI: Not running")
            except:
                print("❓ TopDeck GUI: Status unknown")
            
            # Check configuration
            show_config = (hasattr(args, 'config') and args.config) or not any([
                hasattr(args, 'services') and args.services,
                hasattr(args, 'hardware') and args.hardware
            ])

            if show_config:
                config_script = self.script_dir / 'topdeck-config'
                if config_script.exists():
                    result = subprocess.run([str(config_script), '--status'],
                                          capture_output=True, text=True)
                    if result.returncode == 0:
                        print("\n📋 Configuration Status:")
                        print(result.stdout)
                    else:
                        print("❌ Configuration: Error checking status")
                else:
                    print("❌ Configuration utility not found")

            # Check services
            show_services = (hasattr(args, 'services') and args.services) or not any([
                hasattr(args, 'config') and args.config,
                hasattr(args, 'hardware') and args.hardware
            ])

            if show_services:
                print("\n⚙️ Service Status:")
                try:
                    result = subprocess.run(['systemctl', '--user', 'is-active', 'topdeck'],
                                          capture_output=True, text=True)
                    if result.returncode == 0:
                        print("✅ TopDeck service: Active")
                    else:
                        print("❌ TopDeck service: Inactive")
                except:
                    print("❓ TopDeck service: Status unknown")

            # Check hardware
            show_hardware = (hasattr(args, 'hardware') and args.hardware) or not any([
                hasattr(args, 'config') and args.config,
                hasattr(args, 'services') and args.services
            ])

            if show_hardware:
                print("\n🖥️ Hardware Status:")
                try:
                    # Check sensors
                    result = subprocess.run(['sensors'], capture_output=True, text=True)
                    if result.returncode == 0:
                        print("✅ Hardware sensors: Available")
                    else:
                        print("❌ Hardware sensors: Not available")
                except:
                    print("❓ Hardware sensors: Status unknown")
            
            return 0
            
        except Exception as e:
            print(f"Error checking status: {e}")
            return 1
    
    def run(self, args: Optional[List[str]] = None) -> int:
        """Main entry point"""
        parser = self.create_parser()
        parsed_args = parser.parse_args(args)
        
        # Set up logging level
        if hasattr(parsed_args, 'debug') and parsed_args.debug:
            os.environ['TOPDECK_DEBUG'] = '1'
        if hasattr(parsed_args, 'verbose') and parsed_args.verbose:
            os.environ['TOPDECK_VERBOSE'] = '1'
        
        # Handle commands
        if parsed_args.command == 'launch':
            return self.launch_gui(parsed_args)
        elif parsed_args.command == 'config':
            return self.run_config(parsed_args)
        elif parsed_args.command == 'setup':
            return self.run_setup(parsed_args)
        elif parsed_args.command == 'validate':
            return self.run_validate(parsed_args)
        elif parsed_args.command == 'status':
            return self.show_status(parsed_args)
        else:
            # Default: launch GUI
            return self.launch_gui(parsed_args)


def main():
    """Main entry point for the CLI"""
    cli = TopDeckCLI()
    return cli.run()


if __name__ == '__main__':
    sys.exit(main())
