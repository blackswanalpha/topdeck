"""Alerts and notifications framework for TopDeck."""

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Any, Optional, Callable, Union
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal, QTimer

from core.logger import get_logger
from core.config_manager import config


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    ERROR = "error"


class AlertState(Enum):
    """Alert states."""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


class ConditionOperator(Enum):
    """Condition operators for alert rules."""
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    GREATER_EQUAL = "gte"
    LESS_EQUAL = "lte"
    EQUAL = "eq"
    NOT_EQUAL = "ne"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    REGEX_MATCH = "regex"
    CHANGE_PERCENT = "change_percent"


class NotificationChannel(Enum):
    """Notification delivery channels."""
    DESKTOP = "desktop"
    EMAIL = "email"
    SOUND = "sound"
    LOG = "log"
    WEBHOOK = "webhook"
    SYSTEM_TRAY = "system_tray"


@dataclass
class AlertCondition:
    """Alert condition definition."""
    metric_path: str  # e.g., "cpu.usage_percent", "memory.percent"
    operator: ConditionOperator
    threshold: Union[float, int, str]
    duration: int = 0  # seconds condition must persist
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'metric_path': self.metric_path,
            'operator': self.operator.value,
            'threshold': self.threshold,
            'duration': self.duration
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AlertCondition':
        """Create from dictionary."""
        return cls(
            metric_path=data['metric_path'],
            operator=ConditionOperator(data['operator']),
            threshold=data['threshold'],
            duration=data.get('duration', 0)
        )


@dataclass
class AlertRule:
    """Alert rule definition."""
    id: str
    name: str
    description: str
    conditions: List[AlertCondition]
    severity: AlertSeverity
    enabled: bool = True
    notification_channels: List[NotificationChannel] = None
    cooldown_period: int = 300  # seconds between repeated alerts
    auto_resolve: bool = True
    tags: List[str] = None
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if self.notification_channels is None:
            self.notification_channels = [NotificationChannel.DESKTOP]
        if self.tags is None:
            self.tags = []
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'conditions': [c.to_dict() for c in self.conditions],
            'severity': self.severity.value,
            'enabled': self.enabled,
            'notification_channels': [c.value for c in self.notification_channels],
            'cooldown_period': self.cooldown_period,
            'auto_resolve': self.auto_resolve,
            'tags': self.tags,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AlertRule':
        """Create from dictionary."""
        return cls(
            id=data['id'],
            name=data['name'],
            description=data['description'],
            conditions=[AlertCondition.from_dict(c) for c in data['conditions']],
            severity=AlertSeverity(data['severity']),
            enabled=data.get('enabled', True),
            notification_channels=[NotificationChannel(c) for c in data.get('notification_channels', ['desktop'])],
            cooldown_period=data.get('cooldown_period', 300),
            auto_resolve=data.get('auto_resolve', True),
            tags=data.get('tags', []),
            created_at=data.get('created_at', ''),
            updated_at=data.get('updated_at', '')
        )


@dataclass
class Alert:
    """Active alert instance."""
    id: str
    rule_id: str
    rule_name: str
    message: str
    severity: AlertSeverity
    state: AlertState
    triggered_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    acknowledged_by: str = ""
    resolution_message: str = ""
    metric_values: Dict[str, Any] = None
    tags: List[str] = None
    
    def __post_init__(self):
        if self.metric_values is None:
            self.metric_values = {}
        if self.tags is None:
            self.tags = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'rule_id': self.rule_id,
            'rule_name': self.rule_name,
            'message': self.message,
            'severity': self.severity.value,
            'state': self.state.value,
            'triggered_at': self.triggered_at.isoformat(),
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'acknowledged_by': self.acknowledged_by,
            'resolution_message': self.resolution_message,
            'metric_values': self.metric_values,
            'tags': self.tags
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Alert':
        """Create from dictionary."""
        return cls(
            id=data['id'],
            rule_id=data['rule_id'],
            rule_name=data['rule_name'],
            message=data['message'],
            severity=AlertSeverity(data['severity']),
            state=AlertState(data['state']),
            triggered_at=datetime.fromisoformat(data['triggered_at']),
            acknowledged_at=datetime.fromisoformat(data['acknowledged_at']) if data.get('acknowledged_at') else None,
            resolved_at=datetime.fromisoformat(data['resolved_at']) if data.get('resolved_at') else None,
            acknowledged_by=data.get('acknowledged_by', ''),
            resolution_message=data.get('resolution_message', ''),
            metric_values=data.get('metric_values', {}),
            tags=data.get('tags', [])
        )


class NotificationHandler(ABC):
    """Base class for notification handlers."""
    
    def __init__(self, channel: NotificationChannel, config: Dict[str, Any] = None):
        """Initialize notification handler.
        
        Args:
            channel: Notification channel
            config: Handler configuration
        """
        self.channel = channel
        self.config = config or {}
        self.logger = get_logger(f"NotificationHandler.{channel.value}")
        self.enabled = True
    
    @abstractmethod
    def send_notification(self, alert: Alert, rule: AlertRule) -> bool:
        """Send notification for alert.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        pass
    
    def is_enabled(self) -> bool:
        """Check if handler is enabled.
        
        Returns:
            True if enabled, False otherwise
        """
        return self.enabled
    
    def set_enabled(self, enabled: bool) -> None:
        """Set handler enabled state.
        
        Args:
            enabled: Whether handler should be enabled
        """
        self.enabled = enabled


class ConditionEvaluator:
    """Evaluates alert conditions against metric data."""
    
    def __init__(self):
        """Initialize condition evaluator."""
        self.logger = get_logger(self.__class__.__name__)
        self._metric_history: Dict[str, List[tuple]] = {}  # metric_path -> [(timestamp, value), ...]
        self._condition_states: Dict[str, Dict[str, Any]] = {}  # condition_id -> state
    
    def evaluate_condition(self, condition: AlertCondition, metric_data: Dict[str, Any]) -> bool:
        """Evaluate a single condition.
        
        Args:
            condition: Alert condition
            metric_data: Current metric data
            
        Returns:
            True if condition is met, False otherwise
        """
        try:
            # Get metric value
            value = self._get_metric_value(condition.metric_path, metric_data)
            if value is None:
                return False
            
            # Store metric history
            self._store_metric_value(condition.metric_path, value)
            
            # Evaluate condition
            condition_met = self._evaluate_operator(condition.operator, value, condition.threshold)
            
            # Check duration requirement
            if condition.duration > 0:
                return self._check_duration_requirement(condition, condition_met)
            
            return condition_met
            
        except Exception as e:
            self.logger.error(f"Error evaluating condition {condition.metric_path}: {e}")
            return False
    
    def evaluate_rule(self, rule: AlertRule, metric_data: Dict[str, Any]) -> bool:
        """Evaluate all conditions in a rule.
        
        Args:
            rule: Alert rule
            metric_data: Current metric data
            
        Returns:
            True if all conditions are met, False otherwise
        """
        if not rule.enabled:
            return False
        
        # All conditions must be met (AND logic)
        for condition in rule.conditions:
            if not self.evaluate_condition(condition, metric_data):
                return False
        
        return True
    
    def _get_metric_value(self, metric_path: str, metric_data: Dict[str, Any]) -> Any:
        """Get metric value from data using dot notation path.
        
        Args:
            metric_path: Dot-separated path to metric
            metric_data: Metric data dictionary
            
        Returns:
            Metric value or None if not found
        """
        try:
            parts = metric_path.split('.')
            value = metric_data
            
            for part in parts:
                if isinstance(value, dict) and part in value:
                    value = value[part]
                else:
                    return None
            
            return value
            
        except Exception:
            return None
    
    def _store_metric_value(self, metric_path: str, value: Any) -> None:
        """Store metric value in history.
        
        Args:
            metric_path: Metric path
            value: Metric value
        """
        timestamp = time.time()
        
        if metric_path not in self._metric_history:
            self._metric_history[metric_path] = []
        
        history = self._metric_history[metric_path]
        history.append((timestamp, value))
        
        # Keep only last 1000 entries or 1 hour of data
        cutoff_time = timestamp - 3600  # 1 hour
        self._metric_history[metric_path] = [
            (t, v) for t, v in history[-1000:] if t > cutoff_time
        ]
    
    def _evaluate_operator(self, operator: ConditionOperator, value: Any, threshold: Any) -> bool:
        """Evaluate operator condition.
        
        Args:
            operator: Condition operator
            value: Current value
            threshold: Threshold value
            
        Returns:
            True if condition is met, False otherwise
        """
        try:
            if operator == ConditionOperator.GREATER_THAN:
                return float(value) > float(threshold)
            elif operator == ConditionOperator.LESS_THAN:
                return float(value) < float(threshold)
            elif operator == ConditionOperator.GREATER_EQUAL:
                return float(value) >= float(threshold)
            elif operator == ConditionOperator.LESS_EQUAL:
                return float(value) <= float(threshold)
            elif operator == ConditionOperator.EQUAL:
                return value == threshold
            elif operator == ConditionOperator.NOT_EQUAL:
                return value != threshold
            elif operator == ConditionOperator.CONTAINS:
                return str(threshold) in str(value)
            elif operator == ConditionOperator.NOT_CONTAINS:
                return str(threshold) not in str(value)
            elif operator == ConditionOperator.REGEX_MATCH:
                import re
                return bool(re.search(str(threshold), str(value)))
            elif operator == ConditionOperator.CHANGE_PERCENT:
                return self._evaluate_change_percent(value, threshold)
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"Error evaluating operator {operator}: {e}")
            return False
    
    def _evaluate_change_percent(self, current_value: Any, threshold_percent: Any) -> bool:
        """Evaluate percentage change condition.
        
        Args:
            current_value: Current metric value
            threshold_percent: Percentage change threshold
            
        Returns:
            True if change exceeds threshold, False otherwise
        """
        # Implementation would compare with historical values
        # For now, return False as placeholder
        return False
    
    def _check_duration_requirement(self, condition: AlertCondition, condition_met: bool) -> bool:
        """Check if condition has been met for required duration.
        
        Args:
            condition: Alert condition
            condition_met: Whether condition is currently met
            
        Returns:
            True if duration requirement is satisfied, False otherwise
        """
        condition_id = f"{condition.metric_path}_{condition.operator.value}_{condition.threshold}"
        current_time = time.time()
        
        if condition_id not in self._condition_states:
            self._condition_states[condition_id] = {
                'first_met': None,
                'last_checked': current_time
            }
        
        state = self._condition_states[condition_id]
        
        if condition_met:
            if state['first_met'] is None:
                state['first_met'] = current_time
            
            # Check if duration requirement is met
            duration_met = (current_time - state['first_met']) >= condition.duration
            state['last_checked'] = current_time
            return duration_met
        else:
            # Reset state if condition is not met
            state['first_met'] = None
            state['last_checked'] = current_time
            return False
