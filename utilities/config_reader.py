"""Backwards-compatible configuration facade.

Prefer :class:`utilities.settings.Settings` in new code. This class remains so
existing tests and external scripts keep working without parsing config files
themselves.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from utilities.settings import Settings


class ConfigReader:
    @staticmethod
    def read_config(overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return the merged configuration as a dictionary.

        Deprecated: use ``utilities.settings.get_settings()`` instead.
        """
        root = Path(__file__).resolve().parent.parent
        return Settings.load(project_root=root, overrides=overrides).as_dict()
