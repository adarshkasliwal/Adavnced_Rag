"""Custom exception classes for the RAG chatbot backend."""
from fastapi import HTTPException, status


class RAGException(Exception):
    """Base exception for RAG application errors."""

    def __init__(self, message: str, detail: str = "") -> None:
        self.message = message
        self.detail = detail
        super().__init__(message)


class ProjectNotFoundError(RAGException):
    """Raised when a requested project does not exist."""

    def __init__(self, project_id: str) -> None:
        super().__init__(
            message=f"Project '{project_id}' not found",
            detail="The project may have been deleted or the ID is incorrect.",
        )


class DocumentNotFoundError(RAGException):
    """Raised when a requested document does not exist."""

    def __init__(self, document_id: str) -> None:
        super().__init__(
            message=f"Document '{document_id}' not found",
            detail="The document may have been deleted or the ID is incorrect.",
        )


class DuplicateDocumentError(RAGException):
    """Raised when a document with the same hash already exists in a project."""

    def __init__(self, filename: str) -> None:
        super().__init__(
            message=f"Document '{filename}' already ingested",
            detail="A document with the same content hash already exists in this project.",
        )


class InvalidFileTypeError(RAGException):
    """Raised for unsupported file types."""

    def __init__(self, filename: str) -> None:
        super().__init__(
            message=f"Invalid file type for '{filename}'",
            detail="Only PDF files are supported.",
        )


class FileTooLargeError(RAGException):
    """Raised when an uploaded file exceeds the size limit."""

    def __init__(self, filename: str, max_mb: int) -> None:
        super().__init__(
            message=f"File '{filename}' exceeds {max_mb}MB limit",
            detail=f"Maximum allowed upload size is {max_mb}MB per file.",
        )


class InsufficientPagesError(RAGException):
    """Raised when total pages across uploaded files is below the minimum."""

    def __init__(self, total: int, minimum: int) -> None:
        super().__init__(
            message=f"Insufficient pages: {total} (minimum {minimum} required)",
            detail="Please add more PDF files to meet the minimum page requirement.",
        )


class EmbeddingError(RAGException):
    """Raised when embedding generation fails."""


class LLMError(RAGException):
    """Raised when LLM API call fails."""


def project_not_found_http(project_id: str) -> HTTPException:
    """Return 404 HTTPException for missing project."""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"error": f"Project '{project_id}' not found", "detail": ""},
    )
