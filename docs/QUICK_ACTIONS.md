# TopDeck Quick Actions System

The TopDeck Quick Actions System provides rapid access to common tasks, system operations, and TopDeck features through customizable shortcuts and actions. It supports multiple action types and offers a comprehensive management interface.

## Features

### ⚡ Multiple Action Types
- **Command Actions**: Execute shell commands and scripts
- **Python Actions**: Run Python code snippets
- **Internal Actions**: Trigger TopDeck internal functions
- **URL Actions**: Open web links in default browser

### 🎯 Visual Interface
- **Action Grid**: Visual grid layout with customizable action buttons
- **Tabbed Organization**: All Actions, Recent, and Favorites tabs
- **Search & Filter**: Real-time search and category filtering
- **Context Menus**: Right-click actions for additional options

### 📋 Action Management
- **Custom Actions**: Create and edit personalized actions
- **Categories**: Organize actions into logical groups
- **Favorites**: Mark frequently used actions
- **Recent Tracking**: Automatic tracking of recently used actions

### 🔧 Advanced Features
- **Import/Export**: Backup and share action configurations
- **Usage Statistics**: Track action usage and frequency
- **Confirmation Prompts**: Optional confirmation for destructive actions
- **Terminal Integration**: Run commands in terminal windows

## Action Types

### 🖥️ Command Actions
Execute shell commands and system operations:

```json
{
  "action_type": "command",
  "command": "gnome-terminal",
  "run_in_terminal": false,
  "requires_confirmation": false
}
```

**Use Cases:**
- Launch applications
- File operations
- System maintenance
- Script execution

### 🐍 Python Actions
Execute Python code snippets:

```json
{
  "action_type": "python",
  "command": "import os; print(f'Current directory: {os.getcwd()}')"
}
```

**Use Cases:**
- Data processing
- Calculations
- System automation
- Quick scripts

### 🔧 Internal Actions
Trigger TopDeck internal functions:

```json
{
  "action_type": "internal",
  "command": "switch_view",
  "parameters": {"view": "processes"}
}
```

**Available Internal Actions:**
- `refresh_all_views`: Refresh all monitoring views
- `switch_view`: Switch to specific TopDeck view
- `create_note`: Create new note
- `show_system_info`: Display system information

### 🌐 URL Actions
Open web links in browser:

```json
{
  "action_type": "url",
  "command": "https://github.com"
}
```

**Use Cases:**
- Web shortcuts
- Documentation links
- Online tools
- Social media

## Default Actions

### System Category
- **🔄 Refresh All Views**: Refresh all TopDeck monitoring views
- **💻 Open Terminal**: Open a new terminal window
- **📁 Open File Manager**: Open the default file manager
- **📊 System Monitor**: Open GNOME System Monitor

### Maintenance Category
- **🧹 Clean Temp Files**: Clean temporary files and cache
- **📦 Update Package List**: Update package manager database
- **💿 Check Disk Usage**: Show disk usage information

### TopDeck Category
- **⚙️ Task Manager**: Switch to process monitoring view
- **💿 Disk Monitor**: Switch to disk usage view
- **🌐 Network Monitor**: Switch to network monitoring view
- **📝 New Note**: Create a new note

### Quick Access Category
- **🧮 Calculator**: Open calculator application
- **📝 Text Editor**: Open text editor
- **📸 Take Screenshot**: Take a screenshot

### Web Category
- **🐙 GitHub**: Open GitHub in browser
- **📚 Stack Overflow**: Open Stack Overflow in browser

## Architecture

### Quick Actions Service (`src/services/quick_actions_service.py`)

Core service managing actions and execution:

```python
class QuickActionsService(BaseService):
    """Service for managing and executing quick actions."""
    
    def execute_action(action_id: str) -> Dict[str, Any]
    def add_action(action: QuickAction) -> bool
    def update_action(action: QuickAction) -> bool
    def delete_action(action_id: str) -> bool
    def search_actions(query: str) -> List[Dict[str, Any]]
    def toggle_favorite(action_id: str) -> bool
    def export_actions(file_path: str) -> bool
    def import_actions(file_path: str) -> Dict[str, Any]
```

### Quick Action Model (`QuickAction` class)

Action definition and metadata:

```python
@dataclass
class QuickAction:
    id: str                    # Unique identifier
    name: str                  # Display name
    description: str           # Action description
    category: str              # Organization category
    action_type: str           # Type (command, python, internal, url)
    command: str               # Command/code to execute
    parameters: Dict           # Additional parameters
    icon: str                  # Display icon (emoji)
    shortcut: str              # Keyboard shortcut
    enabled: bool              # Enable/disable status
    requires_confirmation: bool # Confirmation requirement
    run_in_terminal: bool      # Terminal execution
```

### Quick Actions View (`src/ui/views/quick_actions_view.py`)

Main UI component with tabbed interface:

- **All Actions Tab**: Grid view with search and filtering
- **Recent Tab**: Recently used actions list
- **Favorites Tab**: Favorite actions list

## Configuration

### Service Configuration
```python
# Quick actions service settings
refresh_interval = 30000     # 30 seconds
max_recent_actions = 20      # Recent actions limit
auto_save = True            # Automatic configuration saving
```

### Action Storage
Actions are stored in JSON format at:
```
~/.local/share/topdeck/quick_actions.json
```

### Configuration Structure
```json
{
  "actions": [
    {
      "id": "unique_id",
      "name": "Action Name",
      "description": "Action description",
      "category": "Category",
      "action_type": "command",
      "command": "command_to_execute",
      "icon": "⚡",
      "enabled": true
    }
  ],
  "recent_actions": ["action_id1", "action_id2"],
  "favorites": ["action_id3", "action_id4"]
}
```

## Usage Examples

### Creating Custom Actions

#### Command Action
```python
from services.quick_actions_service import QuickAction

action = QuickAction(
    id="custom_backup",
    name="Backup Documents",
    description="Backup documents folder",
    category="Maintenance",
    action_type="command",
    command="rsync -av ~/Documents/ ~/Backup/Documents/",
    icon="💾",
    requires_confirmation=True
)
```

#### Python Action
```python
action = QuickAction(
    id="disk_space_check",
    name="Check Disk Space",
    description="Calculate available disk space",
    category="System",
    action_type="python",
    command="""
import shutil
total, used, free = shutil.disk_usage('/')
print(f'Free space: {free // (1024**3)} GB')
""",
    icon="💿"
)
```

#### Internal Action
```python
action = QuickAction(
    id="switch_to_sensors",
    name="Sensor Monitor",
    description="Switch to sensor monitoring view",
    category="TopDeck",
    action_type="internal",
    command="switch_view",
    parameters={"view": "sensors"},
    icon="🌡️"
)
```

### Service Integration
```python
from services.quick_actions_service import QuickActionsService

service = QuickActionsService()

# Execute action
result = service.execute_action("action_id")
if result['success']:
    print(f"Action executed: {result['message']}")

# Search actions
results = service.search_actions("terminal")
print(f"Found {len(results)} matching actions")

# Add to favorites
service.toggle_favorite("action_id")
```

## UI Features

### Action Grid
- **Visual Layout**: Grid of action buttons with icons
- **Responsive Design**: Adapts to window size
- **Category Headers**: Visual separation by category
- **Status Indicators**: Visual feedback for action states

### Search and Filtering
- **Real-time Search**: Instant filtering as you type
- **Category Filter**: Filter by specific categories
- **Combined Filters**: Search within filtered categories

### Context Menus
- **Execute**: Run the action
- **Edit**: Modify action properties
- **Favorite**: Add/remove from favorites
- **Delete**: Remove custom actions

### Action Editor Dialog
- **Form Interface**: Easy-to-use form for action creation
- **Type Selection**: Dropdown for action types
- **Validation**: Input validation and error checking
- **Preview**: Test actions before saving

## Import/Export

### Export Format
```json
{
  "export_info": {
    "application": "TopDeck",
    "version": "1.0.0",
    "export_date": "2024-01-01T12:00:00",
    "total_actions": 25
  },
  "actions": [...]
}
```

### Import Options
- **Overwrite**: Replace existing actions with same ID
- **Skip**: Keep existing actions, import only new ones
- **Merge**: Combine imported actions with existing ones

## Security Considerations

### Command Execution
- **Timeout Protection**: Commands timeout after 30 seconds
- **Confirmation Prompts**: Optional confirmation for destructive actions
- **Terminal Isolation**: Terminal commands run in separate processes

### Python Execution
- **Safe Environment**: Limited built-in functions available
- **Import Restrictions**: Only safe modules accessible
- **Error Handling**: Exceptions caught and reported safely

## Performance

### Optimization Features
- **Lazy Loading**: Actions loaded on-demand
- **Caching**: Recent actions cached for speed
- **Background Execution**: Non-blocking action execution
- **Memory Management**: Efficient storage and cleanup

### Limits
- **Maximum Actions**: 1000 actions per configuration
- **Command Timeout**: 30 seconds for command execution
- **Recent Actions**: 20 most recent actions tracked
- **Search Results**: 100 maximum search results

## Troubleshooting

### Common Issues

1. **Action Not Executing**
   - Check action is enabled
   - Verify command syntax
   - Check file permissions

2. **Command Timeout**
   - Reduce command complexity
   - Use terminal execution for long commands
   - Check system performance

3. **Import/Export Errors**
   - Verify JSON file format
   - Check file permissions
   - Validate action data

### Debug Mode
Enable detailed logging:
```python
import logging
logging.getLogger("QuickActionsService").setLevel(logging.DEBUG)
```

## Testing

Run quick actions tests:
```bash
# Basic functionality test
python3 demo_quick_actions.py

# Comprehensive test suite
python3 test_quick_actions.py

# Full application test
python3 src/main.py
```
