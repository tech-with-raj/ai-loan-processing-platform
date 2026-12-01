from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.exceptions import (
    CustomerNotFoundError,
    DatabaseOperationError,
    DocumentValidationError,
    DuplicateCustomerError,
    ApplicationNotFoundError,
    InvalidApplicationStatusTransitionError,
)

from app.exceptions import (
    UnsupportedDocumentTypeError,
    InvalidDocumentContentTypeError,
    InvalidDocumentSignatureError,
    DocumentTooLargeError,
)

async def handle_customer_not_found(
    request: Request,
    exc: CustomerNotFoundError,
):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)},
    )


async def handle_duplicate_customer(
    request: Request,
    exc: DuplicateCustomerError,
):
    return JSONResponse(
        status_code=409,
        content={"detail": str(exc)},
    )


async def handle_database_operation(
    request: Request,
    exc: DatabaseOperationError,
):
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)},
    )

async def handle_application_not_found(
    request: Request,
    exc: ApplicationNotFoundError,
):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)},
    )


async def handle_invalid_application_status_transition(
    request: Request,
    exc: InvalidApplicationStatusTransitionError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)},
    )

async def unsupported_document_type_handler(
    request: Request,
    exc: UnsupportedDocumentTypeError,
):
    return JSONResponse(
        status_code=415,
        content={"detail": str(exc)},
    )


async def invalid_document_content_type_handler(
    request: Request,
    exc: InvalidDocumentContentTypeError,
):
    return JSONResponse(
        status_code=415,
        content={"detail": str(exc)},
    )


async def invalid_document_signature_handler(
    request: Request,
    exc: InvalidDocumentSignatureError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)},
    )


async def document_too_large_handler(
    request: Request,
    exc: DocumentTooLargeError,
):
    return JSONResponse(
        status_code=413,
        content={"detail": str(exc)},
    )

async def document_validation_error_handler(
    request: Request,
    exc: DocumentValidationError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        CustomerNotFoundError,
        handle_customer_not_found,
    )
    app.add_exception_handler(
        DuplicateCustomerError,
        handle_duplicate_customer,
    )
    app.add_exception_handler(
        DatabaseOperationError,
        handle_database_operation,
    )
    app.add_exception_handler(
        ApplicationNotFoundError,
        handle_application_not_found,
    )
    app.add_exception_handler(
        InvalidApplicationStatusTransitionError,
        handle_invalid_application_status_transition,
    )
    app.add_exception_handler(
        UnsupportedDocumentTypeError,
        unsupported_document_type_handler,
    )

    app.add_exception_handler(
        InvalidDocumentContentTypeError,
        invalid_document_content_type_handler,
    )

    app.add_exception_handler(
        InvalidDocumentSignatureError,
        invalid_document_signature_handler,
    )

    app.add_exception_handler(
        DocumentTooLargeError,
        document_too_large_handler,
    )

    app.add_exception_handler(
        DocumentValidationError,
        document_validation_error_handler,
    )
