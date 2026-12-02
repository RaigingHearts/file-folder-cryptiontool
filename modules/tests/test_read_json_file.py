"""Tests for the generic JSON file reader."""

import json

import pytest

from modules import datahandler


@pytest.mark.parametrize(
    "json_text, expected",
    [
        ('{"name": "sample", "items": [1, 2]}', {"name": "sample", "items": [1, 2]}),
        ("null", None),
        ("[]", []),
        ("{}", {}),
        ('""', ""),
        ("0", 0),
        ("false", False),
    ],
)
def test_read_json_file_returns_decoded_json_value(tmp_path, json_text, expected):
    path = tmp_path / "sample.json"
    path.write_text(json_text, encoding="utf-8")

    assert datahandler.read_json_file(path) == expected


def test_read_json_file_reads_utf8(tmp_path):
    path = tmp_path / "unicode.json"
    path.write_text('{"message": "佐渡・日本語"}', encoding="utf-8")

    assert datahandler.read_json_file(path) == {"message": "佐渡・日本語"}


def test_read_json_file_missing_path_propagates_file_not_found(tmp_path):
    path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        datahandler.read_json_file(path)


@pytest.mark.parametrize("json_text", ["", "{", '{"key": }', "not-json"])
def test_read_json_file_invalid_json_propagates_decode_error(tmp_path, json_text):
    path = tmp_path / "invalid.json"
    path.write_text(json_text, encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        datahandler.read_json_file(path)


def test_read_json_file_invalid_utf8_propagates_decode_error(tmp_path):
    path = tmp_path / "invalid-encoding.json"
    path.write_bytes(b'{"value": "\xff"}')

    with pytest.raises(UnicodeDecodeError):
        datahandler.read_json_file(path)


def test_read_json_file_other_io_error_propagates(monkeypatch, tmp_path):
    path = tmp_path / "io-error.json"

    def raise_io_error(*args, **kwargs):
        raise OSError("read failed")

    monkeypatch.setattr("builtins.open", raise_io_error)

    with pytest.raises(OSError, match="read failed"):
        datahandler.read_json_file(path)
