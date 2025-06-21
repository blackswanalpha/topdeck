"""Advanced JSON-based configuration management system."""

import json
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import copy

from PyQt6.QtCore import QObject, pyqtSignal, QFileSystemWatcher

from core.logger import get_logger


class ConfigScope(Enum):
    """Configuration scope levels."""
    SYSTEM = "system"      # System-wide configuration
    USER = "user"          # User-specific configuration
    SESSION = "session"    # Session-specific configuration
    RUNTIME = "runtime"    # Runtime-only configuration


@dataclass
class ConfigSchema:
    """Configuration schema definition."""
    key: str
    data_type: type
    default_value: Any
    description: str = ""
    required: bool = False
    validator: Optional[Callable[[Any], bool]] = None
    scope: ConfigScope = ConfigScope.USER
    
    def validate(self, value: Any) -> bool:
        """Validate a configuration value."""
        # Type check
        if not isinstance(value, self.data_type):
            try:
                # Try to convert
                value = self.data_type(value)
            except (ValueError, TypeError):
                return False
        
        # Custom validator
        if self.validator and not self.validator(value):
            return False
        
        return True


class ConfigurationManager(QObject):
    """Advanced configuration management system with JSON backend."""
    
    # Signals
    config_changed = pyqtSignal(str, Any, Any)  # key, old_value, new_value
    config_loaded = pyqtSignal(str)  # config_file_path
    config_saved = pyqtSignal(str)  # config_file_path
    config_error = pyqtSignal(str, str)  # error_type, message
    
    def __init__(self, app_name: str = "topdeck", config_dir: Optional[str] = None):
        """Initialize configuration manager.
        
        Args:
            app_name: Application name for config directory
            config_dir: Custom configuration directory
        """
        super().__init__()
        
        self._app_name = app_name
        self._logger = get_logger("config")
        
        # Configuration data storage
        self._configs: Dict[ConfigScope, Dict[str, Any]] = {
            scope: {} for scope in ConfigScope
        }
        
        # Schema registry
        self._schemas: Dict[str, ConfigSchema] = {}
        
        # File paths
        self._config_paths = self._setup_config_paths(config_dir)
        
        # Thread safety
        self._lock = threading.RLock()
        
        # File watching
        self._file_watcher: Optional[QFileSystemWatcher] = None
        self._watch_enabled = True
        
        # Change tracking
        self._change_listeners: Dict[str, List[Callable]] = {}
        self._dirty_scopes: set = set()
        
        # Auto-save settings
        self._auto_save = True
        self._save_delay = 1.0  # seconds
        
        self._initialize_default_schemas()
        self._load_all_configs()
        self._setup_file_watching()
    
    def _setup_config_paths(self, custom_dir: Optional[str]) -> Dict[ConfigScope, Path]:
        """Setup configuration file paths for different scopes."""
        if custom_dir:
            base_dir = Path(custom_dir)
        else:
            # Use XDG Base Directory specification
            config_home = os.environ.get('XDG_CONFIG_HOME', 
                                       os.path.expanduser('~/.config'))
            base_dir = Path(config_home) / self._app_name
        
        # Ensure directory exists
        base_dir.mkdir(parents=True, exist_ok=True)
        
        paths = {
            ConfigScope.SYSTEM: Path(f"/etc/{self._app_name}/config.json"),
            ConfigScope.USER: base_dir / "config.json",
            ConfigScope.SESSION: base_dir / "session.json",
            ConfigScope.RUNTIME: base_dir / "runtime.json"
        }
        
        self._logger.debug(f"Configuration paths: {paths}")
        return paths
    
    def _initialize_default_schemas(self) -> None:
        """Initialize default configuration schemas."""
        default_schemas = [
            # Application settings
            ConfigSchema("app.name", str, "TopDeck", "Application name"),
            ConfigSchema("app.version", str, "1.0.0", "Application version"),
            ConfigSchema("app.debug", bool, False, "Debug mode enabled"),
            ConfigSchema("app.auto_start", bool, True, "Auto-start with system"),
            
            # UI settings
            ConfigSchema("ui.theme", str, "default", "UI theme name"),
            ConfigSchema("ui.window.width", int, 1200, "Main window width"),
            ConfigSchema("ui.window.height", int, 800, "Main window height"),
            ConfigSchema("ui.window.maximized", bool, False, "Window maximized state"),
            ConfigSchema("ui.sidebar.width", int, 250, "Sidebar width"),
            ConfigSchema("ui.sidebar.collapsed", bool, False, "Sidebar collapsed state"),
            
            # Service settings
            ConfigSchema("services.auto_start", bool, True, "Auto-start services"),
            ConfigSchema("services.update_interval", float, 2.0, "Default update interval"),
            ConfigSchema("services.max_retries", int, 3, "Maximum retry attempts"),
            ConfigSchema("services.timeout", float, 30.0, "Service operation timeout"),
            
            # Monitoring settings
            ConfigSchema("monitoring.cpu.enabled", bool, True, "CPU monitoring enabled"),
            ConfigSchema("monitoring.memory.enabled", bool, True, "Memory monitoring enabled"),
            ConfigSchema("monitoring.disk.enabled", bool, True, "Disk monitoring enabled"),
            ConfigSchema("monitoring.network.enabled", bool, True, "Network monitoring enabled"),
            ConfigSchema("monitoring.sensors.enabled", bool, True, "Sensor monitoring enabled"),
            
            # Database settings
            ConfigSchema("database.path", str, "~/.local/share/topdeck/data.db", 
                        "Database file path"),
            ConfigSchema("database.backup_enabled", bool, True, "Database backup enabled"),
            ConfigSchema("database.backup_interval", int, 24, "Backup interval in hours"),
            
            # Logging settings
            ConfigSchema("logging.level", str, "INFO", "Logging level"),
            ConfigSchema("logging.file_enabled", bool, True, "File logging enabled"),
            ConfigSchema("logging.console_enabled", bool, True, "Console logging enabled"),
            ConfigSchema("logging.max_files", int, 5, "Maximum log files to keep"),
            ConfigSchema("logging.max_size", int, 10485760, "Maximum log file size in bytes"),
        ]
        
        for schema in default_schemas:
            self.register_schema(schema)
    
    def register_schema(self, schema: ConfigSchema) -> None:
        """Register a configuration schema.
        
        Args:
            schema: Configuration schema to register
        """
        with self._lock:
            self._schemas[schema.key] = schema
            
            # Set default value if not already configured
            if not self._has_value(schema.key):
                self._set_value(schema.key, schema.default_value, schema.scope)
        
        self._logger.debug(f"Registered schema: {schema.key}")
    
    def get_schema(self, key: str) -> Optional[ConfigSchema]:
        """Get configuration schema for a key.
        
        Args:
            key: Configuration key
            
        Returns:
            Configuration schema or None if not found
        """
        return self._schemas.get(key)
    
    def get_schemas(self) -> Dict[str, ConfigSchema]:
        """Get all registered schemas."""
        return self._schemas.copy()
    
    def get(self, key: str, default: Any = None, scope: Optional[ConfigScope] = None) -> Any:
        """Get configuration value.
        
        Args:
            key: Configuration key (supports dot notation)
            default: Default value if key not found
            scope: Specific scope to search (searches all if None)
            
        Returns:
            Configuration value or default
        """
        with self._lock:
            # Search specific scope
            if scope:
                value = self._get_from_scope(key, scope)
                if value is not None:
                    return value
                return default
            
            # Search all scopes in priority order
            for scope in [ConfigScope.RUNTIME, ConfigScope.SESSION, 
                         ConfigScope.USER, ConfigScope.SYSTEM]:
                value = self._get_from_scope(key, scope)
                if value is not None:
                    return value
            
            # Return schema default if available
            schema = self._schemas.get(key)
            if schema:
                return schema.default_value
            
            return default
    
    def set(self, key: str, value: Any, scope: ConfigScope = ConfigScope.USER,
            validate: bool = True, save: bool = None) -> bool:
        """Set configuration value.
        
        Args:
            key: Configuration key
            value: Value to set
            scope: Configuration scope
            validate: Whether to validate against schema
            save: Whether to save immediately (uses auto_save if None)
            
        Returns:
            True if value was set successfully, False otherwise
        """
        with self._lock:
            # Validate against schema
            if validate:
                schema = self._schemas.get(key)
                if schema and not schema.validate(value):
                    self._logger.error(f"Invalid value for {key}: {value}")
                    self.config_error.emit("validation", f"Invalid value for {key}")
                    return False
            
            # Get old value for change notification
            old_value = self.get(key)
            
            # Set value
            if self._set_value(key, value, scope):
                # Mark scope as dirty
                self._dirty_scopes.add(scope)
                
                # Emit change signal
                if old_value != value:
                    self.config_changed.emit(key, old_value, value)
                    
                    # Notify listeners
                    self._notify_listeners(key, old_value, value)
                
                # Auto-save if enabled
                should_save = save if save is not None else self._auto_save
                if should_save:
                    self.save(scope)
                
                return True
            
            return False
    
    def delete(self, key: str, scope: Optional[ConfigScope] = None) -> bool:
        """Delete configuration value.
        
        Args:
            key: Configuration key
            scope: Specific scope (deletes from all if None)
            
        Returns:
            True if value was deleted, False otherwise
        """
        with self._lock:
            deleted = False
            
            scopes_to_check = [scope] if scope else list(ConfigScope)
            
            for check_scope in scopes_to_check:
                if self._delete_from_scope(key, check_scope):
                    self._dirty_scopes.add(check_scope)
                    deleted = True
            
            if deleted and self._auto_save:
                for dirty_scope in self._dirty_scopes:
                    self.save(dirty_scope)
            
            return deleted
    
    def has(self, key: str, scope: Optional[ConfigScope] = None) -> bool:
        """Check if configuration key exists.
        
        Args:
            key: Configuration key
            scope: Specific scope (checks all if None)
            
        Returns:
            True if key exists, False otherwise
        """
        with self._lock:
            if scope:
                return self._has_in_scope(key, scope)
            
            for check_scope in ConfigScope:
                if self._has_in_scope(key, check_scope):
                    return True
            
            return False
    
    def load(self, scope: Optional[ConfigScope] = None) -> bool:
        """Load configuration from file.
        
        Args:
            scope: Specific scope to load (loads all if None)
            
        Returns:
            True if loaded successfully, False otherwise
        """
        with self._lock:
            if scope:
                return self._load_scope(scope)
            
            return self._load_all_configs()
    
    def save(self, scope: Optional[ConfigScope] = None) -> bool:
        """Save configuration to file.
        
        Args:
            scope: Specific scope to save (saves all dirty if None)
            
        Returns:
            True if saved successfully, False otherwise
        """
        with self._lock:
            if scope:
                return self._save_scope(scope)
            
            # Save all dirty scopes
            success = True
            for dirty_scope in self._dirty_scopes.copy():
                if self._save_scope(dirty_scope):
                    self._dirty_scopes.discard(dirty_scope)
                else:
                    success = False
            
            return success
    
    def reset(self, key: Optional[str] = None, scope: Optional[ConfigScope] = None) -> bool:
        """Reset configuration to defaults.
        
        Args:
            key: Specific key to reset (resets all if None)
            scope: Specific scope to reset (resets all if None)
            
        Returns:
            True if reset successfully, False otherwise
        """
        with self._lock:
            if key:
                # Reset specific key
                schema = self._schemas.get(key)
                if schema:
                    return self.set(key, schema.default_value, 
                                  scope or schema.scope, validate=False)
                return False
            
            # Reset all keys
            success = True
            for schema_key, schema in self._schemas.items():
                if scope is None or schema.scope == scope:
                    if not self.set(schema_key, schema.default_value, 
                                  schema.scope, validate=False):
                        success = False
            
            return success
    
    def add_change_listener(self, key: str, callback: Callable[[str, Any, Any], None]) -> None:
        """Add a change listener for a configuration key.
        
        Args:
            key: Configuration key to watch
            callback: Callback function (key, old_value, new_value)
        """
        with self._lock:
            if key not in self._change_listeners:
                self._change_listeners[key] = []
            self._change_listeners[key].append(callback)
    
    def remove_change_listener(self, key: str, callback: Callable) -> bool:
        """Remove a change listener.
        
        Args:
            key: Configuration key
            callback: Callback function to remove
            
        Returns:
            True if listener was removed, False otherwise
        """
        with self._lock:
            if key in self._change_listeners:
                try:
                    self._change_listeners[key].remove(callback)
                    if not self._change_listeners[key]:
                        del self._change_listeners[key]
                    return True
                except ValueError:
                    pass
            return False
    
    def get_all(self, scope: Optional[ConfigScope] = None) -> Dict[str, Any]:
        """Get all configuration values.
        
        Args:
            scope: Specific scope (merges all if None)
            
        Returns:
            Dictionary of all configuration values
        """
        with self._lock:
            if scope:
                return copy.deepcopy(self._configs[scope])
            
            # Merge all scopes
            merged = {}
            for merge_scope in [ConfigScope.SYSTEM, ConfigScope.USER, 
                              ConfigScope.SESSION, ConfigScope.RUNTIME]:
                merged.update(self._configs[merge_scope])
            
            return merged
    
    def export_config(self, file_path: str, scope: Optional[ConfigScope] = None,
                     include_defaults: bool = False) -> bool:
        """Export configuration to file.
        
        Args:
            file_path: Export file path
            scope: Specific scope to export (exports all if None)
            include_defaults: Whether to include default values
            
        Returns:
            True if exported successfully, False otherwise
        """
        try:
            config_data = self.get_all(scope)
            
            if include_defaults:
                # Add schema information
                export_data = {
                    "config": config_data,
                    "schemas": {
                        key: {
                            "type": schema.data_type.__name__,
                            "default": schema.default_value,
                            "description": schema.description,
                            "required": schema.required,
                            "scope": schema.scope.value
                        }
                        for key, schema in self._schemas.items()
                    },
                    "exported_at": datetime.now().isoformat()
                }
            else:
                export_data = config_data
            
            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            self._logger.info(f"Configuration exported to: {file_path}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to export configuration: {e}")
            self.config_error.emit("export", str(e))
            return False
    
    def import_config(self, file_path: str, scope: ConfigScope = ConfigScope.USER,
                     merge: bool = True) -> bool:
        """Import configuration from file.
        
        Args:
            file_path: Import file path
            scope: Target scope for imported configuration
            merge: Whether to merge with existing config
            
        Returns:
            True if imported successfully, False otherwise
        """
        try:
            with open(file_path, 'r') as f:
                import_data = json.load(f)
            
            # Handle different export formats
            if isinstance(import_data, dict) and "config" in import_data:
                config_data = import_data["config"]
            else:
                config_data = import_data
            
            if not merge:
                self._configs[scope].clear()
            
            # Import configuration values
            for key, value in config_data.items():
                self.set(key, value, scope, validate=True, save=False)
            
            # Save imported configuration
            self.save(scope)
            
            self._logger.info(f"Configuration imported from: {file_path}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to import configuration: {e}")
            self.config_error.emit("import", str(e))
            return False
    
    # Internal methods
    def _get_from_scope(self, key: str, scope: ConfigScope) -> Any:
        """Get value from specific scope."""
        config = self._configs[scope]
        
        # Support dot notation
        keys = key.split('.')
        value = config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return None
    
    def _set_value(self, key: str, value: Any, scope: ConfigScope) -> bool:
        """Set value in specific scope."""
        try:
            config = self._configs[scope]
            
            # Support dot notation
            keys = key.split('.')
            current = config
            
            # Navigate to parent
            for k in keys[:-1]:
                if k not in current:
                    current[k] = {}
                current = current[k]
            
            # Set final value
            current[keys[-1]] = value
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to set value {key}: {e}")
            return False
    
    def _has_value(self, key: str) -> bool:
        """Check if key has any value in any scope."""
        for scope in ConfigScope:
            if self._get_from_scope(key, scope) is not None:
                return True
        return False
    
    def _has_in_scope(self, key: str, scope: ConfigScope) -> bool:
        """Check if key exists in specific scope."""
        return self._get_from_scope(key, scope) is not None
    
    def _delete_from_scope(self, key: str, scope: ConfigScope) -> bool:
        """Delete key from specific scope."""
        try:
            config = self._configs[scope]
            keys = key.split('.')
            
            # Navigate to parent
            current = config
            for k in keys[:-1]:
                current = current[k]
            
            # Delete final key
            if keys[-1] in current:
                del current[keys[-1]]
                return True
            
            return False
            
        except (KeyError, TypeError):
            return False
    
    def _load_scope(self, scope: ConfigScope) -> bool:
        """Load configuration for specific scope."""
        config_path = self._config_paths[scope]
        
        try:
            if config_path.exists():
                with open(config_path, 'r') as f:
                    data = json.load(f)
                
                self._configs[scope] = data
                self.config_loaded.emit(str(config_path))
                self._logger.debug(f"Loaded config from: {config_path}")
                return True
            else:
                # Create empty config for missing files
                self._configs[scope] = {}
                return True
                
        except Exception as e:
            self._logger.error(f"Failed to load config from {config_path}: {e}")
            self.config_error.emit("load", str(e))
            return False
    
    def _save_scope(self, scope: ConfigScope) -> bool:
        """Save configuration for specific scope."""
        config_path = self._config_paths[scope]
        
        try:
            # Ensure directory exists
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write configuration
            with open(config_path, 'w') as f:
                json.dump(self._configs[scope], f, indent=2, default=str)
            
            self.config_saved.emit(str(config_path))
            self._logger.debug(f"Saved config to: {config_path}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to save config to {config_path}: {e}")
            self.config_error.emit("save", str(e))
            return False
    
    def _load_all_configs(self) -> bool:
        """Load all configuration scopes."""
        success = True
        for scope in ConfigScope:
            if not self._load_scope(scope):
                success = False
        return success
    
    def _setup_file_watching(self) -> None:
        """Setup file system watching for configuration files."""
        if not self._watch_enabled:
            return
        
        try:
            self._file_watcher = QFileSystemWatcher()
            
            # Watch existing config files
            for scope, path in self._config_paths.items():
                if path.exists():
                    self._file_watcher.addPath(str(path))
            
            # Connect signals
            self._file_watcher.fileChanged.connect(self._on_file_changed)
            
            self._logger.debug("File watching enabled for configuration files")
            
        except Exception as e:
            self._logger.warning(f"Failed to setup file watching: {e}")
    
    def _on_file_changed(self, file_path: str) -> None:
        """Handle configuration file changes."""
        try:
            # Find which scope changed
            changed_scope = None
            for scope, path in self._config_paths.items():
                if str(path) == file_path:
                    changed_scope = scope
                    break
            
            if changed_scope:
                self._logger.info(f"Configuration file changed: {file_path}")
                self._load_scope(changed_scope)
        
        except Exception as e:
            self._logger.error(f"Error handling file change {file_path}: {e}")
    
    def _notify_listeners(self, key: str, old_value: Any, new_value: Any) -> None:
        """Notify change listeners."""
        listeners = self._change_listeners.get(key, [])
        for listener in listeners:
            try:
                listener(key, old_value, new_value)
            except Exception as e:
                self._logger.error(f"Error in change listener for {key}: {e}")


# Global configuration manager instance
config_manager: Optional[ConfigurationManager] = None


def get_config_manager() -> ConfigurationManager:
    """Get global configuration manager instance."""
    global config_manager
    if config_manager is None:
        config_manager = ConfigurationManager()
    return config_manager


def get_config(key: str, default: Any = None) -> Any:
    """Convenience function to get configuration value."""
    return get_config_manager().get(key, default)


def set_config(key: str, value: Any, save: bool = True) -> bool:
    """Convenience function to set configuration value."""
    return get_config_manager().set(key, value, save=save)
