#!/usr/bin/env python3
"""Demonstration script for TopDeck service foundation."""

import sys
import time
import signal
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from core.logger import get_logger
from core.config_manager import config
from core.service_manager import get_service_manager
from services.example_service import register_example_services


class FoundationDemo:
    """Demonstration of TopDeck foundation components."""
    
    def __init__(self):
        """Initialize demonstration."""
        self.app = None
        self.running = True
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print(f"\nReceived signal {signum}, shutting down...")
        self.running = False
        if self.app:
            self.app.quit()
    
    def setup_logging(self):
        """Setup and demonstrate logging system."""
        print("=== Setting up Logging System ===")

        # Get logger for demo
        logger = get_logger("demo")

        # Demonstrate different log levels
        logger.debug("This is a debug message")
        logger.info("This is an info message")
        logger.warning("This is a warning message")
        logger.error("This is an error message")

        print("✓ Logging system setup complete\n")
        return logger
    
    def setup_configuration(self):
        """Setup and demonstrate configuration system."""
        print("=== Setting up Configuration System ===")

        # Demonstrate configuration operations
        config.set('demo.name', 'TopDeck Foundation Demo')
        config.set('demo.version', '1.0.0')
        config.set('demo.features.logging', True)
        config.set('demo.features.services', True)
        config.set('demo.settings.update_interval', 2.0)

        # Show configuration retrieval
        name = config.get('demo.name')
        version = config.get('demo.version')
        interval = config.get('demo.settings.update_interval')

        print(f"Application: {name} v{version}")
        print(f"Update interval: {interval}s")

        # Save configuration
        config.save()

        print("✓ Configuration system setup complete\n")
        return config
    
    def setup_services(self, logger):
        """Setup and demonstrate service system."""
        print("=== Setting up Service System ===")
        
        # Get service manager
        manager = get_service_manager()
        
        # Register example services
        if register_example_services():
            logger.info("Example services registered successfully")
        else:
            logger.error("Failed to register example services")
            return None
        
        # Show registered services
        services = manager.list_services()
        print(f"Registered services: {services}")
        
        # Start all services
        print("Starting services...")
        if manager.start_all_services():
            logger.info("All services started successfully")
        else:
            logger.error("Failed to start some services")
            return None
        
        # Show service status
        status = manager.get_service_status()
        print(f"Service status: {status['running_services']}/{status['total_services']} running")
        
        print("✓ Service system setup complete\n")
        return manager
    
    def demonstrate_runtime(self, logger, config, manager):
        """Demonstrate runtime operations."""
        print("=== Runtime Demonstration ===")
        
        # Monitor services for a period
        monitor_duration = 15  # seconds
        check_interval = 3     # seconds
        
        print(f"Monitoring services for {monitor_duration} seconds...")
        
        start_time = time.time()
        while time.time() - start_time < monitor_duration and self.running:
            # Perform health check
            health_report = manager.perform_health_check()
            healthy_count = health_report['summary']['healthy']
            total_count = health_report['summary']['total']
            
            logger.info(f"Health check: {healthy_count}/{total_count} services healthy")
            
            # Show service data
            monitor_service = manager.get_service("example_monitor")
            if monitor_service and hasattr(monitor_service, 'get_summary'):
                summary = monitor_service.get_summary()
                logger.info(f"Monitor service: counter={summary['counter']}, "
                           f"health={summary['health_score']:.1f}%")
            
            # Show service metrics
            print(f"Service metrics available")
            
            # Wait before next check
            time.sleep(check_interval)
        
        print("✓ Runtime demonstration complete\n")
    
    def demonstrate_error_handling(self, logger, manager):
        """Demonstrate error handling and recovery."""
        print("=== Error Handling Demonstration ===")
        
        # Get example service
        monitor_service = manager.get_service("example_monitor")
        if monitor_service and hasattr(monitor_service, 'enable_error_simulation'):
            # Enable error simulation
            monitor_service.enable_error_simulation(True)
            logger.info("Enabled error simulation")
            
            # Wait for some errors to occur
            time.sleep(5)
            
            # Check error statistics
            metrics = monitor_service.metrics
            logger.info(f"Service metrics: {metrics.error_count} errors, "
                       f"health score: {metrics.health_score:.1f}%")
            
            # Disable error simulation
            monitor_service.enable_error_simulation(False)
            logger.info("Disabled error simulation")
        
        print("✓ Error handling demonstration complete\n")
    
    def cleanup(self, logger, manager):
        """Cleanup demonstration resources."""
        print("=== Cleanup ===")
        
        # Stop all services
        if manager.stop_all_services():
            logger.info("All services stopped successfully")
        else:
            logger.error("Failed to stop some services")
        
        # Show final statistics
        stats = manager.get_statistics()
        logger.info(f"Final stats: {stats['total_restarts']} restarts, "
                   f"uptime: {stats.get('uptime', 'unknown')}")
        
        # Show final status
        logger.info("Foundation demonstration completed")
        
        print("✓ Cleanup complete\n")
    
    def run_gui_demo(self):
        """Run demonstration with Qt event loop."""
        print("Starting TopDeck Foundation Demonstration (GUI Mode)")
        print("Press Ctrl+C to stop\n")
        
        # Create Qt application
        self.app = QApplication(sys.argv)
        
        # Setup components
        logger = self.setup_logging()
        config = self.setup_configuration()
        manager = self.setup_services(logger)
        
        if not manager:
            print("Failed to setup services, exiting")
            return 1
        
        # Create timer for demonstration phases
        demo_timer = QTimer()
        demo_phase = 0
        
        def run_demo_phase():
            nonlocal demo_phase
            
            if demo_phase == 0:
                self.demonstrate_runtime(logger, config, manager)
                demo_phase += 1
                demo_timer.start(2000)  # Next phase in 2 seconds
            elif demo_phase == 1:
                self.demonstrate_error_handling(logger, manager)
                demo_phase += 1
                demo_timer.start(2000)
            else:
                # Cleanup and exit
                self.cleanup(logger, manager)
                self.app.quit()
        
        demo_timer.timeout.connect(run_demo_phase)
        demo_timer.setSingleShot(True)
        demo_timer.start(1000)  # Start first phase in 1 second
        
        # Run Qt event loop
        result = self.app.exec()
        
        print("Foundation demonstration completed")
        return result
    
    def run_console_demo(self):
        """Run demonstration in console mode."""
        print("Starting TopDeck Foundation Demonstration (Console Mode)")
        print("Press Ctrl+C to stop\n")
        
        try:
            # Setup components
            logger = self.setup_logging()
            config = self.setup_configuration()
            manager = self.setup_services(logger)
            
            if not manager:
                print("Failed to setup services, exiting")
                return 1
            
            # Run demonstration phases
            self.demonstrate_runtime(logger, config, manager)
            
            if self.running:
                self.demonstrate_error_handling(logger, manager)
            
            # Cleanup
            self.cleanup(logger, manager)
            
            print("Foundation demonstration completed successfully")
            return 0
            
        except KeyboardInterrupt:
            print("\nDemonstration interrupted by user")
            return 0
        except Exception as e:
            print(f"Error during demonstration: {e}")
            import traceback
            traceback.print_exc()
            return 1


def main():
    """Main demonstration function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="TopDeck Foundation Demonstration")
    parser.add_argument("--mode", choices=["gui", "console"], default="console",
                       help="Demonstration mode")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO", help="Log level")
    
    args = parser.parse_args()
    
    # Create and run demonstration
    demo = FoundationDemo()
    
    if args.mode == "gui":
        return demo.run_gui_demo()
    else:
        return demo.run_console_demo()


if __name__ == "__main__":
    sys.exit(main())
