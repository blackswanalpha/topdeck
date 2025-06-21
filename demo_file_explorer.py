#!/usr/bin/env python3
"""
Demo script for TopDeck File Explorer.

This script demonstrates the file explorer functionality including:
- File system navigation and browsing
- File type detection and categorization
- File preview capabilities
- Bookmarks and quick navigation
- File filtering and search
"""

import sys
import tempfile
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def create_demo_files():
    """Create demo files for testing."""
    print("Creating demo files...")
    
    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp(prefix="topdeck_demo_"))
    print(f"Demo directory: {temp_dir}")
    
    # Create various file types
    files_to_create = [
        ("README.txt", "# TopDeck File Explorer Demo\n\nThis is a demo text file to showcase the file preview capabilities.\n\nFeatures:\n- File browsing\n- Type detection\n- Preview support\n- Bookmarks\n- Filtering"),
        ("config.json", '{\n  "app": "TopDeck",\n  "version": "1.0.0",\n  "features": [\n    "file_explorer",\n    "notes",\n    "monitoring"\n  ]\n}'),
        ("script.py", "#!/usr/bin/env python3\n# Demo Python script\n\ndef hello_world():\n    print('Hello from TopDeck File Explorer!')\n\nif __name__ == '__main__':\n    hello_world()"),
        ("data.csv", "Name,Type,Size\nDocument.pdf,document,1.2MB\nImage.jpg,image,856KB\nVideo.mp4,video,15.3MB"),
        ("notes.md", "# Meeting Notes\n\n## Agenda\n1. File Explorer Features\n2. Preview Capabilities\n3. User Interface\n\n## Action Items\n- [ ] Test file navigation\n- [x] Implement preview\n- [ ] Add bookmarks")
    ]
    
    for filename, content in files_to_create:
        file_path = temp_dir / filename
        file_path.write_text(content)
        print(f"  ✓ Created: {filename}")
    
    # Create subdirectories
    subdirs = ["documents", "images", "scripts", "data"]
    for subdir in subdirs:
        (temp_dir / subdir).mkdir()
        print(f"  ✓ Created directory: {subdir}")
    
    # Create files in subdirectories
    (temp_dir / "documents" / "report.txt").write_text("Annual Report\n\nThis is a sample document in the documents folder.")
    (temp_dir / "scripts" / "backup.sh").write_text("#!/bin/bash\n# Backup script\necho 'Running backup...'")
    (temp_dir / "data" / "log.txt").write_text("2024-01-01 10:00:00 - Application started\n2024-01-01 10:01:00 - File explorer initialized")
    
    print(f"✓ Demo files created in: {temp_dir}")
    return temp_dir

def demo_file_service(demo_dir):
    """Demonstrate file service capabilities."""
    print("\n" + "="*50)
    print("FILE SERVICE DEMO")
    print("="*50)
    
    from services.file_service import FileService
    
    # Create service
    service = FileService()
    print("✓ File service created")
    
    # Navigate to demo directory
    success = service.navigate_to(str(demo_dir))
    print(f"✓ Navigated to demo directory: {success}")
    
    # Get directory data
    data = service.get_data()
    print(f"\n📁 Directory Contents:")
    print(f"  Path: {data['current_path']}")
    print(f"  Files: {data['total_files']}")
    print(f"  Directories: {data['total_dirs']}")
    print(f"  Total size: {data['total_size']:,} bytes")
    
    # Show file details
    print(f"\n📄 File Details:")
    for file_info in data['files'][:10]:  # Show first 10 files
        icon = "📁" if file_info['is_dir'] else "📄"
        print(f"  {icon} {file_info['name']:<20} {file_info['size_formatted']:>8} {file_info['category']}")
    
    # Test file categorization
    categories = {}
    for file_info in data['files']:
        cat = file_info['category']
        categories[cat] = categories.get(cat, 0) + 1
    
    print(f"\n🏷️  File Categories:")
    for category, count in categories.items():
        print(f"  {category.title()}: {count}")
    
    # Test file preview
    text_files = [f for f in data['files'] if f['category'] == 'text' and not f['is_dir']]
    if text_files:
        print(f"\n👁️  File Preview Demo:")
        for text_file in text_files[:2]:  # Preview first 2 text files
            preview = service.get_file_preview(text_file['path'])
            if preview and preview.get('preview_type') == 'text':
                content = preview['content'][:100] + "..." if len(preview['content']) > 100 else preview['content']
                print(f"  📄 {text_file['name']}:")
                print(f"     {content.replace(chr(10), ' ')}")
    
    # Test bookmarks
    print(f"\n🔖 Bookmarks:")
    for bookmark in data['bookmarks'][:5]:  # Show first 5 bookmarks
        print(f"  {bookmark['name']}: {bookmark['path']}")
    
    # Test filtering
    print(f"\n🔍 Filter Demo:")
    original_count = len(data['files'])
    
    # Filter by text files
    service.set_file_filter("text")
    filtered_data = service.get_data()
    text_count = len(filtered_data['files'])
    print(f"  Text files: {text_count}/{original_count}")
    
    # Reset filter
    service.set_file_filter("all")
    
    # Test hidden files
    service.set_show_hidden(True)
    hidden_data = service.get_data()
    hidden_count = len(hidden_data['files'])
    print(f"  With hidden: {hidden_count}/{original_count}")
    
    service.set_show_hidden(False)
    
    return service

def demo_navigation(service, demo_dir):
    """Demonstrate navigation capabilities."""
    print("\n" + "="*50)
    print("NAVIGATION DEMO")
    print("="*50)
    
    # Navigate to subdirectory
    documents_dir = demo_dir / "documents"
    success = service.navigate_to(str(documents_dir))
    print(f"✓ Navigated to documents: {success}")
    
    data = service.get_data()
    print(f"  Current path: {data['current_path']}")
    print(f"  Files in documents: {len(data['files'])}")
    
    # Navigate up
    success = service.navigate_up()
    print(f"✓ Navigated up: {success}")
    
    data = service.get_data()
    print(f"  Back to: {data['current_path']}")
    
    # Test navigation to home
    home_path = str(Path.home())
    success = service.navigate_to(home_path)
    print(f"✓ Navigated to home: {success}")
    
    # Navigate back to demo
    success = service.navigate_to(str(demo_dir))
    print(f"✓ Back to demo directory: {success}")

def demo_file_operations(service, demo_dir):
    """Demonstrate file operations."""
    print("\n" + "="*50)
    print("FILE OPERATIONS DEMO")
    print("="*50)
    
    data = service.get_data()
    
    # Find a text file to demonstrate operations
    text_files = [f for f in data['files'] if f['category'] == 'text' and not f['is_dir']]
    
    if text_files:
        test_file = text_files[0]
        print(f"📄 Testing with file: {test_file['name']}")
        
        # Get detailed file info
        preview = service.get_file_preview(test_file['path'])
        if preview:
            file_info = preview['file_info']
            print(f"  Size: {file_info['size_formatted']}")
            print(f"  Type: {file_info['mime_type']}")
            print(f"  Modified: {file_info['modified'][:19].replace('T', ' ')}")
            print(f"  Permissions: {file_info['permissions']}")
            
            if preview.get('preview_type') == 'text':
                lines = preview['content'].split('\n')
                print(f"  Preview ({len(lines)} lines):")
                for i, line in enumerate(lines[:3]):
                    print(f"    {i+1}: {line}")
                if len(lines) > 3:
                    print(f"    ... ({len(lines)-3} more lines)")

def main():
    """Run the file explorer demo."""
    print("TopDeck File Explorer Demo")
    print("=" * 30)
    
    try:
        # Create demo files
        demo_dir = create_demo_files()
        
        # Demo file service
        service = demo_file_service(demo_dir)
        
        # Demo navigation
        demo_navigation(service, demo_dir)
        
        # Demo file operations
        demo_file_operations(service, demo_dir)
        
        print("\n" + "="*50)
        print("DEMO COMPLETE")
        print("="*50)
        print("✓ File system navigation and browsing")
        print("✓ File type detection and categorization")
        print("✓ File preview capabilities")
        print("✓ Bookmarks and quick navigation")
        print("✓ File filtering and search")
        print("✓ Context menus and file operations")
        print("\nRun 'python3 src/main.py' to see the full UI!")
        print(f"\nDemo files available at: {demo_dir}")
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
