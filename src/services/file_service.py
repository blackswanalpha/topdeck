"""File system monitoring and management service."""

import os
import stat
import mimetypes
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from services.base_service import BaseService


class FileInfo:
    """File information container."""
    
    def __init__(self, path: Path):
        """Initialize file info.
        
        Args:
            path: Path to the file/directory
        """
        self.path = path
        self.name = path.name
        self.is_dir = path.is_dir()
        self.is_file = path.is_file()
        self.is_symlink = path.is_symlink()
        
        try:
            self.stat = path.stat()
            self.size = self.stat.st_size
            self.modified = datetime.fromtimestamp(self.stat.st_mtime)
            self.created = datetime.fromtimestamp(self.stat.st_ctime)
            self.permissions = stat.filemode(self.stat.st_mode)
            self.owner_readable = bool(self.stat.st_mode & stat.S_IRUSR)
            self.owner_writable = bool(self.stat.st_mode & stat.S_IWUSR)
            self.owner_executable = bool(self.stat.st_mode & stat.S_IXUSR)
        except (OSError, PermissionError):
            self.stat = None
            self.size = 0
            self.modified = datetime.now()
            self.created = datetime.now()
            self.permissions = "----------"
            self.owner_readable = False
            self.owner_writable = False
            self.owner_executable = False
        
        # Determine MIME type
        if self.is_file:
            self.mime_type, _ = mimetypes.guess_type(str(path))
            if not self.mime_type:
                self.mime_type = "application/octet-stream"
        else:
            self.mime_type = "inode/directory"
        
        # File category for filtering
        self.category = self._determine_category()
    
    def _determine_category(self) -> str:
        """Determine file category based on MIME type."""
        if self.is_dir:
            return "directory"
        
        if not self.mime_type:
            return "unknown"
        
        main_type = self.mime_type.split('/')[0]
        
        if main_type == "text":
            return "text"
        elif main_type == "image":
            return "image"
        elif main_type == "audio":
            return "audio"
        elif main_type == "video":
            return "video"
        elif main_type == "application":
            sub_type = self.mime_type.split('/')[1]
            if sub_type in ["pdf", "msword", "vnd.openxmlformats-officedocument"]:
                return "document"
            elif sub_type in ["zip", "x-tar", "gzip", "x-rar"]:
                return "archive"
            else:
                return "application"
        else:
            return "other"
    
    def get_size_formatted(self) -> str:
        """Get human-readable file size."""
        if self.size == 0:
            return "0 B"
        
        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(self.size)
        unit_index = 0
        
        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1
        
        if unit_index == 0:
            return f"{int(size)} {units[unit_index]}"
        else:
            return f"{size:.1f} {units[unit_index]}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "name": self.name,
            "path": str(self.path),
            "is_dir": self.is_dir,
            "is_file": self.is_file,
            "is_symlink": self.is_symlink,
            "size": self.size,
            "size_formatted": self.get_size_formatted(),
            "modified": self.modified.isoformat(),
            "created": self.created.isoformat(),
            "permissions": self.permissions,
            "mime_type": self.mime_type,
            "category": self.category,
            "owner_readable": self.owner_readable,
            "owner_writable": self.owner_writable,
            "owner_executable": self.owner_executable
        }


class FileService(BaseService):
    """Service for file system operations and monitoring."""
    
    def __init__(self, refresh_interval: int = 10000):
        """Initialize file service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        self.current_path = Path.home()
        self.bookmarks = self._get_default_bookmarks()
        self.show_hidden = False
        self.file_filter = "all"  # all, text, image, audio, video, document, archive
        
    def get_data(self) -> Dict[str, Any]:
        """Get current directory data.
        
        Returns:
            Dictionary containing directory contents and metadata
        """
        try:
            files = self.list_directory(self.current_path)
            
            # Apply filters
            if not self.show_hidden:
                files = [f for f in files if not f.name.startswith('.')]
            
            if self.file_filter != "all":
                files = [f for f in files if f.category == self.file_filter]
            
            # Sort: directories first, then by name
            files.sort(key=lambda x: (not x.is_dir, x.name.lower()))
            
            return {
                "current_path": str(self.current_path),
                "parent_path": str(self.current_path.parent) if self.current_path.parent != self.current_path else None,
                "files": [f.to_dict() for f in files],
                "total_files": len([f for f in files if f.is_file]),
                "total_dirs": len([f for f in files if f.is_dir]),
                "total_size": sum(f.size for f in files if f.is_file),
                "bookmarks": self.bookmarks,
                "show_hidden": self.show_hidden,
                "file_filter": self.file_filter
            }
            
        except Exception as e:
            self.logger.error(f"Error getting directory data: {e}")
            return {
                "current_path": str(self.current_path),
                "parent_path": None,
                "files": [],
                "total_files": 0,
                "total_dirs": 0,
                "total_size": 0,
                "bookmarks": self.bookmarks,
                "show_hidden": self.show_hidden,
                "file_filter": self.file_filter,
                "error": str(e)
            }
    
    def list_directory(self, path: Path) -> List[FileInfo]:
        """List contents of a directory.
        
        Args:
            path: Directory path to list
            
        Returns:
            List of FileInfo objects
        """
        files = []
        
        try:
            for item in path.iterdir():
                try:
                    file_info = FileInfo(item)
                    files.append(file_info)
                except (OSError, PermissionError) as e:
                    self.logger.warning(f"Cannot access {item}: {e}")
                    
        except (OSError, PermissionError) as e:
            self.logger.error(f"Cannot list directory {path}: {e}")
            raise
        
        return files
    
    def navigate_to(self, path: str) -> bool:
        """Navigate to a specific path.
        
        Args:
            path: Path to navigate to
            
        Returns:
            True if successful, False otherwise
        """
        try:
            new_path = Path(path).resolve()
            if new_path.exists() and new_path.is_dir():
                self.current_path = new_path
                self.logger.info(f"Navigated to: {self.current_path}")
                return True
            else:
                self.logger.warning(f"Path does not exist or is not a directory: {path}")
                return False
        except Exception as e:
            self.logger.error(f"Error navigating to {path}: {e}")
            return False
    
    def navigate_up(self) -> bool:
        """Navigate to parent directory.
        
        Returns:
            True if successful, False if already at root
        """
        parent = self.current_path.parent
        if parent != self.current_path:
            return self.navigate_to(str(parent))
        return False
    
    def set_show_hidden(self, show: bool) -> None:
        """Set whether to show hidden files.
        
        Args:
            show: Whether to show hidden files
        """
        self.show_hidden = show
        self.logger.info(f"Show hidden files: {show}")
    
    def set_file_filter(self, filter_type: str) -> None:
        """Set file type filter.
        
        Args:
            filter_type: Filter type (all, text, image, audio, video, document, archive)
        """
        valid_filters = ["all", "text", "image", "audio", "video", "document", "archive"]
        if filter_type in valid_filters:
            self.file_filter = filter_type
            self.logger.info(f"File filter set to: {filter_type}")
        else:
            self.logger.warning(f"Invalid filter type: {filter_type}")
    
    def get_file_preview(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get preview information for a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Preview information or None if not available
        """
        try:
            path = Path(file_path)
            if not path.exists() or not path.is_file():
                return None
            
            file_info = FileInfo(path)
            preview = {
                "file_info": file_info.to_dict(),
                "preview_type": "none",
                "content": None
            }
            
            # Text file preview
            if file_info.category == "text" and file_info.size < 1024 * 1024:  # Max 1MB
                try:
                    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read(5000)  # First 5000 characters
                        preview["preview_type"] = "text"
                        preview["content"] = content
                except Exception:
                    pass
            
            # Image file preview (just metadata for now)
            elif file_info.category == "image":
                preview["preview_type"] = "image"
                preview["content"] = str(path)
            
            return preview
            
        except Exception as e:
            self.logger.error(f"Error getting file preview for {file_path}: {e}")
            return None
    
    def _get_default_bookmarks(self) -> List[Dict[str, str]]:
        """Get default bookmarks.
        
        Returns:
            List of bookmark dictionaries
        """
        home = Path.home()
        bookmarks = [
            {"name": "Home", "path": str(home)},
            {"name": "Desktop", "path": str(home / "Desktop")},
            {"name": "Documents", "path": str(home / "Documents")},
            {"name": "Downloads", "path": str(home / "Downloads")},
            {"name": "Pictures", "path": str(home / "Pictures")},
            {"name": "Music", "path": str(home / "Music")},
            {"name": "Videos", "path": str(home / "Videos")},
            {"name": "Root", "path": "/"},
            {"name": "Tmp", "path": "/tmp"}
        ]
        
        # Filter to only existing directories
        return [bm for bm in bookmarks if Path(bm["path"]).exists()]
    
    def open_file_with_system(self, file_path: str) -> bool:
        """Open file with system default application.
        
        Args:
            file_path: Path to the file to open
            
        Returns:
            True if successful, False otherwise
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return False
            
            # Use xdg-open on Linux
            subprocess.run(["xdg-open", str(path)], check=True)
            self.logger.info(f"Opened file with system default: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error opening file {file_path}: {e}")
            return False
