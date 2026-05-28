import os
from unittest.mock import MagicMock, patch

import pytest


@pytest.mark.parametrize("enabled", ["false", "0", ""])
def test_start_gcp_profiler_skips_when_disabled(enabled: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_CLOUD_PROFILER_ENABLED", enabled)
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)

    with patch("googlecloudprofiler.start", MagicMock()) as mock_start:
        from src import gcp_profiler

        gcp_profiler.start_gcp_profiler()
        mock_start.assert_not_called()


def test_resolve_project_id_from_credentials_json(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pathlib import Path

    creds = Path(tmp_path) / "creds.json"
    creds.write_text('{"project_id": "real-gcp-project"}', encoding="utf-8")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "your-gcp-project-id")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(creds))

    from src.gcp_profiler import _resolve_project_id

    assert _resolve_project_id() == "real-gcp-project"
