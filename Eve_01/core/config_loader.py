from pathlib import Path
from typing import Any

import yaml


class ConfigLoader:
    """Carrega configurações YAML e oferece acesso por seção/chave."""

    def __init__(self, path: str | Path = "config/settings.yaml") -> None:
        self.path = Path(path)
        with self.path.open("r", encoding="utf-8") as file:
            self._data: dict[str, Any] = yaml.safe_load(file) or {}

    def get(
        self,
        section: str,
        key: str | None = None,
        default: Any = None,
    ) -> Any:
        value = self._data.get(section, default)
        if key is None:
            return value
        if not isinstance(value, dict):
            return default
        return value.get(key, default)
