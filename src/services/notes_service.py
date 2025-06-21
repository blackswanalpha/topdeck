"""Notes management service."""

from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc

from services.base_service import BaseService
from models.database import get_db_session, init_database
from models.note import Note, NoteCategory, NoteTemplate


class NotesService(BaseService):
    """Service for managing notes, categories, and templates."""
    
    def __init__(self, refresh_interval: int = 30000):
        """Initialize notes service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        
        # Initialize database
        init_database()
        
        # Create default categories and templates
        self._create_defaults()
    
    def get_data(self) -> Dict[str, Any]:
        """Get notes data.
        
        Returns:
            Dictionary containing notes information
        """
        try:
            with get_db_session() as db:
                # Get all notes (not deleted)
                notes = db.query(Note).filter(Note.is_deleted == False).all()
                
                # Get all categories
                categories = db.query(NoteCategory).all()
                
                # Get all templates
                templates = db.query(NoteTemplate).all()
                
                # Convert to dictionaries
                notes_data = [self._note_to_dict(note) for note in notes]
                categories_data = [self._category_to_dict(category) for category in categories]
                templates_data = [self._template_to_dict(template) for template in templates]
                
                # Calculate statistics
                stats = self._calculate_stats(notes)
                
                return {
                    'notes': notes_data,
                    'categories': categories_data,
                    'templates': templates_data,
                    'stats': stats
                }
                
        except Exception as e:
            self.logger.error(f"Error getting notes data: {e}")
            return {
                'notes': [],
                'categories': [],
                'templates': [],
                'stats': {},
                'error': str(e)
            }
    
    def create_note(self, title: str, content: str = "", category_id: Optional[int] = None,
                   tags: Optional[List[str]] = None, priority: int = 0, is_pinned: bool = False) -> Optional[int]:
        """Create a new note.

        Args:
            title: Note title
            content: Note content
            category_id: Category ID
            tags: List of tags
            priority: Priority level (0-3)
            is_pinned: Whether the note is pinned

        Returns:
            Note ID if successful, None otherwise
        """
        try:
            with get_db_session() as db:
                note = Note(
                    title=title,
                    content=content,
                    category_id=category_id,
                    priority=priority,
                    is_pinned=is_pinned
                )
                
                if tags:
                    note.tag_list = tags
                
                db.add(note)
                db.flush()  # Get the ID
                note_id = note.id
                
                self.logger.info(f"Created note: {title} (ID: {note_id})")
                return note_id
                
        except Exception as e:
            self.logger.error(f"Error creating note: {e}")
            return None
    
    def update_note(self, note_id: int, **kwargs) -> bool:
        """Update a note.
        
        Args:
            note_id: Note ID
            **kwargs: Fields to update
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with get_db_session() as db:
                note = db.query(Note).filter(Note.id == note_id).first()
                if not note:
                    self.logger.warning(f"Note not found: {note_id}")
                    return False
                
                # Update fields
                for key, value in kwargs.items():
                    if hasattr(note, key):
                        if key == 'tags' and isinstance(value, list):
                            note.tag_list = value
                        else:
                            setattr(note, key, value)
                
                self.logger.info(f"Updated note: {note_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error updating note {note_id}: {e}")
            return False
    
    def delete_note(self, note_id: int, permanent: bool = False) -> bool:
        """Delete a note.
        
        Args:
            note_id: Note ID
            permanent: If True, permanently delete; if False, mark as deleted
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with get_db_session() as db:
                note = db.query(Note).filter(Note.id == note_id).first()
                if not note:
                    self.logger.warning(f"Note not found: {note_id}")
                    return False
                
                if permanent:
                    db.delete(note)
                    self.logger.info(f"Permanently deleted note: {note_id}")
                else:
                    note.is_deleted = True
                    self.logger.info(f"Marked note as deleted: {note_id}")
                
                return True
                
        except Exception as e:
            self.logger.error(f"Error deleting note {note_id}: {e}")
            return False
    
    def search_notes(self, query: str, category_id: Optional[int] = None,
                    tags: Optional[List[str]] = None, include_archived: bool = False) -> List[Dict[str, Any]]:
        """Search notes.
        
        Args:
            query: Search query
            category_id: Filter by category
            tags: Filter by tags
            include_archived: Include archived notes
            
        Returns:
            List of matching notes
        """
        try:
            with get_db_session() as db:
                # Base query
                q = db.query(Note).filter(Note.is_deleted == False)
                
                # Filter by archived status
                if not include_archived:
                    q = q.filter(Note.is_archived == False)
                
                # Filter by category
                if category_id:
                    q = q.filter(Note.category_id == category_id)
                
                # Search in title and content
                if query:
                    search_filter = or_(
                        Note.title.ilike(f"%{query}%"),
                        Note.content.ilike(f"%{query}%")
                    )
                    q = q.filter(search_filter)
                
                # Filter by tags
                if tags:
                    for tag in tags:
                        q = q.filter(Note.tags.ilike(f"%{tag}%"))
                
                # Order by updated date
                notes = q.order_by(desc(Note.updated_at)).all()
                
                return [self._note_to_dict(note) for note in notes]
                
        except Exception as e:
            self.logger.error(f"Error searching notes: {e}")
            return []
    
    def create_category(self, name: str, description: str = "", color: str = "#0057D8") -> Optional[int]:
        """Create a new category.
        
        Args:
            name: Category name
            description: Category description
            color: Category color
            
        Returns:
            Category ID if successful, None otherwise
        """
        try:
            with get_db_session() as db:
                category = NoteCategory(
                    name=name,
                    description=description,
                    color=color
                )
                
                db.add(category)
                db.flush()
                category_id = category.id
                
                self.logger.info(f"Created category: {name} (ID: {category_id})")
                return category_id
                
        except Exception as e:
            self.logger.error(f"Error creating category: {e}")
            return None
    
    def create_template(self, name: str, title_template: str = "", content_template: str = "",
                       description: str = "", default_category_id: Optional[int] = None,
                       default_tags: Optional[List[str]] = None) -> Optional[int]:
        """Create a new template.
        
        Args:
            name: Template name
            title_template: Title template
            content_template: Content template
            description: Template description
            default_category_id: Default category
            default_tags: Default tags
            
        Returns:
            Template ID if successful, None otherwise
        """
        try:
            with get_db_session() as db:
                template = NoteTemplate(
                    name=name,
                    title_template=title_template,
                    content_template=content_template,
                    description=description,
                    default_category_id=default_category_id
                )
                
                if default_tags:
                    template.default_tags = ', '.join(default_tags)
                
                db.add(template)
                db.flush()
                template_id = template.id
                
                self.logger.info(f"Created template: {name} (ID: {template_id})")
                return template_id
                
        except Exception as e:
            self.logger.error(f"Error creating template: {e}")
            return None
    
    def create_note_from_template(self, template_id: int, custom_title: str = None,
                                 custom_content: str = None) -> Optional[int]:
        """Create a note from a template.
        
        Args:
            template_id: Template ID
            custom_title: Override title
            custom_content: Override content
            
        Returns:
            Note ID if successful, None otherwise
        """
        try:
            with get_db_session() as db:
                template = db.query(NoteTemplate).filter(NoteTemplate.id == template_id).first()
                if not template:
                    self.logger.warning(f"Template not found: {template_id}")
                    return None
                
                # Create note data from template
                note_data = template.create_note(custom_title, custom_content)
                
                # Create the note
                note = Note(
                    title=note_data['title'],
                    content=note_data['content'],
                    category_id=note_data['category_id']
                )
                
                if note_data['tags']:
                    note.tags = note_data['tags']
                
                db.add(note)
                db.flush()
                note_id = note.id
                
                self.logger.info(f"Created note from template {template_id}: {note_id}")
                return note_id
                
        except Exception as e:
            self.logger.error(f"Error creating note from template: {e}")
            return None
    
    def _create_defaults(self) -> None:
        """Create default categories and templates."""
        try:
            with get_db_session() as db:
                # Create default categories if they don't exist
                default_categories = [
                    ("General", "General notes", "#0057D8"),
                    ("Tasks", "Task and todo items", "#28a745"),
                    ("Ideas", "Ideas and brainstorming", "#ffc107"),
                    ("System", "System monitoring notes", "#dc3545")
                ]
                
                for name, desc, color in default_categories:
                    existing = db.query(NoteCategory).filter(NoteCategory.name == name).first()
                    if not existing:
                        category = NoteCategory(name=name, description=desc, color=color)
                        db.add(category)
                
                # Create default templates if they don't exist
                default_templates = [
                    ("Daily Note", "Daily Note - {date}", "# Daily Note - {date}\n\n## Tasks\n- \n\n## Notes\n\n\n## Thoughts\n\n"),
                    ("Meeting Notes", "Meeting - {title}", "# Meeting Notes\n\n**Date:** {datetime}\n**Attendees:** \n\n## Agenda\n\n## Discussion\n\n## Action Items\n- \n\n## Next Steps\n\n"),
                    ("Task", "Task: {title}", "# Task: {title}\n\n**Priority:** \n**Due Date:** \n**Status:** Not Started\n\n## Description\n\n\n## Steps\n1. \n\n## Notes\n\n"),
                    ("System Issue", "System Issue - {title}", "# System Issue\n\n**Date:** {datetime}\n**Severity:** \n**Status:** Open\n\n## Problem Description\n\n\n## Steps to Reproduce\n1. \n\n## Solution\n\n\n## Follow-up\n\n")
                ]
                
                for name, title_template, content_template in default_templates:
                    existing = db.query(NoteTemplate).filter(NoteTemplate.name == name).first()
                    if not existing:
                        template = NoteTemplate(
                            name=name,
                            title_template=title_template,
                            content_template=content_template,
                            is_system=True
                        )
                        db.add(template)
                
                self.logger.info("Created default categories and templates")
                
        except Exception as e:
            self.logger.error(f"Error creating defaults: {e}")
    
    def _note_to_dict(self, note: Note) -> Dict[str, Any]:
        """Convert note to dictionary."""
        return {
            'id': note.id,
            'title': note.title,
            'content': note.content,
            'category_id': note.category_id,
            'category_name': note.category.name if note.category else None,
            'is_pinned': note.is_pinned,
            'is_archived': note.is_archived,
            'priority': note.priority,
            'priority_text': note.get_priority_text(),
            'priority_color': note.get_priority_color(),
            'tags': note.tag_list,
            'created_at': note.created_at.isoformat() if note.created_at else None,
            'updated_at': note.updated_at.isoformat() if note.updated_at else None
        }
    
    def _category_to_dict(self, category: NoteCategory) -> Dict[str, Any]:
        """Convert category to dictionary."""
        return {
            'id': category.id,
            'name': category.name,
            'description': category.description,
            'color': category.color,
            'note_count': len(category.notes),
            'created_at': category.created_at.isoformat() if category.created_at else None
        }
    
    def _template_to_dict(self, template: NoteTemplate) -> Dict[str, Any]:
        """Convert template to dictionary."""
        return {
            'id': template.id,
            'name': template.name,
            'description': template.description,
            'title_template': template.title_template,
            'content_template': template.content_template,
            'default_category_id': template.default_category_id,
            'default_tags': template.default_tag_list,
            'is_system': template.is_system,
            'created_at': template.created_at.isoformat() if template.created_at else None
        }
    
    def _calculate_stats(self, notes: List[Note]) -> Dict[str, Any]:
        """Calculate notes statistics."""
        total_notes = len(notes)
        pinned_notes = len([n for n in notes if n.is_pinned])
        archived_notes = len([n for n in notes if n.is_archived])
        
        # Priority distribution
        priority_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        for note in notes:
            priority_counts[note.priority] += 1
        
        return {
            'total_notes': total_notes,
            'pinned_notes': pinned_notes,
            'archived_notes': archived_notes,
            'active_notes': total_notes - archived_notes,
            'priority_distribution': priority_counts
        }
