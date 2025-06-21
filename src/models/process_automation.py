"""Process automation models for advanced process management."""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid


class ProcessConditionType(Enum):
    """Types of process monitoring conditions."""
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    RUNTIME = "runtime"
    STATUS = "status"
    THREAD_COUNT = "thread_count"
    FILE_DESCRIPTOR_COUNT = "fd_count"
    CHILD_COUNT = "child_count"
    CUSTOM = "custom"


class ProcessActionType(Enum):
    """Types of automated process actions."""
    KILL = "kill"
    SUSPEND = "suspend"
    RESUME = "resume"
    RESTART = "restart"
    CHANGE_PRIORITY = "change_priority"
    SEND_SIGNAL = "send_signal"
    LOG_EVENT = "log_event"
    ALERT = "alert"
    CUSTOM = "custom"


class ComparisonOperator(Enum):
    """Comparison operators for conditions."""
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    GREATER_EQUAL = "gte"
    LESS_EQUAL = "lte"
    EQUAL = "eq"
    NOT_EQUAL = "ne"
    CONTAINS = "contains"
    MATCHES = "matches"


@dataclass
class ProcessCondition:
    """Condition for process monitoring."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    condition_type: ProcessConditionType = ProcessConditionType.CPU_USAGE
    operator: ComparisonOperator = ComparisonOperator.GREATER_THAN
    threshold: Any = 80.0
    duration_seconds: int = 60  # How long condition must persist
    custom_expression: Optional[str] = None  # For custom conditions
    enabled: bool = True
    
    def evaluate(self, process_data: Dict[str, Any], duration: float = 0) -> bool:
        """Evaluate condition against process data.
        
        Args:
            process_data: Process information dictionary
            duration: How long the condition has been true (seconds)
            
        Returns:
            True if condition is met
        """
        if not self.enabled:
            return False
        
        # Check duration requirement
        if duration < self.duration_seconds:
            return False
        
        # Get value based on condition type
        if self.condition_type == ProcessConditionType.CPU_USAGE:
            value = process_data.get('cpu_percent', 0)
        elif self.condition_type == ProcessConditionType.MEMORY_USAGE:
            value = process_data.get('memory_percent', 0)
        elif self.condition_type == ProcessConditionType.RUNTIME:
            create_time = process_data.get('create_time', 0)
            value = (datetime.now().timestamp() - create_time) / 3600  # Hours
        elif self.condition_type == ProcessConditionType.STATUS:
            value = process_data.get('status', '')
        elif self.condition_type == ProcessConditionType.THREAD_COUNT:
            value = process_data.get('num_threads', 0)
        elif self.condition_type == ProcessConditionType.FILE_DESCRIPTOR_COUNT:
            value = process_data.get('num_fds', 0)
        elif self.condition_type == ProcessConditionType.CHILD_COUNT:
            value = len(process_data.get('children', []))
        elif self.condition_type == ProcessConditionType.CUSTOM:
            return self._evaluate_custom(process_data)
        else:
            return False
        
        # Apply comparison operator
        return self._compare_values(value, self.threshold, self.operator)
    
    def _evaluate_custom(self, process_data: Dict[str, Any]) -> bool:
        """Evaluate custom expression."""
        if not self.custom_expression:
            return False
        
        try:
            # Create safe evaluation environment
            safe_globals = {
                "__builtins__": {},
                "process": process_data,
                "datetime": datetime,
                "len": len,
                "str": str,
                "int": int,
                "float": float
            }
            
            return bool(eval(self.custom_expression, safe_globals))
        except Exception:
            return False
    
    def _compare_values(self, value: Any, threshold: Any, operator: ComparisonOperator) -> bool:
        """Compare values using operator."""
        try:
            if operator == ComparisonOperator.GREATER_THAN:
                return value > threshold
            elif operator == ComparisonOperator.LESS_THAN:
                return value < threshold
            elif operator == ComparisonOperator.GREATER_EQUAL:
                return value >= threshold
            elif operator == ComparisonOperator.LESS_EQUAL:
                return value <= threshold
            elif operator == ComparisonOperator.EQUAL:
                return value == threshold
            elif operator == ComparisonOperator.NOT_EQUAL:
                return value != threshold
            elif operator == ComparisonOperator.CONTAINS:
                return str(threshold) in str(value)
            elif operator == ComparisonOperator.MATCHES:
                import re
                return bool(re.search(str(threshold), str(value)))
            else:
                return False
        except Exception:
            return False


@dataclass
class ProcessAction:
    """Action to take when condition is met."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    action_type: ProcessActionType = ProcessActionType.LOG_EVENT
    parameters: Dict[str, Any] = field(default_factory=dict)
    delay_seconds: int = 0  # Delay before executing action
    enabled: bool = True
    
    def execute(self, pid: int, process_data: Dict[str, Any], executor: Callable) -> bool:
        """Execute the action.
        
        Args:
            pid: Process ID
            process_data: Process information
            executor: Function to execute the action
            
        Returns:
            True if action executed successfully
        """
        if not self.enabled:
            return False
        
        try:
            return executor(self, pid, process_data)
        except Exception:
            return False


@dataclass
class ProcessRule:
    """Process monitoring and automation rule."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    process_pattern: str = "*"  # Process name pattern (glob or regex)
    conditions: List[ProcessCondition] = field(default_factory=list)
    actions: List[ProcessAction] = field(default_factory=list)
    cooldown_seconds: int = 300  # Minimum time between rule executions
    max_executions: Optional[int] = None  # Maximum executions per process
    enabled: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_executed: Optional[datetime] = None
    execution_count: int = 0
    
    def matches_process(self, process_name: str) -> bool:
        """Check if rule applies to process.
        
        Args:
            process_name: Name of the process
            
        Returns:
            True if rule applies to this process
        """
        if not self.enabled:
            return False
        
        import fnmatch
        import re
        
        # Try glob pattern first
        if fnmatch.fnmatch(process_name, self.process_pattern):
            return True
        
        # Try regex pattern
        try:
            return bool(re.search(self.process_pattern, process_name))
        except re.error:
            return False
    
    def can_execute(self) -> bool:
        """Check if rule can be executed (cooldown and max executions).
        
        Returns:
            True if rule can be executed
        """
        if not self.enabled:
            return False
        
        # Check max executions
        if self.max_executions and self.execution_count >= self.max_executions:
            return False
        
        # Check cooldown
        if self.last_executed:
            elapsed = datetime.now(timezone.utc) - self.last_executed
            if elapsed.total_seconds() < self.cooldown_seconds:
                return False
        
        return True
    
    def mark_executed(self) -> None:
        """Mark rule as executed."""
        self.last_executed = datetime.now(timezone.utc)
        self.execution_count += 1


@dataclass
class ProcessMonitoringState:
    """State tracking for process monitoring."""
    pid: int
    process_name: str
    condition_states: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # condition_id -> state
    rule_executions: Dict[str, int] = field(default_factory=dict)  # rule_id -> count
    last_seen: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    def update_condition_state(self, condition_id: str, is_met: bool) -> float:
        """Update condition state and return duration.
        
        Args:
            condition_id: Condition identifier
            is_met: Whether condition is currently met
            
        Returns:
            Duration in seconds that condition has been true
        """
        now = datetime.now(timezone.utc)
        
        if condition_id not in self.condition_states:
            self.condition_states[condition_id] = {
                'is_met': False,
                'first_met': None,
                'duration': 0.0
            }
        
        state = self.condition_states[condition_id]
        
        if is_met:
            if not state['is_met']:
                # Condition just became true
                state['first_met'] = now
                state['duration'] = 0.0
            else:
                # Condition continues to be true
                if state['first_met']:
                    state['duration'] = (now - state['first_met']).total_seconds()
        else:
            # Condition is not met, reset
            state['first_met'] = None
            state['duration'] = 0.0
        
        state['is_met'] = is_met
        self.last_seen = now
        
        return state['duration']


@dataclass
class ProcessAutomationEvent:
    """Event record for process automation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    event_type: str = "rule_execution"
    pid: int = 0
    process_name: str = ""
    rule_id: str = ""
    rule_name: str = ""
    condition_id: Optional[str] = None
    action_id: Optional[str] = None
    success: bool = True
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)


# Utility functions
def create_cpu_threshold_rule(name: str, cpu_threshold: float, action_type: ProcessActionType,
                             duration: int = 60, process_pattern: str = "*") -> ProcessRule:
    """Create a CPU threshold monitoring rule."""
    condition = ProcessCondition(
        condition_type=ProcessConditionType.CPU_USAGE,
        operator=ComparisonOperator.GREATER_THAN,
        threshold=cpu_threshold,
        duration_seconds=duration
    )
    
    action = ProcessAction(action_type=action_type)
    
    return ProcessRule(
        name=name,
        description=f"Monitor CPU usage > {cpu_threshold}% for {duration}s",
        process_pattern=process_pattern,
        conditions=[condition],
        actions=[action]
    )


def create_memory_threshold_rule(name: str, memory_threshold: float, action_type: ProcessActionType,
                                duration: int = 60, process_pattern: str = "*") -> ProcessRule:
    """Create a memory threshold monitoring rule."""
    condition = ProcessCondition(
        condition_type=ProcessConditionType.MEMORY_USAGE,
        operator=ComparisonOperator.GREATER_THAN,
        threshold=memory_threshold,
        duration_seconds=duration
    )
    
    action = ProcessAction(action_type=action_type)
    
    return ProcessRule(
        name=name,
        description=f"Monitor memory usage > {memory_threshold}% for {duration}s",
        process_pattern=process_pattern,
        conditions=[condition],
        actions=[action]
    )
