import json

import pytest

from modules import datahandler


@pytest.mark.parametrize("value", [None, [], {}, "", 0, False, {"message": "佐渡・日本語"}])
def test_write_json_file_round_trips_json_values(tmp_path, value):
    path = tmp_path / "sample.json"
    datahandler.write_json_file(path, value)
    assert json.loads(path.read_text(encoding="utf-8")) == value


def test_write_json_file_atomic_replaces_existing_file(tmp_path):
    path = tmp_path / "sample.json"
    path.write_text('"old"', encoding="utf-8")
    datahandler.write_json_file_atomic(path, {"new": "日本語"})
    assert json.loads(path.read_text(encoding="utf-8")) == {"new": "日本語"}
    assert sorted(p.name for p in tmp_path.iterdir()) == ["sample.json"]


def test_write_json_file_atomic_serialization_failure_preserves_existing_file(tmp_path):
    path = tmp_path / "sample.json"
    path.write_text('"old"', encoding="utf-8")
    with pytest.raises(TypeError):
        datahandler.write_json_file_atomic(path, {"invalid": object()})
    assert path.read_text(encoding="utf-8") == '"old"'
    assert sorted(p.name for p in tmp_path.iterdir()) == ["sample.json"]


def test_write_json_file_atomic_replace_failure_preserves_existing_file(tmp_path, monkeypatch):
    path = tmp_path / "sample.json"
    path.write_text('"old"', encoding="utf-8")

    def fail_replace(source, destination):
        raise OSError("replace failed")

    monkeypatch.setattr(datahandler.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        datahandler.write_json_file_atomic(path, {"new": True})

    assert path.read_text(encoding="utf-8") == '"old"'
    assert sorted(p.name for p in tmp_path.iterdir()) == ["sample.json"]


def test_write_json_file_propagates_io_error(tmp_path, monkeypatch):
    path = tmp_path / "sample.json"

    def fail_open(*args, **kwargs):
        raise OSError("write failed")

    monkeypatch.setattr("builtins.open", fail_open)
    with pytest.raises(OSError, match="write failed"):
        datahandler.write_json_file(path, {})
