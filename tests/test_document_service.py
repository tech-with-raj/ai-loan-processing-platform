
import logging
import uuid
from decimal import Decimal
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.exceptions import ApplicationNotFoundError
from app.models import Customer, Document
from app.schemas import LoanApplicationCreate
from app.services.document_service import (
    DocumentService,
    MAX_DOCUMENT_SIZE_BYTES,
)

from app.services.loan_application_service import LoanApplicationService


from io import BytesIO
from unittest.mock import Mock

import pytest

from app.exceptions import (
    DocumentTooLargeError,
    InvalidDocumentContentTypeError,
    InvalidDocumentSignatureError,
    UnsupportedDocumentTypeError,
)
from app.services.document_service import DocumentService


def create_customer(db_session):
    customer = Customer(
        customer_id=uuid.uuid4(),
        name="Test Customer",
        email=f"{uuid.uuid4()}@example.com",
        phone="9876543210",
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    return customer


def create_application(db_session):
    customer = create_customer(db_session)

    application_data = LoanApplicationCreate(
        customer_id=customer.customer_id,
        loan_type="Personal Loan",
        loan_amount=Decimal("50000.00"),
    )

    return LoanApplicationService.create_application(
        db_session,
        application_data,
    )


@pytest.fixture
def mock_storage():
    return MagicMock()


@pytest.fixture
def document_service(mock_storage):
    return DocumentService(storage=mock_storage)


def test_upload_document_success(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)
    file_obj = BytesIO(b"%PDF-1.7 test document")

    result = document_service.upload_document(
        db=db_session,
        application_id=application.application_id,
        file_obj=file_obj,
        filename="test.pdf",
        content_type="application/pdf",
    )

    assert result.document_id is not None
    assert result.application_id == application.application_id
    assert result.original_filename == "test.pdf"
    assert result.content_type == "application/pdf"
    assert result.storage_key.startswith("documents/")

    mock_storage.upload_file.assert_called_once()
    mock_storage.delete_file.assert_not_called()

    saved_document = db_session.get(Document, result.document_id)
    assert saved_document is not None


def test_upload_document_with_unsupported_extension(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)

    with pytest.raises(ValueError, match="Unsupported document extension"):
        document_service.upload_document(
            db=db_session,
            application_id=application.application_id,
            file_obj=BytesIO(b"test content"),
            filename="test.txt",
            content_type="text/plain",
        )

    mock_storage.upload_file.assert_not_called()


def test_upload_document_with_invalid_content_type(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)

    with pytest.raises(ValueError, match="Invalid document content type"):
        document_service.upload_document(
            db=db_session,
            application_id=application.application_id,
            file_obj=BytesIO(b"%PDF-1.7 test"),
            filename="test.pdf",
            content_type="text/plain",
        )

    mock_storage.upload_file.assert_not_called()


def test_upload_document_with_invalid_file_signature(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)

    with pytest.raises(ValueError, match="Invalid document file signature"):
        document_service.upload_document(
            db=db_session,
            application_id=application.application_id,
            file_obj=BytesIO(b"NOT A PDF"),
            filename="test.pdf",
            content_type="application/pdf",
        )

    mock_storage.upload_file.assert_not_called()


def test_upload_document_exceeding_maximum_size(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)

    oversized_file = BytesIO(
        b"%PDF-" + b"a" * MAX_DOCUMENT_SIZE_BYTES
    )

    with pytest.raises(ValueError, match="exceeds maximum allowed size"):
        document_service.upload_document(
            db=db_session,
            application_id=application.application_id,
            file_obj=oversized_file,
            filename="large.pdf",
            content_type="application/pdf",
        )

    mock_storage.upload_file.assert_not_called()


def test_upload_document_for_missing_application(
    db_session,
    document_service,
    mock_storage,
):
    with pytest.raises(ApplicationNotFoundError):
        document_service.upload_document(
            db=db_session,
            application_id=uuid.uuid4(),
            file_obj=BytesIO(b"%PDF-1.7 test"),
            filename="test.pdf",
            content_type="application/pdf",
        )

    mock_storage.upload_file.assert_not_called()


def test_upload_document_when_s3_fails(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)

    mock_storage.upload_file.side_effect = RuntimeError(
        "S3 upload failed"
    )

    with pytest.raises(RuntimeError, match="S3 upload failed"):
        document_service.upload_document(
            db=db_session,
            application_id=application.application_id,
            file_obj=BytesIO(b"%PDF-1.7 test"),
            filename="test.pdf",
            content_type="application/pdf",
        )

    documents = (
        db_session.query(Document)
        .filter_by(application_id=application.application_id)
        .all()
    )

    assert documents == []
    mock_storage.delete_file.assert_not_called()


def test_upload_document_when_database_fails(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)

    db_session.commit = MagicMock(
        side_effect=SQLAlchemyError("Database unavailable")
    )

    with pytest.raises(SQLAlchemyError, match="Database unavailable"):
        document_service.upload_document(
            db=db_session,
            application_id=application.application_id,
            file_obj=BytesIO(b"%PDF-1.7 test"),
            filename="test.pdf",
            content_type="application/pdf",
        )

    db_session.rollback()
    mock_storage.upload_file.assert_called_once()
    mock_storage.delete_file.assert_called_once()


def test_upload_document_deletes_s3_file_on_database_failure(
    db_session,
    document_service,
    mock_storage,
):
    application = create_application(db_session)

    db_session.commit = MagicMock(
        side_effect=SQLAlchemyError("Database unavailable")
    )

    with pytest.raises(SQLAlchemyError):
        document_service.upload_document(
            db=db_session,
            application_id=application.application_id,
            file_obj=BytesIO(b"%PDF-1.7 test"),
            filename="test.pdf",
            content_type="application/pdf",
        )

    mock_storage.delete_file.assert_called_once()

    storage_key = mock_storage.delete_file.call_args.args[0]
    assert storage_key.startswith("documents/")


def test_upload_document_logs_s3_cleanup_failure(
    db_session,
    document_service,
    mock_storage,
    caplog,
):
    application = create_application(db_session)

    db_session.commit = MagicMock(
        side_effect=SQLAlchemyError("Database unavailable")
    )

    mock_storage.delete_file.side_effect = RuntimeError(
        "S3 cleanup failed"
    )

    with caplog.at_level(logging.ERROR):
        with pytest.raises(SQLAlchemyError, match="Database unavailable"):
            document_service.upload_document(
                db=db_session,
                application_id=application.application_id,
                file_obj=BytesIO(b"%PDF-1.7 test"),
                filename="test.pdf",
                content_type="application/pdf",
            )

    assert "Failed to clean up S3 object" in caplog.text
    assert "S3 cleanup failed" in caplog.text


def test_generate_storage_key(document_service):
    document_id = uuid.uuid4()

    storage_key = document_service.generate_storage_key(
        document_id,
        ".pdf",
    )

    assert storage_key == f"documents/{document_id}.pdf"


def test_valid_pdf_document(document_service):
    file_obj = BytesIO(b"%PDF-1.7 test document")

    extension = document_service.validate_document(
        file_obj=file_obj,
        filename="identity.pdf",
        content_type="application/pdf",
    )

    assert extension == ".pdf"


def test_valid_png_document(document_service):
    file_obj = BytesIO(
        b"\x89PNG\r\n\x1a\n" + b"test image"
    )

    extension = document_service.validate_document(
        file_obj=file_obj,
        filename="identity.png",
        content_type="image/png",
    )

    assert extension == ".png"


def test_reject_unsupported_extension(document_service):
    file_obj = BytesIO(b"some content")

    with pytest.raises(UnsupportedDocumentTypeError):
        document_service.validate_document(
            file_obj=file_obj,
            filename="identity.exe",
            content_type="application/octet-stream",
        )


def test_reject_invalid_content_type(document_service):
    file_obj = BytesIO(b"%PDF-1.7 test document")

    with pytest.raises(InvalidDocumentContentTypeError):
        document_service.validate_document(
            file_obj=file_obj,
            filename="identity.pdf",
            content_type="image/png",
        )


def test_reject_invalid_file_signature(document_service):
    file_obj = BytesIO(b"not a real pdf")

    with pytest.raises(InvalidDocumentSignatureError):
        document_service.validate_document(
            file_obj=file_obj,
            filename="identity.pdf",
            content_type="application/pdf",
        )


def test_reject_file_larger_than_5_mb(document_service):
    file_obj = BytesIO(
        b"%PDF-" + b"a" * (5 * 1024 * 1024)
    )

    with pytest.raises(DocumentTooLargeError):
        document_service.validate_document(
            file_obj=file_obj,
            filename="large.pdf",
            content_type="application/pdf",
        )