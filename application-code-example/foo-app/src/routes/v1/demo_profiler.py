import logging

from fastapi import APIRouter, Query

from src.demo.workload import cpu_burn_dict, memory_hold_dict
from src.otel_logging import get_logger, logging_context

router = APIRouter(prefix="/v1", tags=["demo-profiler"])
logger = get_logger(__name__)
stdlib_logger = logging.getLogger(__name__)


@router.get("/demo/cpu")
def demo_cpu_burn(
    iterations: int = Query(3, ge=1, le=50, description="Outer loop repetitions"),
    matrix_size: int = Query(72, ge=8, le=256, description="N for NxN matrix work"),
) -> dict[str, float | int]:
    """Burn CPU with matrix math; visible in New Relic CPU profiler flame graphs."""
    with logging_context(endpoint="GET /v1/demo/cpu", workload="cpu"):
        stdlib_logger.info(
            "demo cpu burn",
            extra={"iterations": iterations, "matrix_size": matrix_size},
        )
        result = cpu_burn_dict(iterations=iterations, matrix_size=matrix_size)
        logger.info("cpu burn complete", **{k: str(v) for k, v in result.items()})
        return result


@router.get("/demo/memory")
def demo_memory_hold(
    megabytes: int = Query(48, ge=1, le=256, description="Heap to allocate (MB)"),
    hold_seconds: float = Query(
        0.75, ge=0.1, le=5.0, description="Seconds to retain allocation"
    ),
) -> dict[str, float | int]:
    """Allocate and hold memory; visible in New Relic memory profiler views."""
    with logging_context(endpoint="GET /v1/demo/memory", workload="memory"):
        stdlib_logger.info(
            "demo memory hold",
            extra={"megabytes": megabytes, "hold_seconds": hold_seconds},
        )
        result = memory_hold_dict(megabytes=megabytes, hold_seconds=hold_seconds)
        logger.info("memory hold complete", **{k: str(v) for k, v in result.items()})
        return result
