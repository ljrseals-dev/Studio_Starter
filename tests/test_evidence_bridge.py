import hashlib
from types import SimpleNamespace

import pytest

from engine.evidence_bridge import GapError, submit_artifact_hashes_to_apple_cider


class FakeEvidenceStore:
    instances = []

    def __init__(self, db_path):
        self.db_path = db_path
        self.rows = {}
        self.conn = SimpleNamespace(close=lambda: None)
        self.__class__.instances.append(self)

    def ingest(self, payload, source_host, artifact_type, payload_ref):
        digest = hashlib.sha256(payload).hexdigest()
        evidence_id = f"ev-{digest[:16]}"
        self.rows.setdefault(evidence_id, {
            "sha256": digest,
            "source_host": source_host,
            "captured_at": 1.0,
            "artifact_type": artifact_type,
            "payload_ref": payload_ref,
        })
        return SimpleNamespace(evidence_id=evidence_id, sha256=digest)

    def exists(self, evidence_id):
        return evidence_id in self.rows

    def manifest(self):
        return dict(self.rows)


def test_evidence_bridge_snapshots_and_records_hash(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    artifact = workspace / "build.log"
    artifact.write_bytes(b"successful build evidence")
    db = tmp_path / "apple-cider" / "evidence.sqlite3"
    blob_dir = tmp_path / "evidence-blobs"

    result = submit_artifact_hashes_to_apple_cider(
        "WO-42", ["build.log"], workspace,
        db_path=db, blob_dir=blob_dir, store_factory=FakeEvidenceStore,
    )

    record = result["evidence"][0]
    expected = hashlib.sha256(b"successful build evidence").hexdigest()
    blob = blob_dir / "sha256" / expected[:2] / expected
    assert record["sha256"] == expected
    assert record["evidence_id"] == f"ev-{expected[:16]}"
    assert blob.read_bytes() == b"successful build evidence"
    assert result["work_order_transition"] == "not_performed"
    assert FakeEvidenceStore.instances[-1].db_path == str(db)


def test_missing_artifact_fails_before_store_open(tmp_path):
    opened = []
    def factory(path):
        opened.append(path)
        return FakeEvidenceStore(path)
    with pytest.raises(FileNotFoundError):
        submit_artifact_hashes_to_apple_cider(
            "WO-1", ["missing.txt"], tmp_path,
            db_path=tmp_path / "evidence.sqlite3",
            blob_dir=tmp_path / "blobs",
            store_factory=factory,
        )
    assert opened == []


@pytest.mark.parametrize("path", ["../outside.txt", "/etc/passwd", "a\\b", "a/../b"])
def test_rejects_unsafe_artifact_paths(tmp_path, path):
    with pytest.raises(ValueError):
        submit_artifact_hashes_to_apple_cider(
            "WO-1", [path], tmp_path,
            db_path=tmp_path / "evidence.sqlite3",
            blob_dir=tmp_path / "blobs",
            store_factory=FakeEvidenceStore,
        )


def test_rejects_symlink_artifacts(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("outside")
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    link = workspace / "link.txt"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are unavailable on this runner")
    with pytest.raises(ValueError):
        submit_artifact_hashes_to_apple_cider(
            "WO-1", ["link.txt"], workspace,
            db_path=tmp_path / "evidence.sqlite3",
            blob_dir=tmp_path / "blobs",
            store_factory=FakeEvidenceStore,
        )


def test_requires_explicit_pinned_apple_cider_checkout(tmp_path):
    (tmp_path / "x").write_text("artifact")
    with pytest.raises(GapError, match="APPLE_CIDER_ROOT"):
        submit_artifact_hashes_to_apple_cider(
            "WO-1", ["x"], tmp_path,
            db_path=tmp_path / "evidence.sqlite3",
            blob_dir=tmp_path / "blobs",
        )


def test_integrates_with_real_pinned_apple_cider_store(tmp_path):
    import os
    from pathlib import Path

    apple_cider_root = os.environ.get("APPLE_CIDER_ROOT")
    if not apple_cider_root:
        pytest.skip("CI supplies the pinned Apple Cider checkout")
    root = Path(apple_cider_root)
    assert (root / "evidence" / "store.py").is_file()

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    artifact_bytes = b"real Apple Cider EvidenceStore integration"
    (workspace / "build.log").write_bytes(artifact_bytes)
    db = tmp_path / "apple-cider" / "evidence.sqlite3"
    blob_dir = tmp_path / "evidence-blobs"

    result = submit_artifact_hashes_to_apple_cider(
        "WO-REAL-STORE",
        ["build.log"],
        workspace,
        apple_cider_root=root,
        db_path=db,
        blob_dir=blob_dir,
    )

    from evidence.store import EvidenceStore

    store = EvidenceStore(str(db))
    try:
        record = result["evidence"][0]
        manifest_record = store.manifest()[record["evidence_id"]]
        expected = hashlib.sha256(artifact_bytes).hexdigest()
        assert store.exists(record["evidence_id"])
        assert manifest_record["sha256"] == expected
        assert manifest_record["payload_ref"] == record["payload_ref"]
        assert Path(record["payload_ref"]).read_bytes() == artifact_bytes
        assert result["verification"] == "content_hash_recorded_not_truth_verified"
        assert result["work_order_transition"] == "not_performed"
    finally:
        store.conn.close()
