"""Database configuration and setup."""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pathlib import Path
from contextlib import contextmanager

from core.config_manager import config
from core.logger import get_logger

# Create base class for models
Base = declarative_base()

# Global database components
engine = None
SessionLocal = None
metadata = MetaData()

logger = get_logger("Database")


def init_database():
    """Initialize the database connection and create tables."""
    global engine, SessionLocal
    
    # Get database path from config
    db_path = config.get('database.path', '~/.local/share/topdeck/notes.db')
    db_path = config.expand_path(db_path)
    
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Create engine
    engine = create_engine(f'sqlite:///{db_path}', echo=False)
    
    # Create session factory
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    logger.info(f"Database initialized at {db_path}")


def get_db():
    """Get database session."""
    if SessionLocal is None:
        init_database()

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_session() -> Session:
    """Get database session using context manager."""
    if SessionLocal is None:
        init_database()

    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def close_database():
    """Close database connections."""
    global engine
    if engine:
        engine.dispose()
        logger.info("Database connections closed")
