"""Resolution order and folder helpers of the library config layer."""

import os

from src.core import config


def _isolate(monkeypatch, file_values=None):
    monkeypatch.delenv(config.ENV_ROOT, raising=False)
    monkeypatch.delenv(config.ENV_DEFAULT_FOLDER, raising=False)
    monkeypatch.setattr(config, "_read_config_file", lambda: dict(file_values or {}))


def test_fallback_keeps_the_canonical_library(monkeypatch):
    _isolate(monkeypatch)
    assert config.get_library_root() == os.path.abspath(config.FALLBACK_ROOT)
    assert config.get_default_folder_name() == config.FALLBACK_DEFAULT_FOLDER


def test_environment_variables_win_over_config_file(monkeypatch, tmp_path):
    _isolate(monkeypatch, {"library_root": "should/be/ignored"})
    monkeypatch.setenv(config.ENV_ROOT, str(tmp_path))
    monkeypatch.setenv(config.ENV_DEFAULT_FOLDER, "2026_12_14")

    root = os.path.abspath(str(tmp_path))
    assert config.get_library_root() == root
    assert config.default_source_dir() == os.path.join(root, "2026_12_14")


def test_config_file_is_used_when_environment_is_absent(monkeypatch, tmp_path):
    _isolate(monkeypatch, {"library_root": str(tmp_path), "default_folder": "2026_01_01"})
    assert config.get_library_root() == os.path.abspath(str(tmp_path))
    assert config.get_default_folder_name() == "2026_01_01"


def test_curation_folder_helpers(monkeypatch, tmp_path):
    _isolate(monkeypatch)
    monkeypatch.setenv(config.ENV_ROOT, str(tmp_path))
    root = os.path.abspath(str(tmp_path))

    assert config.image_selected_dir() == os.path.join(root, "ImageSelected")
    assert config.ai_select_dir() == os.path.join(root, "AISelect")
    assert config.ai_select_dir("2026_08_02") == os.path.join(root, "AISelect", "2026_08_02")
    assert config.trash_dir("2026_08_02") == os.path.join(root, "TrashQuarantine", "2026_08_02")
