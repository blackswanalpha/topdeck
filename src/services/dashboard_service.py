"""Dashboard service for TopDeck system overview and widgets."""

import json
import uuid
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from services.base_service import BaseService, service_manager
from core.dashboard_framework import DashboardLayout, WidgetConfig, WidgetSize, WidgetType


class DashboardService(BaseService):
    """Service for managing dashboard layouts and widgets."""
    
    def __init__(self, refresh_interval: int = 10000):
        """Initialize dashboard service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        
        # Data storage
        self.layouts: Dict[str, DashboardLayout] = {}
        self.current_layout_id: Optional[str] = None
        self.widget_data: Dict[str, Dict[str, Any]] = {}
        
        # Statistics
        self.stats = {
            'total_layouts': 0,
            'total_widgets': 0,
            'active_widgets': 0,
            'data_sources': 0
        }
        
        # Load layouts and create default if needed
        self._load_layouts()
        if not self.layouts:
            self._create_default_layout()
    
    def get_data(self) -> Dict[str, Any]:
        """Get current dashboard data.

        Returns:
            Dictionary containing dashboard information
        """
        # Prevent recursion by checking if we're already collecting data
        if hasattr(self, '_collecting_data') and self._collecting_data:
            self.logger.debug("DashboardService data collection already in progress, returning cached data")
            return self._get_cached_data()

        self._collecting_data = True

        try:
            # Update statistics
            self._update_statistics()

            # Get current layout
            current_layout = None
            if self.current_layout_id and self.current_layout_id in self.layouts:
                current_layout = self.layouts[self.current_layout_id].to_dict()

            # Get all layouts
            all_layouts = [layout.to_dict() for layout in self.layouts.values()]

            return {
                'current_layout': current_layout,
                'all_layouts': all_layouts,
                'widget_data': self.widget_data,
                'statistics': self.stats,
                'available_data_sources': self._get_available_data_sources(),
                'last_updated': datetime.now().isoformat()
            }
        finally:
            self._collecting_data = False

    def _get_cached_data(self) -> Dict[str, Any]:
        """Get cached dashboard data to prevent recursion."""
        return {
            'current_layout': None,
            'all_layouts': [layout.to_dict() for layout in self.layouts.values()],
            'widget_data': self.widget_data,
            'statistics': self.stats,
            'available_data_sources': [],
            'last_updated': datetime.now().isoformat()
        }
    
    def create_layout(self, name: str, description: str = "", grid_rows: int = 6, grid_cols: int = 4) -> str:
        """Create a new dashboard layout.
        
        Args:
            name: Layout name
            description: Layout description
            grid_rows: Number of grid rows
            grid_cols: Number of grid columns
            
        Returns:
            Layout ID if created successfully, empty string otherwise
        """
        try:
            layout_id = str(uuid.uuid4())
            
            layout = DashboardLayout(
                id=layout_id,
                name=name,
                description=description,
                grid_rows=grid_rows,
                grid_cols=grid_cols
            )
            
            self.layouts[layout_id] = layout
            self._save_layouts()
            
            self.logger.info(f"Created dashboard layout: {name}")
            return layout_id
            
        except Exception as e:
            self.logger.error(f"Error creating layout: {e}")
            return ""
    
    def update_layout(self, layout_id: str, name: str = None, description: str = None,
                     grid_rows: int = None, grid_cols: int = None) -> bool:
        """Update a dashboard layout.
        
        Args:
            layout_id: Layout ID to update
            name: New name (optional)
            description: New description (optional)
            grid_rows: New grid rows (optional)
            grid_cols: New grid columns (optional)
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if layout_id not in self.layouts:
                self.logger.warning(f"Layout not found: {layout_id}")
                return False
            
            layout = self.layouts[layout_id]
            
            if name is not None:
                layout.name = name
            if description is not None:
                layout.description = description
            if grid_rows is not None:
                layout.grid_rows = grid_rows
            if grid_cols is not None:
                layout.grid_cols = grid_cols
            
            layout.updated_at = datetime.now().isoformat()
            self._save_layouts()
            
            self.logger.info(f"Updated dashboard layout: {layout.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating layout: {e}")
            return False
    
    def delete_layout(self, layout_id: str) -> bool:
        """Delete a dashboard layout.
        
        Args:
            layout_id: Layout ID to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            if layout_id not in self.layouts:
                self.logger.warning(f"Layout not found: {layout_id}")
                return False
            
            layout_name = self.layouts[layout_id].name
            del self.layouts[layout_id]
            
            # Switch to another layout if this was current
            if self.current_layout_id == layout_id:
                if self.layouts:
                    self.current_layout_id = next(iter(self.layouts.keys()))
                else:
                    self.current_layout_id = None
            
            self._save_layouts()
            
            self.logger.info(f"Deleted dashboard layout: {layout_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting layout: {e}")
            return False
    
    def set_current_layout(self, layout_id: str) -> bool:
        """Set the current active layout.
        
        Args:
            layout_id: Layout ID to set as current
            
        Returns:
            True if set successfully, False otherwise
        """
        try:
            if layout_id not in self.layouts:
                self.logger.warning(f"Layout not found: {layout_id}")
                return False
            
            self.current_layout_id = layout_id
            self.logger.info(f"Set current layout: {self.layouts[layout_id].name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error setting current layout: {e}")
            return False
    
    def add_widget(self, layout_id: str, widget_config: WidgetConfig) -> bool:
        """Add a widget to a layout.
        
        Args:
            layout_id: Layout ID
            widget_config: Widget configuration
            
        Returns:
            True if added successfully, False otherwise
        """
        try:
            if layout_id not in self.layouts:
                self.logger.warning(f"Layout not found: {layout_id}")
                return False
            
            layout = self.layouts[layout_id]
            
            # Check for position conflicts
            if self._has_position_conflict(layout, widget_config):
                self.logger.warning(f"Position conflict for widget: {widget_config.id}")
                return False
            
            layout.widgets.append(widget_config)
            layout.updated_at = datetime.now().isoformat()
            self._save_layouts()
            
            self.logger.info(f"Added widget to layout: {widget_config.title}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding widget: {e}")
            return False
    
    def update_widget(self, layout_id: str, widget_id: str, widget_config: WidgetConfig) -> bool:
        """Update a widget in a layout.
        
        Args:
            layout_id: Layout ID
            widget_id: Widget ID to update
            widget_config: New widget configuration
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if layout_id not in self.layouts:
                self.logger.warning(f"Layout not found: {layout_id}")
                return False
            
            layout = self.layouts[layout_id]
            
            # Find and update widget
            for i, widget in enumerate(layout.widgets):
                if widget.id == widget_id:
                    layout.widgets[i] = widget_config
                    layout.updated_at = datetime.now().isoformat()
                    self._save_layouts()
                    
                    self.logger.info(f"Updated widget: {widget_config.title}")
                    return True
            
            self.logger.warning(f"Widget not found: {widget_id}")
            return False
            
        except Exception as e:
            self.logger.error(f"Error updating widget: {e}")
            return False
    
    def remove_widget(self, layout_id: str, widget_id: str) -> bool:
        """Remove a widget from a layout.
        
        Args:
            layout_id: Layout ID
            widget_id: Widget ID to remove
            
        Returns:
            True if removed successfully, False otherwise
        """
        try:
            if layout_id not in self.layouts:
                self.logger.warning(f"Layout not found: {layout_id}")
                return False
            
            layout = self.layouts[layout_id]
            
            # Find and remove widget
            for i, widget in enumerate(layout.widgets):
                if widget.id == widget_id:
                    widget_title = widget.title
                    del layout.widgets[i]
                    layout.updated_at = datetime.now().isoformat()
                    self._save_layouts()
                    
                    self.logger.info(f"Removed widget: {widget_title}")
                    return True
            
            self.logger.warning(f"Widget not found: {widget_id}")
            return False
            
        except Exception as e:
            self.logger.error(f"Error removing widget: {e}")
            return False
    
    def get_widget_data(self, widget_id: str) -> Dict[str, Any]:
        """Get data for a specific widget.
        
        Args:
            widget_id: Widget ID
            
        Returns:
            Widget data dictionary
        """
        return self.widget_data.get(widget_id, {})
    
    def _collect_data(self) -> Dict[str, Any]:
        """Collect data for dashboard widgets."""
        try:
            # Collect data from all services for widgets
            self._collect_widget_data()
            
            return self.get_data()
            
        except Exception as e:
            self.logger.error(f"Error in dashboard data collection: {e}")
            return {}
    
    def _collect_widget_data(self) -> None:
        """Collect data for all widgets in current layout."""
        if not self.current_layout_id or self.current_layout_id not in self.layouts:
            return

        current_layout = self.layouts[self.current_layout_id]

        for widget in current_layout.widgets:
            if not widget.enabled:
                continue

            try:
                # Get service name from data source
                service_name = widget.data_source.split('.')[0]

                # Skip dashboard service to prevent recursion
                if service_name == "dashboard":
                    continue

                service = service_manager.get_service(service_name)

                if service and hasattr(service, 'is_running') and service.is_running():
                    try:
                        service_data = service.get_data()
                        if service_data:
                            self.widget_data[widget.id] = {service_name: service_data}
                    except Exception as e:
                        self.logger.debug(f"Error getting data from {service_name} for widget {widget.id}: {e}")

            except Exception as e:
                self.logger.warning(f"Error collecting data for widget {widget.id}: {e}")
    
    def _get_available_data_sources(self) -> List[Dict[str, Any]]:
        """Get available data sources for widgets.

        Returns:
            List of available data sources
        """
        # Prevent recursion by checking if we're already collecting data sources
        if hasattr(self, '_collecting_sources') and self._collecting_sources:
            self.logger.debug("Data source collection already in progress, returning empty list")
            return []

        self._collecting_sources = True
        data_sources = []

        try:
            # Get all registered services
            for service_name in service_manager.get_service_names():
                # Skip dashboard service to prevent recursion
                if service_name == "dashboard":
                    continue

                service = service_manager.get_service(service_name)
                if service and hasattr(service, 'get_data'):
                    try:
                        # Only get data if service is running and not the current service
                        if hasattr(service, 'is_running') and service.is_running():
                            # Get sample data to determine available metrics
                            sample_data = service.get_data()
                            if sample_data:
                                metrics = self._extract_metrics_from_data(sample_data, service_name)
                                data_sources.extend(metrics)
                        else:
                            # Service not running, add basic info
                            data_sources.append({
                                'path': service_name,
                                'name': service_name.title(),
                                'type': 'service',
                                'description': f'{service_name} service data (not running)'
                            })
                    except Exception as e:
                        # Service might not be ready, add basic info
                        self.logger.debug(f"Could not get data from {service_name}: {e}")
                        data_sources.append({
                            'path': service_name,
                            'name': service_name.title(),
                            'type': 'service',
                            'description': f'{service_name} service data (error)'
                        })
        finally:
            self._collecting_sources = False

        return data_sources
    
    def _extract_metrics_from_data(self, data: Dict[str, Any], prefix: str = "") -> List[Dict[str, Any]]:
        """Extract metric paths from service data.
        
        Args:
            data: Service data
            prefix: Path prefix
            
        Returns:
            List of metric definitions
        """
        metrics = []
        
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else key
            
            if isinstance(value, dict):
                # Recursive extraction for nested data
                metrics.extend(self._extract_metrics_from_data(value, path))
            elif isinstance(value, (int, float)):
                # Numeric metric
                metrics.append({
                    'path': path,
                    'name': key.replace('_', ' ').title(),
                    'type': 'numeric',
                    'description': f'{key} metric from {prefix or "service"}'
                })
            elif isinstance(value, str):
                # String metric
                metrics.append({
                    'path': path,
                    'name': key.replace('_', ' ').title(),
                    'type': 'string',
                    'description': f'{key} value from {prefix or "service"}'
                })
        
        return metrics
    
    def _has_position_conflict(self, layout: DashboardLayout, widget_config: WidgetConfig) -> bool:
        """Check if widget position conflicts with existing widgets.
        
        Args:
            layout: Dashboard layout
            widget_config: Widget configuration to check
            
        Returns:
            True if there's a conflict, False otherwise
        """
        # For now, just check if exact position is taken
        # TODO: Implement proper grid collision detection
        for existing_widget in layout.widgets:
            if existing_widget.position == widget_config.position:
                return True
        return False
    
    def _update_statistics(self) -> None:
        """Update dashboard statistics."""
        self.stats['total_layouts'] = len(self.layouts)
        
        total_widgets = 0
        active_widgets = 0
        
        for layout in self.layouts.values():
            total_widgets += len(layout.widgets)
            active_widgets += len([w for w in layout.widgets if w.enabled])
        
        self.stats['total_widgets'] = total_widgets
        self.stats['active_widgets'] = active_widgets
        self.stats['data_sources'] = len(self._get_available_data_sources())
    
    def _load_layouts(self) -> None:
        """Load dashboard layouts from file."""
        layouts_file = Path.home() / ".local" / "share" / "topdeck" / "dashboard_layouts.json"
        
        if layouts_file.exists():
            try:
                with open(layouts_file, 'r') as f:
                    layouts_data = json.load(f)
                
                for layout_data in layouts_data.get('layouts', []):
                    layout = DashboardLayout.from_dict(layout_data)
                    self.layouts[layout.id] = layout
                
                # Load current layout ID
                self.current_layout_id = layouts_data.get('current_layout_id')
                
                self.logger.info(f"Loaded {len(self.layouts)} dashboard layouts")
                
            except Exception as e:
                self.logger.error(f"Error loading dashboard layouts: {e}")
    
    def _save_layouts(self) -> None:
        """Save dashboard layouts to file."""
        layouts_dir = Path.home() / ".local" / "share" / "topdeck"
        layouts_dir.mkdir(parents=True, exist_ok=True)
        
        layouts_file = layouts_dir / "dashboard_layouts.json"
        
        try:
            layouts_data = {
                'layouts': [layout.to_dict() for layout in self.layouts.values()],
                'current_layout_id': self.current_layout_id,
                'saved_at': datetime.now().isoformat()
            }
            
            with open(layouts_file, 'w') as f:
                json.dump(layouts_data, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving dashboard layouts: {e}")
    
    def _create_default_layout(self) -> None:
        """Create default dashboard layout."""
        layout_id = self.create_layout(
            name="System Overview",
            description="Default system monitoring dashboard",
            grid_rows=6,
            grid_cols=4
        )
        
        if layout_id:
            # Add default widgets
            default_widgets = [
                WidgetConfig(
                    id="cpu_usage",
                    title="CPU Usage",
                    widget_type=WidgetType.PROGRESS,
                    size=WidgetSize.MEDIUM,
                    position=(0, 0),
                    data_source="cpu.usage_percent",
                    settings={'unit': '%', 'warning_threshold': 80, 'critical_threshold': 90}
                ),
                WidgetConfig(
                    id="memory_usage",
                    title="Memory Usage",
                    widget_type=WidgetType.PROGRESS,
                    size=WidgetSize.MEDIUM,
                    position=(0, 2),
                    data_source="memory.percent",
                    settings={'unit': '%', 'warning_threshold': 85, 'critical_threshold': 95}
                ),
                WidgetConfig(
                    id="disk_usage",
                    title="Disk Usage",
                    widget_type=WidgetType.METRIC,
                    size=WidgetSize.SMALL,
                    position=(1, 0),
                    data_source="disk.usage_percent",
                    settings={'unit': '%', 'precision': 1}
                ),
                WidgetConfig(
                    id="network_sent",
                    title="Network Sent",
                    widget_type=WidgetType.METRIC,
                    size=WidgetSize.SMALL,
                    position=(1, 1),
                    data_source="network.bytes_sent",
                    settings={'unit': 'MB', 'precision': 2}
                )
            ]
            
            for widget in default_widgets:
                self.add_widget(layout_id, widget)
            
            # Set as current layout
            self.set_current_layout(layout_id)
            
            self.logger.info("Created default dashboard layout")
