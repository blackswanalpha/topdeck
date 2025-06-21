-- TopDeck Disk Usage Monitoring Database Schema
-- Version 1.0

-- System metadata table
CREATE TABLE IF NOT EXISTS system_metadata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hostname TEXT NOT NULL,
    collection_interval INTEGER NOT NULL DEFAULT 300, -- 5 minutes
    os_type TEXT NOT NULL,
    os_version TEXT NOT NULL,
    python_version TEXT NOT NULL,
    topdeck_version TEXT NOT NULL DEFAULT '1.0.0',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(hostname)
);

-- Partition information table
CREATE TABLE IF NOT EXISTS partitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_path TEXT NOT NULL,
    mount_point TEXT NOT NULL,
    filesystem_type TEXT NOT NULL,
    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1,
    UNIQUE(device_path, mount_point)
);

-- Historical disk usage data (detailed - kept for 30 days)
CREATE TABLE IF NOT EXISTS disk_usage_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP NOT NULL,
    hostname TEXT NOT NULL,
    partition_id INTEGER NOT NULL,
    device_path TEXT NOT NULL,
    mount_point TEXT NOT NULL,
    filesystem_type TEXT NOT NULL,
    total_bytes INTEGER NOT NULL,
    used_bytes INTEGER NOT NULL,
    free_bytes INTEGER NOT NULL,
    usage_percent REAL NOT NULL,
    -- I/O Statistics
    read_count INTEGER,
    write_count INTEGER,
    read_bytes INTEGER,
    write_bytes INTEGER,
    read_time_ms INTEGER,
    write_time_ms INTEGER,
    -- Metadata
    collection_interval INTEGER DEFAULT 300,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (partition_id) REFERENCES partitions(id)
);

-- Aggregated hourly data (kept for 1 year)
CREATE TABLE IF NOT EXISTS disk_usage_hourly (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hour_timestamp TIMESTAMP NOT NULL, -- Start of the hour
    hostname TEXT NOT NULL,
    partition_id INTEGER NOT NULL,
    device_path TEXT NOT NULL,
    mount_point TEXT NOT NULL,
    -- Aggregated usage statistics
    avg_usage_percent REAL NOT NULL,
    min_usage_percent REAL NOT NULL,
    max_usage_percent REAL NOT NULL,
    avg_total_bytes INTEGER NOT NULL,
    avg_used_bytes INTEGER NOT NULL,
    avg_free_bytes INTEGER NOT NULL,
    -- Aggregated I/O statistics
    total_read_count INTEGER,
    total_write_count INTEGER,
    total_read_bytes INTEGER,
    total_write_bytes INTEGER,
    avg_read_time_ms REAL,
    avg_write_time_ms REAL,
    -- Metadata
    sample_count INTEGER NOT NULL, -- Number of samples in this hour
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (partition_id) REFERENCES partitions(id),
    UNIQUE(hour_timestamp, hostname, partition_id)
);

-- Database schema version tracking
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT
);

-- Insert initial schema version
INSERT OR IGNORE INTO schema_version (version, description) 
VALUES (1, 'Initial schema with disk usage history and aggregation');

-- Indexes for efficient querying

-- History table indexes
CREATE INDEX IF NOT EXISTS idx_disk_usage_history_timestamp 
ON disk_usage_history(timestamp);

CREATE INDEX IF NOT EXISTS idx_disk_usage_history_hostname_partition 
ON disk_usage_history(hostname, partition_id);

CREATE INDEX IF NOT EXISTS idx_disk_usage_history_device_mount 
ON disk_usage_history(device_path, mount_point);

CREATE INDEX IF NOT EXISTS idx_disk_usage_history_usage_percent 
ON disk_usage_history(usage_percent);

CREATE INDEX IF NOT EXISTS idx_disk_usage_history_cleanup 
ON disk_usage_history(created_at);

-- Hourly aggregation indexes
CREATE INDEX IF NOT EXISTS idx_disk_usage_hourly_timestamp 
ON disk_usage_hourly(hour_timestamp);

CREATE INDEX IF NOT EXISTS idx_disk_usage_hourly_hostname_partition 
ON disk_usage_hourly(hostname, partition_id);

CREATE INDEX IF NOT EXISTS idx_disk_usage_hourly_cleanup 
ON disk_usage_hourly(created_at);

-- Partitions table indexes
CREATE INDEX IF NOT EXISTS idx_partitions_device_mount 
ON partitions(device_path, mount_point);

CREATE INDEX IF NOT EXISTS idx_partitions_active 
ON partitions(is_active);

-- System metadata indexes
CREATE INDEX IF NOT EXISTS idx_system_metadata_hostname 
ON system_metadata(hostname);
