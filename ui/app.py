from __future__ import annotations

import logging
import tempfile
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
import sys

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.pipeline import ViralPipeline
from core.health_check import run_health_check


logging.basicConfig(level=logging.INFO)

CONFIG_PATH = ROOT_DIR / "configs" / "tools_config.yaml"
WORK_ROOT = ROOT_DIR / "results"


def main() -> None:
    st.set_page_config(page_title="Viral-X", layout="wide")
    st.title("Viral-X: 可扩展的多模态病毒序列识别系统")
    st.caption("主控调度器 + 插件化Runner + Conda/Mamba环境隔离")

    pipeline = ViralPipeline(config_path=CONFIG_PATH)
    tools = pipeline.list_tools()

    uploaded = st.file_uploader("上传 FASTA 文件", type=["fasta", "fa", "fna"])

    st.subheader("工具选择")
    selected_tools: list[str] = []
    cols = st.columns(3)
    for idx, tool in enumerate(tools):
        with cols[idx % 3]:
            checked = st.checkbox(tool.name, value=tool.enabled, key=f"tool_{tool.name}")
            if checked:
                selected_tools.append(tool.name)

    run_clicked = st.button("开始分析", type="primary")
    health_check_clicked = st.button("环境健康检查")

    if health_check_clicked:
        with st.spinner("正在检查工具环境与路径..."):
            check_df, check_details = run_health_check(tools)

        st.subheader("环境健康检查结果")
        st.dataframe(check_df, width="stretch")

        for item in check_details:
            with st.expander(f"{item['tool']} 详细信息"):
                st.text(f"env_check: {item['env_check']}")
                st.text(f"executable_check: {item['executable_check']}")
                st.text(f"script_check: {item['script_check']}")
                st.text(f"database_check: {item['database_check']}")

    if run_clicked:
        if uploaded is None:
            st.error("请先上传一个 FASTA 文件。")
            return
        if not selected_tools:
            st.error("请至少选择一个工具后再运行。")
            return

        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        progress = st.progress(0.0, text="准备中")

        with tempfile.NamedTemporaryFile(delete=False, suffix=".fasta", dir=WORK_ROOT) as tmp:
            tmp.write(uploaded.getvalue())
            fasta_path = Path(tmp.name)

        run_dir = WORK_ROOT / fasta_path.stem

        def on_progress(message: str, ratio: float) -> None:
            progress.progress(min(max(ratio, 0.0), 1.0), text=message)

        with st.spinner("正在调用子工具并整合结果..."):
            try:
                merged_df = pipeline.run(
                    fasta_path=fasta_path,
                    work_dir=run_dir,
                    selected_tool_names=selected_tools,
                    progress_callback=on_progress,
                )
            except Exception as exc:
                st.exception(exc)
                return

        progress.progress(1.0, text="完成")
        st.success("分析完成")

        st.subheader("多工具预测宽表")
        st.dataframe(merged_df, width="stretch")

        csv_bytes = merged_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="下载 CSV 结果",
            data=csv_bytes,
            file_name="viralx_merged_predictions.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
