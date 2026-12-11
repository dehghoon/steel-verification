"""Optional trusted Core CISC snapshot for existing W-Section API.

Default route behavior is unchanged. A trusted operator provisions a pinned
Core catalog directory and sets all three SEL01_* environment variables (directory, Core commit and trusted normalized SHA-256). This uses
Core's shared validator rather than introducing another CISC data library.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from app.services.cisc import CiscDatasetService


class CoreCiscDatasetService(CiscDatasetService):
    def __init__(self, path: str, core_commit: str, expected_sha256: str):
        super().__init__(path)
        if not re.fullmatch(r"[0-9a-f]{40}", core_commit):
            raise self._invalid("SEL-01 Core snapshot requires a pinned commit.")
        if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
            raise self._invalid("SEL-01 requires a trusted normalized SHA-256 pin.")
        self.core_commit = core_commit
        self.expected_sha256 = expected_sha256

    def _load_raw(self) -> dict:
        # Import only when explicitly enabled. Absence of the central package
        # must fail closed rather than silently using unverified local data.
        try:
            from linkoteq_shared_catalog import verify_legacy_cisc_bundle, CatalogIntegrityError
        except ImportError as exc:
            raise self._invalid("Shared Core catalog validator is unavailable.") from exc
        try:
            payload = verify_legacy_cisc_bundle(self.path, expected_normalized_sha256=self.expected_sha256)
            if not isinstance(payload.get("dataset_version"), str) or not payload["dataset_version"]:
                raise CatalogIntegrityError("CISC dataset version is missing")
            return self._normalize_payload(payload)
        except CatalogIntegrityError as exc:
            raise self._invalid("Core CISC catalog integrity verification failed.") from exc


def cisc_service_from_settings(default_path: str) -> CiscDatasetService:
    """Return old service by default; enable central source only by explicit opt-in."""
    core_path = os.environ.get("SEL01_CORE_CISC_DATASET_DIR", "").strip()
    if not core_path:
        return CiscDatasetService(default_path)
    core_commit = os.environ.get("SEL01_CORE_CISC_COMMIT", "")
    expected_sha256 = os.environ.get("SEL01_CORE_CISC_SHA256", "")
    return CoreCiscDatasetService(str(Path(core_path)), core_commit, expected_sha256)
