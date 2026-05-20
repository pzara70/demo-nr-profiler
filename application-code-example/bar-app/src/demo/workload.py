"""Synthetic CPU and memory workloads for New Relic profiler verification."""

from __future__ import annotations

import gc
import math
import time
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CpuBurnResult:
    iterations: int
    matrix_size: int
    checksum: float
    duration_ms: float


@dataclass(frozen=True)
class MemoryHoldResult:
    megabytes: int
    buffers_allocated: int
    hold_seconds: float
    duration_ms: float


def burn_cpu(*, iterations: int, matrix_size: int) -> CpuBurnResult:
    """Matrix math in a tight loop to generate CPU samples in the profiler."""
    start = time.perf_counter()
    total = 0.0
    for _ in range(iterations):
        matrix = [
            [math.sin(i * j) for j in range(matrix_size)] for i in range(matrix_size)
        ]
        for row in matrix:
            total += sum(row)
    duration_ms = (time.perf_counter() - start) * 1000.0
    return CpuBurnResult(
        iterations=iterations,
        matrix_size=matrix_size,
        checksum=total,
        duration_ms=round(duration_ms, 2),
    )


def hold_memory(*, megabytes: int, hold_seconds: float) -> MemoryHoldResult:
    """Allocate heap and retain it briefly so memory profiler views show growth."""
    start = time.perf_counter()
    buffers: list[bytearray] = []
    byte_count = max(1, megabytes) * 1024 * 1024
    buffers.append(bytearray(byte_count))
    time.sleep(hold_seconds)
    duration_ms = (time.perf_counter() - start) * 1000.0
    buffers.clear()
    gc.collect()
    return MemoryHoldResult(
        megabytes=megabytes,
        buffers_allocated=1,
        hold_seconds=hold_seconds,
        duration_ms=round(duration_ms, 2),
    )


def cpu_burn_dict(*, iterations: int, matrix_size: int) -> dict[str, float | int]:
    return asdict(burn_cpu(iterations=iterations, matrix_size=matrix_size))


def memory_hold_dict(*, megabytes: int, hold_seconds: float) -> dict[str, float | int]:
    return asdict(hold_memory(megabytes=megabytes, hold_seconds=hold_seconds))
