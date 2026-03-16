from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

from core.base_runner import BaseToolRunner


class GeNomadRunner(BaseToolRunner):
    """Runner for geNomad executed through conda/mamba/shell."""

    def build_command(self, fasta_path: str | Path, output_dir: str | Path) -> list[str]:
        fasta_path = str(fasta_path)
        output_dir = str(output_dir)

        env_manager_bin = shutil.which(self.env_manager) if self.env_manager in {"conda", "mamba"} else None
        if self.env_manager in {"conda", "mamba"} and env_manager_bin is None:
            raise RuntimeError(
                f"{self.name}: environment manager '{self.env_manager}' not found in PATH."
            )

        db_raw = self.config.get("database_path", "")
        if not db_raw:
            raise RuntimeError(
                f"{self.name}: missing 'database_path' in tools_config.yaml. "
                "Run `genomad download-database <dir>` and set this path."
            )

        database_path = Path(db_raw).expanduser()
        if not database_path.is_absolute():
            database_path = (Path.cwd() / database_path).resolve()

        if not database_path.exists():
            hint = self.config.get("install_hint", "")
            msg = f"{self.name}: database path not found: {database_path}"
            if hint:
                msg += f"\nInstall hint:\n{hint}"
            raise RuntimeError(msg)

        tool_cmd = [
            self.executable_path or "genomad",
            "end-to-end",
            fasta_path,
            output_dir,
            str(database_path),
        ]
        tool_cmd.extend(self.extra_args)

        if self.env_manager in {"conda", "mamba"}:
            return [self.env_manager, "run", "-n", self.env_name, *tool_cmd]
        return tool_cmd

    def parse_output(self, output_dir: str | Path) -> pd.DataFrame:
        """Mock TSV parser for geNomad summary output."""
        output_dir = Path(output_dir)

        candidates = [
            output_dir / "summary" / "virus_summary.tsv",
            output_dir / "virus_summary.tsv",
            *output_dir.glob("**/*virus_summary*.tsv"),
            *output_dir.glob("**/*summary*.tsv"),
        ]

        for candidate in candidates:
            if candidate.exists():
                df = pd.read_csv(candidate, sep="\t")
                rename_map = {}
                if "seq_name" in df.columns:
                    rename_map["seq_name"] = "sequence_id"
                if "virus_score" in df.columns:
                    rename_map["virus_score"] = "genomad_score"
                if rename_map:
                    df = df.rename(columns=rename_map)
                required = ["sequence_id", "genomad_score"]
                if all(col in df.columns for col in required):
                    return df[required]

        return pd.DataFrame(columns=["sequence_id", "genomad_score"])
