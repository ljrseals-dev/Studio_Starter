"""Explicit local evidence handoff to Apple Cider's pinned EvidenceStore.

This is a local Python/SQLite integration, not an HTTP endpoint. It records
content-addressed evidence and immutable local blob snapshots; it never marks
a work order VERIFIED.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Callable

APPLE_CIDER_COMMIT = "5a613ad596a0fb662323187a93a638e64ca7d3ab"
WORK_ORDER_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,95}$")
MAX_ARTIFACT_BYTES = 32 * 1024 * 1024


class GapError(RuntimeError):
    pass


def unavailable(what: str) -> None:
    """Keep unsupported ENGINE operations fail-closed."""
    raise GapError(f"GAP: Apple Cider interface for {what} is not implemented; nothing was done")


def _load_pinned_store(root_value: str | Path | None):
    if not root_value:
        raise GapError("APPLE_CIDER_ROOT is required for the Apple Cider evidence bridge")
    root = Path(root_value).expanduser().resolve()
    store_path = root / "evidence" / "store.py"
    if not store_path.is_file() or store_path.is_symlink():
        raise GapError("Apple Cider root does not contain a regular evidence/store.py")

    try:
        revision = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--", "evidence/store.py"],
            check=True, capture_output=True, text=True, timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise GapError("Unable to verify the Apple Cider checkout revision") from exc
    if revision != APPLE_CIDER_COMMIT or dirty:
        raise GapError(
            f"Apple Cider evidence adapter requires clean commit {APPLE_CIDER_COMMIT}"
        )

    spec = importlib.util.spec_from_file_location(
        "_studio_apple_cider_evidence_store", store_path
    )
    if spec is None or spec.loader is None:
        raise GapError("Unable to load the pinned Apple Cider EvidenceStore")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    factory = getattr(module, "EvidenceStore", None)
    if factory is None:
        raise GapError("Pinned Apple Cider EvidenceStore class is unavailable")
    return factory


def _reject_symlink_ancestors(path: Path, label: str) -> None:
    for component in (path, *path.parents):
        if component.is_symlink():
            raise GapError(f"{label} must not traverse symlink paths")


def _absolute_path(value: str | Path | None, label: str) -> Path:
    if not value:
        raise GapError(f"{label} must be explicitly configured")
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise GapError(f"{label} must be an absolute path")
    _reject_symlink_ancestors(path, label)
    return path


def _read_artifacts(workspace: str | Path, artifact_paths: list[str]) -> list[tuple[str, bytes, str]]:
    root = Path(workspace).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"workspace is not a directory: {root}")
    if not artifact_paths:
        raise ValueError("at least one --artifact is required")

    prepared: list[tuple[str, bytes, str]] = []
    for value in artifact_paths:
        if not isinstance(value, str) or not value:
            raise ValueError("artifact paths must be non-empty relative paths")
        relative = PurePosixPath(value)
        if (
            relative.is_absolute()
            or value in {".", ""}
            or ".." in relative.parts
            or "\\" in value
            or ":" in value
            or str(relative) != value
        ):
            raise ValueError(f"artifact path is not a normalized relative path: {value!r}")
        candidate = root.joinpath(*relative.parts)
        current = root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError(f"symlink artifacts are not accepted: {value!r}")
        resolved = candidate.resolve(strict=True)
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise ValueError(f"artifact is outside the workspace or not a file: {value!r}")
        if resolved.stat().st_size > MAX_ARTIFACT_BYTES:
            raise ValueError(f"artifact exceeds {MAX_ARTIFACT_BYTES} bytes: {value!r}")
        payload = resolved.read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        prepared.append((value, payload, digest))
    return prepared


def _write_blob(blob_root: Path, digest: str, payload: bytes) -> Path:
    blob = blob_root / "sha256" / digest[:2] / digest
    _reject_symlink_ancestors(blob.parent, "Evidence blob storage")
    blob.parent.mkdir(parents=True, exist_ok=True)
    _reject_symlink_ancestors(blob, "Evidence blob storage")
    if blob.exists():
        if not blob.is_file() or hashlib.sha256(blob.read_bytes()).hexdigest() != digest:
            raise GapError(f"Existing content-addressed blob failed integrity check: {digest}")
        return blob

    try:
        descriptor = os.open(blob, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        if not blob.is_file() or hashlib.sha256(blob.read_bytes()).hexdigest() != digest:
            raise GapError(f"Concurrent content-addressed blob failed integrity check: {digest}")
    except OSError as exc:
        try:
            blob.unlink(missing_ok=True)
        except OSError:
            pass
        raise GapError(f"Unable to persist evidence blob {digest}") from exc

    if hashlib.sha256(blob.read_bytes()).hexdigest() != digest:
        raise GapError(f"Persisted evidence blob failed integrity check: {digest}")
    return blob


def submit_artifact_hashes_to_apple_cider(
    work_order_id: str,
    artifact_paths: list[str],
    workspace: str | Path,
    *,
    apple_cider_root: str | Path | None = None,
    db_path: str | Path | None = None,
    blob_dir: str | Path | None = None,
    store_factory: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    """Snapshot artifacts, then append their hashes to the pinned local EvidenceStore."""
    if not isinstance(work_order_id, str) or not WORK_ORDER_ID_RE.fullmatch(work_order_id):
        raise ValueError("invalid work-order ID")
    prepared = _read_artifacts(workspace, artifact_paths)
    database = _absolute_path(db_path or os.getenv("APPLE_CIDER_EVIDENCE_DB"), "APPLE_CIDER_EVIDENCE_DB")
    blobs = _absolute_path(blob_dir or os.getenv("APPLE_CIDER_EVIDENCE_BLOB_DIR"), "APPLE_CIDER_EVIDENCE_BLOB_DIR")
    root = apple_cider_root or os.getenv("APPLE_CIDER_ROOT")
    factory = store_factory or _load_pinned_store(root)

    _reject_symlink_ancestors(database.parent, "Evidence database parent")
    _reject_symlink_ancestors(blobs, "Evidence blob directory")
    database.parent.mkdir(parents=True, exist_ok=True)
    if database.exists() and database.is_symlink():
        raise GapError("Evidence database path must not be a symlink")
    blobs.mkdir(parents=True, exist_ok=True)
    _reject_symlink_ancestors(blobs, "Evidence blob directory")

    snapshots = [
        (relative, _write_blob(blobs, digest, payload), digest)
        for relative, payload, digest in prepared
    ]
    store = factory(str(database))
    records: list[dict[str, str]] = []
    try:
        for relative, blob, digest in snapshots:
            item = store.ingest(
                payload=blob.read_bytes(),
                source_host="studio-starter-local",
                artifact_type="work_order_artifact",
                payload_ref=str(blob),
            )
            record = store.manifest().get(item.evidence_id)
            if (
                not store.exists(item.evidence_id)
                or not isinstance(record, dict)
                or record.get("sha256") != digest
                or record.get("payload_ref") != str(blob)
            ):
                raise GapError(f"Apple Cider evidence record failed verification: {item.evidence_id}")
            records.append({
                "evidence_id": item.evidence_id,
                "sha256": digest,
                "payload_ref": str(blob),
                "artifact_path": relative,
            })
    finally:
        connection = getattr(store, "conn", None)
        if connection is not None:
            connection.close()

    return {
        "work_order_id": work_order_id,
        "evidence": records,
        "verification": "content_hash_recorded_not_truth_verified",
        "work_order_transition": "not_performed",
    }
