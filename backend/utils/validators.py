"""General validation utilities."""
import os
from typing import Optional

def get_file_extension(filename: str) -> str:
    """Extract and normalize file extension."""
    _, ext = os.path.splitext(filename)
    return ext.lower().replace(".", "")

def is_valid_uuid(val: Any) -> bool:
    """Check if object is a valid UUID string/object."""
    from uuid import UUID
    try:
        UUID(str(val))
        return True
    except ValueError:
        return False
