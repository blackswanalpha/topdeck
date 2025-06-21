# TopDeck File Explorer

The TopDeck File Explorer is a comprehensive file management system with preview capabilities, advanced navigation, and seamless integration with the TopDeck ecosystem.

## Features

### 🗂️ File System Navigation
- **Directory browsing**: Navigate through the file system with ease
- **Path navigation**: Direct path input and breadcrumb navigation
- **Quick navigation**: Up/back buttons and keyboard shortcuts
- **Bookmarks**: Quick access to frequently used directories

### 📄 File Preview System
- **Text file preview**: View content of text files without opening
- **File metadata**: Size, type, permissions, and timestamps
- **MIME type detection**: Automatic file type identification
- **Category classification**: Organized by file types (text, image, audio, etc.)

### 🔍 Advanced Filtering
- **File type filters**: Filter by category (text, images, documents, etc.)
- **Hidden files toggle**: Show/hide hidden files and directories
- **Real-time filtering**: Instant results as you type
- **Smart categorization**: Automatic grouping by file types

### 📋 File Operations
- **Context menus**: Right-click for file operations
- **System integration**: Open files with default applications
- **Copy operations**: Copy file paths to clipboard
- **File properties**: Detailed file information dialogs

### 🎨 Modern Interface
- **Three-panel layout**: Navigation, file list, and preview
- **Responsive design**: Adapts to different window sizes
- **Visual indicators**: Icons and colors for different file types
- **Sortable columns**: Sort by name, size, type, or date

## Architecture

### File Service (`src/services/file_service.py`)
The core service handling file system operations:

```python
class FileService(BaseService):
    """Service for file system operations and monitoring."""
    
    def get_data() -> Dict[str, Any]
    def list_directory(path: Path) -> List[FileInfo]
    def navigate_to(path: str) -> bool
    def navigate_up() -> bool
    def get_file_preview(file_path: str) -> Optional[Dict[str, Any]]
    def set_file_filter(filter_type: str) -> None
    def set_show_hidden(show: bool) -> None
```

### File Information (`FileInfo` class)
Comprehensive file metadata container:

```python
class FileInfo:
    """File information container."""
    
    # Basic properties
    path: Path
    name: str
    is_dir: bool
    is_file: bool
    is_symlink: bool
    
    # Metadata
    size: int
    modified: datetime
    created: datetime
    permissions: str
    mime_type: str
    category: str
    
    # Methods
    def get_size_formatted() -> str
    def to_dict() -> Dict[str, Any]
```

### File Explorer View (`src/ui/views/file_explorer_view.py`)
The main UI component with three panels:

1. **Left Panel**: Navigation and bookmarks
2. **Center Panel**: File list with sortable table
3. **Right Panel**: File preview and properties

## File Categories

The system automatically categorizes files based on MIME types:

- **📁 Directory**: Folders and directories
- **📄 Text**: Plain text, code, configuration files
- **🖼️ Image**: Photos, graphics, icons
- **🎵 Audio**: Music, sound files
- **🎬 Video**: Movies, video clips
- **📋 Document**: PDFs, Word docs, presentations
- **📦 Archive**: ZIP, TAR, compressed files
- **⚙️ Application**: Executables, binaries
- **📄 Other**: Unknown or miscellaneous files

## Bookmarks

Default bookmarks include:
- **Home**: User home directory
- **Desktop**: Desktop folder
- **Documents**: Documents folder
- **Downloads**: Downloads folder
- **Pictures**: Pictures folder
- **Music**: Music folder
- **Videos**: Videos folder
- **Root**: System root (/)
- **Tmp**: Temporary files (/tmp)

## File Preview

### Supported Preview Types

1. **Text Files** (< 1MB):
   - Plain text files
   - Source code
   - Configuration files
   - Markdown files
   - CSV files

2. **Image Files**:
   - Metadata display
   - File information
   - System default viewer integration

3. **Other Files**:
   - File properties
   - Metadata information
   - System integration for opening

### Preview Limitations
- Text files limited to 5000 characters
- Binary files show metadata only
- Large files (>1MB) show properties only

## Configuration

### Service Configuration
```python
# File service settings
refresh_interval = 10000  # 10 seconds
show_hidden = False       # Hide hidden files by default
file_filter = "all"       # Show all file types
```

### UI Configuration
```python
# File explorer layout
left_panel_width = 200    # Navigation panel
center_panel_width = 500  # File list
right_panel_width = 300   # Preview panel
```

## Usage Examples

### Basic Navigation
```python
from services.file_service import FileService

service = FileService()

# Navigate to directory
service.navigate_to("/home/user/Documents")

# Get directory contents
data = service.get_data()
files = data['files']

# Navigate up
service.navigate_up()
```

### File Filtering
```python
# Filter by file type
service.set_file_filter("text")    # Show only text files
service.set_file_filter("image")   # Show only images
service.set_file_filter("all")     # Show all files

# Toggle hidden files
service.set_show_hidden(True)      # Show hidden files
service.set_show_hidden(False)     # Hide hidden files
```

### File Preview
```python
# Get file preview
preview = service.get_file_preview("/path/to/file.txt")

if preview and preview['preview_type'] == 'text':
    content = preview['content']
    print(f"File content: {content[:100]}...")
```

### Integration with UI
```python
from ui.views.file_explorer_view import FileExplorerView

# Create file explorer view
explorer = FileExplorerView()

# Connect to file operations
explorer.open_file_requested.connect(handle_file_open)
```

## Keyboard Shortcuts

- **Enter**: Open selected file/directory
- **Backspace**: Navigate to parent directory
- **F5**: Refresh current directory
- **Ctrl+L**: Focus path input
- **Ctrl+H**: Toggle hidden files
- **Ctrl+C**: Copy selected file path

## Context Menu Actions

- **Open**: Open file with system default application
- **Copy Path**: Copy file path to clipboard
- **Properties**: Show detailed file information
- **Refresh**: Refresh directory contents

## Error Handling

The file explorer gracefully handles:
- **Permission errors**: Shows accessible files only
- **Invalid paths**: Displays error messages
- **Missing files**: Updates view automatically
- **Network issues**: Timeout and retry mechanisms

## Performance Considerations

- **Lazy loading**: Directories loaded on-demand
- **Caching**: Recent directories cached for speed
- **Throttling**: Prevents excessive file system calls
- **Background processing**: Non-blocking operations

## Testing

Run file explorer tests:
```bash
# Simple component test
python3 simple_file_test.py

# Comprehensive demo
python3 demo_file_explorer.py

# Full application test
python3 src/main.py
```

## Troubleshooting

### Common Issues

1. **Permission Denied**
   - Check file/directory permissions
   - Run with appropriate user privileges

2. **Slow Performance**
   - Reduce refresh interval
   - Avoid large directories
   - Check disk performance

3. **Preview Not Working**
   - Verify file size limits
   - Check MIME type detection
   - Ensure file is readable

### Debug Mode
Enable debug logging for detailed information:
```python
import logging
logging.getLogger("FileService").setLevel(logging.DEBUG)
```
