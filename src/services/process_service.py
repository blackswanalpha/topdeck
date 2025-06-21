"""Process monitoring and management service."""

import psutil
import signal
from datetime import datetime
from typing import Dict, List, Any, Optional

from core.service_base import BaseService, ServicePriority


class ProcessService(BaseService):
    """Service for monitoring and managing system processes."""
    
    def __init__(self, refresh_interval: float = 2.0):
        """Initialize process service.

        Args:
            refresh_interval: Refresh interval in seconds
        """
        super().__init__(
            name="process",
            priority=ServicePriority.NORMAL,
            update_interval=refresh_interval,
            auto_start=True
        )

        # Enhanced features
        self.automation_enabled = True
        self.process_history: Dict[int, List[Dict[str, Any]]] = {}
        self.max_history_per_process = 10

    def collect_data(self) -> Dict[str, Any]:
        """Collect process data for base service."""
        return self.get_data()

    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate process service configuration.

        Args:
            config: Configuration dictionary

        Returns:
            True if configuration is valid
        """
        # Validate automation_enabled
        if 'automation_enabled' in config:
            if not isinstance(config['automation_enabled'], bool):
                return False

        return True

    def get_process_automation_service(self):
        """Get process automation service if available."""
        try:
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()
            return service_manager.get_service("process_automation")
        except:
            return None

    def enable_automation(self) -> bool:
        """Enable process automation."""
        self.automation_enabled = True
        automation_service = self.get_process_automation_service()
        if automation_service:
            self._logger.info("Process automation enabled")
            return True
        return False

    def disable_automation(self) -> bool:
        """Disable process automation."""
        self.automation_enabled = False
        self._logger.info("Process automation disabled")
        return True

    def add_process_to_history(self, pid: int, process_data: Dict[str, Any]) -> None:
        """Add process data to history.

        Args:
            pid: Process ID
            process_data: Process information
        """
        if pid not in self.process_history:
            self.process_history[pid] = []

        # Add timestamp
        process_data['timestamp'] = datetime.now().isoformat()

        self.process_history[pid].append(process_data)

        # Limit history size
        if len(self.process_history[pid]) > self.max_history_per_process:
            self.process_history[pid] = self.process_history[pid][-self.max_history_per_process:]

    def get_process_history(self, pid: int) -> List[Dict[str, Any]]:
        """Get process history.

        Args:
            pid: Process ID

        Returns:
            List of historical process data
        """
        return self.process_history.get(pid, [])

    def get_last_data(self) -> Optional[Dict[str, Any]]:
        """Get the last collected data.

        Returns:
            Dictionary containing the last process data
        """
        # Use the base service's last_data property for consistency
        return self.last_data

    def refresh_now(self) -> None:
        """Force immediate data refresh."""
        # Use the base service's force_update method
        self.force_update()

    def get_data(self) -> Dict[str, Any]:
        """Get current process information.

        Returns:
            Dictionary containing process information
        """
        # Prevent recursion by checking if we're already collecting data
        if hasattr(self, '_collecting_data') and self._collecting_data:
            self._logger.warning("ProcessService data collection already in progress, skipping")
            return self._get_fallback_data()

        self._collecting_data = True

        try:
            return self._collect_process_data()
        finally:
            self._collecting_data = False

    def _get_fallback_data(self) -> Dict[str, Any]:
        """Get fallback data when collection is not possible."""
        return {
            'processes': [],
            'system_stats': {
                'cpu_percent': 0.0,
                'memory_percent': 0.0,
                'memory_total_gb': 0.0,
                'memory_used_gb': 0.0,
                'memory_available_gb': 0.0
            },
            'process_count': 0
        }

    def _collect_process_data(self) -> Dict[str, Any]:
        """Collect process data with proper error handling."""
        processes = []

        try:
            # Limit the number of processes to avoid performance issues
            process_count = 0
            max_processes = 100  # Limit to top 100 processes

            # Get all running processes with minimal attributes first
            for proc in psutil.process_iter(['pid', 'name']):
                if process_count >= max_processes:
                    break

                try:
                    # Get basic process info first
                    pid = proc.info['pid']
                    name = proc.info['name'] or 'Unknown'

                    # Get additional info with individual error handling
                    process_info = {
                        'pid': pid,
                        'name': name,
                        'username': self._safe_get_username(proc),
                        'status': self._safe_get_status(proc),
                        'cpu_percent': self._safe_get_cpu_percent(proc),
                        'memory_percent': self._safe_get_memory_percent(proc),
                        'memory_mb': self._safe_get_memory_mb(proc),
                        'create_time': self._safe_get_create_time(proc),
                        'cmdline': self._safe_get_cmdline(proc, name)
                    }

                    processes.append(process_info)
                    process_count += 1

                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    # Process disappeared or access denied - this is normal
                    continue
                except Exception as e:
                    # Log but continue with other processes
                    self._logger.debug(f"Error getting process {proc.info.get('pid', 'unknown')}: {e}")
                    continue

        except Exception as e:
            self._logger.error(f"Error iterating processes: {e}")
            return self._get_fallback_data()

        # Sort by CPU usage (descending) - limit to top processes
        processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
        processes = processes[:50]  # Keep only top 50 processes

        # Get system-wide stats with error handling
        system_stats = self._get_system_stats()

        return {
            'processes': processes,
            'system_stats': system_stats,
            'process_count': len(processes)
        }

    def _safe_get_username(self, proc) -> str:
        """Safely get process username."""
        try:
            return proc.username()
        except:
            return 'Unknown'

    def _safe_get_status(self, proc) -> str:
        """Safely get process status."""
        try:
            return proc.status()
        except:
            return 'unknown'

    def _safe_get_cpu_percent(self, proc) -> float:
        """Safely get process CPU percentage."""
        try:
            return round(proc.cpu_percent() or 0, 1)
        except:
            return 0.0

    def _safe_get_memory_percent(self, proc) -> float:
        """Safely get process memory percentage."""
        try:
            return round(proc.memory_percent() or 0, 1)
        except:
            return 0.0

    def _safe_get_memory_mb(self, proc) -> float:
        """Safely get process memory usage in MB."""
        try:
            memory_info = proc.memory_info()
            return round(memory_info.rss / (1024 * 1024), 1)
        except:
            return 0.0

    def _safe_get_create_time(self, proc) -> float:
        """Safely get process creation time."""
        try:
            return proc.create_time()
        except:
            return 0.0

    def _safe_get_cmdline(self, proc, fallback_name: str) -> str:
        """Safely get process command line."""
        try:
            cmdline_list = proc.cmdline()
            if cmdline_list:
                cmdline = ' '.join(cmdline_list)
                if len(cmdline) > 100:
                    cmdline = cmdline[:97] + '...'
                return cmdline
            return fallback_name
        except:
            return fallback_name

    def _get_system_stats(self) -> Dict[str, float]:
        """Get system-wide statistics with error handling."""
        try:
            # Get CPU percentage (non-blocking)
            cpu_percent = psutil.cpu_percent(interval=None)

            # Get memory info
            memory = psutil.virtual_memory()

            return {
                'cpu_percent': round(cpu_percent, 1),
                'memory_percent': round(memory.percent, 1),
                'memory_total_gb': round(memory.total / (1024**3), 2),
                'memory_used_gb': round(memory.used / (1024**3), 2),
                'memory_available_gb': round(memory.available / (1024**3), 2)
            }
        except Exception as e:
            self._logger.error(f"Error getting system stats: {e}")
            return {
                'cpu_percent': 0.0,
                'memory_percent': 0.0,
                'memory_total_gb': 0.0,
                'memory_used_gb': 0.0,
                'memory_available_gb': 0.0
            }

    def kill_process(self, pid: int) -> bool:
        """Kill a process by PID.
        
        Args:
            pid: Process ID to kill
            
        Returns:
            True if process was killed successfully, False otherwise
        """
        try:
            process = psutil.Process(pid)
            process.terminate()
            
            # Wait a bit for graceful termination
            try:
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                # Force kill if graceful termination failed
                process.kill()
            
            self._logger.info(f"Successfully killed process {pid}")
            return True

        except psutil.NoSuchProcess:
            self._logger.warning(f"Process {pid} not found")
            return False
        except psutil.AccessDenied:
            self._logger.error(f"Access denied killing process {pid}")
            return False
        except Exception as e:
            self._logger.error(f"Error killing process {pid}: {e}")
            return False
    
    def suspend_process(self, pid: int) -> bool:
        """Suspend a process by PID.
        
        Args:
            pid: Process ID to suspend
            
        Returns:
            True if process was suspended successfully, False otherwise
        """
        try:
            process = psutil.Process(pid)
            process.suspend()
            self._logger.info(f"Successfully suspended process {pid}")
            return True

        except psutil.NoSuchProcess:
            self._logger.warning(f"Process {pid} not found")
            return False
        except psutil.AccessDenied:
            self._logger.error(f"Access denied suspending process {pid}")
            return False
        except Exception as e:
            self._logger.error(f"Error suspending process {pid}: {e}")
            return False
    
    def resume_process(self, pid: int) -> bool:
        """Resume a suspended process by PID.
        
        Args:
            pid: Process ID to resume
            
        Returns:
            True if process was resumed successfully, False otherwise
        """
        try:
            process = psutil.Process(pid)
            process.resume()
            self._logger.info(f"Successfully resumed process {pid}")
            return True

        except psutil.NoSuchProcess:
            self._logger.warning(f"Process {pid} not found")
            return False
        except psutil.AccessDenied:
            self._logger.error(f"Access denied resuming process {pid}")
            return False
        except Exception as e:
            self._logger.error(f"Error resuming process {pid}: {e}")
            return False
    
    def get_process_details(self, pid: int) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific process.
        
        Args:
            pid: Process ID
            
        Returns:
            Detailed process information or None if not found
        """
        try:
            process = psutil.Process(pid)
            
            # Get comprehensive process info
            with process.oneshot():
                details = {
                    'pid': process.pid,
                    'ppid': process.ppid(),
                    'name': process.name(),
                    'exe': process.exe(),
                    'cmdline': process.cmdline(),
                    'status': process.status(),
                    'username': process.username(),
                    'create_time': process.create_time(),
                    'cpu_percent': process.cpu_percent(),
                    'memory_percent': process.memory_percent(),
                    'memory_info': process.memory_info()._asdict(),
                    'num_threads': process.num_threads(),
                    'num_fds': process.num_fds() if hasattr(process, 'num_fds') else None,
                    'cwd': process.cwd(),
                    'nice': process.nice()
                }
            
            return details
            
        except psutil.NoSuchProcess:
            return None
        except psutil.AccessDenied:
            self._logger.warning(f"Access denied getting details for process {pid}")
            return None
        except Exception as e:
            self._logger.error(f"Error getting process details for {pid}: {e}")
            return None
