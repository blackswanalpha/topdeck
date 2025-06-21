"""Database migration manager for schema updates."""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from core.logger import get_logger


class MigrationManager:
    """Manages database schema migrations."""
    
    def __init__(self, db_path: str):
        """Initialize migration manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.logger = get_logger(self.__class__.__name__)
        self.migrations_dir = Path(__file__).parent / 'migrations'
        
        # Ensure migrations directory exists
        self.migrations_dir.mkdir(exist_ok=True)
    
    def get_current_version(self) -> int:
        """Get current database schema version.
        
        Returns:
            Current schema version number
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT MAX(version) FROM schema_version")
                result = cursor.fetchone()
                return result[0] if result[0] is not None else 0
        except sqlite3.OperationalError:
            # Table doesn't exist, assume version 0
            return 0
        except Exception as e:
            self.logger.error(f"Failed to get current version: {e}")
            return 0
    
    def get_available_migrations(self) -> List[Dict[str, Any]]:
        """Get list of available migration files.
        
        Returns:
            List of migration information dictionaries
        """
        migrations = []
        
        try:
            # Look for migration files in format: 001_description.sql, 002_description.sql, etc.
            for migration_file in sorted(self.migrations_dir.glob('*.sql')):
                try:
                    # Extract version number from filename
                    filename = migration_file.stem
                    version_str = filename.split('_')[0]
                    version = int(version_str)
                    
                    # Extract description
                    description = '_'.join(filename.split('_')[1:]).replace('_', ' ').title()
                    
                    migrations.append({
                        'version': version,
                        'description': description,
                        'filename': migration_file.name,
                        'path': str(migration_file)
                    })
                    
                except (ValueError, IndexError) as e:
                    self.logger.warning(f"Invalid migration filename format: {migration_file.name}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Failed to scan migration files: {e}")
        
        return sorted(migrations, key=lambda x: x['version'])
    
    def apply_migration(self, migration: Dict[str, Any]) -> bool:
        """Apply a single migration.
        
        Args:
            migration: Migration information dictionary
            
        Returns:
            True if migration was applied successfully
        """
        try:
            self.logger.info(f"Applying migration {migration['version']}: {migration['description']}")
            
            # Read migration SQL
            with open(migration['path'], 'r') as f:
                migration_sql = f.read()
            
            # Apply migration in a transaction
            with sqlite3.connect(self.db_path) as conn:
                # Execute migration SQL
                conn.executescript(migration_sql)
                
                # Record migration in schema_version table
                conn.execute("""
                    INSERT INTO schema_version (version, description, applied_at)
                    VALUES (?, ?, ?)
                """, (migration['version'], migration['description'], datetime.now()))
                
                conn.commit()
            
            self.logger.info(f"Successfully applied migration {migration['version']}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to apply migration {migration['version']}: {e}")
            return False
    
    def migrate_to_latest(self) -> bool:
        """Migrate database to the latest schema version.
        
        Returns:
            True if all migrations were applied successfully
        """
        try:
            current_version = self.get_current_version()
            available_migrations = self.get_available_migrations()
            
            # Filter migrations that need to be applied
            pending_migrations = [
                m for m in available_migrations 
                if m['version'] > current_version
            ]
            
            if not pending_migrations:
                self.logger.info(f"Database is already at latest version {current_version}")
                return True
            
            self.logger.info(f"Applying {len(pending_migrations)} pending migrations")
            
            # Apply each pending migration
            for migration in pending_migrations:
                if not self.apply_migration(migration):
                    self.logger.error(f"Migration failed at version {migration['version']}")
                    return False
            
            final_version = self.get_current_version()
            self.logger.info(f"Database migrated successfully to version {final_version}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to migrate to latest: {e}")
            return False
    
    def rollback_migration(self, target_version: int) -> bool:
        """Rollback database to a specific version.
        
        Note: This is a destructive operation and should be used with caution.
        
        Args:
            target_version: Target schema version to rollback to
            
        Returns:
            True if rollback was successful
        """
        try:
            current_version = self.get_current_version()
            
            if target_version >= current_version:
                self.logger.warning(f"Target version {target_version} is not less than current version {current_version}")
                return False
            
            self.logger.warning(f"Rolling back database from version {current_version} to {target_version}")
            
            # This is a simplified rollback - in practice, you'd need rollback scripts
            # For now, we'll just remove the schema_version entries
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "DELETE FROM schema_version WHERE version > ?",
                    (target_version,)
                )
                conn.commit()
            
            self.logger.info(f"Rollback completed to version {target_version}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to rollback to version {target_version}: {e}")
            return False
    
    def create_migration_template(self, version: int, description: str) -> str:
        """Create a new migration file template.
        
        Args:
            version: Migration version number
            description: Migration description
            
        Returns:
            Path to created migration file
        """
        try:
            # Format filename
            filename = f"{version:03d}_{description.lower().replace(' ', '_')}.sql"
            migration_path = self.migrations_dir / filename
            
            # Create template content
            template = f"""-- Migration {version}: {description}
-- Created: {datetime.now().isoformat()}

-- Add your migration SQL here
-- Example:
-- ALTER TABLE disk_usage_history ADD COLUMN new_field TEXT;

-- Update schema version (this will be done automatically)
-- INSERT INTO schema_version (version, description) VALUES ({version}, '{description}');
"""
            
            # Write template file
            with open(migration_path, 'w') as f:
                f.write(template)
            
            self.logger.info(f"Created migration template: {migration_path}")
            return str(migration_path)
            
        except Exception as e:
            self.logger.error(f"Failed to create migration template: {e}")
            raise
    
    def validate_database_integrity(self) -> Dict[str, Any]:
        """Validate database integrity and structure.
        
        Returns:
            Dictionary with validation results
        """
        try:
            results = {
                'valid': True,
                'errors': [],
                'warnings': [],
                'table_counts': {},
                'index_status': {},
                'foreign_key_status': True
            }
            
            with sqlite3.connect(self.db_path) as conn:
                # Check table existence and record counts
                expected_tables = [
                    'system_metadata', 'partitions', 'disk_usage_history',
                    'disk_usage_hourly', 'schema_version'
                ]
                
                for table in expected_tables:
                    try:
                        cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")
                        count = cursor.fetchone()[0]
                        results['table_counts'][table] = count
                    except sqlite3.OperationalError:
                        results['valid'] = False
                        results['errors'].append(f"Missing table: {table}")
                
                # Check foreign key constraints
                conn.execute("PRAGMA foreign_key_check")
                fk_violations = conn.fetchall()
                if fk_violations:
                    results['valid'] = False
                    results['foreign_key_status'] = False
                    results['errors'].extend([f"Foreign key violation: {v}" for v in fk_violations])
                
                # Check index existence
                cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='index'")
                indexes = [row[0] for row in cursor.fetchall()]
                
                expected_indexes = [
                    'idx_disk_usage_history_timestamp',
                    'idx_disk_usage_history_hostname_partition',
                    'idx_disk_usage_hourly_timestamp'
                ]
                
                for index in expected_indexes:
                    if index in indexes:
                        results['index_status'][index] = 'exists'
                    else:
                        results['warnings'].append(f"Missing index: {index}")
                        results['index_status'][index] = 'missing'
            
            return results
            
        except Exception as e:
            return {
                'valid': False,
                'errors': [f"Validation failed: {e}"],
                'warnings': [],
                'table_counts': {},
                'index_status': {},
                'foreign_key_status': False
            }
