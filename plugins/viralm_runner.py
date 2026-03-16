from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

from core.base_runner import BaseToolRunner


class ViraLMRunner(BaseToolRunner):
    """Runner for ViraLM executed through conda/mamba/shell."""

    def build_command(self, fasta_path: str | Path, output_dir: str | Path) -> list[str]:
        fasta_path_obj = Path(fasta_path)
        fasta_path = str(fasta_path_obj)
        output_dir = str(output_dir)

        env_manager_bin = shutil.which(self.env_manager) if self.env_manager in {"conda", "mamba"} else None
        if self.env_manager in {"conda", "mamba"} and env_manager_bin is None:
            raise RuntimeError(
                f"{self.name}: environment manager '{self.env_manager}' not found in PATH."
            )

        viralm_script_raw = self.config.get("script_path", "")
        if not viralm_script_raw:
            raise RuntimeError(
                f"{self.name}: missing 'script_path' in tools_config.yaml. "
                "Please point to ViraLM/viralm.py"
            )

        viralm_script = Path(viralm_script_raw).expanduser()
        if not viralm_script.is_absolute():
            viralm_script = (Path.cwd() / viralm_script).resolve()

        if not viralm_script.exists():
            hint = self.config.get("install_hint", "")
            msg = f"{self.name}: script not found: {viralm_script}"
            if hint:
                msg += f"\nInstall hint:\n{hint}"
            raise RuntimeError(msg)

        tool_cmd = [
            self.executable_path or "python",
            str(viralm_script),
            "--input",
            fasta_path,
            "--output",
            output_dir,
        ]

        database_raw = self.config.get("database_path", "")
        if database_raw:
            database_path = Path(database_raw).expanduser()
            if not database_path.is_absolute():
                database_path = (Path.cwd() / database_path).resolve()
            if database_path.exists():
                tool_cmd.extend(["--database", str(database_path)])

        if fasta_path_obj.stem:
            tool_cmd.extend(["--filename", fasta_path_obj.stem])

        tool_cmd.extend(self.extra_args)

        if self.env_manager in {"conda", "mamba"}:
            return [self.env_manager, "run", "-n", self.env_name, *tool_cmd]
        return tool_cmd

    def parse_output(self, output_dir: str | Path) -> pd.DataFrame:
        """Parse ViraLM CSV output into standardized columns."""
        output_dir = Path(output_dir)
        csv_candidates = [
            *output_dir.glob("result_*.csv"),
            *output_dir.glob("*.csv"),
        ]

        for candidate in csv_candidates:
            df = pd.read_csv(candidate)
            rename_map = {}
            if "seq_name" in df.columns:
                rename_map["seq_name"] = "sequence_id"
            if "virus_score" in df.columns:
                rename_map["virus_score"] = "viralm_score"
            if rename_map:
                df = df.rename(columns=rename_map)
            required = ["sequence_id", "viralm_score"]
            if all(col in df.columns for col in required):
                return df[required]

        return pd.DataFrame(columns=["sequence_id", "viralm_score"])
