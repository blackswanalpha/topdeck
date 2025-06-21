"""Database models for task management persistence."""

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, Float, 
    ForeignKey, JSON, Index, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy import create_engine
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
import json

Base = declarative_base()


class TaskModel(Base):
    """Database model for tasks."""
    __tablename__ = 'tasks'
    
    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    task_type = Column(String(50), nullable=False)  # SCHEDULED, IMMEDIATE, WORKFLOW
    action_type = Column(String(50), nullable=False)  # COMMAND, PYTHON, INTERNAL
    command = Column(Text)
    parameters = Column(JSON)
    priority = Column(String(20), default='NORMAL')
    
    # Schedule information
    cron_expression = Column(String(100))
    timezone = Column(String(50), default='UTC')
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    max_runs = Column(Integer)
    run_count = Column(Integer, default=0)
    last_run = Column(DateTime)
    next_run = Column(DateTime)
    
    # Configuration
    timeout = Column(Integer)
    working_directory = Column(String(500))
    environment = Column(JSON)
    retry_max_attempts = Column(Integer, default=3)
    retry_initial_delay = Column(Integer, default=60)
    retry_max_delay = Column(Integer, default=3600)
    retry_backoff_multiplier = Column(Float, default=2.0)
    
    # Metadata
    tags = Column(JSON)
    category = Column(String(100), default='General')
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    created_by = Column(String(100), default='system')
    modified_at = Column(DateTime)
    modified_by = Column(String(100))
    enabled = Column(Boolean, default=True)
    metadata = Column(JSON)
    
    # Relationships
    executions = relationship("TaskExecutionModel", back_populates="task", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_task_type_enabled', 'task_type', 'enabled'),
        Index('idx_task_next_run', 'next_run'),
        Index('idx_task_created_at', 'created_at'),
    )


class TaskExecutionModel(Base):
    """Database model for task executions."""
    __tablename__ = 'task_executions'
    
    id = Column(String(36), primary_key=True)
    task_id = Column(String(36), ForeignKey('tasks.id'), nullable=False)
    status = Column(String(20), nullable=False)  # PENDING, RUNNING, COMPLETED, FAILED, etc.
    
    # Timing
    scheduled_at = Column(DateTime)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Results
    result = Column(JSON)
    output = Column(Text)
    error = Column(Text)
    error_details = Column(JSON)
    
    # Execution details
    attempt_number = Column(Integer, default=1)
    worker_id = Column(String(100))
    progress = Column(Float, default=0.0)
    
    # Performance metrics
    cpu_time = Column(Float, default=0.0)
    memory_peak = Column(Integer, default=0)
    disk_io = Column(Integer, default=0)
    network_io = Column(Integer, default=0)
    execution_time = Column(Float, default=0.0)
    
    # Relationships
    task = relationship("TaskModel", back_populates="executions")
    logs = relationship("TaskExecutionLogModel", back_populates="execution", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_execution_task_status', 'task_id', 'status'),
        Index('idx_execution_started_at', 'started_at'),
        Index('idx_execution_completed_at', 'completed_at'),
    )


class TaskExecutionLogModel(Base):
    """Database model for task execution logs."""
    __tablename__ = 'task_execution_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    execution_id = Column(String(36), ForeignKey('task_executions.id'), nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    level = Column(String(10), default='INFO')  # DEBUG, INFO, WARN, ERROR
    message = Column(Text, nullable=False)
    
    # Relationships
    execution = relationship("TaskExecutionModel", back_populates="logs")
    
    # Indexes
    __table_args__ = (
        Index('idx_log_execution_timestamp', 'execution_id', 'timestamp'),
        Index('idx_log_level', 'level'),
    )


class WorkflowModel(Base):
    """Database model for workflows."""
    __tablename__ = 'workflows'
    
    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    version = Column(Integer, default=1)
    
    # Workflow definition
    steps = Column(JSON)  # Serialized workflow steps
    variables = Column(JSON)  # Default variables
    start_step = Column(String(36))
    
    # Metadata
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    created_by = Column(String(100), default='system')
    modified_at = Column(DateTime)
    modified_by = Column(String(100))
    enabled = Column(Boolean, default=True)
    
    # Relationships
    executions = relationship("WorkflowExecutionModel", back_populates="workflow", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_workflow_enabled', 'enabled'),
        Index('idx_workflow_created_at', 'created_at'),
    )


class WorkflowExecutionModel(Base):
    """Database model for workflow executions."""
    __tablename__ = 'workflow_executions'
    
    id = Column(String(36), primary_key=True)
    workflow_id = Column(String(36), ForeignKey('workflows.id'), nullable=False)
    status = Column(String(20), nullable=False)  # PENDING, RUNNING, COMPLETED, FAILED, etc.
    
    # Timing
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Execution state
    current_step = Column(String(36))
    variables = Column(JSON)  # Runtime variables
    step_executions = Column(JSON)  # Step execution states
    error = Column(Text)
    
    # Relationships
    workflow = relationship("WorkflowModel", back_populates="executions")
    logs = relationship("WorkflowExecutionLogModel", back_populates="execution", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_workflow_exec_status', 'workflow_id', 'status'),
        Index('idx_workflow_exec_started', 'started_at'),
    )


class WorkflowExecutionLogModel(Base):
    """Database model for workflow execution logs."""
    __tablename__ = 'workflow_execution_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    execution_id = Column(String(36), ForeignKey('workflow_executions.id'), nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    level = Column(String(10), default='INFO')
    message = Column(Text, nullable=False)
    
    # Relationships
    execution = relationship("WorkflowExecutionModel", back_populates="logs")
    
    # Indexes
    __table_args__ = (
        Index('idx_workflow_log_execution_timestamp', 'execution_id', 'timestamp'),
    )


class ProcessAutomationRuleModel(Base):
    """Database model for process automation rules."""
    __tablename__ = 'process_automation_rules'
    
    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    process_pattern = Column(String(255), default='*')
    
    # Rule configuration
    conditions = Column(JSON)  # Serialized conditions
    actions = Column(JSON)  # Serialized actions
    cooldown_seconds = Column(Integer, default=300)
    max_executions = Column(Integer)
    
    # Metadata
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_executed = Column(DateTime)
    execution_count = Column(Integer, default=0)
    enabled = Column(Boolean, default=True)
    
    # Relationships
    events = relationship("ProcessAutomationEventModel", back_populates="rule", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_automation_rule_enabled', 'enabled'),
        Index('idx_automation_rule_pattern', 'process_pattern'),
    )


class ProcessAutomationEventModel(Base):
    """Database model for process automation events."""
    __tablename__ = 'process_automation_events'
    
    id = Column(String(36), primary_key=True)
    rule_id = Column(String(36), ForeignKey('process_automation_rules.id'), nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    event_type = Column(String(50), nullable=False)
    
    # Process information
    pid = Column(Integer)
    process_name = Column(String(255))
    
    # Event details
    condition_id = Column(String(36))
    action_id = Column(String(36))
    success = Column(Boolean, default=True)
    message = Column(Text)
    details = Column(JSON)
    
    # Relationships
    rule = relationship("ProcessAutomationRuleModel", back_populates="events")
    
    # Indexes
    __table_args__ = (
        Index('idx_automation_event_rule_timestamp', 'rule_id', 'timestamp'),
        Index('idx_automation_event_type', 'event_type'),
        Index('idx_automation_event_pid', 'pid'),
    )


class TaskMetricsModel(Base):
    """Database model for task performance metrics."""
    __tablename__ = 'task_metrics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String(36), ForeignKey('tasks.id'), nullable=False)
    execution_id = Column(String(36), ForeignKey('task_executions.id'))
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Performance metrics
    execution_time = Column(Float)
    cpu_usage = Column(Float)
    memory_usage = Column(Integer)
    success_rate = Column(Float)
    error_rate = Column(Float)
    
    # Aggregation period
    period_type = Column(String(20))  # HOURLY, DAILY, WEEKLY, MONTHLY
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    
    # Indexes
    __table_args__ = (
        Index('idx_metrics_task_period', 'task_id', 'period_type', 'period_start'),
        Index('idx_metrics_timestamp', 'timestamp'),
        UniqueConstraint('task_id', 'period_type', 'period_start', name='uq_task_metrics_period'),
    )


# Database utility functions
def create_database_engine(database_url: str = "sqlite:///topdeck_tasks.db"):
    """Create database engine."""
    engine = create_engine(database_url, echo=False)
    return engine


def create_tables(engine):
    """Create all tables."""
    Base.metadata.create_all(engine)


def get_session_factory(engine):
    """Get session factory."""
    return sessionmaker(bind=engine)


def init_task_database(database_url: str = "sqlite:///topdeck_tasks.db"):
    """Initialize task database."""
    engine = create_database_engine(database_url)
    create_tables(engine)
    session_factory = get_session_factory(engine)
    return engine, session_factory
