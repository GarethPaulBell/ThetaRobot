import { FormEvent, useEffect, useState } from "react";
import { Link, Route, Routes, useNavigate, useParams } from "react-router-dom";

import {
  analyse,
  candidateScatterPoints,
  compareRuns,
  defaultAnalysisRequest,
  exportRunHtml,
  fetchRun,
  fetchRuns,
  finaliseRun,
  login,
  logout,
  me,
  rerun,
} from "./api";
import type { AnalysisRequest, ComparisonResponse, RunDetail, RunSummary, User } from "./types";

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ScatterChart({
  title,
  points,
}: {
  title: string;
  points: Array<{ id: string; x: number; y: number }>;
}) {
  const width = 360;
  const height = 240;
  if (!points.length) {
    return null;
  }
  const xs = points.map((point) => point.x);
  const ys = points.map((point) => point.y);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const scaleX = (value: number) => 30 + ((value - minX) / Math.max(maxX - minX, 1)) * (width - 60);
  const scaleY = (value: number) => height - 30 - ((value - minY) / Math.max(maxY - minY, 1)) * (height - 60);

  return (
    <section className="panel">
      <div className="section-header">
        <h3>{title}</h3>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="chart">
        <line x1="30" y1={height - 30} x2={width - 20} y2={height - 30} stroke="currentColor" />
        <line x1="30" y1="20" x2="30" y2={height - 30} stroke="currentColor" />
        {points.map((point) => (
          <g key={point.id}>
            <circle cx={scaleX(point.x)} cy={scaleY(point.y)} r="6" className="chart-point" />
            <text x={scaleX(point.x) + 8} y={scaleY(point.y) - 8} className="chart-label">
              {point.id}
            </text>
          </g>
        ))}
      </svg>
    </section>
  );
}

function RunTable({ runs }: { runs: RunSummary[] }) {
  return (
    <div className="table-shell">
      <table>
        <thead>
          <tr>
            <th>Project</th>
            <th>Created</th>
            <th>Feasible</th>
            <th>Strength</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.run_id}>
              <td>
                <Link to={`/runs/${run.run_id}`}>{run.project_name}</Link>
              </td>
              <td>{new Date(run.created_at).toLocaleString()}</td>
              <td>{run.feasible_count}</td>
              <td>{run.recommendation_strength}</td>
              <td>{run.finalised ? "Finalised" : "Open"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AnalysisForm({
  initialValue,
  disabled,
  onSubmit,
}: {
  initialValue: AnalysisRequest;
  disabled?: boolean;
  onSubmit: (payload: AnalysisRequest) => Promise<void>;
}) {
  const [payload, setPayload] = useState<AnalysisRequest>(initialValue);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSubmit(payload);
    } catch (submissionError) {
      setError((submissionError as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function update<K extends keyof AnalysisRequest>(key: K, value: AnalysisRequest[K]) {
    setPayload((current) => ({ ...current, [key]: value }));
  }

  return (
    <form className="panel form-grid" onSubmit={handleSubmit}>
      <div className="section-header">
        <h3>New analysis</h3>
        <p>Guided form flow over the existing request schema.</p>
      </div>
      <label>
        Project
        <input value={payload.project_name} onChange={(event) => update("project_name", event.target.value)} />
      </label>
      <label>
        Throughput target (pph)
        <input
          type="number"
          value={payload.throughput_target_pph}
          onChange={(event) => update("throughput_target_pph", Number(event.target.value))}
        />
      </label>
      <label>
        Max capex (USD)
        <input
          type="number"
          value={payload.max_capex_usd}
          onChange={(event) => update("max_capex_usd", Number(event.target.value))}
        />
      </label>
      <label>
        Max footprint (m2)
        <input
          type="number"
          step="0.1"
          value={payload.max_footprint_m2}
          onChange={(event) => update("max_footprint_m2", Number(event.target.value))}
        />
      </label>
      <label>
        Allowed families
        <input
          value={payload.allowed_families.join(",")}
          onChange={(event) =>
            update(
              "allowed_families",
              event.target.value.split(",").map((item) => item.trim()).filter(Boolean),
            )
          }
        />
      </label>
      <label>
        Candidate count
        <input
          type="number"
          value={payload.total_candidates}
          onChange={(event) => update("total_candidates", Number(event.target.value))}
        />
      </label>
      <div className="wide three-up">
        <label>
          Throughput weight
          <input
            type="number"
            step="0.1"
            value={payload.throughput_importance}
            onChange={(event) => update("throughput_importance", Number(event.target.value))}
          />
        </label>
        <label>
          Cost weight
          <input
            type="number"
            step="0.1"
            value={payload.cost_importance}
            onChange={(event) => update("cost_importance", Number(event.target.value))}
          />
        </label>
        <label>
          Footprint weight
          <input
            type="number"
            step="0.1"
            value={payload.footprint_importance}
            onChange={(event) => update("footprint_importance", Number(event.target.value))}
          />
        </label>
      </div>
      {error ? <p className="error-banner">{error}</p> : null}
      <button type="submit" className="primary" disabled={busy || disabled}>
        {busy ? "Working..." : disabled ? "Viewer access" : "Run analysis"}
      </button>
    </form>
  );
}

function LoginPage({ onLogin }: { onLogin: (user: User) => void }) {
  const [email, setEmail] = useState("operator@theta.local");
  const [password, setPassword] = useState("theta-operator");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      const user = await login(email, password);
      onLogin(user);
    } catch (loginError) {
      setError((loginError as Error).message);
    }
  }

  return (
    <main className="auth-layout">
      <section className="auth-card">
        <p className="eyebrow">Theta Deploy</p>
        <h1>Decision engine for client delivery</h1>
        <p>Authenticate, submit constraints, inspect shortlist trade-offs, and export the executive brief.</p>
        <form onSubmit={handleSubmit} className="form-grid">
          <label>
            Email
            <input value={email} onChange={(event) => setEmail(event.target.value)} />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          {error ? <p className="error-banner">{error}</p> : null}
          <button className="primary" type="submit">Sign in</button>
        </form>
      </section>
    </main>
  );
}

function DashboardPage({ user }: { user: User }) {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    void fetchRuns().then(setRuns).catch(() => setRuns([]));
  }, []);

  return (
    <div className="page-grid">
      <AnalysisForm
        initialValue={defaultAnalysisRequest}
        disabled={user.role !== "operator"}
        onSubmit={async (payload) => {
          const response = await analyse(payload);
          navigate(`/runs/${response.run_id}`);
        }}
      />
      <section className="panel">
        <div className="section-header">
          <h3>Recent runs</h3>
          <p>Track active studies and recommendation strength.</p>
        </div>
        <RunTable runs={runs} />
      </section>
    </div>
  );
}

function HistoryPage() {
  const [filter, setFilter] = useState("");
  const [runs, setRuns] = useState<RunSummary[]>([]);

  useEffect(() => {
    void fetchRuns(filter ? { project_name: filter } : undefined).then(setRuns).catch(() => setRuns([]));
  }, [filter]);

  return (
    <section className="panel">
      <div className="section-header">
        <h3>Run history</h3>
        <p>Filter by project name and inspect previous decisions.</p>
      </div>
      <input placeholder="Filter by project" value={filter} onChange={(event) => setFilter(event.target.value)} />
      <RunTable runs={runs} />
    </section>
  );
}

function RunDetailPage({ user }: { user: User }) {
  const { runId = "" } = useParams();
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    void fetchRun(runId).then(setDetail);
  }, [runId]);

  if (!detail) {
    return <section className="panel">Loading run...</section>;
  }

  const chartPoints = candidateScatterPoints(detail.report);
  const footprintPoints = detail.report.viable_candidates.map((candidate) => ({
    id: candidate.genotype_id,
    x: candidate.metrics.footprint_m2,
    y: candidate.metrics.utilisation_pct,
  }));

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="section-header">
          <h3>{detail.project_name}</h3>
          <p>{detail.report.recommendation_strength}</p>
        </div>
        <div className="metrics">
          <MetricCard label="Run ID" value={detail.run_id.slice(0, 8)} />
          <MetricCard label="Feasible" value={`${detail.feasible_count}`} />
          <MetricCard label="Recommended" value={detail.report.recommended_architecture.genotype_id} />
        </div>
        <div className="action-row">
          <button onClick={() => exportRunHtml(detail.run_id)}>Export HTML</button>
          {user.role === "operator" && !detail.finalised ? (
            <button
              className="primary"
              onClick={async () => {
                await finaliseRun(detail.run_id);
                setDetail(await fetchRun(detail.run_id));
              }}
            >
              Finalise run
            </button>
          ) : null}
          {user.role === "operator" ? (
            <button
              onClick={async () => {
                const response = await rerun(detail.run_id, { max_capex_usd: detail.request.max_capex_usd * 0.9 });
                navigate(`/runs/${response.run_id}`);
              }}
            >
              Rerun at -10% capex
            </button>
          ) : null}
        </div>
        <RunTable runs={[detail]} />
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Rank</th>
                <th>Candidate</th>
                <th>Throughput</th>
                <th>Capex</th>
                <th>Utilisation</th>
              </tr>
            </thead>
            <tbody>
              {detail.report.viable_candidates.map((candidate) => (
                <tr key={candidate.genotype_id}>
                  <td>{candidate.rank}</td>
                  <td>{candidate.genotype_id}</td>
                  <td>{candidate.metrics.throughput_pph.toFixed(0)}</td>
                  <td>${candidate.metrics.capex_estimated.toFixed(0)}</td>
                  <td>{candidate.metrics.utilisation_pct.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <ScatterChart title="Throughput / Capex" points={chartPoints} />
      <ScatterChart title="Footprint / Utilisation" points={footprintPoints} />
    </div>
  );
}

function ComparePage() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [runA, setRunA] = useState("");
  const [runB, setRunB] = useState("");
  const [result, setResult] = useState<ComparisonResponse | null>(null);

  useEffect(() => {
    void fetchRuns().then((items) => {
      setRuns(items);
      if (items[0]) {
        setRunA(items[0].run_id);
      }
      if (items[1]) {
        setRunB(items[1].run_id);
      }
    });
  }, []);

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="section-header">
          <h3>Compare runs</h3>
          <p>Inspect whether the recommendation or metric balance changed.</p>
        </div>
        <div className="three-up">
          <label>
            Run A
            <select value={runA} onChange={(event) => setRunA(event.target.value)}>
              {runs.map((run) => (
                <option key={run.run_id} value={run.run_id}>{run.project_name} / {run.run_id.slice(0, 8)}</option>
              ))}
            </select>
          </label>
          <label>
            Run B
            <select value={runB} onChange={(event) => setRunB(event.target.value)}>
              {runs.map((run) => (
                <option key={run.run_id} value={run.run_id}>{run.project_name} / {run.run_id.slice(0, 8)}</option>
              ))}
            </select>
          </label>
          <button className="primary" onClick={async () => setResult(await compareRuns(runA, runB))}>Compare</button>
        </div>
      </section>
      {result ? (
        <section className="panel">
          <div className="section-header">
            <h3>Comparison result</h3>
            <p>{result.summary}</p>
          </div>
          <div className="table-shell">
            <table>
              <thead>
                <tr>
                  <th>Candidate</th>
                  <th>Family</th>
                  <th>Rank changed</th>
                  <th>Metric deltas</th>
                </tr>
              </thead>
              <tbody>
                {result.candidate_diffs.map((diff) => (
                  <tr key={diff.genotype_id}>
                    <td>{diff.genotype_id}</td>
                    <td>{diff.family}</td>
                    <td>{diff.rank_changed ? "Yes" : "No"}</td>
                    <td>{diff.metric_deltas.map((metric) => `${metric.metric}: ${metric.delta_pct.toFixed(1)}%`).join(" | ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
    </div>
  );
}

function AppShell({ user, onLogout }: { user: User; onLogout: () => Promise<void> }) {
  return (
    <div className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Theta Deploy</p>
          <h1>Third-party deployment console</h1>
        </div>
        <div className="topbar-actions">
          <span>{user.display_name} · {user.role}</span>
          <button onClick={() => void onLogout()}>Logout</button>
        </div>
      </header>
      <nav className="nav-tabs">
        <Link to="/">New analysis</Link>
        <Link to="/history">Run history</Link>
        <Link to="/compare">Compare</Link>
      </nav>
      <Routes>
        <Route path="/" element={<DashboardPage user={user} />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/compare" element={<ComparePage />} />
        <Route path="/runs/:runId" element={<RunDetailPage user={user} />} />
      </Routes>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    void me().then(setUser).catch(() => setUser(null));
  }, []);

  if (!user) {
    return <LoginPage onLogin={setUser} />;
  }

  return (
    <AppShell
      user={user}
      onLogout={async () => {
        await logout();
        setUser(null);
      }}
    />
  );
}
