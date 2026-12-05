import pytest

from modules import fileoperations


def test_read_text_file_reads_utf8(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("佐渡・日本語", encoding="utf-8")
    assert fileoperations.read_text_file(path) == "佐渡・日本語"


def test_read_text_file_missing_path_propagates(tmp_path):
    with pytest.raises(FileNotFoundError):
        fileoperations.read_text_file(tmp_path / "missing.txt")


def test_write_text_file_writes_utf8(tmp_path):
    path = tmp_path / "sample.txt"
    fileoperations.write_text_file(path, "佐渡・日本語")
    assert path.read_bytes() == "佐渡・日本語".encode("utf-8")


def test_write_text_file_atomic_replaces_existing_file(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("old", encoding="utf-8")
    fileoperations.write_text_file_atomic(path, "new・日本語")
    assert path.read_text(encoding="utf-8") == "new・日本語"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["sample.txt"]


def test_write_text_file_atomic_failure_preserves_existing_file(tmp_path, monkeypatch):
    path = tmp_path / "sample.txt"
    path.write_text("old", encoding="utf-8")

    def fail_replace(source, destination):
        raise OSError("replace failed")

    monkeypatch.setattr(fileoperations.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        fileoperations.write_text_file_atomic(path, "new")

    assert path.read_text(encoding="utf-8") == "old"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["sample.txt"]
