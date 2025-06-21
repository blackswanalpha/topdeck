"""Data models for disk usage monitoring database."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any
import json


@dataclass
class SystemMetadata:
    """System metadata for disk usage collection."""
    hostname: str
    collection_interval: int  # seconds
    os_type: str
    os_version: str
    python_version: str
    topdeck_version: str = "1.0.0"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON storage."""
        return {
            'hostname': self.hostname,
            'collection_interval': self.collection_interval,
            'os_type': self.os_type,
            'os_version': self.os_version,
            'python_version': self.python_version,
            'topdeck_version': self.topdeck_version
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SystemMetadata':
        """Create from dictionary."""
        return cls(**data)


@dataclass
class PartitionInfo:
    """Partition information."""
    device_path: str
    mount_point: str
    filesystem_type: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    usage_percent: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON storage."""
        return {
            'device_path': self.device_path,
            'mount_point': self.mount_point,
            'filesystem_type': self.filesystem_type,
            'total_bytes': self.total_bytes,
            'used_bytes': self.used_bytes,
            'free_bytes': self.free_bytes,
            'usage_percent': self.usage_percent
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PartitionInfo':
        """Create from dictionary."""
        return cls(**data)


@dataclass
class IOStats:
    """I/O statistics."""
    read_count: int
    write_count: int
    read_bytes: int
    write_bytes: int
    read_time_ms: int
    write_time_ms: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON storage."""
        return {
            'read_count': self.read_count,
            'write_count': self.write_count,
            'read_bytes': self.read_bytes,
            'write_bytes': self.write_bytes,
            'read_time_ms': self.read_time_ms,
            'write_time_ms': self.write_time_ms
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'IOStats':
        """Create from dictionary."""
        return cls(**data)


@dataclass
class DiskUsageRecord:
    """Complete disk usage record."""
    id: Optional[int]
    timestamp: datetime
    hostname: str
    partition_info: PartitionInfo
    io_stats: Optional[IOStats]
    system_metadata: Optional[SystemMetadata]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'hostname': self.hostname,
            'partition_info': self.partition_info.to_dict(),
            'io_stats': self.io_stats.to_dict() if self.io_stats else None,
            'system_metadata': self.system_metadata.to_dict() if self.system_metadata else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DiskUsageRecord':
        """Create from dictionary."""
        return cls(
            id=data.get('id'),
            timestamp=datetime.fromisoformat(data['timestamp']),
            hostname=data['hostname'],
            partition_info=PartitionInfo.from_dict(data['partition_info']),
            io_stats=IOStats.from_dict(data['io_stats']) if data.get('io_stats') else None,
            system_metadata=SystemMetadata.from_dict(data['system_metadata']) if data.get('system_metadata') else None
        )
