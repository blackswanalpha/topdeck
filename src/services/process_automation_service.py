"""Process automation service for advanced process lifecycle management."""

import threading
import time
import signal
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional, Set
from dataclasses import asdict
from PyQt6.QtCore import pyqtSignal

from core.service_base import BaseService, ServicePriority
from models.process_automation import (
    ProcessRule, ProcessCondition, ProcessAction, ProcessMonitoringState,
    ProcessAutomationEvent, ProcessActionType, ProcessConditionType
)
from core.logger import get_logger
import psutil


class ProcessAutomationService(BaseService):
    """Service for automated process monitoring and management."""
    
    # Signals
    rule_triggered = pyqtSignal(str, int, str)  # rule_id, pid, action_type
    action_executed = pyqtSignal(str, int, bool)  # action_id, pid, success
    automation_event = pyqtSignal(dict)  # event_data
    
    def __init__(self, refresh_interval: float = 30.0):
        """Initialize process automation service.
        
        Args:
            refresh_interval: Monitoring check interval in seconds
        """
        super().__init__(
            name="process_automation",
            priority=ServicePriority.NORMAL,
            update_interval=refresh_interval,
            auto_start=True
        )
        
        # Rules and state
        self.rules: Dict[str, ProcessRule] = {}
        self.process_states: Dict[int, ProcessMonitoringState] = {}
        self.automation_events: List[ProcessAutomationEvent] = []
        
        # Configuration
        self.max_events_history = 1000
        self.state_cleanup_interval = 3600  # 1 hour
        self.last_cleanup = datetime.now(timezone.utc)
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Statistics
        self.total_rule_executions = 0
        self.successful_actions = 0
        self.failed_actions = 0
        
        # Setup default rules
        self._setup_default_rules()
        
        self._logger.info("ProcessAutomationService initialized")
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect automation data for base service."""
        return self.get_data()
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate automation configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            True if configuration is valid
        """
        # Validate max_events_history
        if 'max_events_history' in config:
            if not isinstance(config['max_events_history'], int) or config['max_events_history'] < 1:
                return False
        
        return True
    
    def get_data(self) -> Dict[str, Any]:
        """Get current automation data.
        
        Returns:
            Dictionary containing automation status and statistics
        """
        with self._lock:
            # Get active rules
            active_rules = []
            for rule in self.rules.values():
                if rule.enabled:
                    active_rules.append({
                        'rule_id': rule.id,
                        'name': rule.name,
                        'process_pattern': rule.process_pattern,
                        'conditions_count': len(rule.conditions),
                        'actions_count': len(rule.actions),
                        'execution_count': rule.execution_count,
                        'last_executed': rule.last_executed.isoformat() if rule.last_executed else None
                    })
            
            # Get monitored processes
            monitored_processes = []
            for pid, state in self.process_states.items():
                monitored_processes.append({
                    'pid': pid,
                    'process_name': state.process_name,
                    'active_conditions': len([c for c in state.condition_states.values() if c['is_met']]),
                    'last_seen': state.last_seen.isoformat()
                })
            
            # Get recent events
            recent_events = []
            for event in self.automation_events[-20:]:  # Last 20 events
                recent_events.append({
                    'timestamp': event.timestamp.isoformat(),
                    'event_type': event.event_type,
                    'pid': event.pid,
                    'process_name': event.process_name,
                    'rule_name': event.rule_name,
                    'success': event.success,
                    'message': event.message
                })
            
            return {
                'automation_status': {
                    'total_rules': len(self.rules),
                    'active_rules': len([r for r in self.rules.values() if r.enabled]),
                    'monitored_processes': len(self.process_states),
                    'active_conditions': sum(
                        len([c for c in state.condition_states.values() if c['is_met']])
                        for state in self.process_states.values()
                    )
                },
                'active_rules': active_rules,
                'monitored_processes': monitored_processes,
                'recent_events': recent_events,
                'statistics': {
                    'total_rule_executions': self.total_rule_executions,
                    'successful_actions': self.successful_actions,
                    'failed_actions': self.failed_actions,
                    'success_rate': (self.successful_actions / max(self.total_rule_executions, 1)) * 100
                },
                'last_updated': datetime.now(timezone.utc).isoformat()
            }
    
    def start(self) -> bool:
        """Start the process automation service."""
        if not super().start():
            return False
        
        self._logger.info("Process automation started")
        return True
    
    def stop(self) -> bool:
        """Stop the process automation service."""
        with self._lock:
            self.process_states.clear()
        
        return super().stop()
    
    def add_rule(self, rule: ProcessRule) -> bool:
        """Add a process automation rule.
        
        Args:
            rule: Rule to add
            
        Returns:
            True if added successfully
        """
        try:
            with self._lock:
                if not rule.name:
                    rule.name = f"Rule-{rule.id[:8]}"
                
                self.rules[rule.id] = rule
                
                self._logger.info(f"Added automation rule: {rule.name}")
                return True
                
        except Exception as e:
            self._logger.error(f"Failed to add rule: {e}")
            return False
    
    def remove_rule(self, rule_id: str) -> bool:
        """Remove a process automation rule.
        
        Args:
            rule_id: Rule ID to remove
            
        Returns:
            True if removed successfully
        """
        with self._lock:
            if rule_id in self.rules:
                rule = self.rules[rule_id]
                del self.rules[rule_id]
                self._logger.info(f"Removed automation rule: {rule.name}")
                return True
            
            return False
    
    def enable_rule(self, rule_id: str) -> bool:
        """Enable a rule.
        
        Args:
            rule_id: Rule ID to enable
            
        Returns:
            True if enabled successfully
        """
        with self._lock:
            if rule_id in self.rules:
                self.rules[rule_id].enabled = True
                self._logger.info(f"Enabled rule: {self.rules[rule_id].name}")
                return True
            
            return False
    
    def disable_rule(self, rule_id: str) -> bool:
        """Disable a rule.
        
        Args:
            rule_id: Rule ID to disable
            
        Returns:
            True if disabled successfully
        """
        with self._lock:
            if rule_id in self.rules:
                self.rules[rule_id].enabled = False
                self._logger.info(f"Disabled rule: {self.rules[rule_id].name}")
                return True
            
            return False
    
    def get_rules(self) -> List[ProcessRule]:
        """Get all automation rules.
        
        Returns:
            List of automation rules
        """
        with self._lock:
            return list(self.rules.values())
    
    def get_rule(self, rule_id: str) -> Optional[ProcessRule]:
        """Get a specific rule.
        
        Args:
            rule_id: Rule ID
            
        Returns:
            Rule or None if not found
        """
        return self.rules.get(rule_id)
    
    def get_events(self, limit: int = 100) -> List[ProcessAutomationEvent]:
        """Get automation events.
        
        Args:
            limit: Maximum number of events to return
            
        Returns:
            List of automation events
        """
        with self._lock:
            return self.automation_events[-limit:]
    
    def monitor_processes(self) -> None:
        """Monitor processes and apply automation rules."""
        try:
            # Get current processes
            current_processes = self._get_current_processes()
            current_pids = set(current_processes.keys())
            
            with self._lock:
                # Clean up states for dead processes
                dead_pids = set(self.process_states.keys()) - current_pids
                for pid in dead_pids:
                    del self.process_states[pid]
                
                # Process each current process
                for pid, process_data in current_processes.items():
                    self._monitor_process(pid, process_data)
                
                # Cleanup old events and states
                self._cleanup_old_data()
                
        except Exception as e:
            self._logger.error(f"Error monitoring processes: {e}")
    
    def _get_current_processes(self) -> Dict[int, Dict[str, Any]]:
        """Get current process information.
        
        Returns:
            Dictionary of PID -> process data
        """
        processes = {}
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 
                                           'status', 'create_time', 'num_threads']):
                try:
                    pid = proc.info['pid']
                    
                    # Get additional process info
                    with proc.oneshot():
                        process_data = {
                            'pid': pid,
                            'name': proc.info['name'] or 'Unknown',
                            'cpu_percent': proc.cpu_percent() or 0,
                            'memory_percent': proc.memory_percent() or 0,
                            'status': proc.status(),
                            'create_time': proc.create_time(),
                            'num_threads': proc.num_threads(),
                            'num_fds': proc.num_fds() if hasattr(proc, 'num_fds') else 0,
                            'children': [child.pid for child in proc.children()]
                        }
                    
                    processes[pid] = process_data
                    
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
                except Exception as e:
                    self._logger.debug(f"Error getting process {pid}: {e}")
                    continue
                    
        except Exception as e:
            self._logger.error(f"Error iterating processes: {e}")
        
        return processes

    def _monitor_process(self, pid: int, process_data: Dict[str, Any]) -> None:
        """Monitor a specific process against all rules.

        Args:
            pid: Process ID
            process_data: Process information
        """
        process_name = process_data.get('name', '')

        # Get or create process state
        if pid not in self.process_states:
            self.process_states[pid] = ProcessMonitoringState(
                pid=pid,
                process_name=process_name
            )

        state = self.process_states[pid]
        state.process_name = process_name  # Update in case it changed

        # Check each rule
        for rule in self.rules.values():
            if not rule.matches_process(process_name) or not rule.can_execute():
                continue

            # Check all conditions for this rule
            all_conditions_met = True
            for condition in rule.conditions:
                if not condition.enabled:
                    continue

                # Evaluate condition
                is_met = condition.evaluate(process_data, 0)  # Initial check

                # Update condition state and get duration
                duration = state.update_condition_state(condition.id, is_met)

                # Re-evaluate with duration
                is_met = condition.evaluate(process_data, duration)

                if not is_met:
                    all_conditions_met = False
                    break

            # Execute actions if all conditions are met
            if all_conditions_met:
                self._execute_rule_actions(rule, pid, process_data)

    def _execute_rule_actions(self, rule: ProcessRule, pid: int, process_data: Dict[str, Any]) -> None:
        """Execute actions for a triggered rule.

        Args:
            rule: Triggered rule
            pid: Process ID
            process_data: Process information
        """
        try:
            rule.mark_executed()
            self.total_rule_executions += 1

            # Log rule trigger event
            event = ProcessAutomationEvent(
                event_type="rule_triggered",
                pid=pid,
                process_name=process_data.get('name', ''),
                rule_id=rule.id,
                rule_name=rule.name,
                message=f"Rule '{rule.name}' triggered for process {pid}"
            )
            self._add_event(event)

            self.rule_triggered.emit(rule.id, pid, "multiple")

            # Execute each action
            for action in rule.actions:
                if not action.enabled:
                    continue

                success = self._execute_action(action, pid, process_data)

                # Log action execution
                action_event = ProcessAutomationEvent(
                    event_type="action_executed",
                    pid=pid,
                    process_name=process_data.get('name', ''),
                    rule_id=rule.id,
                    rule_name=rule.name,
                    action_id=action.id,
                    success=success,
                    message=f"Action {action.action_type.value} {'succeeded' if success else 'failed'}"
                )
                self._add_event(action_event)

                self.action_executed.emit(action.id, pid, success)

                if success:
                    self.successful_actions += 1
                else:
                    self.failed_actions += 1

                # Add delay if specified
                if action.delay_seconds > 0:
                    time.sleep(action.delay_seconds)

        except Exception as e:
            self._logger.error(f"Error executing rule {rule.name}: {e}")

    def _execute_action(self, action: ProcessAction, pid: int, process_data: Dict[str, Any]) -> bool:
        """Execute a specific action.

        Args:
            action: Action to execute
            pid: Process ID
            process_data: Process information

        Returns:
            True if action executed successfully
        """
        try:
            if action.action_type == ProcessActionType.KILL:
                return self._kill_process(pid)

            elif action.action_type == ProcessActionType.SUSPEND:
                return self._suspend_process(pid)

            elif action.action_type == ProcessActionType.RESUME:
                return self._resume_process(pid)

            elif action.action_type == ProcessActionType.RESTART:
                return self._restart_process(pid, process_data)

            elif action.action_type == ProcessActionType.CHANGE_PRIORITY:
                priority = action.parameters.get('priority', 0)
                return self._change_process_priority(pid, priority)

            elif action.action_type == ProcessActionType.SEND_SIGNAL:
                signal_num = action.parameters.get('signal', signal.SIGTERM)
                return self._send_signal(pid, signal_num)

            elif action.action_type == ProcessActionType.LOG_EVENT:
                message = action.parameters.get('message', f'Process {pid} triggered automation')
                level = action.parameters.get('level', 'INFO')
                self._logger.log(getattr(self._logger, level.lower(), self._logger.info), message)
                return True

            elif action.action_type == ProcessActionType.ALERT:
                return self._send_alert(pid, process_data, action.parameters)

            elif action.action_type == ProcessActionType.CUSTOM:
                return self._execute_custom_action(action, pid, process_data)

            else:
                self._logger.warning(f"Unknown action type: {action.action_type}")
                return False

        except Exception as e:
            self._logger.error(f"Error executing action {action.action_type}: {e}")
            return False

    def _kill_process(self, pid: int) -> bool:
        """Kill a process."""
        try:
            process = psutil.Process(pid)
            process.terminate()

            # Wait for graceful termination
            try:
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                process.kill()

            self._logger.info(f"Killed process {pid}")
            return True

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self._logger.warning(f"Cannot kill process {pid}: {e}")
            return False

    def _suspend_process(self, pid: int) -> bool:
        """Suspend a process."""
        try:
            process = psutil.Process(pid)
            process.suspend()
            self._logger.info(f"Suspended process {pid}")
            return True

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self._logger.warning(f"Cannot suspend process {pid}: {e}")
            return False

    def _resume_process(self, pid: int) -> bool:
        """Resume a process."""
        try:
            process = psutil.Process(pid)
            process.resume()
            self._logger.info(f"Resumed process {pid}")
            return True

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self._logger.warning(f"Cannot resume process {pid}: {e}")
            return False

    def _restart_process(self, pid: int, process_data: Dict[str, Any]) -> bool:
        """Restart a process."""
        try:
            process = psutil.Process(pid)
            cmdline = process.cmdline()
            cwd = process.cwd()

            # Kill the process
            process.terminate()
            process.wait(timeout=5)

            # Restart it
            import subprocess
            subprocess.Popen(cmdline, cwd=cwd)

            self._logger.info(f"Restarted process {pid}")
            return True

        except Exception as e:
            self._logger.error(f"Cannot restart process {pid}: {e}")
            return False

    def _change_process_priority(self, pid: int, priority: int) -> bool:
        """Change process priority."""
        try:
            process = psutil.Process(pid)
            process.nice(priority)
            self._logger.info(f"Changed priority of process {pid} to {priority}")
            return True

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self._logger.warning(f"Cannot change priority of process {pid}: {e}")
            return False

    def _send_signal(self, pid: int, signal_num: int) -> bool:
        """Send signal to process."""
        try:
            process = psutil.Process(pid)
            process.send_signal(signal_num)
            self._logger.info(f"Sent signal {signal_num} to process {pid}")
            return True

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self._logger.warning(f"Cannot send signal to process {pid}: {e}")
            return False

    def _send_alert(self, pid: int, process_data: Dict[str, Any], parameters: Dict[str, Any]) -> bool:
        """Send alert for process event."""
        try:
            # Get alert service
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()
            alert_service = service_manager.get_service("alerts")

            if alert_service:
                message = parameters.get('message', f'Process automation alert for PID {pid}')
                severity = parameters.get('severity', 'warning')

                # Create alert (implementation depends on alert service interface)
                self._logger.warning(f"Process alert: {message}")
                return True
            else:
                self._logger.warning("Alert service not available")
                return False

        except Exception as e:
            self._logger.error(f"Error sending alert: {e}")
            return False

    def _execute_custom_action(self, action: ProcessAction, pid: int, process_data: Dict[str, Any]) -> bool:
        """Execute custom action."""
        try:
            custom_code = action.parameters.get('code', '')
            if not custom_code:
                return False

            # Create safe execution environment
            safe_globals = {
                "__builtins__": {
                    "print": print,
                    "len": len,
                    "str": str,
                    "int": int,
                    "float": float
                },
                "pid": pid,
                "process_data": process_data,
                "logger": self._logger,
                "psutil": psutil
            }

            exec(custom_code, safe_globals)
            return True

        except Exception as e:
            self._logger.error(f"Error executing custom action: {e}")
            return False

    def _add_event(self, event: ProcessAutomationEvent) -> None:
        """Add automation event to history.

        Args:
            event: Event to add
        """
        self.automation_events.append(event)

        # Limit history size
        if len(self.automation_events) > self.max_events_history:
            self.automation_events = self.automation_events[-self.max_events_history:]

        # Emit signal
        self.automation_event.emit(asdict(event))

    def _cleanup_old_data(self) -> None:
        """Clean up old process states and events."""
        now = datetime.now(timezone.utc)

        # Only cleanup periodically
        if (now - self.last_cleanup).total_seconds() < self.state_cleanup_interval:
            return

        # Remove old process states (processes not seen for 1 hour)
        cutoff_time = now - timedelta(hours=1)
        old_pids = []

        for pid, state in self.process_states.items():
            if state.last_seen < cutoff_time:
                old_pids.append(pid)

        for pid in old_pids:
            del self.process_states[pid]

        # Remove old events (older than 7 days)
        event_cutoff = now - timedelta(days=7)
        self.automation_events = [
            event for event in self.automation_events
            if event.timestamp > event_cutoff
        ]

        self.last_cleanup = now

        if old_pids:
            self._logger.debug(f"Cleaned up {len(old_pids)} old process states")

    def _setup_default_rules(self) -> None:
        """Setup default automation rules."""
        from models.process_automation import (
            create_cpu_threshold_rule, create_memory_threshold_rule,
            ProcessActionType
        )

        # High CPU usage rule
        cpu_rule = create_cpu_threshold_rule(
            name="High CPU Usage Alert",
            cpu_threshold=90.0,
            action_type=ProcessActionType.LOG_EVENT,
            duration=120,  # 2 minutes
            process_pattern="*"
        )
        cpu_rule.actions[0].parameters = {
            'message': 'Process using high CPU detected',
            'level': 'WARNING'
        }
        self.add_rule(cpu_rule)

        # High memory usage rule
        memory_rule = create_memory_threshold_rule(
            name="High Memory Usage Alert",
            memory_threshold=85.0,
            action_type=ProcessActionType.LOG_EVENT,
            duration=180,  # 3 minutes
            process_pattern="*"
        )
        memory_rule.actions[0].parameters = {
            'message': 'Process using high memory detected',
            'level': 'WARNING'
        }
        self.add_rule(memory_rule)

        self._logger.info("Setup default automation rules")

    def update_data(self) -> None:
        """Override base service update to monitor processes."""
        # Call parent update first
        super().update_data()

        # Monitor processes
        self.monitor_processes()
