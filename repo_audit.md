# Repo Operating System Audit

### 1. Executive judgment
The repository shows strong underlying system rigor for mathematical, simulation, and benchmark testing, indicating high readiness for specialized logic execution, but lacks typical unified dev-ops orchestration resulting in friction for general agent navigation. Both eval quality and domain context are exceptionally well-specified through `instructions_from_developer.md` and `AGENTS.md`. The major deficiency lies in the scattered, undocumented CLI targets and absence of standardized CI, meaning an agent is forced to guess how to correctly install, test, and validate multi-service components simultaneously.

### 2. Dominant drivers

**Context quality:** Strong
- **Evidence:** `instructions_from_developer.md` explicitly lists target files, mathematical formulas, and rigorous expectations for logic modules. `AGENTS.md` supplies durable constraints and specific non-negotiable benchmark invariants for the agent to follow.
- **Why this rating matters:** High context quality means the LLM knows the "why" and "what to avoid" without guessing. There is no tribal knowledge obscuring the control logic.
- **Main bottleneck:** While deep technical specs exist for the simulation algorithms, higher-level architecture documentation for integrating `.theta`, `.theta_mvp`, and `.theta_ui` is minimal, leaving structural integrations slightly ambiguous.

**Tool-mediated execution:** Partial
- **Evidence:** There are Docker orchestration files (`docker-compose.yaml`) and build files across sub-projects (`theta/pyproject.toml`, `theta_mvp/pyproject.toml`, `theta_ui/package.json`).
- **Why this rating matters:** Agents need consistent buttons to press. Fragmented environments (`pytest` for `theta`, `playwright` for `theta_ui`, `ps1` scripts) require context-switching and piecemeal execution.
- **Main bottleneck:** No unified task runner (e.g., a root `Makefile`, `Justfile`, or `noxfile`) and no automated CI definitions (`.github/workflows` is missing), preventing an agent from quickly running a single "test all" command. 

**Feedback/eval quality:** Strong
- **Evidence:** The codebase possesses a rich suite of regression paths: `theta/tests/` defines deep physics-oriented unit tests (`test_traction_manifold.py`), while `theta/evals/` handles high-level parameter benchmarking. Smoke testing is formalized (`scripts/smoke-compose.ps1` and `theta_mvp.smoke_test`).
- **Why this rating matters:** The agent can immediately verify whether a proposed change breaks the math or the system APIs, dramatically reducing hallucination risk.
- **Main bottleneck:** The tests are siloed; verifying a full-stack MVP change requires running tests in multiple isolated environments sequentially. 

### 3. What is working
- Exceptional physics and math specification in developer instructions, operationalizing correctness for the core engine.
- Clear separation between the core benchmark (`theta`) and the deployment surface (`theta_mvp` & `theta_ui`), preventing concern crossover.
- Durable agent invariants explicitly codified in `AGENTS.md`.
- Readily available smoke tests and E2E stubs (`app.spec.ts`) for system validation.

### 4. Structural gaps
- **Fragmented Execution:** No root-level orchestrator (Makefile/Justfile) exists to install, lint, and test all sub-projects (core, MVP API, UI) in one command.
- **Missing CI Definition:** The lack of a CI file (such as `.github/workflows/ci.yml` referenced in `README.md` but missing from the repo) hides the authoritative source of truth for the validation sequence.
- **Unclear Environment Management:** Agents are forced to manually navigate python virtual environments and npm installs separately across three independent sub-directories.

### 5. Recommended fixes
- **Create a root Makefile or Justfile**
  - **Why it matters:** Provides an LLM with clear, discoverable unified commands (`make test`, `make lint`, `make smoke`) instead of forcing it to parse `pyproject.toml` and manually navigate sub-folders.
  - **Effort level:** Low
  - **Leverage:** High
- **Add a minimal GitHub Actions CI configuration (`.github/workflows/ci.yml`)**
  - **Why it matters:** Even if only used centrally, it acts as the canonical definition of "what it means for this repo to build and pass." The `theta/README.md` claims it exists, but it doesn't.
  - **Effort level:** Low
  - **Leverage:** High

### 6. Safe ignores
- Do not prioritize unifying the Python and TypeScript codebases. The separation of concerns is appropriate; the issue is just orchestration, not architecture.
- Do not build complex bespoke agent scaffolding—the existing `AGENTS.md` and `instructions_from_developer.md` are currently sufficient.

### 7. Residual uncertainty
- It's unclear if the `theta_ui/e2e/app.spec.ts` script checks meaningful business logic or is just a boilerplate stub.
- Whether the Docker deployment requires specific host configurations (like GPU passthrough) missing from the standard `docker-compose.yaml` cannot be determined from static files.