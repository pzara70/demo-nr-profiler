"""Locust load test for foo-app and bar-app profiler demo endpoints."""

from __future__ import annotations

import os
import random

from locust import HttpUser, between, task


class FooAppUser(HttpUser):
    """Traffic against foo-app Service (cluster DNS foo-app:8000)."""

    host = os.environ.get("FOO_APP_HOST", "http://foo-app:8000")
    wait_time = between(0.3, 1.5)

    @task(5)
    def health(self) -> None:
        self.client.get("/health/live", name="foo/health/live")

    @task(12)
    def cpu_burn(self) -> None:
        iterations = random.randint(2, 6)
        matrix_size = random.randint(64, 120)
        self.client.get(
            "/v1/demo/cpu",
            params={"iterations": iterations, "matrix_size": matrix_size},
            name="foo/demo/cpu",
        )

    @task(8)
    def memory_hold(self) -> None:
        megabytes = random.randint(32, 96)
        self.client.get(
            "/v1/demo/memory",
            params={"megabytes": megabytes, "hold_seconds": 0.5},
            name="foo/demo/memory",
        )

    @task(6)
    def pokemon(self) -> None:
        names = ["pikachu", "bulbasaur", "charmander", "squirtle", "mewtwo"]
        name = random.choice(names)
        self.client.get(f"/v1/pokemon/{name}", name="foo/pokemon")

    @task(4)
    def bar_cache_proxy(self) -> None:
        key = f"demo-key-{random.randint(1, 50)}"
        self.client.get(f"/v1/bar/cache/{key}", name="foo/bar/cache-proxy")


class BarAppUser(HttpUser):
    """Direct traffic to bar-app (cluster-internal)."""

    host = os.environ.get("BAR_APP_HOST", "http://bar-app:8000")
    wait_time = between(0.3, 1.5)

    @task(5)
    def health(self) -> None:
        self.client.get("/health/live", name="bar/health/live")

    @task(12)
    def cpu_burn(self) -> None:
        iterations = random.randint(2, 6)
        matrix_size = random.randint(64, 120)
        self.client.get(
            "/v1/demo/cpu",
            params={"iterations": iterations, "matrix_size": matrix_size},
            name="bar/demo/cpu",
        )

    @task(8)
    def memory_hold(self) -> None:
        megabytes = random.randint(32, 96)
        self.client.get(
            "/v1/demo/memory",
            params={"megabytes": megabytes, "hold_seconds": 0.5},
            name="bar/demo/memory",
        )

    @task(4)
    def postgres_query(self) -> None:
        self.client.post(
            "/v1/postgres/query",
            json={"query": "SELECT id, name FROM demo_items ORDER BY id LIMIT 10"},
            name="bar/postgres/query",
        )

    @task(3)
    def cache_miss(self) -> None:
        key = f"missing-{random.randint(1000, 9999)}"
        with self.client.get(
            f"/v1/cache/{key}",
            name="bar/cache/get",
            catch_response=True,
        ) as response:
            if response.status_code in (404, 503):
                response.success()
