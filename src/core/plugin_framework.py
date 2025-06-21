"""Plugin framework for TopDeck extensibility."""

import os
import sys
import json
import importlib
import importlib.util
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Any, Optional, Type, Callable
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QWidget

from core.logger import get_logger
from core.config_manager import config


class PluginState(Enum):
    """Plugin states."""
    UNLOADED = "unloaded"
    LOADING = "loading"
    LOADED = "loaded"
    ACTIVE = "active"
    ERROR = "error"
    DISABLED = "disabled"


class PluginType(Enum):
    """Plugin types."""
    SERVICE = "service"
    VIEW = "view"
    WIDGET = "widget"
    TOOL = "tool"
    THEME = "theme"
    EXTENSION = "extension"


@dataclass
class PluginInfo:
    """Plugin metadata and information."""
    id: str
    name: str
    version: str
    description: str
    author: str
    plugin_type: PluginType
    entry_point: str
    dependencies: List[str] = None
    min_topdeck_version: str = "1.0.0"
    max_topdeck_version: str = ""
    enabled: bool = True
    auto_load: bool = True
    config_schema: Dict[str, Any] = None
    permissions: List[str] = None
    tags: List[str] = None
    homepage: str = ""
    license: str = ""
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.config_schema is None:
            self.config_schema = {}
        if self.permissions is None:
            self.permissions = []
        if self.tags is None:
            self.tags = []
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = asdict(self)
        data['plugin_type'] = self.plugin_type.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PluginInfo':
        """Create from dictionary."""
        if 'plugin_type' in data:
            data['plugin_type'] = PluginType(data['plugin_type'])
        return cls(**data)


class PluginInterface(ABC):
    """Base interface for all plugins."""
    
    def __init__(self, plugin_info: PluginInfo):
        """Initialize plugin.
        
        Args:
            plugin_info: Plugin metadata
        """
        self.plugin_info = plugin_info
        self.logger = get_logger(f"Plugin.{plugin_info.name}")
        self._config = {}
        self._enabled = True
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the plugin.
        
        Returns:
            True if initialization successful, False otherwise
        """
        pass
    
    @abstractmethod
    def cleanup(self) -> bool:
        """Cleanup plugin resources.
        
        Returns:
            True if cleanup successful, False otherwise
        """
        pass
    
    def get_config(self) -> Dict[str, Any]:
        """Get plugin configuration.
        
        Returns:
            Plugin configuration dictionary
        """
        return self._config.copy()
    
    def set_config(self, config_data: Dict[str, Any]) -> None:
        """Set plugin configuration.
        
        Args:
            config_data: Configuration data
        """
        self._config = config_data.copy()
    
    def is_enabled(self) -> bool:
        """Check if plugin is enabled.
        
        Returns:
            True if enabled, False otherwise
        """
        return self._enabled
    
    def set_enabled(self, enabled: bool) -> None:
        """Set plugin enabled state.
        
        Args:
            enabled: Whether plugin should be enabled
        """
        self._enabled = enabled


class ServicePlugin(PluginInterface):
    """Base class for service plugins."""
    
    @abstractmethod
    def get_service(self):
        """Get the service instance.
        
        Returns:
            Service instance
        """
        pass


class ViewPlugin(PluginInterface):
    """Base class for view plugins."""
    
    @abstractmethod
    def get_view(self) -> QWidget:
        """Get the view widget.
        
        Returns:
            View widget instance
        """
        pass
    
    @abstractmethod
    def get_view_name(self) -> str:
        """Get the view name for registration.
        
        Returns:
            View name
        """
        pass


class WidgetPlugin(PluginInterface):
    """Base class for widget plugins."""
    
    @abstractmethod
    def get_widget(self) -> QWidget:
        """Get the widget instance.
        
        Returns:
            Widget instance
        """
        pass


class ToolPlugin(PluginInterface):
    """Base class for tool plugins."""
    
    @abstractmethod
    def get_tool_name(self) -> str:
        """Get the tool name.
        
        Returns:
            Tool name
        """
        pass
    
    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """Execute the tool.
        
        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments
            
        Returns:
            Tool execution result
        """
        pass


class ThemePlugin(PluginInterface):
    """Base class for theme plugins."""
    
    @abstractmethod
    def get_theme_name(self) -> str:
        """Get the theme name.
        
        Returns:
            Theme name
        """
        pass
    
    @abstractmethod
    def get_stylesheet(self) -> str:
        """Get the theme stylesheet.
        
        Returns:
            CSS stylesheet string
        """
        pass


class ExtensionPlugin(PluginInterface):
    """Base class for extension plugins."""
    
    @abstractmethod
    def get_extension_points(self) -> List[str]:
        """Get extension points this plugin provides.
        
        Returns:
            List of extension point names
        """
        pass
    
    @abstractmethod
    def handle_extension_call(self, extension_point: str, *args, **kwargs) -> Any:
        """Handle extension point call.
        
        Args:
            extension_point: Extension point name
            *args: Positional arguments
            **kwargs: Keyword arguments
            
        Returns:
            Extension result
        """
        pass


@dataclass
class LoadedPlugin:
    """Container for loaded plugin information."""
    info: PluginInfo
    instance: PluginInterface
    module: Any
    state: PluginState
    load_time: datetime
    error_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'info': self.info.to_dict(),
            'state': self.state.value,
            'load_time': self.load_time.isoformat(),
            'error_message': self.error_message,
            'module_name': getattr(self.module, '__name__', 'unknown'),
            'class_name': self.instance.__class__.__name__ if self.instance else 'none'
        }


class PluginManager(QObject):
    """Manager for plugin loading, lifecycle, and coordination."""
    
    # Signals
    plugin_loaded = pyqtSignal(str)  # plugin_id
    plugin_unloaded = pyqtSignal(str)  # plugin_id
    plugin_activated = pyqtSignal(str)  # plugin_id
    plugin_deactivated = pyqtSignal(str)  # plugin_id
    plugin_error = pyqtSignal(str, str)  # plugin_id, error_message
    
    def __init__(self):
        """Initialize plugin manager."""
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        
        # Plugin storage
        self.plugins: Dict[str, LoadedPlugin] = {}
        self.plugin_directories: List[Path] = []
        
        # Extension points
        self.extension_points: Dict[str, List[Callable]] = {}
        
        # Plugin type handlers
        self.type_handlers: Dict[PluginType, Callable] = {
            PluginType.SERVICE: self._handle_service_plugin,
            PluginType.VIEW: self._handle_view_plugin,
            PluginType.WIDGET: self._handle_widget_plugin,
            PluginType.TOOL: self._handle_tool_plugin,
            PluginType.THEME: self._handle_theme_plugin,
            PluginType.EXTENSION: self._handle_extension_plugin
        }
        
        # Setup default plugin directories
        self._setup_plugin_directories()
    
    def _setup_plugin_directories(self) -> None:
        """Setup default plugin directories."""
        # Built-in plugins directory
        builtin_dir = Path(__file__).parent.parent / "plugins"
        if builtin_dir.exists():
            self.plugin_directories.append(builtin_dir)
        
        # User plugins directory
        user_dir = Path.home() / ".local" / "share" / "topdeck" / "plugins"
        user_dir.mkdir(parents=True, exist_ok=True)
        self.plugin_directories.append(user_dir)
        
        # System plugins directory
        system_dir = Path("/usr/share/topdeck/plugins")
        if system_dir.exists():
            self.plugin_directories.append(system_dir)
        
        self.logger.info(f"Plugin directories: {[str(d) for d in self.plugin_directories]}")
    
    def add_plugin_directory(self, directory: Path) -> None:
        """Add a plugin directory.
        
        Args:
            directory: Directory path to add
        """
        if directory.exists() and directory not in self.plugin_directories:
            self.plugin_directories.append(directory)
            self.logger.info(f"Added plugin directory: {directory}")
    
    def discover_plugins(self) -> List[PluginInfo]:
        """Discover available plugins in all directories.
        
        Returns:
            List of discovered plugin information
        """
        discovered = []
        
        for directory in self.plugin_directories:
            if not directory.exists():
                continue
            
            self.logger.info(f"Scanning plugin directory: {directory}")
            
            # Look for plugin.json files
            for plugin_file in directory.rglob("plugin.json"):
                try:
                    plugin_info = self._load_plugin_info(plugin_file)
                    if plugin_info:
                        discovered.append(plugin_info)
                        self.logger.info(f"Discovered plugin: {plugin_info.name} v{plugin_info.version}")
                except Exception as e:
                    self.logger.error(f"Error discovering plugin {plugin_file}: {e}")
        
        return discovered
    
    def _load_plugin_info(self, plugin_file: Path) -> Optional[PluginInfo]:
        """Load plugin information from plugin.json file.

        Args:
            plugin_file: Path to plugin.json file

        Returns:
            PluginInfo instance or None if invalid
        """
        try:
            with open(plugin_file, 'r') as f:
                data = json.load(f)

            # Validate required fields
            required_fields = ['id', 'name', 'version', 'description', 'author', 'plugin_type', 'entry_point']
            for field in required_fields:
                if field not in data:
                    self.logger.error(f"Missing required field '{field}' in {plugin_file}")
                    return None

            # Create plugin info
            plugin_info = PluginInfo.from_dict(data)

            # Store plugin directory separately (not in the dataclass)
            plugin_dir = plugin_file.parent
            plugin_info._plugin_directory = str(plugin_dir)

            return plugin_info

        except Exception as e:
            self.logger.error(f"Error loading plugin info from {plugin_file}: {e}")
            return None

    def load_plugin(self, plugin_info: PluginInfo) -> bool:
        """Load a plugin.

        Args:
            plugin_info: Plugin information

        Returns:
            True if loaded successfully, False otherwise
        """
        plugin_id = plugin_info.id

        if plugin_id in self.plugins:
            self.logger.warning(f"Plugin {plugin_id} already loaded")
            return True

        try:
            self.logger.info(f"Loading plugin: {plugin_info.name}")

            # Check dependencies
            if not self._check_dependencies(plugin_info):
                self.logger.error(f"Dependencies not met for plugin {plugin_id}")
                return False

            # Load plugin module
            module = self._load_plugin_module(plugin_info)
            if not module:
                return False

            # Create plugin instance
            instance = self._create_plugin_instance(plugin_info, module)
            if not instance:
                return False

            # Initialize plugin
            if not instance.initialize():
                self.logger.error(f"Plugin {plugin_id} initialization failed")
                return False

            # Store loaded plugin
            loaded_plugin = LoadedPlugin(
                info=plugin_info,
                instance=instance,
                module=module,
                state=PluginState.LOADED,
                load_time=datetime.now()
            )

            self.plugins[plugin_id] = loaded_plugin

            # Handle plugin type-specific loading
            handler = self.type_handlers.get(plugin_info.plugin_type)
            if handler:
                try:
                    handler(loaded_plugin)
                except Exception as e:
                    self.logger.error(f"Error in type handler for {plugin_id}: {e}")
                    self.unload_plugin(plugin_id)
                    return False

            self.plugin_loaded.emit(plugin_id)
            self.logger.info(f"Successfully loaded plugin: {plugin_info.name}")
            return True

        except Exception as e:
            self.logger.error(f"Error loading plugin {plugin_id}: {e}")
            self.plugin_error.emit(plugin_id, str(e))
            return False

    def unload_plugin(self, plugin_id: str) -> bool:
        """Unload a plugin.

        Args:
            plugin_id: Plugin ID to unload

        Returns:
            True if unloaded successfully, False otherwise
        """
        if plugin_id not in self.plugins:
            self.logger.warning(f"Plugin {plugin_id} not loaded")
            return True

        try:
            loaded_plugin = self.plugins[plugin_id]
            self.logger.info(f"Unloading plugin: {loaded_plugin.info.name}")

            # Deactivate if active
            if loaded_plugin.state == PluginState.ACTIVE:
                self.deactivate_plugin(plugin_id)

            # Cleanup plugin
            if loaded_plugin.instance:
                loaded_plugin.instance.cleanup()

            # Remove from storage
            del self.plugins[plugin_id]

            self.plugin_unloaded.emit(plugin_id)
            self.logger.info(f"Successfully unloaded plugin: {loaded_plugin.info.name}")
            return True

        except Exception as e:
            self.logger.error(f"Error unloading plugin {plugin_id}: {e}")
            return False

    def get_plugin_info(self, plugin_id: str) -> Optional[PluginInfo]:
        """Get plugin information.

        Args:
            plugin_id: Plugin ID

        Returns:
            PluginInfo instance or None if not found
        """
        if plugin_id in self.plugins:
            return self.plugins[plugin_id].info
        return None

    def get_loaded_plugins(self) -> Dict[str, LoadedPlugin]:
        """Get all loaded plugins.

        Returns:
            Dictionary of loaded plugins
        """
        return self.plugins.copy()

    def get_plugins_by_type(self, plugin_type: PluginType) -> List[LoadedPlugin]:
        """Get plugins by type.

        Args:
            plugin_type: Plugin type to filter by

        Returns:
            List of plugins of the specified type
        """
        return [p for p in self.plugins.values() if p.info.plugin_type == plugin_type]

    def _check_dependencies(self, plugin_info: PluginInfo) -> bool:
        """Check if plugin dependencies are met.

        Args:
            plugin_info: Plugin information

        Returns:
            True if dependencies are met, False otherwise
        """
        for dep in plugin_info.dependencies:
            if dep not in self.plugins:
                self.logger.error(f"Dependency {dep} not loaded for plugin {plugin_info.id}")
                return False
        return True

    def _load_plugin_module(self, plugin_info: PluginInfo) -> Optional[Any]:
        """Load plugin module.

        Args:
            plugin_info: Plugin information

        Returns:
            Loaded module or None if failed
        """
        try:
            plugin_dir = Path(getattr(plugin_info, '_plugin_directory', ''))
            entry_point = plugin_info.entry_point

            # Add plugin directory to Python path
            if str(plugin_dir) not in sys.path:
                sys.path.insert(0, str(plugin_dir))

            # Load module
            if entry_point.endswith('.py'):
                # Load from file
                module_path = plugin_dir / entry_point
                spec = importlib.util.spec_from_file_location(plugin_info.id, module_path)
                if not spec or not spec.loader:
                    self.logger.error(f"Could not load module spec for {plugin_info.id}")
                    return None

                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            else:
                # Load from module name
                module = importlib.import_module(entry_point)

            return module

        except Exception as e:
            self.logger.error(f"Error loading module for plugin {plugin_info.id}: {e}")
            return None

    def _create_plugin_instance(self, plugin_info: PluginInfo, module: Any) -> Optional[PluginInterface]:
        """Create plugin instance.

        Args:
            plugin_info: Plugin information
            module: Loaded module

        Returns:
            Plugin instance or None if failed
        """
        try:
            # Look for plugin class
            plugin_class = None

            # Try common class names
            class_names = [
                'Plugin',
                f'{plugin_info.name}Plugin',
                f'{plugin_info.name.replace(" ", "")}Plugin'
            ]

            for class_name in class_names:
                if hasattr(module, class_name):
                    plugin_class = getattr(module, class_name)
                    break

            if not plugin_class:
                self.logger.error(f"No plugin class found in module for {plugin_info.id}")
                return None

            # Verify plugin class inheritance
            if not issubclass(plugin_class, PluginInterface):
                self.logger.error(f"Plugin class does not inherit from PluginInterface: {plugin_info.id}")
                return None

            # Create instance
            instance = plugin_class(plugin_info)
            return instance

        except Exception as e:
            self.logger.error(f"Error creating plugin instance for {plugin_info.id}: {e}")
            return None

    def _handle_service_plugin(self, loaded_plugin: LoadedPlugin) -> None:
        """Handle service plugin loading.

        Args:
            loaded_plugin: Loaded plugin information
        """
        if not isinstance(loaded_plugin.instance, ServicePlugin):
            raise ValueError("Plugin is not a ServicePlugin")

        # Register service with service manager
        from services.base_service import service_manager

        service = loaded_plugin.instance.get_service()
        service_name = f"plugin_{loaded_plugin.info.id}"

        if service_manager.register_service(service_name, service):
            self.logger.info(f"Registered service plugin: {service_name}")
        else:
            raise RuntimeError(f"Failed to register service plugin: {service_name}")

    def _handle_view_plugin(self, loaded_plugin: LoadedPlugin) -> None:
        """Handle view plugin loading.

        Args:
            loaded_plugin: Loaded plugin information
        """
        if not isinstance(loaded_plugin.instance, ViewPlugin):
            raise ValueError("Plugin is not a ViewPlugin")

        # Register view with view manager
        from ui.views.base_view import view_manager

        view = loaded_plugin.instance.get_view()
        view_name = loaded_plugin.instance.get_view_name()

        view_manager.register_view(view_name, view)
        self.logger.info(f"Registered view plugin: {view_name}")

    def _handle_widget_plugin(self, loaded_plugin: LoadedPlugin) -> None:
        """Handle widget plugin loading.

        Args:
            loaded_plugin: Loaded plugin information
        """
        if not isinstance(loaded_plugin.instance, WidgetPlugin):
            raise ValueError("Plugin is not a WidgetPlugin")

        # Widget plugins are handled by the UI layer
        self.logger.info(f"Loaded widget plugin: {loaded_plugin.info.name}")

    def _handle_tool_plugin(self, loaded_plugin: LoadedPlugin) -> None:
        """Handle tool plugin loading.

        Args:
            loaded_plugin: Loaded plugin information
        """
        if not isinstance(loaded_plugin.instance, ToolPlugin):
            raise ValueError("Plugin is not a ToolPlugin")

        # Tool plugins are handled by the tools system
        self.logger.info(f"Loaded tool plugin: {loaded_plugin.info.name}")

    def _handle_theme_plugin(self, loaded_plugin: LoadedPlugin) -> None:
        """Handle theme plugin loading.

        Args:
            loaded_plugin: Loaded plugin information
        """
        if not isinstance(loaded_plugin.instance, ThemePlugin):
            raise ValueError("Plugin is not a ThemePlugin")

        # Theme plugins are handled by the theme system
        self.logger.info(f"Loaded theme plugin: {loaded_plugin.info.name}")

    def _handle_extension_plugin(self, loaded_plugin: LoadedPlugin) -> None:
        """Handle extension plugin loading.

        Args:
            loaded_plugin: Loaded plugin information
        """
        if not isinstance(loaded_plugin.instance, ExtensionPlugin):
            raise ValueError("Plugin is not an ExtensionPlugin")

        # Register extension points
        extension_points = loaded_plugin.instance.get_extension_points()
        for point in extension_points:
            handler = lambda *args, **kwargs: loaded_plugin.instance.handle_extension_call(point, *args, **kwargs)
            self.register_extension_point(point, handler)

        self.logger.info(f"Loaded extension plugin: {loaded_plugin.info.name}")


# Global plugin manager instance
_plugin_manager = None


def get_plugin_manager() -> PluginManager:
    """Get the global plugin manager instance.

    Returns:
        PluginManager instance
    """
    global _plugin_manager
    if _plugin_manager is None:
        _plugin_manager = PluginManager()
    return _plugin_manager
