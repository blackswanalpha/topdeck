"""Network monitoring service."""

import psutil
import time
from typing import Dict, List, Any, Optional
from collections import defaultdict, deque

from services.base_service import BaseService


class NetworkService(BaseService):
    """Service for monitoring network interfaces and traffic."""
    
    def __init__(self, refresh_interval: int = 1000):
        """Initialize network service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        self._last_stats = {}
        self._history_size = 60  # Keep 60 data points for graphs
        self._interface_history = defaultdict(lambda: {
            'bytes_sent': deque(maxlen=self._history_size),
            'bytes_recv': deque(maxlen=self._history_size),
            'packets_sent': deque(maxlen=self._history_size),
            'packets_recv': deque(maxlen=self._history_size),
            'timestamps': deque(maxlen=self._history_size)
        })
    
    def get_data(self) -> Dict[str, Any]:
        """Get current network data.
        
        Returns:
            Dictionary containing network information
        """
        interfaces = {}
        current_time = time.time()
        
        try:
            # Get network I/O statistics per interface
            net_io = psutil.net_io_counters(pernic=True)
            
            for interface_name, stats in net_io.items():
                # Skip loopback and virtual interfaces for main display
                if interface_name.startswith(('lo', 'docker', 'veth', 'br-')):
                    continue
                
                interface_info = {
                    'name': interface_name,
                    'bytes_sent': stats.bytes_sent,
                    'bytes_recv': stats.bytes_recv,
                    'packets_sent': stats.packets_sent,
                    'packets_recv': stats.packets_recv,
                    'errin': stats.errin,
                    'errout': stats.errout,
                    'dropin': stats.dropin,
                    'dropout': stats.dropout,
                    'bytes_sent_mb': round(stats.bytes_sent / (1024**2), 2),
                    'bytes_recv_mb': round(stats.bytes_recv / (1024**2), 2)
                }
                
                # Calculate speed if we have previous data
                if interface_name in self._last_stats:
                    last_stats = self._last_stats[interface_name]
                    time_diff = current_time - last_stats['timestamp']
                    
                    if time_diff > 0:
                        # Calculate bytes per second
                        sent_speed = (stats.bytes_sent - last_stats['bytes_sent']) / time_diff
                        recv_speed = (stats.bytes_recv - last_stats['bytes_recv']) / time_diff
                        
                        interface_info.update({
                            'send_speed_bps': max(0, sent_speed),
                            'recv_speed_bps': max(0, recv_speed),
                            'send_speed_kbps': max(0, sent_speed / 1024),
                            'recv_speed_kbps': max(0, recv_speed / 1024),
                            'send_speed_mbps': max(0, sent_speed / (1024**2)),
                            'recv_speed_mbps': max(0, recv_speed / (1024**2))
                        })
                        
                        # Store in history for graphs
                        history = self._interface_history[interface_name]
                        history['bytes_sent'].append(interface_info['send_speed_bps'])
                        history['bytes_recv'].append(interface_info['recv_speed_bps'])
                        history['packets_sent'].append(stats.packets_sent)
                        history['packets_recv'].append(stats.packets_recv)
                        history['timestamps'].append(current_time)
                        
                        interface_info['history'] = {
                            'send_speeds': list(history['bytes_sent']),
                            'recv_speeds': list(history['bytes_recv']),
                            'timestamps': list(history['timestamps'])
                        }
                else:
                    interface_info.update({
                        'send_speed_bps': 0,
                        'recv_speed_bps': 0,
                        'send_speed_kbps': 0,
                        'recv_speed_kbps': 0,
                        'send_speed_mbps': 0,
                        'recv_speed_mbps': 0,
                        'history': {'send_speeds': [], 'recv_speeds': [], 'timestamps': []}
                    })
                
                # Store current stats for next calculation
                self._last_stats[interface_name] = {
                    'bytes_sent': stats.bytes_sent,
                    'bytes_recv': stats.bytes_recv,
                    'timestamp': current_time
                }
                
                interfaces[interface_name] = interface_info
        
        except Exception as e:
            self.logger.error(f"Error getting network I/O stats: {e}")
        
        # Get network addresses
        addresses = {}
        try:
            net_addrs = psutil.net_if_addrs()
            for interface_name, addrs in net_addrs.items():
                if interface_name in interfaces:
                    addr_info = []
                    for addr in addrs:
                        addr_info.append({
                            'family': str(addr.family),
                            'address': addr.address,
                            'netmask': addr.netmask,
                            'broadcast': addr.broadcast
                        })
                    addresses[interface_name] = addr_info
        except Exception as e:
            self.logger.error(f"Error getting network addresses: {e}")
        
        # Get network interface statistics
        interface_stats = {}
        try:
            net_stats = psutil.net_if_stats()
            for interface_name, stats in net_stats.items():
                if interface_name in interfaces:
                    interface_stats[interface_name] = {
                        'isup': stats.isup,
                        'duplex': str(stats.duplex),
                        'speed': stats.speed,  # Mbps
                        'mtu': stats.mtu
                    }
        except Exception as e:
            self.logger.error(f"Error getting network interface stats: {e}")
        
        # Get total network usage
        total_sent = sum(iface.get('bytes_sent', 0) for iface in interfaces.values())
        total_recv = sum(iface.get('bytes_recv', 0) for iface in interfaces.values())
        total_send_speed = sum(iface.get('send_speed_bps', 0) for iface in interfaces.values())
        total_recv_speed = sum(iface.get('recv_speed_bps', 0) for iface in interfaces.values())
        
        return {
            'interfaces': interfaces,
            'addresses': addresses,
            'interface_stats': interface_stats,
            'total_stats': {
                'total_sent': total_sent,
                'total_recv': total_recv,
                'total_sent_mb': round(total_sent / (1024**2), 2),
                'total_recv_mb': round(total_recv / (1024**2), 2),
                'total_send_speed_bps': total_send_speed,
                'total_recv_speed_bps': total_recv_speed,
                'total_send_speed_kbps': total_send_speed / 1024,
                'total_recv_speed_kbps': total_recv_speed / 1024,
                'total_send_speed_mbps': total_send_speed / (1024**2),
                'total_recv_speed_mbps': total_recv_speed / (1024**2)
            },
            'interface_count': len(interfaces)
        }
    
    def get_interface_history(self, interface_name: str) -> Dict[str, List]:
        """Get historical data for a specific interface.
        
        Args:
            interface_name: Name of the network interface
            
        Returns:
            Dictionary with historical data
        """
        if interface_name in self._interface_history:
            history = self._interface_history[interface_name]
            return {
                'send_speeds': list(history['bytes_sent']),
                'recv_speeds': list(history['bytes_recv']),
                'timestamps': list(history['timestamps'])
            }
        return {'send_speeds': [], 'recv_speeds': [], 'timestamps': []}
    
    def reset_interface_history(self, interface_name: Optional[str] = None) -> None:
        """Reset historical data for interface(s).
        
        Args:
            interface_name: Specific interface to reset, or None for all
        """
        if interface_name:
            if interface_name in self._interface_history:
                del self._interface_history[interface_name]
        else:
            self._interface_history.clear()
        
        self.logger.info(f"Reset network history for {interface_name or 'all interfaces'}")
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Get network connection information.
        
        Returns:
            Dictionary with connection details
        """
        try:
            connections = psutil.net_connections()
            
            connection_stats = {
                'total_connections': len(connections),
                'established': 0,
                'listen': 0,
                'time_wait': 0,
                'close_wait': 0,
                'by_protocol': defaultdict(int),
                'by_status': defaultdict(int)
            }
            
            for conn in connections:
                if conn.status:
                    connection_stats['by_status'][conn.status] += 1
                    
                    if conn.status == 'ESTABLISHED':
                        connection_stats['established'] += 1
                    elif conn.status == 'LISTEN':
                        connection_stats['listen'] += 1
                    elif conn.status == 'TIME_WAIT':
                        connection_stats['time_wait'] += 1
                    elif conn.status == 'CLOSE_WAIT':
                        connection_stats['close_wait'] += 1
                
                if conn.type:
                    protocol = 'TCP' if conn.type == 1 else 'UDP' if conn.type == 2 else 'Other'
                    connection_stats['by_protocol'][protocol] += 1
            
            return connection_stats
            
        except Exception as e:
            self.logger.error(f"Error getting connection info: {e}")
            return {
                'total_connections': 0,
                'established': 0,
                'listen': 0,
                'time_wait': 0,
                'close_wait': 0,
                'by_protocol': {},
                'by_status': {}
            }
