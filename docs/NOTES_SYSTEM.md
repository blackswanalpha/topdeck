# TopDeck Notes System

The TopDeck Notes System is a comprehensive note-taking and organization solution with rich text support, categories, templates, and advanced search capabilities.

## Features

### 📝 Rich Text Editing
- **HTML-based formatting**: Bold, italic, underline, colors
- **Font customization**: Size, family, and styling options
- **Structured content**: Headers, lists, code blocks
- **Visual toolbar**: Easy-to-use formatting controls

### 🗂️ Organization
- **Categories**: Color-coded organization system
- **Tags**: Flexible labeling and filtering
- **Priority levels**: Normal, Low, Medium, High
- **Pin/Archive**: Quick access and organization

### 📋 Templates
- **Pre-built templates**: Meeting notes, daily standups
- **Custom templates**: Create your own note structures
- **Dynamic placeholders**: Date, time, datetime insertion
- **Quick creation**: One-click note generation

### 🔍 Search & Filtering
- **Full-text search**: Search across titles and content
- **Category filtering**: Filter by specific categories
- **Tag-based search**: Find notes by tags
- **Advanced filters**: Archived, pinned, priority-based

### 📊 Statistics & Analytics
- **Note counts**: Total, active, archived, pinned
- **Category breakdown**: Notes per category
- **Priority distribution**: Visual priority analysis
- **Template usage**: Track template effectiveness

### 💾 Import/Export
- **JSON export**: Complete data backup
- **Structured format**: Categories, notes, templates
- **Import capability**: Restore from backup files
- **Cross-platform**: Standard JSON format

## Database Schema

### Notes Table
```sql
CREATE TABLE notes (
    id INTEGER PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    content TEXT,
    category_id INTEGER,
    is_pinned BOOLEAN DEFAULT FALSE,
    is_archived BOOLEAN DEFAULT FALSE,
    is_deleted BOOLEAN DEFAULT FALSE,
    priority INTEGER DEFAULT 0,
    tags VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Categories Table
```sql
CREATE TABLE note_categories (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    color VARCHAR(7) DEFAULT '#0057D8',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Templates Table
```sql
CREATE TABLE note_templates (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    title_template VARCHAR(200),
    content_template TEXT,
    default_category_id INTEGER,
    default_tags VARCHAR(500),
    is_system BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## API Reference

### NotesService Class

#### Core Methods
```python
# Create operations
create_note(title, content="", category_id=None, tags=None, priority=0) -> int
create_category(name, description="", color="#0057D8") -> int
create_template(name, title_template="", content_template="", ...) -> int

# Read operations
get_data() -> Dict[str, Any]
search_notes(query, category_id=None, tags=None, include_archived=False) -> List[Dict]
get_note(note_id) -> Dict
get_category(category_id) -> Dict

# Update operations
update_note(note_id, **kwargs) -> bool
update_category(category_id, **kwargs) -> bool

# Delete operations
delete_note(note_id, permanent=False) -> bool
delete_category(category_id) -> bool
```

#### Template Operations
```python
create_note_from_template(template_id, custom_title=None, custom_content=None) -> int
get_templates() -> List[Dict]
```

### Note Model Properties
```python
# Tag management
note.tag_list -> List[str]  # Get tags as list
note.tag_list = ["tag1", "tag2"]  # Set tags from list
note.add_tag("new_tag")  # Add single tag
note.remove_tag("old_tag")  # Remove single tag

# Priority levels
0 = Normal, 1 = Low, 2 = Medium, 3 = High
```

## Usage Examples

### Creating Notes Programmatically
```python
from services.notes_service import NotesService

service = NotesService()

# Create category
cat_id = service.create_category(
    name="Work",
    description="Work-related notes",
    color="#0057D8"
)

# Create note with rich content
note_id = service.create_note(
    title="Meeting Notes",
    content="<h2>Project Meeting</h2><p><strong>Date:</strong> Today</p>",
    category_id=cat_id,
    tags=["meeting", "project"],
    priority=2
)
```

### Searching Notes
```python
# Text search
results = service.search_notes(query="project")

# Category filter
results = service.search_notes(query="", category_id=cat_id)

# Tag search
results = service.search_notes(query="meeting")

# Include archived
results = service.search_notes(query="", include_archived=True)
```

### Using Templates
```python
# Create template
template_id = service.create_template(
    name="Daily Standup",
    title_template="Standup - {date}",
    content_template="<h3>Yesterday:</h3><ul><li></li></ul>",
    default_category_id=cat_id
)

# Create note from template
note_id = service.create_note_from_template(template_id)
```

## Configuration

### Database Settings
```json
{
  "database": {
    "path": "~/.local/share/topdeck/notes.db"
  }
}
```

### Default Categories
The system automatically creates these default categories:
- **General**: Default category for uncategorized notes
- **Tasks**: For to-do items and task management
- **Ideas**: For brainstorming and creative thoughts
- **Meeting Notes**: For meeting documentation
- **Personal**: For personal notes and reminders

## File Locations

- **Database**: `~/.local/share/topdeck/notes.db`
- **Exports**: User-specified locations (JSON format)
- **Logs**: `~/.cache/topdeck/logs/app.log`

## Testing

Run the notes system tests:
```bash
# Test core functionality
python3 test_notes_system.py

# Demo with sample data
python3 demo_notes.py

# Test UI components
python3 src/main.py
```

## Troubleshooting

### Database Issues
- **Permission errors**: Check write access to `~/.local/share/topdeck/`
- **Corruption**: Delete database file to reset (data will be lost)
- **Migration**: Automatic schema updates on startup

### Performance
- **Large databases**: Consider archiving old notes
- **Search speed**: Database indexes on title and content
- **Memory usage**: Notes loaded on-demand

### Import/Export
- **File format**: Ensure JSON files are properly formatted
- **Encoding**: Use UTF-8 encoding for international characters
- **Large files**: May take time to process many notes
