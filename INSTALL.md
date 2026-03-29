# Theta MVP Install

1. Use Python 3.11 or newer.
2. Install the benchmark engine: `pip install -e theta/`
3. Install the MVP package: `pip install -e theta_mvp/`
4. Verify the environment: `python -m theta_mvp.smoke_test`
5. Start the API: `uvicorn theta_mvp.api.server:app`
6. CLI usage: `python -m theta_mvp.api.main --problem examples/problem_definition.yaml --config examples/evaluation_config.yaml --rank`
7. API usage: `POST /analyse` with an `AnalysisRequest` JSON body.
8. Results are stored under `theta_mvp/results/runs/<run_id>/`, with registry metadata in `theta_mvp/results/run_registry.db` and audit logs in `theta_mvp/results/logs/audit.jsonl`.
