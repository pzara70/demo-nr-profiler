"""Google Cloud Profiler — exports CPU/wall profiles for foo-app to GCP."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_PLACEHOLDER_PROJECTS = frozenset({"", "your-gcp-project-id", "YOUR_GCP_PROJECT_ID"})


def _is_enabled() -> bool:
    return os.environ.get("GOOGLE_CLOUD_PROFILER_ENABLED", "").lower() in (
        "1",
        "true",
        "yes",
    )


def _fail_on_error() -> bool:
    return os.environ.get("GOOGLE_CLOUD_PROFILER_FAIL_ON_ERROR", "").lower() in (
        "1",
        "true",
        "yes",
    )


def _resolve_project_id() -> str:
    """Prefer explicit env; fall back to project_id inside the service account JSON."""
    project_id = (
        os.environ.get("GOOGLE_CLOUD_PROJECT")
        or os.environ.get("GCP_PROJECT_ID")
        or ""
    ).strip()

    if project_id not in _PLACEHOLDER_PROJECTS:
        return project_id

    creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if creds_path and Path(creds_path).is_file():
        try:
            data = json.loads(Path(creds_path).read_text(encoding="utf-8"))
            sa_project = str(data.get("project_id", "")).strip()
            if sa_project:
                logger.info(
                    "Using project_id=%s from service account JSON (env had %r)",
                    sa_project,
                    project_id or "<empty>",
                )
                return sa_project
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not read project_id from credentials: %s", exc)

    return project_id


def start_gcp_profiler() -> None:
    """Start Cloud Profiler daemon thread (no-op when disabled or misconfigured)."""
    if not _is_enabled():
        logger.info(
            "Google Cloud Profiler disabled (set GOOGLE_CLOUD_PROFILER_ENABLED=true)"
        )
        return

    project_id = _resolve_project_id()
    if not project_id or project_id in _PLACEHOLDER_PROJECTS:
        logger.warning(
            "Google Cloud Profiler enabled but no valid GCP project_id "
            "(set GOOGLE_CLOUD_PROJECT or GCP_PROJECT_ID to your GCP project)"
        )
        return

    service = os.environ.get("GOOGLE_CLOUD_PROFILER_SERVICE", "foo-app")
    service_version = os.environ.get(
        "GOOGLE_CLOUD_PROFILER_SERVICE_VERSION",
        os.environ.get("IMAGE_TAG", "dev"),
    )
    verbose = int(os.environ.get("GOOGLE_CLOUD_PROFILER_VERBOSE", "0"))

    creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if creds_path and not Path(creds_path).is_file():
        msg = f"GOOGLE_APPLICATION_CREDENTIALS file not found: {creds_path}"
        if _fail_on_error():
            raise FileNotFoundError(msg)
        logger.warning("%s — profiler cannot authenticate", msg)
        return

    start_kwargs: dict[str, Any] = {
        "project_id": project_id,
        "service": service,
        "service_version": service_version,
        "verbose": verbose,
    }

    sa_json = os.environ.get("GOOGLE_CLOUD_PROFILER_SERVICE_ACCOUNT_JSON", "")
    if sa_json and Path(sa_json).is_file():
        start_kwargs["service_account_json_file"] = sa_json
    elif creds_path and Path(creds_path).is_file():
        start_kwargs["service_account_json_file"] = creds_path

    try:
        import googlecloudprofiler
    except ImportError as exc:
        logger.error(
            "google-cloud-profiler is not installed in this image (%s). "
            "Rebuild foo-app: ./scripts/build-images.sh",
            exc,
        )
        if _fail_on_error():
            raise
        return

    try:
        googlecloudprofiler.start(**start_kwargs)
        logger.info(
            "Google Cloud Profiler started (project=%s service=%s version=%s)",
            project_id,
            service,
            service_version,
        )
    except Exception:
        logger.exception(
            "Failed to start Google Cloud Profiler for project=%s", project_id
        )
        if _fail_on_error():
            raise
