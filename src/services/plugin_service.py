"""Plugin management service for TopDeck."""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from services.base_service import BaseService
from core.plugin_framework import (
    get_plugin_manager, PluginInfo, PluginState, PluginType, LoadedPlugin
)


class PluginService(BaseService):
    """Service for managing plugins and their lifecycle."""
    
    def __init__(self, refresh_interval: int = 60000):
        """Initialize plugin service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        self.plugin_manager = get_plugin_manager()
        self.available_plugins: List[PluginInfo] = []
        self.plugin_configs: Dict[str, Dict[str, Any]] = {}
        
        # Connect plugin manager signals
        self._connect_plugin_signals()
        
        # Load plugin configurations
        self._load_plugin_configs()
    
    def get_data(self) -> Dict[str, Any]:
        """Get current plugin data.
        
        Returns:
            Dictionary containing plugin information
        """
        loaded_plugins = self.plugin_manager.get_loaded_plugins()
        
        # Organize plugins by type
        plugins_by_type = {}
        for plugin_type in PluginType:
            plugins_by_type[plugin_type.value] = []
        
        # Add loaded plugins
        for plugin_id, loaded_plugin in loaded_plugins.items():
            plugin_type = loaded_plugin.info.plugin_type.value
            plugin_data = self._get_plugin_data(loaded_plugin)
            plugins_by_type[plugin_type].append(plugin_data)
        
        # Add available but not loaded plugins
        for plugin_info in self.available_plugins:
            if plugin_info.id not in loaded_plugins:
                plugin_type = plugin_info.plugin_type.value
                plugin_data = {
                    'id': plugin_info.id,
                    'name': plugin_info.name,
                    'version': plugin_info.version,
                    'description': plugin_info.description,
                    'author': plugin_info.author,
                    'plugin_type': plugin_type,
                    'state': PluginState.UNLOADED.value,
                    'enabled': plugin_info.enabled,
                    'auto_load': plugin_info.auto_load,
                    'dependencies': plugin_info.dependencies,
                    'tags': plugin_info.tags,
                    'homepage': plugin_info.homepage,
                    'license': plugin_info.license,
                    'load_time': None,
                    'error_message': ''
                }
                plugins_by_type[plugin_type].append(plugin_data)
        
        # Calculate statistics
        total_plugins = len(self.available_plugins)
        loaded_count = len(loaded_plugins)
        active_count = len([p for p in loaded_plugins.values() if p.state == PluginState.ACTIVE])
        error_count = len([p for p in loaded_plugins.values() if p.state == PluginState.ERROR])
        
        return {
            'plugins': plugins_by_type,
            'statistics': {
                'total_plugins': total_plugins,
                'loaded_plugins': loaded_count,
                'active_plugins': active_count,
                'error_plugins': error_count,
                'available_plugins': total_plugins - loaded_count
            },
            'plugin_directories': [str(d) for d in self.plugin_manager.plugin_directories],
            'last_updated': datetime.now().isoformat()
        }
    
    def discover_plugins(self) -> List[PluginInfo]:
        """Discover available plugins.
        
        Returns:
            List of discovered plugins
        """
        self.available_plugins = self.plugin_manager.discover_plugins()
        self.logger.info(f"Discovered {len(self.available_plugins)} plugins")
        return self.available_plugins
    
    def load_plugin(self, plugin_id: str) -> bool:
        """Load a plugin.
        
        Args:
            plugin_id: Plugin ID to load
            
        Returns:
            True if loaded successfully, False otherwise
        """
        # Find plugin info
        plugin_info = self._find_plugin_info(plugin_id)
        if not plugin_info:
            self.logger.error(f"Plugin not found: {plugin_id}")
            return False
        
        # Load plugin configuration
        config_data = self.plugin_configs.get(plugin_id, {})
        if config_data:
            # Apply configuration to plugin info
            plugin_info.enabled = config_data.get('enabled', plugin_info.enabled)
            plugin_info.auto_load = config_data.get('auto_load', plugin_info.auto_load)
        
        # Load plugin
        success = self.plugin_manager.load_plugin(plugin_info)
        
        if success:
            # Set plugin configuration
            loaded_plugin = self.plugin_manager.plugins.get(plugin_id)
            if loaded_plugin and config_data:
                loaded_plugin.instance.set_config(config_data.get('config', {}))
        
        return success
    
    def unload_plugin(self, plugin_id: str) -> bool:
        """Unload a plugin.
        
        Args:
            plugin_id: Plugin ID to unload
            
        Returns:
            True if unloaded successfully, False otherwise
        """
        return self.plugin_manager.unload_plugin(plugin_id)
    
    def activate_plugin(self, plugin_id: str) -> bool:
        """Activate a plugin.
        
        Args:
            plugin_id: Plugin ID to activate
            
        Returns:
            True if activated successfully, False otherwise
        """
        return self.plugin_manager.activate_plugin(plugin_id)
    
    def deactivate_plugin(self, plugin_id: str) -> bool:
        """Deactivate a plugin.
        
        Args:
            plugin_id: Plugin ID to deactivate
            
        Returns:
            True if deactivated successfully, False otherwise
        """
        return self.plugin_manager.deactivate_plugin(plugin_id)
    
    def enable_plugin(self, plugin_id: str) -> bool:
        """Enable a plugin.
        
        Args:
            plugin_id: Plugin ID to enable
            
        Returns:
            True if enabled successfully, False otherwise
        """
        # Update configuration
        if plugin_id not in self.plugin_configs:
            self.plugin_configs[plugin_id] = {}
        
        self.plugin_configs[plugin_id]['enabled'] = True
        self._save_plugin_configs()
        
        # Update plugin info if available
        plugin_info = self._find_plugin_info(plugin_id)
        if plugin_info:
            plugin_info.enabled = True
        
        self.logger.info(f"Enabled plugin: {plugin_id}")
        return True
    
    def disable_plugin(self, plugin_id: str) -> bool:
        """Disable a plugin.
        
        Args:
            plugin_id: Plugin ID to disable
            
        Returns:
            True if disabled successfully, False otherwise
        """
        # Unload if currently loaded
        if plugin_id in self.plugin_manager.plugins:
            self.unload_plugin(plugin_id)
        
        # Update configuration
        if plugin_id not in self.plugin_configs:
            self.plugin_configs[plugin_id] = {}
        
        self.plugin_configs[plugin_id]['enabled'] = False
        self._save_plugin_configs()
        
        # Update plugin info if available
        plugin_info = self._find_plugin_info(plugin_id)
        if plugin_info:
            plugin_info.enabled = False
        
        self.logger.info(f"Disabled plugin: {plugin_id}")
        return True
    
    def get_plugin_config(self, plugin_id: str) -> Dict[str, Any]:
        """Get plugin configuration.
        
        Args:
            plugin_id: Plugin ID
            
        Returns:
            Plugin configuration dictionary
        """
        return self.plugin_configs.get(plugin_id, {}).get('config', {})
    
    def set_plugin_config(self, plugin_id: str, config_data: Dict[str, Any]) -> bool:
        """Set plugin configuration.
        
        Args:
            plugin_id: Plugin ID
            config_data: Configuration data
            
        Returns:
            True if set successfully, False otherwise
        """
        try:
            if plugin_id not in self.plugin_configs:
                self.plugin_configs[plugin_id] = {}
            
            self.plugin_configs[plugin_id]['config'] = config_data
            self._save_plugin_configs()
            
            # Apply to loaded plugin
            if plugin_id in self.plugin_manager.plugins:
                loaded_plugin = self.plugin_manager.plugins[plugin_id]
                loaded_plugin.instance.set_config(config_data)
            
            self.logger.info(f"Updated configuration for plugin: {plugin_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error setting plugin config for {plugin_id}: {e}")
            return False
    
    def install_plugin(self, plugin_path: str) -> bool:
        """Install a plugin from file.
        
        Args:
            plugin_path: Path to plugin file or directory
            
        Returns:
            True if installed successfully, False otherwise
        """
        try:
            plugin_path_obj = Path(plugin_path)
            
            # Determine installation directory
            user_plugins_dir = Path.home() / ".local" / "share" / "topdeck" / "plugins"
            user_plugins_dir.mkdir(parents=True, exist_ok=True)
            
            if plugin_path_obj.is_file():
                # Handle plugin archive (zip, tar.gz, etc.)
                # For now, just copy the file
                import shutil
                dest_path = user_plugins_dir / plugin_path_obj.name
                shutil.copy2(plugin_path_obj, dest_path)
                self.logger.info(f"Installed plugin file: {dest_path}")
            elif plugin_path_obj.is_dir():
                # Handle plugin directory
                import shutil
                dest_path = user_plugins_dir / plugin_path_obj.name
                if dest_path.exists():
                    shutil.rmtree(dest_path)
                shutil.copytree(plugin_path_obj, dest_path)
                self.logger.info(f"Installed plugin directory: {dest_path}")
            else:
                self.logger.error(f"Invalid plugin path: {plugin_path}")
                return False
            
            # Rediscover plugins
            self.discover_plugins()
            return True
            
        except Exception as e:
            self.logger.error(f"Error installing plugin from {plugin_path}: {e}")
            return False
    
    def uninstall_plugin(self, plugin_id: str) -> bool:
        """Uninstall a plugin.
        
        Args:
            plugin_id: Plugin ID to uninstall
            
        Returns:
            True if uninstalled successfully, False otherwise
        """
        try:
            # Unload plugin first
            if plugin_id in self.plugin_manager.plugins:
                self.unload_plugin(plugin_id)
            
            # Find plugin directory
            plugin_info = self._find_plugin_info(plugin_id)
            if not plugin_info:
                self.logger.error(f"Plugin not found: {plugin_id}")
                return False
            
            plugin_dir = Path(plugin_info.__dict__.get('plugin_directory', ''))
            if plugin_dir.exists():
                import shutil
                shutil.rmtree(plugin_dir)
                self.logger.info(f"Uninstalled plugin: {plugin_id}")
            
            # Remove from available plugins
            self.available_plugins = [p for p in self.available_plugins if p.id != plugin_id]
            
            # Remove configuration
            if plugin_id in self.plugin_configs:
                del self.plugin_configs[plugin_id]
                self._save_plugin_configs()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error uninstalling plugin {plugin_id}: {e}")
            return False
    
    def auto_load_plugins(self) -> None:
        """Auto-load plugins that are configured for auto-loading."""
        for plugin_info in self.available_plugins:
            if plugin_info.enabled and plugin_info.auto_load:
                if plugin_info.id not in self.plugin_manager.plugins:
                    self.logger.info(f"Auto-loading plugin: {plugin_info.name}")
                    self.load_plugin(plugin_info.id)
    
    def _connect_plugin_signals(self) -> None:
        """Connect plugin manager signals."""
        self.plugin_manager.plugin_loaded.connect(self._on_plugin_loaded)
        self.plugin_manager.plugin_unloaded.connect(self._on_plugin_unloaded)
        self.plugin_manager.plugin_error.connect(self._on_plugin_error)
    
    def _on_plugin_loaded(self, plugin_id: str) -> None:
        """Handle plugin loaded signal."""
        self.logger.info(f"Plugin loaded: {plugin_id}")
        self.data_updated.emit(self.get_data())
    
    def _on_plugin_unloaded(self, plugin_id: str) -> None:
        """Handle plugin unloaded signal."""
        self.logger.info(f"Plugin unloaded: {plugin_id}")
        self.data_updated.emit(self.get_data())
    
    def _on_plugin_error(self, plugin_id: str, error_message: str) -> None:
        """Handle plugin error signal."""
        self.logger.error(f"Plugin error {plugin_id}: {error_message}")
        self.error_occurred.emit(f"Plugin {plugin_id} error", Exception(error_message))
    
    def _find_plugin_info(self, plugin_id: str) -> Optional[PluginInfo]:
        """Find plugin info by ID.
        
        Args:
            plugin_id: Plugin ID to find
            
        Returns:
            PluginInfo instance or None if not found
        """
        for plugin_info in self.available_plugins:
            if plugin_info.id == plugin_id:
                return plugin_info
        return None
    
    def _get_plugin_data(self, loaded_plugin: LoadedPlugin) -> Dict[str, Any]:
        """Get plugin data dictionary.
        
        Args:
            loaded_plugin: Loaded plugin information
            
        Returns:
            Plugin data dictionary
        """
        info = loaded_plugin.info
        return {
            'id': info.id,
            'name': info.name,
            'version': info.version,
            'description': info.description,
            'author': info.author,
            'plugin_type': info.plugin_type.value,
            'state': loaded_plugin.state.value,
            'enabled': info.enabled,
            'auto_load': info.auto_load,
            'dependencies': info.dependencies,
            'tags': info.tags,
            'homepage': info.homepage,
            'license': info.license,
            'load_time': loaded_plugin.load_time.isoformat() if loaded_plugin.load_time else None,
            'error_message': loaded_plugin.error_message
        }
    
    def _load_plugin_configs(self) -> None:
        """Load plugin configurations from file."""
        config_file = Path.home() / ".local" / "share" / "topdeck" / "plugin_configs.json"
        
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    self.plugin_configs = json.load(f)
                self.logger.info(f"Loaded plugin configurations for {len(self.plugin_configs)} plugins")
            except Exception as e:
                self.logger.error(f"Error loading plugin configurations: {e}")
                self.plugin_configs = {}
        else:
            self.plugin_configs = {}
    
    def _save_plugin_configs(self) -> None:
        """Save plugin configurations to file."""
        config_dir = Path.home() / ".local" / "share" / "topdeck"
        config_dir.mkdir(parents=True, exist_ok=True)
        
        config_file = config_dir / "plugin_configs.json"
        
        try:
            with open(config_file, 'w') as f:
                json.dump(self.plugin_configs, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving plugin configurations: {e}")
