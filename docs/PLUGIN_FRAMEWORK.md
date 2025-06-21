# TopDeck Plugin Framework

The TopDeck Plugin Framework provides a comprehensive extensibility system that allows developers to create custom plugins to extend TopDeck's functionality. The framework supports multiple plugin types and provides a complete lifecycle management system.

## Features

### 🔌 Plugin Types
- **Service Plugins**: Extend TopDeck with new monitoring services
- **View Plugins**: Add custom UI views and dashboards
- **Widget Plugins**: Create reusable UI components
- **Tool Plugins**: Implement utility tools and functions
- **Theme Plugins**: Customize TopDeck's appearance
- **Extension Plugins**: Provide extension points for other plugins

### 🔄 Lifecycle Management
- **Discovery**: Automatic plugin discovery from multiple directories
- **Loading**: Dynamic plugin loading with dependency resolution
- **Activation**: Plugin activation and deactivation
- **Configuration**: Runtime configuration management
- **Installation**: Plugin installation and uninstallation

### 🛡️ Security & Safety
- **Sandboxing**: Safe plugin execution environment
- **Permissions**: Plugin permission system
- **Validation**: Plugin validation and verification
- **Error Handling**: Comprehensive error handling and recovery

## Architecture

### Plugin Framework Core (`src/core/plugin_framework.py`)

The core framework provides base classes and management:

```python
# Plugin base classes
class PluginInterface(ABC)      # Base interface for all plugins
class ServicePlugin(PluginInterface)  # Service plugin base
class ViewPlugin(PluginInterface)     # View plugin base
class WidgetPlugin(PluginInterface)   # Widget plugin base
class ToolPlugin(PluginInterface)     # Tool plugin base
class ThemePlugin(PluginInterface)    # Theme plugin base
class ExtensionPlugin(PluginInterface) # Extension plugin base

# Plugin management
class PluginManager(QObject)    # Central plugin manager
class PluginInfo                # Plugin metadata container
class LoadedPlugin              # Loaded plugin information
```

### Plugin Service (`src/services/plugin_service.py`)

Service for plugin management and integration:

```python
class PluginService(BaseService):
    def discover_plugins() -> List[PluginInfo]
    def load_plugin(plugin_id: str) -> bool
    def unload_plugin(plugin_id: str) -> bool
    def activate_plugin(plugin_id: str) -> bool
    def deactivate_plugin(plugin_id: str) -> bool
    def install_plugin(plugin_path: str) -> bool
    def uninstall_plugin(plugin_id: str) -> bool
```

### Plugin View (`src/ui/views/plugin_view.py`)

Management interface for plugins:

- **Plugin List**: Table view of all available plugins
- **Plugin Details**: Detailed information panel
- **Controls**: Load, unload, enable, disable, configure
- **Installation**: Install and uninstall plugins

## Plugin Development

### Plugin Structure

Each plugin consists of:

```
my_plugin/
├── plugin.json          # Plugin metadata
├── my_plugin.py         # Main plugin code
├── requirements.txt     # Dependencies (optional)
├── config_schema.json   # Configuration schema (optional)
└── assets/             # Plugin assets (optional)
    ├── icons/
    └── styles/
```

### Plugin Metadata (`plugin.json`)

```json
{
  "id": "my_plugin",
  "name": "My Plugin",
  "version": "1.0.0",
  "description": "A sample plugin for TopDeck",
  "author": "Plugin Developer",
  "plugin_type": "view",
  "entry_point": "my_plugin.py",
  "dependencies": [],
  "min_topdeck_version": "1.0.0",
  "max_topdeck_version": "",
  "enabled": true,
  "auto_load": false,
  "config_schema": {
    "type": "object",
    "properties": {
      "setting1": {
        "type": "string",
        "default": "default_value"
      }
    }
  },
  "permissions": ["read_system_info"],
  "tags": ["monitoring", "custom"],
  "homepage": "https://github.com/user/my-plugin",
  "license": "MIT"
}
```

### Required Fields

- **id**: Unique plugin identifier
- **name**: Human-readable plugin name
- **version**: Plugin version (semantic versioning)
- **description**: Plugin description
- **author**: Plugin author/developer
- **plugin_type**: Plugin type (service, view, widget, tool, theme, extension)
- **entry_point**: Main plugin file

### Optional Fields

- **dependencies**: List of required plugin dependencies
- **min_topdeck_version**: Minimum TopDeck version required
- **max_topdeck_version**: Maximum TopDeck version supported
- **enabled**: Whether plugin is enabled by default
- **auto_load**: Whether to auto-load on startup
- **config_schema**: JSON schema for plugin configuration
- **permissions**: Required permissions
- **tags**: Plugin tags for categorization
- **homepage**: Plugin homepage URL
- **license**: Plugin license

## Plugin Types

### 🔧 Service Plugins

Extend TopDeck with new monitoring services:

```python
from core.plugin_framework import ServicePlugin
from services.base_service import BaseService

class MyService(BaseService):
    def get_data(self):
        return {"custom_data": "value"}

class Plugin(ServicePlugin):
    def initialize(self) -> bool:
        self.service = MyService()
        return True
    
    def get_service(self):
        return self.service
```

### 📊 View Plugins

Add custom UI views and dashboards:

```python
from core.plugin_framework import ViewPlugin
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout

class MyWidget(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Custom View"))

class Plugin(ViewPlugin):
    def initialize(self) -> bool:
        self.widget = MyWidget()
        return True
    
    def get_view(self) -> QWidget:
        return self.widget
    
    def get_view_name(self) -> str:
        return "my_custom_view"
```

### 🧩 Widget Plugins

Create reusable UI components:

```python
from core.plugin_framework import WidgetPlugin
from PyQt6.QtWidgets import QWidget, QPushButton

class MyCustomWidget(QWidget):
    def __init__(self):
        super().__init__()
        # Custom widget implementation

class Plugin(WidgetPlugin):
    def initialize(self) -> bool:
        self.widget = MyCustomWidget()
        return True
    
    def get_widget(self) -> QWidget:
        return self.widget
```

### 🛠️ Tool Plugins

Implement utility tools and functions:

```python
from core.plugin_framework import ToolPlugin

class Plugin(ToolPlugin):
    def initialize(self) -> bool:
        return True
    
    def get_tool_name(self) -> str:
        return "my_tool"
    
    def execute(self, *args, **kwargs):
        # Tool implementation
        return "Tool executed"
```

### 🎨 Theme Plugins

Customize TopDeck's appearance:

```python
from core.plugin_framework import ThemePlugin

class Plugin(ThemePlugin):
    def initialize(self) -> bool:
        return True
    
    def get_theme_name(self) -> str:
        return "my_theme"
    
    def get_stylesheet(self) -> str:
        return """
        QMainWindow {
            background-color: #2b2b2b;
            color: #ffffff;
        }
        """
```

### 🔗 Extension Plugins

Provide extension points for other plugins:

```python
from core.plugin_framework import ExtensionPlugin

class Plugin(ExtensionPlugin):
    def initialize(self) -> bool:
        return True
    
    def get_extension_points(self) -> List[str]:
        return ["my_extension_point"]
    
    def handle_extension_call(self, extension_point: str, *args, **kwargs):
        if extension_point == "my_extension_point":
            return "Extension handled"
```

## Plugin Directories

### Default Directories

1. **Built-in Plugins**: `src/plugins/`
2. **User Plugins**: `~/.local/share/topdeck/plugins/`
3. **System Plugins**: `/usr/share/topdeck/plugins/`

### Custom Directories

Add custom plugin directories:

```python
from core.plugin_framework import get_plugin_manager

manager = get_plugin_manager()
manager.add_plugin_directory(Path("/custom/plugin/path"))
```

## Configuration Management

### Plugin Configuration

Plugins can be configured through the plugin manager:

```python
# Get plugin configuration
config = plugin_service.get_plugin_config("my_plugin")

# Set plugin configuration
new_config = {"setting1": "new_value"}
plugin_service.set_plugin_config("my_plugin", new_config)
```

### Configuration Schema

Define configuration schema in `plugin.json`:

```json
{
  "config_schema": {
    "type": "object",
    "properties": {
      "refresh_interval": {
        "type": "integer",
        "minimum": 1000,
        "maximum": 60000,
        "default": 5000,
        "description": "Refresh interval in milliseconds"
      },
      "enabled_features": {
        "type": "array",
        "items": {"type": "string"},
        "default": ["feature1", "feature2"],
        "description": "List of enabled features"
      }
    }
  }
}
```

## Plugin Installation

### Manual Installation

1. **Copy Plugin**: Copy plugin directory to user plugins folder
2. **Discover**: Use "Discover" button in plugin manager
3. **Load**: Load the plugin from the plugin list

### Programmatic Installation

```python
# Install from file/directory
plugin_service.install_plugin("/path/to/plugin")

# Uninstall plugin
plugin_service.uninstall_plugin("plugin_id")
```

### Package Installation

Future support for plugin packages:

```bash
# Install from package
topdeck-plugin install my-plugin.tpkg

# Install from repository
topdeck-plugin install --repo https://plugins.topdeck.com my-plugin
```

## Extension Points

### Registering Extension Points

```python
from core.plugin_framework import get_plugin_manager

manager = get_plugin_manager()

def my_handler(*args, **kwargs):
    return "Extension result"

manager.register_extension_point("my_extension", my_handler)
```

### Calling Extension Points

```python
# Call all handlers for an extension point
results = manager.call_extension_point("my_extension", arg1, arg2)
```

## Security Considerations

### Plugin Permissions

Plugins can request specific permissions:

```json
{
  "permissions": [
    "read_system_info",
    "write_files",
    "network_access",
    "execute_commands"
  ]
}
```

### Sandboxing

- **Limited API Access**: Plugins have restricted access to system APIs
- **Resource Limits**: Memory and CPU usage limits
- **File System Access**: Restricted file system access
- **Network Access**: Controlled network access

### Validation

- **Code Signing**: Plugin code signing verification
- **Dependency Checking**: Dependency validation
- **Version Compatibility**: TopDeck version compatibility checks

## Best Practices

### Plugin Development

1. **Follow Naming Conventions**: Use clear, descriptive names
2. **Handle Errors Gracefully**: Implement proper error handling
3. **Resource Management**: Clean up resources in cleanup()
4. **Configuration**: Support runtime configuration
5. **Documentation**: Provide clear documentation
6. **Testing**: Include unit tests for plugin functionality

### Performance

1. **Lazy Loading**: Load resources only when needed
2. **Efficient Updates**: Minimize update frequency
3. **Memory Management**: Avoid memory leaks
4. **Threading**: Use appropriate threading for long operations

### Compatibility

1. **Version Ranges**: Specify compatible TopDeck versions
2. **Graceful Degradation**: Handle missing features gracefully
3. **API Stability**: Use stable APIs when possible
4. **Backward Compatibility**: Maintain backward compatibility

## Troubleshooting

### Common Issues

1. **Plugin Not Loading**
   - Check plugin.json syntax
   - Verify entry point file exists
   - Check dependencies are met

2. **Import Errors**
   - Ensure Python path is correct
   - Check required modules are installed
   - Verify plugin structure

3. **Configuration Issues**
   - Validate configuration schema
   - Check configuration file format
   - Verify permissions

### Debug Mode

Enable plugin debug logging:

```python
import logging
logging.getLogger("PluginManager").setLevel(logging.DEBUG)
```

## Testing

Run plugin framework tests:

```bash
# Basic functionality test
python3 test_plugin_framework.py

# Full application test
python3 src/main.py
```
