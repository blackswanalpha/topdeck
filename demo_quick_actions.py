#!/usr/bin/env python3
"""
Demo script for TopDeck Quick Actions System.

This script demonstrates the quick actions functionality including:
- Multiple action types (command, python, internal, url)
- Action categorization and organization
- Search and filtering capabilities
- Favorites and recent actions tracking
- Custom action creation and management
"""

import sys
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def demo_action_types():
    """Demonstrate different action types."""
    print("TopDeck Quick Actions Demo")
    print("=" * 30)
    
    try:
        from services.quick_actions_service import QuickAction
        
        print("✓ Quick Actions service imported successfully")
        
        # Demonstrate different action types
        action_types = {
            "command": {
                "description": "Execute shell commands",
                "example": "echo 'Hello from TopDeck!'",
                "use_cases": ["System commands", "File operations", "Application launching"]
            },
            "python": {
                "description": "Execute Python code",
                "example": "print('Python code executed')",
                "use_cases": ["Data processing", "Calculations", "System automation"]
            },
            "internal": {
                "description": "TopDeck internal functions",
                "example": "refresh_all_views",
                "use_cases": ["View switching", "Data refresh", "UI operations"]
            },
            "url": {
                "description": "Open URLs in browser",
                "example": "https://github.com",
                "use_cases": ["Web shortcuts", "Documentation links", "Online tools"]
            }
        }
        
        print("\n📋 Action Types Available:")
        for action_type, info in action_types.items():
            print(f"\n🔧 {action_type.upper()}")
            print(f"   Description: {info['description']}")
            print(f"   Example: {info['example']}")
            print(f"   Use cases: {', '.join(info['use_cases'])}")
        
        # Create example actions
        example_actions = []
        
        # Command action
        cmd_action = QuickAction(
            id="demo_command",
            name="System Info",
            description="Show system information",
            category="Demo",
            action_type="command",
            command="uname -a",
            icon="💻"
        )
        example_actions.append(cmd_action)
        
        # Python action
        python_action = QuickAction(
            id="demo_python",
            name="Calculate Pi",
            description="Calculate Pi using Python",
            category="Demo",
            action_type="python",
            command="import math; print(f'Pi = {math.pi:.6f}')",
            icon="🐍"
        )
        example_actions.append(python_action)
        
        # Internal action
        internal_action = QuickAction(
            id="demo_internal",
            name="Show System Info",
            description="Display system information",
            category="Demo",
            action_type="internal",
            command="show_system_info",
            icon="ℹ️"
        )
        example_actions.append(internal_action)
        
        # URL action
        url_action = QuickAction(
            id="demo_url",
            name="TopDeck GitHub",
            description="Open TopDeck repository",
            category="Demo",
            action_type="url",
            command="https://github.com",
            icon="🐙"
        )
        example_actions.append(url_action)
        
        print(f"\n✓ Created {len(example_actions)} example actions")
        
        return True
        
    except Exception as e:
        print(f"✗ Action types demo failed: {e}")
        return False

def demo_service_features():
    """Demonstrate service features."""
    print("\n" + "="*50)
    print("SERVICE FEATURES DEMO")
    print("="*50)
    
    try:
        from services.quick_actions_service import QuickActionsService
        
        print("Creating Quick Actions service...")
        service = QuickActionsService()
        print("✓ Service created with default actions")
        
        # Get service data
        data = service.get_data()
        print(f"\n📊 Service Statistics:")
        print(f"  Total actions: {data['total_actions']}")
        print(f"  Categories: {len(data['categories'])}")
        print(f"  Recent actions: {len(data['recent_actions'])}")
        print(f"  Favorite actions: {len(data['favorite_actions'])}")
        
        # Show categories and actions
        print(f"\n📁 Actions by Category:")
        actions_by_category = data['actions']
        for category, actions in actions_by_category.items():
            print(f"  {category}: {len(actions)} actions")
            for action in actions[:3]:  # Show first 3 actions
                print(f"    • {action['icon']} {action['name']}")
            if len(actions) > 3:
                print(f"    ... and {len(actions) - 3} more")
        
        # Demonstrate search
        print(f"\n🔍 Search Demonstration:")
        search_terms = ["terminal", "refresh", "system"]
        for term in search_terms:
            results = service.search_actions(term)
            print(f"  '{term}': {len(results)} results")
            if results:
                print(f"    Example: {results[0]['name']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Service features demo failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def demo_default_actions():
    """Demonstrate default actions available."""
    print("\n" + "="*50)
    print("DEFAULT ACTIONS DEMO")
    print("="*50)
    
    default_categories = {
        "System": [
            "🔄 Refresh All Views - Refresh all TopDeck monitoring views",
            "💻 Open Terminal - Open a new terminal window",
            "📁 Open File Manager - Open the default file manager",
            "📊 System Monitor - Open GNOME System Monitor"
        ],
        "Maintenance": [
            "🧹 Clean Temp Files - Clean temporary files and cache",
            "📦 Update Package List - Update the package manager database",
            "💿 Check Disk Usage - Show disk usage for all mounted filesystems"
        ],
        "TopDeck": [
            "⚙️ Task Manager - Switch to process monitoring view",
            "💿 Disk Monitor - Switch to disk usage view",
            "🌐 Network Monitor - Switch to network monitoring view",
            "📝 New Note - Create a new note"
        ],
        "Quick Access": [
            "🧮 Calculator - Open calculator application",
            "📝 Text Editor - Open text editor",
            "📸 Take Screenshot - Take a screenshot"
        ],
        "Web": [
            "🐙 GitHub - Open GitHub in browser",
            "📚 Stack Overflow - Open Stack Overflow in browser"
        ]
    }
    
    print("Default actions included with TopDeck:")
    print()
    for category, actions in default_categories.items():
        print(f"📂 {category}")
        for action in actions:
            print(f"   {action}")
        print()
    
    return True

def demo_ui_features():
    """Demonstrate UI features."""
    print("\n" + "="*50)
    print("UI FEATURES DEMO")
    print("="*50)
    
    ui_features = [
        "🎯 Action Grid - Visual grid layout with action buttons",
        "🔍 Search & Filter - Real-time search and category filtering",
        "📑 Tabbed Interface - All Actions, Recent, and Favorites tabs",
        "⭐ Favorites System - Mark frequently used actions as favorites",
        "📝 Action Editor - Create and edit custom actions with dialog",
        "🖱️ Context Menus - Right-click actions for additional options",
        "📥📤 Import/Export - Backup and share action configurations",
        "🎨 Visual Indicators - Icons, categories, and status displays",
        "⚡ Quick Execution - One-click action execution",
        "🔄 Auto-refresh - Automatic updates of action lists"
    ]
    
    print("TopDeck Quick Actions UI Features:")
    print()
    for feature in ui_features:
        print(f"  {feature}")
    
    print()
    print("Navigation:")
    print("  • Click action buttons to execute")
    print("  • Use search box to find specific actions")
    print("  • Filter by category using dropdown")
    print("  • Right-click actions for context menu")
    print("  • Switch between All/Recent/Favorites tabs")
    print("  • Create new actions with '➕ New Action' button")
    
    return True

def demo_customization():
    """Demonstrate customization capabilities."""
    print("\n" + "="*50)
    print("CUSTOMIZATION DEMO")
    print("="*50)
    
    customization_features = {
        "Action Creation": [
            "Custom commands and scripts",
            "Python code execution",
            "URL shortcuts",
            "Internal TopDeck functions"
        ],
        "Organization": [
            "Custom categories",
            "Icon selection (emojis)",
            "Descriptions and tooltips",
            "Keyboard shortcuts"
        ],
        "Execution Options": [
            "Run in terminal",
            "Require confirmation",
            "Enable/disable actions",
            "Parameter passing"
        ],
        "Management": [
            "Import/export configurations",
            "Favorites and recent tracking",
            "Usage statistics",
            "Search and filtering"
        ]
    }
    
    print("Customization capabilities:")
    print()
    for category, features in customization_features.items():
        print(f"🔧 {category}")
        for feature in features:
            print(f"   • {feature}")
        print()
    
    return True

def main():
    """Run the quick actions demo."""
    try:
        # Demo action types
        if not demo_action_types():
            return 1
        
        # Demo service features
        if not demo_service_features():
            return 1
        
        # Demo default actions
        if not demo_default_actions():
            return 1
        
        # Demo UI features
        if not demo_ui_features():
            return 1
        
        # Demo customization
        if not demo_customization():
            return 1
        
        print("\n" + "="*50)
        print("DEMO COMPLETE")
        print("="*50)
        print("✓ Quick Actions system successfully demonstrated!")
        print()
        print("Key Features:")
        print("  ✓ Multiple action types (command, python, internal, url)")
        print("  ✓ Comprehensive default action library")
        print("  ✓ Visual grid interface with search and filtering")
        print("  ✓ Favorites and recent actions tracking")
        print("  ✓ Custom action creation and editing")
        print("  ✓ Import/export for configuration management")
        print("  ✓ Integration with TopDeck views and functions")
        print()
        print("To see the Quick Actions in action:")
        print("  1. Run: python3 src/main.py")
        print("  2. Click 'Quick Actions' in the sidebar")
        print("  3. Explore the action grid and tabs")
        print("  4. Try executing some actions")
        print("  5. Create your own custom actions")
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
