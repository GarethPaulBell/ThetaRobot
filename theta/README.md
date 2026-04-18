# Theta

Neutral benchmark framework for testing whether Theta can rank machine architectures for pick-and-place without human steering.

## Governance

- `AGENTS.md` defines durable project rules and invariants.
- `skills/proof-point-auditor/SKILL.md` defines the challenge workflow for result classification.
- Search and judgment are separated:
  - Search path: `theta_core/*` and `evals/benchmark_runner.py`
  - Judgment path: `skills/proof-point-auditor/*` and auditor inputs emitted by eval runners

## Repository layout

- `benchmark/`: benchmark, family grammar, scoring, and success criteria configs
- `theta_core/`: generation, simulation, scoring, and search core
- `evals/`: benchmark, sensitivity, family comparison, and reproducibility runners
- `results/runs/`: run artifacts
- `results/reports/`: summarized reports and auditor-ready packets

## Documentation

- [Genotype Authoring](docs/genotype_authoring.md): YAML schema and configuration guide for constructing new machine architectures.
- [Kinodynamics Reference](docs/kinodynamics_reference.md): Mathematical models and cost-function equations (Swept Volumes, Manifolds, Traction Cone).
- [Architecture & Data Flow](docs/architecture_flow.md): Core runtime types, solver pipelines, and multi-agent coordination system.
- [Visualization Guide](docs/visualization_guide.md): How to export deterministic traces and inspect 4D spatiotemporal occupancy using external tools.

## Canonical input split

- `benchmark/proof_point.yaml`: manifest and benchmark contract
- `benchmark/task_model.yaml`: task/object/workspace/handling assumptions
- `benchmark/cost_model.yaml`: CapEx proxies and complexity costs
- `benchmark/scoring.yaml`: scoring mode and coefficients
- `benchmark/success_criteria.yaml`: verdict rules

`proof_point.yaml` references the canonical config files through `canonical_inputs`.

## Run artifacts

- Existing files under `results/` are non-canonical historical artifacts.
- New benchmark runs are written to timestamped folders: `results/runs/run_<UTC timestamp>/seed_<seed>/run.json`.
- Current authoritative run is tracked in `results/reports/latest_run.json`.

## Run benchmark

From repository root:

```powershell
python theta/evals/benchmark_runner.py
```

Primary outputs for each run:
- `results/runs/run_<UTC timestamp>/summary.json`
- `results/runs/run_<UTC timestamp>/global_leaderboard.csv`
- `results/runs/run_<UTC timestamp>/top_per_family.csv`
- `results/runs/run_<UTC timestamp>/report.md`
- `results/reports/latest_run.json` (authoritative pointer)

## Developer quality baseline

Install dev tools:

```powershell
pip install -e ".[dev]"
```

Run lint/type/tests:

```powershell
ruff check .
mypy theta_core evals tests
pytest
```

GitHub Actions CI runs the same checks from `.github/workflows/ci.yml`.

## Results GUI

Install GUI dependencies:

```powershell
pip install -r theta/gui/requirements.txt
```

Run the dashboard:

```powershell
streamlit run theta/gui/results_dashboard.py
```

The GUI reads `results/reports/latest_run.json` by default and lets you switch between run IDs.

If you see `ValueError: numpy.dtype size changed` while launching the GUI, reinstall the pinned GUI stack:

```powershell
pip install --user --upgrade --force-reinstall -r theta/gui/requirements.txt
```

For best isolation from unrelated global packages, use a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r theta/gui/requirements.txt
streamlit run theta/gui/results_dashboard.py
```
