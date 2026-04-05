# Third-Party Deployment Readiness Blueprint

## Executive Summary
The Theta MVP development has successfully established a robust core simulation engine, comprehensive math/optimization models, and a functional API backend utilizing FastAPI. However, it requires a targeted engineering push to transition from an internal "developer-ready" artifact to a "business-ready" product that can be deployed independently to a third-party potential client.

This blueprint outlines the sequential phases necessary to bridge the existing gaps in User Experience, Infrastructure, Architecture Decoupling, and Multi-tenancy.

---

## Phase 1: Establish the Client-Facing User Interface
*Addresses the Phase 4 requirement of a basic, intuitive user interface replacing the CLI.*

**The Gap:** Potential business clients (equipment buyers, managers) cannot be expected to interact with JSON, HTTP curl requests, or CLI scripts to derive value from the decision engine.
**Actions:**
1. **Frontend Scaffolding:** Initialize a web-based UI repository (using React, Vue.js, or a rapid dashboarding framework like Streamlit to piggyback on the existing python ecosystem).
2. **API Integration:** Ensure the frontend consumes the `/analyse`, `/rerun`, and `/compare` FastAPI endpoints seamlessly.
3. **Form Abstraction:** Build user-friendly input forms masking the `problem_definition` and `evaluation_config` JSON payloads.
4. **Visualization:** Parse and render the `executive_report.json` payload natively, allowing for visual tradeoff comparisons (e.g., Pareto front scatter plots, capex vs throughput charts).

---

## Phase 2: Decoupling & Configuration Portability
*Addresses hardcoded file system linkage designed for the development sandbox.*

**The Gap:** `theta_mvp` is currently deeply coupled to the parent `theta/` repository (e.g., hardcoded relative paths traversing upward to `theta/benchmark/...`). It will crash if moved or deployed in isolation.
**Actions:**
1. **Config Injection:** Refactor `theta_mvp/search_engine/generator.py` and downstream modules to consume configuration data (families, cost models, task models) via environment variables or a dedicated `config/` data directory packaged explicitly for the MVP.
2. **Remove Relative Subsystem Traversal:** Eradicate all instances of `Path(__file__).resolve().parents[2]` which rigidly binds the MVP to the internal developer file hierarchy.
3. **Standalone Build:** Ensure `python -m pip install .` within `theta_mvp/` actually bundles all necessary YAML assets as package data.

---

## Phase 3: Infrastructure & Containerization
*Addresses the absence of cloud-ready deployment scripts.*

**The Gap:** The MVP requires manual python virtual environment setups, `pip install` commands, and terminal executions (`uvicorn`). This is unacceptable for enterprise IT deployments.
**Actions:**
1. **Containerization:** Author a production-grade `Dockerfile` for the `theta_mvp` backend.
2. **Orchestration:** Create a `docker-compose.yaml` (including the frontend from Phase 1, the backend from Phase 3, and a standard database).
3. **Health Checks & Scripts:** Formalize startup scripts and container health-checks that utilize the established `/health` endpoint.

---

## Phase 4: Identity Validation & Multi-tenancy
*Addresses primitive security logic suitable for local tests but hazardous for multi-client distribution.*

**The Gap:** The system uses a singular environment variable (`THETA_API_KEY`) for auth and writes local state (run registry DB, JSONL audit logs) directly to the local disk. There is no tenant isolation.
**Actions:**
1. **Abstract persistence layer:** Transition away from saving runs into local SQLite / JSONL `.txt` files directly. Implement an ORM target that allows connection to a robust, containerized database (like PostgreSQL).
2. **Multi-tenant Auth mechanisms:** If deploying as a SaaS, replace the static API key middleware (`theta_mvp/api/middleware/auth.py`) with token-based authentication (e.g., JWT, OAuth2) allowing isolated tenant IDs in logging and run-lookups. 
3. **Role-Based Access (Optional):** Allow non-destructive configurations for "viewer" vs "operator" roles within the API boundary.

---

## Success Criteria for External Deployment

Before handing over to a third-party client:
- [ ] A user can open a web browser, authenticate, and enter constraints via a GUI.
- [ ] The user receives a visualized executive brief containing charts and tables.
- [ ] The IT team can deploy the application using a standard `docker pull` and `docker run` command flow without navigating Python virtual environments structure.
- [ ] Multiple users can use the platform concurrently without overwriting each other's data footprints or `run_ids`.
