from __future__ import annotations

import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from core.config_loader import ToolConfig


def _resolve_path(raw: str) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    return path


def _check_env_manager(tool: ToolConfig) -> tuple[bool, str]:
    if tool.env_manager == "shell":
        return True, "shell mode"

    manager_bin = shutil.which(tool.env_manager)
    if manager_bin is None:
        return False, f"{tool.env_manager} not found in PATH"

    if not tool.env_name:
        return False, "env_name is empty"

    cmd = [tool.env_manager, "run", "-n", tool.env_name, "python", "-V"]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        stderr = (result.stderr or "").strip().splitlines()
        brief = stderr[-1] if stderr else "cannot activate target environment"
        return False, brief

    return True, f"{tool.env_manager} env '{tool.env_name}' is reachable"


def _check_executable_path(tool: ToolConfig) -> tuple[bool, str]:
    if not tool.executable_path:
        return True, "empty executable_path (runner default)"

    if "/" in tool.executable_path:
        path = _resolve_path(tool.executable_path)
        if path.exists():
            return True, str(path)
        return False, f"missing path: {path}"

    return True, f"command name: {tool.executable_path}"


def _check_optional_file(raw_path: str, label: str) -> tuple[bool, str]:
    if not raw_path:
        return True, f"{label} not configured"

    path = _resolve_path(raw_path)
    if path.exists():
        return True, str(path)
    return False, f"missing {label}: {path}"


def run_health_check(tools: list[ToolConfig]) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    rows: list[dict[str, str]] = []
    details: list[dict[str, str]] = []

    for tool in tools:
        env_ok, env_msg = _check_env_manager(tool)
        exe_ok, exe_msg = _check_executable_path(tool)
        script_ok, script_msg = _check_optional_file(tool.script_path, "script_path")
        db_ok, db_msg = _check_optional_file(tool.database_path, "database_path")

        status = "healthy" if all([env_ok, exe_ok, script_ok, db_ok]) else "needs_fix"

        rows.append(
            {
                "tool": tool.name,
                "enabled": str(tool.enabled),
                "status": status,
                "env_manager": tool.env_manager,
                "env": tool.env_name or "-",
                "env_check": "ok" if env_ok else "fail",
                "executable_check": "ok" if exe_ok else "fail",
                "script_check": "ok" if script_ok else "fail",
                "database_check": "ok" if db_ok else "fail",
            }
        )

        details.append(
            {
                "tool": tool.name,
                "env_check": env_msg,
                "executable_check": exe_msg,
                "script_check": script_msg,
                "database_check": db_msg,
                "raw_config": str(asdict(tool)),
            }
        )

    return pd.DataFrame(rows), details
