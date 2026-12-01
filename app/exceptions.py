class ApplicationError(Exception):
    """Base class for application-level exceptions."""


class DuplicateCustomerError(ApplicationError):
    """Raised when a customer with the same email already exists."""


class CustomerNotFoundError(ApplicationError):
    """Raised when the requested customer does not exist."""

    
class DatabaseOperationError(ApplicationError):
    """Raised when a database operation fails."""    


class ApplicationNotFoundError(ApplicationError):
    """Raised when the requested loan application does not exist."""


class InvalidApplicationStatusTransitionError(ApplicationError):
    """Raised when a loan application status transition is not allowed."""


class DocumentValidationError(ApplicationError, ValueError):
    """Base exception for document validation failures."""


class UnsupportedDocumentTypeError(DocumentValidationError):
    """Raised when the document extension is unsupported."""


class InvalidDocumentContentTypeError(DocumentValidationError):
    """Raised when the supplied MIME type is invalid."""


class InvalidDocumentSignatureError(DocumentValidationError):
    """Raised when the file content does not match its extension."""


class DocumentTooLargeError(DocumentValidationError):
    """Raised when the document exceeds the maximum allowed size."""