"""src/core/config.py - Single source of truth for the photo library location.

Resolution order (first match wins):
  1. Environment variable  VISIONCURATOR_ROOT / VISIONCURATOR_DEFAULT_FOLDER
  2. Project config file   .visioncurator.json  {"library_root": ..., "default_folder": ...}
  3. Built-in fallback     the canonical Canon 5D2 scratch library
"""

import json
import os

ENV_ROOT = "VISIONCURATOR_ROOT"
ENV_DEFAULT_FOLDER = "VISIONCURATOR_DEFAULT_FOLDER"
CONFIG_FILE_NAME = ".visioncurator.json"

FOLDER_AI_SELECT = "AISelect"
FOLDER_IMAGE_SELECTED = "ImageSelected"
FOLDER_TRASH = "TrashQuarantine"

FALLBACK_ROOT = r"d:\Canon 5D2"
FALLBACK_DEFAULT_FOLDER = "2026_08_02"

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _read_config_file():
    try:
        with open(os.path.join(PROJECT_ROOT, CONFIG_FILE_NAME), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _resolve(env_name, key, fallback):
    value = os.environ.get(env_name) or _read_config_file().get(key) or fallback
    return str(value).strip()


def get_library_root():
    """Absolute path of the photo library root holding source and curation folders."""
    return os.path.abspath(_resolve(ENV_ROOT, "library_root", FALLBACK_ROOT))


def get_default_folder_name():
    """Session sub-folder name the studio opens on start-up, e.g. 2026_08_02."""
    return _resolve(ENV_DEFAULT_FOLDER, "default_folder", FALLBACK_DEFAULT_FOLDER)


def default_source_dir():
    return os.path.join(get_library_root(), get_default_folder_name())


def image_selected_dir():
    return os.path.join(get_library_root(), FOLDER_IMAGE_SELECTED)


def ai_select_dir(folder_name=None):
    path = os.path.join(get_library_root(), FOLDER_AI_SELECT)
    return os.path.join(path, folder_name) if folder_name else path


def trash_dir(folder_name=None):
    path = os.path.join(get_library_root(), FOLDER_TRASH)
    return os.path.join(path, folder_name) if folder_name else path
