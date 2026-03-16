from __future__ import annotations

import abc
import logging
import os
import subprocess
from pathlib import Path
from typing import Any

import pandas as pd


logger = logging.getLogger(__name__)


SANITIZED_ENV_KEYS = {
    "PYTHONHOME",
    "PYTHONPATH",
    "PYTHONUSERBASE",
    "UV_ACTIVE",
}


class BaseToolRunner(abc.ABC):
    """Base class for all external tool runners in the Viral-X pipeline."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.name = config.get("name", self.__class__.__name__)
        self.env_manager = config.get("env_manager", "shell")
        self.env_name = config.get("env_name", "")
        self.executable_path = config.get("executable_path", "")
        self.extra_args = config.get("extra_args", [])

    @abc.abstractmethod
    def build_command(self, fasta_path: str | Path, output_dir: str | Path) -> list[str]:
        """Build the CLI command for the tool."""

    def run(self, fasta_path: str | Path, output_dir: str | Path) -> pd.DataFrame:
        """Execute the tool and parse output into a standardized DataFrame."""
        output_path = Path(output_dir)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = self.build_command(fasta_path=fasta_path, output_dir=output_path)
        logger.info("[%s] Running command: %s", self.name, " ".join(cmd))

        try:
            child_env = os.environ.copy()

            virtual_env = child_env.get("VIRTUAL_ENV")
            if virtual_env:
                venv_bin = str(Path(virtual_env) / "bin")
                path_parts = child_env.get("PATH", "").split(":")
                path_parts = [part for part in path_parts if part and part != venv_bin]
                child_env["PATH"] = ":".join(path_parts)

            for key in SANITIZED_ENV_KEYS:
                child_env.pop(key, None)

            result = subprocess.run(
                cmd,
                check=False,
                capture_output=True,
                text=True,
                env=child_env,
            )
        except OSError as exc:
            logger.exception("[%s] Failed to launch process", self.name)
            raise RuntimeError(f"{self.name} execution could not be started") from exc

        if result.stdout:
            logger.info("[%s] stdout:\n%s", self.name, result.stdout.strip())
        if result.stderr:
            logger.warning("[%s] stderr:\n%s", self.name, result.stderr.strip())

        if result.returncode != 0:
            raise RuntimeError(
                f"{self.name} failed with return code {result.returncode}. "
                f"See logs for stderr details."
            )

        logger.info("[%s] Command finished successfully", self.name)
        return self.parse_output(output_path)

    @abc.abstractmethod
    def parse_output(self, output_dir: str | Path) -> pd.DataFrame:
        """Parse output files and return standardized features.

        Returns a DataFrame that must contain at least the `sequence_id` column.
        """
