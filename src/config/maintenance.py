#!/usr/bin/env python3
"""
TopDeck Maintenance Module
Handles periodic maintenance tasks for TopDeck
"""

import os
import sys
import sqlite3
import shutil
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List

logger = logging.getLogger(__name__)

class MaintenanceManager:
    """Handles TopDeck maintenance tasks"""
    
    def __init__(self):
        self.home_dir = Path.home()
        self.data_dir = self.home_dir / '.local' / 'share' / 'topdeck'
        self.cache_dir = self.home_dir / '.cache' / 'topdeck'
        self.config_dir = self.home_dir / '.config' / 'topdeck'
        
    def run_all_maintenance(self) -> bool:
        """Run all maintenance tasks"""
        logger.info("🧹 Starting TopDeck maintenance...")
        
        success = True
        
        tasks = [
            ("Database cleanup", self.cleanup_databases),
            ("Log rotation", self.rotate_logs),
            ("Cache cleanup", self.cleanup_cache),
            ("Backup creation", self.create_backups),
            ("Configuration validation", self.validate_configuration),
            ("Performance optimization", self.optimize_performance)
        ]
        
        for task_name, task_func in tasks:
            try:
                logger.info(f"Running: {task_name}")
                if not task_func():
                    logger.warning(f"⚠️ {task_name} completed with warnings")
                    success = False
                else:
                    logger.info(f"✅ {task_name} completed successfully")
            except Exception as e:
                logger.error(f"❌ {task_name} failed: {e}")
                success = False
        
        if success:
            logger.info("🎉 All maintenance tasks completed successfully")
        else:
            logger.warning("⚠️ Some maintenance tasks completed with errors")
        
        return success
    
    def cleanup_databases(self) -> bool:
        """Clean up old database records"""
        try:
            db_dir = self.data_dir / 'databases'
            if not db_dir.exists():
                return True
            
            # Clean monitoring database
            monitoring_db = db_dir / 'monitoring.db'
            if monitoring_db.exists():
                with sqlite3.connect(monitoring_db) as conn:
                    # Remove records older than 30 days
                    cutoff_date = datetime.now() - timedelta(days=30)
                    conn.execute(
                        "DELETE FROM disk_usage WHERE timestamp < ?",
                        (cutoff_date.isoformat(),)
                    )
                    
                    # Vacuum database to reclaim space
                    conn.execute("VACUUM")
                    
                    logger.info("Database cleanup completed")
            
            return True
        except Exception as e:
            logger.error(f"Database cleanup failed: {e}")
            return False
    
    def rotate_logs(self) -> bool:
        """Rotate log files"""
        try:
            log_dir = self.cache_dir / 'logs'
            if not log_dir.exists():
                return True
            
            # Rotate log files
            for log_file in log_dir.glob('*.log'):
                if log_file.stat().st_size > 10 * 1024 * 1024:  # 10MB
                    # Rotate large log files
                    backup_name = f"{log_file.stem}.{datetime.now().strftime('%Y%m%d')}.log"
                    backup_path = log_dir / backup_name
                    shutil.move(log_file, backup_path)
                    
                    # Compress old log
                    import gzip
                    with open(backup_path, 'rb') as f_in:
                        with gzip.open(f"{backup_path}.gz", 'wb') as f_out:
                            shutil.copyfileobj(f_in, f_out)
                    backup_path.unlink()
            
            # Remove old compressed logs (older than 7 days)
            cutoff_time = datetime.now() - timedelta(days=7)
            for gz_file in log_dir.glob('*.log.gz'):
                if datetime.fromtimestamp(gz_file.stat().st_mtime) < cutoff_time:
                    gz_file.unlink()
            
            logger.info("Log rotation completed")
            return True
        except Exception as e:
            logger.error(f"Log rotation failed: {e}")
            return False
    
    def cleanup_cache(self) -> bool:
        """Clean up cache files"""
        try:
            if not self.cache_dir.exists():
                return True
            
            # Remove temporary files
            for temp_file in self.cache_dir.glob('*.tmp'):
                temp_file.unlink()
            
            # Clean old cache files (older than 7 days)
            cutoff_time = datetime.now() - timedelta(days=7)
            for cache_file in self.cache_dir.rglob('*'):
                if cache_file.is_file() and cache_file.suffix in ['.cache', '.tmp']:
                    if datetime.fromtimestamp(cache_file.stat().st_mtime) < cutoff_time:
                        cache_file.unlink()
            
            logger.info("Cache cleanup completed")
            return True
        except Exception as e:
            logger.error(f"Cache cleanup failed: {e}")
            return False
    
    def create_backups(self) -> bool:
        """Create configuration and data backups"""
        try:
            backup_dir = self.data_dir / 'backups'
            backup_dir.mkdir(exist_ok=True)
            
            # Create timestamped backup
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"topdeck_backup_{timestamp}"
            backup_path = backup_dir / backup_name
            backup_path.mkdir(exist_ok=True)
            
            # Backup configuration
            if self.config_dir.exists():
                config_backup = backup_path / 'config'
                shutil.copytree(self.config_dir, config_backup, dirs_exist_ok=True)
            
            # Backup databases
            db_dir = self.data_dir / 'databases'
            if db_dir.exists():
                db_backup = backup_path / 'databases'
                shutil.copytree(db_dir, db_backup, dirs_exist_ok=True)
            
            # Create archive
            import tarfile
            archive_path = backup_dir / f"{backup_name}.tar.gz"
            with tarfile.open(archive_path, 'w:gz') as tar:
                tar.add(backup_path, arcname=backup_name)
            
            # Remove uncompressed backup
            shutil.rmtree(backup_path)
            
            # Keep only last 5 backups
            backups = sorted(backup_dir.glob('topdeck_backup_*.tar.gz'))
            if len(backups) > 5:
                for old_backup in backups[:-5]:
                    old_backup.unlink()
            
            logger.info(f"Backup created: {archive_path}")
            return True
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            return False
    
    def validate_configuration(self) -> bool:
        """Validate configuration files"""
        try:
            config_file = self.config_dir / 'config.json'
            if not config_file.exists():
                logger.warning("Configuration file not found")
                return False
            
            import json
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            # Validate required sections
            required_sections = ['version', 'monitoring', 'ui', 'notifications']
            for section in required_sections:
                if section not in config:
                    logger.warning(f"Missing configuration section: {section}")
                    return False
            
            # Validate monitoring thresholds
            monitoring = config.get('monitoring', {})
            if monitoring.get('disk_threshold_warning', 0) >= monitoring.get('disk_threshold_critical', 100):
                logger.warning("Invalid disk threshold configuration")
                return False
            
            logger.info("Configuration validation passed")
            return True
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def optimize_performance(self) -> bool:
        """Optimize TopDeck performance"""
        try:
            # Optimize databases
            db_dir = self.data_dir / 'databases'
            if db_dir.exists():
                for db_file in db_dir.glob('*.db'):
                    with sqlite3.connect(db_file) as conn:
                        # Analyze database for query optimization
                        conn.execute("ANALYZE")
                        
                        # Update statistics
                        conn.execute("PRAGMA optimize")
            
            # Clean up temporary files
            temp_dirs = [
                self.cache_dir / 'temp',
                self.data_dir / 'temp'
            ]
            
            for temp_dir in temp_dirs:
                if temp_dir.exists():
                    for temp_file in temp_dir.glob('*'):
                        if temp_file.is_file():
                            temp_file.unlink()
            
            logger.info("Performance optimization completed")
            return True
        except Exception as e:
            logger.error(f"Performance optimization failed: {e}")
            return False


def run_maintenance():
    """Entry point for maintenance tasks"""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(Path.home() / '.cache' / 'topdeck' / 'logs' / 'maintenance.log'),
            logging.StreamHandler()
        ]
    )
    
    manager = MaintenanceManager()
    success = manager.run_all_maintenance()
    
    if not success:
        sys.exit(1)


if __name__ == '__main__':
    run_maintenance()
