from fastapi import APIRouter

from src.entities.example_resource import ExampleResource
from src.otel_logging import get_logger, logging_context

router = APIRouter(prefix="/v1", tags=["v1"])

logger = get_logger(__name__)

# -- Example endpoints — delete once the service has its own routes -----------


@router.get("/example_resource")
def example_get_resource():
    """Example GET endpoint."""
    with logging_context(context="example OTel log context", endpoint="GET /example_resource"):
        logger.info("structured log with OTel logger", foo="bar")
    return {"message": "Hello, World!"}


@router.post("/example_resource")
def example_create_resource(request: ExampleResource):
    """Example POST endpoint."""
    with logging_context(context="example OTel log context", endpoint="POST /example_resource"):
        logger.info("structured log with OTel logger", foo="bar")
    return {"message": f"Would have created {request.resource_id} with foo={request.foo}."}
