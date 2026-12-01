from app.services.document_service import DocumentService
from app.storage.s3_storage import S3Storage


def get_document_service() -> DocumentService:
    storage = S3Storage()

    return DocumentService(storage=storage)