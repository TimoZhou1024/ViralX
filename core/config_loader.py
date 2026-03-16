from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


SUPPORTED_ENV_MANAGERS = {"mamba", "conda", "shell"}


@dataclass(slots=True)
class ToolConfig:
    name: str
    enabled: bool = True
    env_manager: str = "shell"
    env_name: str = ""
    executable_path: str = ""
    plugin: str = ""
    output_subdir: str = ""
    extra_args: list[str] = field(default_factory=list)
    script_path: str = ""
    database_path: str = ""
    install_hint: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ToolConfig":
        cfg = cls(
            name=str(data["name"]),
            enabled=bool(data.get("enabled", True)),
            env_manager=str(data.get("env_manager", "shell")),
            env_name=str(data.get("env_name", "")),
            executable_path=str(data.get("executable_path", "")),
            plugin=str(data.get("plugin", "")),
            output_subdir=str(data.get("output_subdir", data.get("name", "").lower())),
            extra_args=list(data.get("extra_args", [])),
            script_path=str(data.get("script_path", "")),
            database_path=str(data.get("database_path", "")),
            install_hint=str(data.get("install_hint", "")),
        )
        cfg.validate()
        return cfg

    def validate(self) -> None:
        if self.env_manager not in SUPPORTED_ENV_MANAGERS:
            raise ValueError(
                f"Unsupported env_manager '{self.env_manager}' for tool '{self.name}'. "
                f"Supported values: {sorted(SUPPORTED_ENV_MANAGERS)}"
            )
        if not self.plugin:
            raise ValueError(f"Tool '{self.name}' must define a plugin path, e.g. plugins.viralm_runner:ViraLMRunner")


def load_tools_config(config_path: str | Path) -> list[ToolConfig]:
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"Config file not found: {config_file}")

    with config_file.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    tools = raw.get("tools", [])
    if not isinstance(tools, list):
        raise ValueError("`tools` must be a list in tools_config.yaml")

    return [ToolConfig.from_dict(item) for item in tools]


def load_enabled_tools(config_path: str | Path) -> list[ToolConfig]:
    return [cfg for cfg in load_tools_config(config_path) if cfg.enabled]
