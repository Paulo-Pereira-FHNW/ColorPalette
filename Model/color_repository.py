from __future__ import annotations

import json
from pathlib import Path

from Model.models import ColorEntry


class ColorRepository:
    def __init__(self, data_path: Path) -> None:
        self._data_path = data_path
        self._cache: list[ColorEntry] | None = None

    def all_colors(self) -> list[ColorEntry]:
        if self._cache is None:
            payload = json.loads(self._data_path.read_text(encoding="utf-8"))
            self._cache = [ColorEntry.from_dict(item) for item in payload]
        return list(self._cache)
