"""Quick actions service for rapid task execution and shortcuts."""

import os
import subprocess
import json
import shlex
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
from dataclasses import dataclass, asdict

from services.base_service import BaseService
from core.config_manager import config


@dataclass
class QuickAction:
    """Quick action definition."""
    id: str
    name: str
    description: str
    category: str
    action_type: str  # command, python, internal, url
    command: str = ""
    parameters: Dict[str, Any] = None
    icon: str = "⚡"
    shortcut: str = ""
    enabled: bool = True
    requires_confirmation: bool = False
    run_in_terminal: bool = False
    created_at: str = ""
    last_used: str = ""
    use_count: int = 0
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'QuickAction':
        """Create from dictionary."""
        return cls(**data)


class QuickActionsService(BaseService):
    """Service for managing and executing quick actions."""
    
    def __init__(self, refresh_interval: int = 30000):
        """Initialize quick actions service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        self.actions: Dict[str, QuickAction] = {}
        self.categories = set()
        self.recent_actions: List[str] = []
        self.favorites: List[str] = []
        
        # Internal action handlers
        self.internal_handlers: Dict[str, Callable] = {}
        
        # Load actions from configuration
        self._load_actions()
        self._setup_default_actions()
        self._register_internal_handlers()
    
    def get_data(self) -> Dict[str, Any]:
        """Get current quick actions data.
        
        Returns:
            Dictionary containing actions and metadata
        """
        # Organize actions by category
        actions_by_category = {}
        for action in self.actions.values():
            if action.enabled:
                category = action.category
                if category not in actions_by_category:
                    actions_by_category[category] = []
                actions_by_category[category].append(action.to_dict())
        
        # Sort actions within categories by name
        for category in actions_by_category:
            actions_by_category[category].sort(key=lambda x: x['name'])
        
        # Get recent actions
        recent_actions_data = []
        for action_id in self.recent_actions[-10:]:  # Last 10
            if action_id in self.actions:
                recent_actions_data.append(self.actions[action_id].to_dict())
        
        # Get favorite actions
        favorite_actions_data = []
        for action_id in self.favorites:
            if action_id in self.actions:
                favorite_actions_data.append(self.actions[action_id].to_dict())
        
        return {
            "actions": actions_by_category,
            "recent_actions": recent_actions_data,
            "favorite_actions": favorite_actions_data,
            "categories": sorted(list(self.categories)),
            "total_actions": len([a for a in self.actions.values() if a.enabled]),
            "last_updated": datetime.now().isoformat()
        }
    
    def execute_action(self, action_id: str) -> Dict[str, Any]:
        """Execute a quick action.
        
        Args:
            action_id: ID of action to execute
            
        Returns:
            Execution result
        """
        if action_id not in self.actions:
            return {"success": False, "error": f"Action not found: {action_id}"}
        
        action = self.actions[action_id]
        
        if not action.enabled:
            return {"success": False, "error": f"Action is disabled: {action.name}"}
        
        try:
            # Update usage statistics
            action.last_used = datetime.now().isoformat()
            action.use_count += 1
            
            # Add to recent actions
            if action_id in self.recent_actions:
                self.recent_actions.remove(action_id)
            self.recent_actions.append(action_id)
            
            # Keep only last 20 recent actions
            if len(self.recent_actions) > 20:
                self.recent_actions = self.recent_actions[-20:]
            
            # Execute based on action type
            result = self._execute_by_type(action)
            
            # Save updated statistics
            self._save_actions()
            
            self.logger.info(f"Executed action: {action.name}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error executing action {action.name}: {e}")
            return {"success": False, "error": str(e)}
    
    def _execute_by_type(self, action: QuickAction) -> Dict[str, Any]:
        """Execute action based on its type.
        
        Args:
            action: Action to execute
            
        Returns:
            Execution result
        """
        if action.action_type == "command":
            return self._execute_command(action)
        elif action.action_type == "python":
            return self._execute_python(action)
        elif action.action_type == "internal":
            return self._execute_internal(action)
        elif action.action_type == "url":
            return self._execute_url(action)
        else:
            return {"success": False, "error": f"Unknown action type: {action.action_type}"}
    
    def _execute_command(self, action: QuickAction) -> Dict[str, Any]:
        """Execute shell command action.

        SECURITY NOTE: Commands are executed with shell=True to support shell features
        (pipes, redirects, etc.). Commands should only come from trusted sources
        (configuration files, not untrusted user input at runtime).

        Args:
            action: Command action to execute

        Returns:
            Execution result
        """
        try:
            # Validate command is not empty
            if not action.command or not action.command.strip():
                return {"success": False, "error": "Command is empty"}

            if action.run_in_terminal:
                # Open in terminal - properly escape the command to prevent injection
                # Use shlex.quote to safely embed the command in the terminal command
                escaped_command = shlex.quote(f"{action.command}; read -p 'Press Enter to continue...'")
                terminal_cmd = f"gnome-terminal -- bash -c {escaped_command}"
                subprocess.Popen(terminal_cmd, shell=True)
                return {"success": True, "message": f"Command started in terminal: {action.name}"}
            else:
                # Run directly with shell=True
                # Note: shell=True is used here to support shell features like pipes, redirects, etc.
                # Commands should only come from trusted configuration, not untrusted user input
                result = subprocess.run(
                    action.command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                if result.returncode == 0:
                    return {
                        "success": True,
                        "message": f"Command executed successfully: {action.name}",
                        "output": result.stdout
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Command failed with code {result.returncode}",
                        "output": result.stderr
                    }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _execute_python(self, action: QuickAction) -> Dict[str, Any]:
        """Execute Python code action.
        
        Args:
            action: Python action to execute
            
        Returns:
            Execution result
        """
        try:
            # Create safe execution environment
            safe_globals = {
                "__builtins__": {
                    "print": print,
                    "len": len,
                    "str": str,
                    "int": int,
                    "float": float,
                    "bool": bool,
                    "list": list,
                    "dict": dict,
                    "tuple": tuple,
                    "set": set
                },
                "os": os,
                "subprocess": subprocess,
                "Path": Path
            }
            
            # Execute Python code
            exec(action.command, safe_globals)
            
            return {
                "success": True,
                "message": f"Python code executed successfully: {action.name}"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _execute_internal(self, action: QuickAction) -> Dict[str, Any]:
        """Execute internal action.
        
        Args:
            action: Internal action to execute
            
        Returns:
            Execution result
        """
        handler_name = action.command
        if handler_name in self.internal_handlers:
            try:
                result = self.internal_handlers[handler_name](action.parameters)
                return {
                    "success": True,
                    "message": f"Internal action executed: {action.name}",
                    "result": result
                }
            except Exception as e:
                return {"success": False, "error": str(e)}
        else:
            return {"success": False, "error": f"Internal handler not found: {handler_name}"}
    
    def _execute_url(self, action: QuickAction) -> Dict[str, Any]:
        """Execute URL action.
        
        Args:
            action: URL action to execute
            
        Returns:
            Execution result
        """
        try:
            subprocess.run(["xdg-open", action.command], check=True)
            return {
                "success": True,
                "message": f"URL opened: {action.name}"
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def add_action(self, action: QuickAction) -> bool:
        """Add a new quick action.
        
        Args:
            action: Action to add
            
        Returns:
            True if added successfully, False otherwise
        """
        if action.id in self.actions:
            self.logger.warning(f"Action already exists: {action.id}")
            return False
        
        self.actions[action.id] = action
        self.categories.add(action.category)
        self._save_actions()
        
        self.logger.info(f"Added action: {action.name}")
        return True
    
    def update_action(self, action: QuickAction) -> bool:
        """Update an existing action.
        
        Args:
            action: Updated action
            
        Returns:
            True if updated successfully, False otherwise
        """
        if action.id not in self.actions:
            self.logger.warning(f"Action not found: {action.id}")
            return False
        
        self.actions[action.id] = action
        self.categories.add(action.category)
        self._save_actions()
        
        self.logger.info(f"Updated action: {action.name}")
        return True
    
    def delete_action(self, action_id: str) -> bool:
        """Delete an action.
        
        Args:
            action_id: ID of action to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        if action_id not in self.actions:
            return False
        
        action = self.actions[action_id]
        del self.actions[action_id]
        
        # Remove from recent and favorites
        if action_id in self.recent_actions:
            self.recent_actions.remove(action_id)
        if action_id in self.favorites:
            self.favorites.remove(action_id)
        
        self._save_actions()
        
        self.logger.info(f"Deleted action: {action.name}")
        return True
    
    def toggle_favorite(self, action_id: str) -> bool:
        """Toggle action favorite status.
        
        Args:
            action_id: ID of action to toggle
            
        Returns:
            True if now favorite, False if removed from favorites
        """
        if action_id not in self.actions:
            return False
        
        if action_id in self.favorites:
            self.favorites.remove(action_id)
            is_favorite = False
        else:
            self.favorites.append(action_id)
            is_favorite = True
        
        self._save_actions()
        return is_favorite
    
    def search_actions(self, query: str) -> List[Dict[str, Any]]:
        """Search actions by name or description.
        
        Args:
            query: Search query
            
        Returns:
            List of matching actions
        """
        query = query.lower()
        results = []
        
        for action in self.actions.values():
            if not action.enabled:
                continue
            
            if (query in action.name.lower() or 
                query in action.description.lower() or 
                query in action.category.lower()):
                results.append(action.to_dict())
        
        # Sort by relevance (name matches first, then description)
        results.sort(key=lambda x: (
            0 if query in x['name'].lower() else 1,
            x['name'].lower()
        ))
        
        return results

    def _load_actions(self) -> None:
        """Load actions from configuration file."""
        actions_file = Path.home() / ".local" / "share" / "topdeck" / "quick_actions.json"

        if not actions_file.exists():
            return

        try:
            with open(actions_file, 'r') as f:
                data = json.load(f)

            # Load actions
            for action_data in data.get('actions', []):
                action = QuickAction.from_dict(action_data)
                self.actions[action.id] = action
                self.categories.add(action.category)

            # Load metadata
            self.recent_actions = data.get('recent_actions', [])
            self.favorites = data.get('favorites', [])

            self.logger.info(f"Loaded {len(self.actions)} quick actions")

        except Exception as e:
            self.logger.error(f"Error loading actions: {e}")

    def _save_actions(self) -> None:
        """Save actions to configuration file."""
        actions_dir = Path.home() / ".local" / "share" / "topdeck"
        actions_dir.mkdir(parents=True, exist_ok=True)

        actions_file = actions_dir / "quick_actions.json"

        try:
            data = {
                "actions": [action.to_dict() for action in self.actions.values()],
                "recent_actions": self.recent_actions,
                "favorites": self.favorites,
                "last_saved": datetime.now().isoformat()
            }

            with open(actions_file, 'w') as f:
                json.dump(data, f, indent=2)

        except Exception as e:
            self.logger.error(f"Error saving actions: {e}")

    def _setup_default_actions(self) -> None:
        """Setup default quick actions."""
        default_actions = [
            # System actions
            QuickAction(
                id="refresh_all",
                name="Refresh All Views",
                description="Refresh all TopDeck monitoring views",
                category="System",
                action_type="internal",
                command="refresh_all_views",
                icon="🔄"
            ),
            QuickAction(
                id="open_terminal",
                name="Open Terminal",
                description="Open a new terminal window",
                category="System",
                action_type="command",
                command="gnome-terminal",
                icon="💻"
            ),
            QuickAction(
                id="open_file_manager",
                name="Open File Manager",
                description="Open the default file manager",
                category="System",
                action_type="command",
                command="nautilus",
                icon="📁"
            ),
            QuickAction(
                id="system_monitor",
                name="System Monitor",
                description="Open GNOME System Monitor",
                category="System",
                action_type="command",
                command="gnome-system-monitor",
                icon="📊"
            ),

            # Maintenance actions
            QuickAction(
                id="clean_temp",
                name="Clean Temp Files",
                description="Clean temporary files and cache",
                category="Maintenance",
                action_type="command",
                command="find /tmp -type f -atime +7 -delete 2>/dev/null || true",
                icon="🧹",
                requires_confirmation=True
            ),
            QuickAction(
                id="update_package_list",
                name="Update Package List",
                description="Update the package manager database",
                category="Maintenance",
                action_type="command",
                command="sudo apt update",
                icon="📦",
                run_in_terminal=True,
                requires_confirmation=True
            ),
            QuickAction(
                id="disk_usage",
                name="Check Disk Usage",
                description="Show disk usage for all mounted filesystems",
                category="Maintenance",
                action_type="command",
                command="df -h",
                icon="💿",
                run_in_terminal=True
            ),

            # TopDeck actions
            QuickAction(
                id="switch_to_processes",
                name="Task Manager",
                description="Switch to process monitoring view",
                category="TopDeck",
                action_type="internal",
                command="switch_view",
                parameters={"view": "processes"},
                icon="⚙️"
            ),
            QuickAction(
                id="switch_to_disk",
                name="Disk Monitor",
                description="Switch to disk usage view",
                category="TopDeck",
                action_type="internal",
                command="switch_view",
                parameters={"view": "disk"},
                icon="💿"
            ),
            QuickAction(
                id="switch_to_network",
                name="Network Monitor",
                description="Switch to network monitoring view",
                category="TopDeck",
                action_type="internal",
                command="switch_view",
                parameters={"view": "network"},
                icon="🌐"
            ),
            QuickAction(
                id="new_note",
                name="New Note",
                description="Create a new note",
                category="TopDeck",
                action_type="internal",
                command="create_note",
                icon="📝"
            ),

            # Quick access
            QuickAction(
                id="calculator",
                name="Calculator",
                description="Open calculator application",
                category="Quick Access",
                action_type="command",
                command="gnome-calculator",
                icon="🧮"
            ),
            QuickAction(
                id="text_editor",
                name="Text Editor",
                description="Open text editor",
                category="Quick Access",
                action_type="command",
                command="gedit",
                icon="📝"
            ),
            QuickAction(
                id="screenshot",
                name="Take Screenshot",
                description="Take a screenshot",
                category="Quick Access",
                action_type="command",
                command="gnome-screenshot -i",
                icon="📸"
            ),

            # Web shortcuts
            QuickAction(
                id="open_github",
                name="GitHub",
                description="Open GitHub in browser",
                category="Web",
                action_type="url",
                command="https://github.com",
                icon="🐙"
            ),
            QuickAction(
                id="open_stackoverflow",
                name="Stack Overflow",
                description="Open Stack Overflow in browser",
                category="Web",
                action_type="url",
                command="https://stackoverflow.com",
                icon="📚"
            )
        ]

        # Add default actions if they don't exist
        for action in default_actions:
            if action.id not in self.actions:
                self.actions[action.id] = action
                self.categories.add(action.category)

        # Save if we added any new actions
        if default_actions:
            self._save_actions()

    def _register_internal_handlers(self) -> None:
        """Register internal action handlers."""
        self.internal_handlers = {
            "refresh_all_views": self._handle_refresh_all_views,
            "switch_view": self._handle_switch_view,
            "create_note": self._handle_create_note,
            "show_system_info": self._handle_show_system_info
        }

    def _handle_refresh_all_views(self, parameters: Dict[str, Any]) -> str:
        """Handle refresh all views action."""
        from services.base_service import service_manager

        # Refresh all registered services
        for service_name in service_manager.get_service_names():
            service = service_manager.get_service(service_name)
            if service and hasattr(service, 'refresh_now'):
                service.refresh_now()

        return "All views refreshed"

    def _handle_switch_view(self, parameters: Dict[str, Any]) -> str:
        """Handle switch view action."""
        view_name = parameters.get('view', 'home')
        # This will be handled by the UI layer
        return f"Switching to {view_name} view"

    def _handle_create_note(self, parameters: Dict[str, Any]) -> str:
        """Handle create note action."""
        # This will be handled by the UI layer
        return "Creating new note"

    def _handle_show_system_info(self, parameters: Dict[str, Any]) -> str:
        """Handle show system info action."""
        import platform
        import psutil

        info = f"System: {platform.system()} {platform.release()}\n"
        info += f"Machine: {platform.machine()}\n"
        info += f"Processor: {platform.processor()}\n"
        info += f"Memory: {psutil.virtual_memory().total // (1024**3)} GB\n"
        info += f"CPU Cores: {psutil.cpu_count()}"

        return info

    def export_actions(self, file_path: str) -> bool:
        """Export actions to file.

        Args:
            file_path: Path to export file

        Returns:
            True if exported successfully, False otherwise
        """
        try:
            export_data = {
                "export_info": {
                    "application": "TopDeck",
                    "version": config.get('app.version', '1.0.0'),
                    "export_date": datetime.now().isoformat(),
                    "total_actions": len(self.actions)
                },
                "actions": [action.to_dict() for action in self.actions.values()]
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2)

            self.logger.info(f"Exported {len(self.actions)} actions to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Error exporting actions: {e}")
            return False

    def import_actions(self, file_path: str, overwrite: bool = False) -> Dict[str, Any]:
        """Import actions from file.

        Args:
            file_path: Path to import file
            overwrite: Whether to overwrite existing actions

        Returns:
            Import result
        """
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)

            imported_actions = data.get('actions', [])
            imported_count = 0
            skipped_count = 0

            for action_data in imported_actions:
                action = QuickAction.from_dict(action_data)

                if action.id in self.actions and not overwrite:
                    skipped_count += 1
                    continue

                self.actions[action.id] = action
                self.categories.add(action.category)
                imported_count += 1

            self._save_actions()

            result = {
                "success": True,
                "imported": imported_count,
                "skipped": skipped_count,
                "total": len(imported_actions)
            }

            self.logger.info(f"Imported {imported_count} actions, skipped {skipped_count}")
            return result

        except Exception as e:
            self.logger.error(f"Error importing actions: {e}")
            return {"success": False, "error": str(e)}
