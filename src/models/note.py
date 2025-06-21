"""Note model for the notes system."""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import List, Optional

from models.database import Base


class NoteCategory(Base):
    """Category model for organizing notes."""
    
    __tablename__ = "note_categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    color = Column(String(7), default="#0057D8")  # Hex color code
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationship
    notes = relationship("Note", back_populates="category", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<NoteCategory(id={self.id}, name='{self.name}')>"


class Note(Base):
    """Note model for storing user notes."""
    
    __tablename__ = "notes"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text)
    category_id = Column(Integer, ForeignKey("note_categories.id"), nullable=True)
    is_pinned = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    priority = Column(Integer, default=0)  # 0=normal, 1=low, 2=medium, 3=high
    tags = Column(String(500))  # Comma-separated tags
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationship
    category = relationship("NoteCategory", back_populates="notes")
    
    def __repr__(self):
        return f"<Note(id={self.id}, title='{self.title}')>"
    
    @property
    def tag_list(self) -> List[str]:
        """Get tags as a list."""
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(',') if tag.strip()]
    
    @tag_list.setter
    def tag_list(self, tags: List[str]) -> None:
        """Set tags from a list."""
        self.tags = ', '.join(tags) if tags else None
    
    def add_tag(self, tag: str) -> None:
        """Add a tag to the note."""
        current_tags = self.tag_list
        if tag not in current_tags:
            current_tags.append(tag)
            self.tag_list = current_tags
    
    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the note."""
        current_tags = self.tag_list
        if tag in current_tags:
            current_tags.remove(tag)
            self.tag_list = current_tags
    
    def get_priority_text(self) -> str:
        """Get priority as text."""
        priority_map = {
            0: "Normal",
            1: "Low", 
            2: "Medium",
            3: "High"
        }
        return priority_map.get(self.priority, "Normal")
    
    def get_priority_color(self) -> str:
        """Get priority color."""
        color_map = {
            0: "#6c757d",  # Gray
            1: "#28a745",  # Green
            2: "#ffc107",  # Yellow
            3: "#dc3545"   # Red
        }
        return color_map.get(self.priority, "#6c757d")


class NoteTemplate(Base):
    """Template model for note templates."""
    
    __tablename__ = "note_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    title_template = Column(String(200))
    content_template = Column(Text)
    default_category_id = Column(Integer, ForeignKey("note_categories.id"), nullable=True)
    default_tags = Column(String(500))
    is_system = Column(Boolean, default=False)  # System templates can't be deleted
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationship
    default_category = relationship("NoteCategory")
    
    def __repr__(self):
        return f"<NoteTemplate(id={self.id}, name='{self.name}')>"
    
    @property
    def default_tag_list(self) -> List[str]:
        """Get default tags as a list."""
        if not self.default_tags:
            return []
        return [tag.strip() for tag in self.default_tags.split(',') if tag.strip()]
    
    def create_note(self, custom_title: str = None, custom_content: str = None) -> dict:
        """Create a note from this template.
        
        Args:
            custom_title: Override title
            custom_content: Override content
            
        Returns:
            Dictionary with note data
        """
        # Replace placeholders in templates
        title = custom_title or self.title_template or "New Note"
        content = custom_content or self.content_template or ""
        
        # Replace common placeholders
        now = datetime.now()
        replacements = {
            "{date}": now.strftime("%Y-%m-%d"),
            "{time}": now.strftime("%H:%M"),
            "{datetime}": now.strftime("%Y-%m-%d %H:%M"),
            "{title}": title
        }
        
        for placeholder, value in replacements.items():
            title = title.replace(placeholder, value)
            content = content.replace(placeholder, value)
        
        return {
            "title": title,
            "content": content,
            "category_id": self.default_category_id,
            "tags": self.default_tags
        }
