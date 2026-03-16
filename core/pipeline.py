from __future__ import annotations

import importlib
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Callable

import pandas as pd

from core.base_runner import BaseToolRunner
from core.config_loader import ToolConfig, load_tools_config


logger = logging.getLogger(__name__)


class ViralPipeline:
    """Orchestrator that dispatches configured tool plugins and merges outputs."""

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)
        self.tool_configs = load_tools_config(self.config_path)

    def list_tools(self) -> list[ToolConfig]:
        return self.tool_configs

    def _load_runner_class(self, plugin_path: str) -> type[BaseToolRunner]:
        module_name, class_name = plugin_path.split(":", maxsplit=1)
        module = importlib.import_module(module_name)
        runner_cls = getattr(module, class_name)
        if not issubclass(runner_cls, BaseToolRunner):
            raise TypeError(f"{plugin_path} is not a BaseToolRunner subclass")
        return runner_cls

    def _instantiate_runner(self, tool_cfg: ToolConfig) -> BaseToolRunner:
        runner_cls = self._load_runner_class(tool_cfg.plugin)
        return runner_cls(config=asdict(tool_cfg))

    def _select_tools(self, selected_tool_names: list[str] | None) -> list[ToolConfig]:
        selected = set(selected_tool_names or [])
        if not selected:
            return [cfg for cfg in self.tool_configs if cfg.enabled]
        return [cfg for cfg in self.tool_configs if cfg.name in selected]

    def run(
        self,
        fasta_path: str | Path,
        work_dir: str | Path,
        selected_tool_names: list[str] | None = None,
        progress_callback: Callable[[str, float], None] | None = None,
    ) -> pd.DataFrame:
        fasta_path = Path(fasta_path)
        work_dir = Path(work_dir)
        work_dir.mkdir(parents=True, exist_ok=True)

        selected_tools = self._select_tools(selected_tool_names)
        if not selected_tools:
            raise ValueError("No tools selected to run")

        merged_df: pd.DataFrame | None = None
        total = len(selected_tools)

        for idx, tool_cfg in enumerate(selected_tools, start=1):
            msg = f"[{idx}/{total}] Running {tool_cfg.name}"
            logger.info(msg)
            if progress_callback:
                progress_callback(msg, idx / total)

            runner = self._instantiate_runner(tool_cfg)
            tool_output_dir = work_dir / (tool_cfg.output_subdir or tool_cfg.name.lower())
            df = runner.run(fasta_path=fasta_path, output_dir=tool_output_dir)

            if "sequence_id" not in df.columns:
                raise ValueError(f"Runner {tool_cfg.name} output missing 'sequence_id' column")

            if merged_df is None:
                merged_df = df
            else:
                merged_df = merged_df.merge(df, on="sequence_id", how="outer")

        if merged_df is None:
            merged_df = pd.DataFrame(columns=["sequence_id"])

        return self.apply_fusion_model(merged_df)

    def apply_fusion_model(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        """Placeholder for late-bound ensemble model integration."""
        df = dataframe.copy()
        if "final_prediction" not in df.columns:
            df["final_prediction"] = "pending_fusion_model"
        return df
