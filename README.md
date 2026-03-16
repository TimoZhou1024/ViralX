# Viral-X Pipeline

Viral-X is an extensible orchestrator for multimodal virus identification tools.

## Highlights

- Orchestrator pattern in a UV-managed control environment
- Plugin-based integration for isolated tool runtimes (conda/mamba/shell)
- Streamlit UI for selecting tools and viewing merged predictions

## Quick Start

```bash
uv sync
uv run streamlit run ui/app.py
```

## Install External Tools

Viral-X orchestrates external tools but does not install them automatically.

### ViraLM

```bash
git clone https://github.com/ChengPENG-wolf/ViraLM.git
cd ViraLM
conda env create -f viralm.yaml -n viralm
conda activate viralm
gdown --id 1EQVPmFbpLGrBLU0xCtZBpwvXrtrRxic1
tar -xzvf model.tar.gz -C .
rm model.tar.gz
```

Then set `script_path` in `configs/tools_config.yaml` to the absolute path of `viralm.py`.

### geNomad

```bash
conda create -n genomad -c conda-forge -c bioconda genomad
conda activate genomad
genomad --help
genomad download-database /path/to/genomad_db
```

Then set `database_path` in `configs/tools_config.yaml` to the downloaded geNomad database directory.

## Notes

- `enabled` is set to `false` by default for tools that are not installed.
- The UI tool checkboxes are generated dynamically from `configs/tools_config.yaml`.
