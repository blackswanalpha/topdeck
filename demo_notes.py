#!/usr/bin/env python3
"""
Demo script for TopDeck enhanced notes system.

This script demonstrates the notes system functionality including:
- Rich text formatting
- Categories and templates
- Import/Export capabilities
- Statistics and search
"""

import sys
import json
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def create_sample_data():
    """Create sample notes data for demonstration."""
    from services.notes_service import NotesService
    
    print("Creating sample notes data...")
    service = NotesService()
    
    # Create categories
    categories = [
        {"name": "Work", "description": "Work-related notes", "color": "#0057D8"},
        {"name": "Personal", "description": "Personal notes and reminders", "color": "#28a745"},
        {"name": "Ideas", "description": "Creative ideas and brainstorming", "color": "#ffc107"},
        {"name": "Learning", "description": "Study notes and learning materials", "color": "#6f42c1"}
    ]
    
    category_ids = {}
    for cat in categories:
        cat_id = service.create_category(**cat)
        if cat_id:
            category_ids[cat['name']] = cat_id
            print(f"  ✓ Created category: {cat['name']}")
    
    # Create sample notes with rich content
    notes = [
        {
            "title": "Project Planning Meeting",
            "content": """<h2>Project Planning Meeting - Q4 2024</h2>
<p><strong>Date:</strong> Today<br>
<strong>Attendees:</strong> Team leads, Product Manager</p>

<h3>Key Points:</h3>
<ul>
<li><em>Timeline:</em> 3 months for MVP</li>
<li><em>Budget:</em> $50k allocated</li>
<li><em>Resources:</em> 5 developers, 2 designers</li>
</ul>

<h3>Action Items:</h3>
<ol>
<li><span style="color: red;">High Priority:</span> Finalize requirements by Friday</li>
<li>Set up development environment</li>
<li>Create initial wireframes</li>
</ol>""",
            "category": "Work",
            "tags": ["meeting", "planning", "q4"],
            "priority": 3
        },
        {
            "title": "Weekend Trip Ideas",
            "content": """<h2>Weekend Getaway Options</h2>

<h3>Mountain Retreat</h3>
<p><strong>Location:</strong> Blue Ridge Mountains<br>
<strong>Activities:</strong> Hiking, camping, stargazing<br>
<strong>Cost:</strong> ~$200</p>

<h3>Beach Weekend</h3>
<p><strong>Location:</strong> Outer Banks<br>
<strong>Activities:</strong> Swimming, surfing, seafood<br>
<strong>Cost:</strong> ~$300</p>

<p><em>Note:</em> Check weather forecast before booking!</p>""",
            "category": "Personal",
            "tags": ["travel", "weekend", "vacation"],
            "priority": 1
        },
        {
            "title": "App Feature Ideas",
            "content": """<h2>New Feature Brainstorm</h2>

<h3>🚀 High Impact Features</h3>
<ul>
<li><strong>Dark Mode:</strong> User-requested, easy to implement</li>
<li><strong>Export Options:</strong> PDF, Word, Markdown formats</li>
<li><strong>Collaboration:</strong> Share notes with team members</li>
</ul>

<h3>💡 Creative Ideas</h3>
<ul>
<li><em>Voice Notes:</em> Record and transcribe audio</li>
<li><em>Smart Tags:</em> AI-powered auto-tagging</li>
<li><em>Templates:</em> Pre-built note structures</li>
</ul>

<p><span style="background-color: yellow;">Follow up:</span> Survey users for priority ranking</p>""",
            "category": "Ideas",
            "tags": ["features", "brainstorm", "development"],
            "priority": 2
        },
        {
            "title": "Python Advanced Concepts",
            "content": """<h2>Advanced Python Programming</h2>

<h3>Decorators</h3>
<pre><code>def timer(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        print(f"Execution time: {time.time() - start:.2f}s")
        return result
    return wrapper</code></pre>

<h3>Context Managers</h3>
<p>Use <code>with</code> statements for resource management:</p>
<pre><code>with open('file.txt', 'r') as f:
    content = f.read()
# File automatically closed</code></pre>

<h3>List Comprehensions</h3>
<p><strong>Basic:</strong> <code>[x**2 for x in range(10)]</code><br>
<strong>With condition:</strong> <code>[x for x in range(10) if x % 2 == 0]</code></p>""",
            "category": "Learning",
            "tags": ["python", "programming", "advanced"],
            "priority": 2
        }
    ]
    
    # Create notes
    for note in notes:
        category_id = category_ids.get(note["category"])
        note_id = service.create_note(
            title=note["title"],
            content=note["content"],
            category_id=category_id,
            tags=note["tags"],
            priority=note["priority"]
        )
        if note_id:
            print(f"  ✓ Created note: {note['title']}")
    
    # Create templates
    templates = [
        {
            "name": "Daily Standup",
            "title_template": "Daily Standup - {date}",
            "content_template": """<h2>Daily Standup - {date}</h2>

<h3>Yesterday's Accomplishments</h3>
<ul>
<li></li>
</ul>

<h3>Today's Goals</h3>
<ul>
<li></li>
</ul>

<h3>Blockers/Issues</h3>
<ul>
<li>None</li>
</ul>""",
            "default_category_id": category_ids.get("Work")
        },
        {
            "name": "Meeting Notes",
            "title_template": "Meeting: [Topic] - {date}",
            "content_template": """<h2>Meeting Notes</h2>

<p><strong>Date:</strong> {datetime}<br>
<strong>Attendees:</strong> <br>
<strong>Duration:</strong> </p>

<h3>Agenda</h3>
<ol>
<li></li>
</ol>

<h3>Discussion Points</h3>
<ul>
<li></li>
</ul>

<h3>Action Items</h3>
<ol>
<li><strong>Owner:</strong> Task description</li>
</ol>

<h3>Next Steps</h3>
<p></p>""",
            "default_category_id": category_ids.get("Work")
        }
    ]
    
    for template in templates:
        template_id = service.create_template(**template)
        if template_id:
            print(f"  ✓ Created template: {template['name']}")
    
    print(f"\n✓ Sample data created successfully!")
    return service

def demo_search_and_statistics(service):
    """Demonstrate search and statistics features."""
    print("\n" + "="*50)
    print("SEARCH AND STATISTICS DEMO")
    print("="*50)
    
    # Get all data
    data = service.get_data()
    
    print(f"📊 Statistics:")
    print(f"  Total Notes: {len(data['notes'])}")
    print(f"  Categories: {len(data['categories'])}")
    print(f"  Templates: {len(data['templates'])}")
    
    # Search examples
    print(f"\n🔍 Search Examples:")
    
    # Search by keyword
    results = service.search_notes(query="python")
    print(f"  'python' keyword: {len(results)} results")
    
    # Search by category
    work_category = next((c for c in data['categories'] if c['name'] == 'Work'), None)
    if work_category:
        results = service.search_notes(query="", category_id=work_category['id'])
        print(f"  Work category: {len(results)} results")
    
    # Search by tags
    results = service.search_notes(query="meeting")
    print(f"  'meeting' tag: {len(results)} results")

def demo_export_import(service):
    """Demonstrate export/import functionality."""
    print("\n" + "="*50)
    print("EXPORT/IMPORT DEMO")
    print("="*50)
    
    # Export data
    export_file = "demo_notes_export.json"
    try:
        data = service.get_data()
        
        export_data = {
            'export_info': {
                'application': 'TopDeck',
                'version': '1.0.0',
                'total_notes': len(data['notes']),
                'total_categories': len(data['categories'])
            },
            'categories': data['categories'],
            'notes': data['notes'],
            'templates': data['templates']
        }
        
        with open(export_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"✓ Exported {len(data['notes'])} notes to {export_file}")
        
        # Show file size
        file_size = Path(export_file).stat().st_size
        print(f"  File size: {file_size:,} bytes")
        
    except Exception as e:
        print(f"✗ Export failed: {e}")

def main():
    """Run the notes system demo."""
    print("TopDeck Enhanced Notes System Demo")
    print("=" * 40)
    
    try:
        # Create sample data
        service = create_sample_data()
        
        # Demo search and statistics
        demo_search_and_statistics(service)
        
        # Demo export/import
        demo_export_import(service)
        
        print("\n" + "="*50)
        print("DEMO COMPLETE")
        print("="*50)
        print("✓ Notes system with rich text formatting")
        print("✓ Categories and templates")
        print("✓ Search and filtering")
        print("✓ Statistics and analytics")
        print("✓ Export/Import functionality")
        print("\nRun 'python3 src/main.py' to see the full UI!")
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
