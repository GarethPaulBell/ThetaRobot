import type {
  AnalysisRequest,
  AnalysisResponse,
  ComparisonResponse,
  RunDetail,
  RunSummary,
  User,
} from "./types";

const API_ROOT = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "/api";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_ROOT}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.detail ?? payload.message ?? `Request failed: ${response.status}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export async function login(email: string, password: string): Promise<User> {
  return request<User>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function logout(): Promise<void> {
  return request<void>("/auth/logout", { method: "POST" });
}

export async function me(): Promise<User> {
  return request<User>("/auth/me");
}

export async function analyse(payload: AnalysisRequest): Promise<AnalysisResponse> {
  return request<AnalysisResponse>("/analyse", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchRuns(params?: { project_name?: string }): Promise<RunSummary[]> {
  const query = new URLSearchParams();
  if (params?.project_name) {
    query.set("project_name", params.project_name);
  }
  const suffix = query.toString() ? `?${query.toString()}` : "";
  const payload = await request<{ items: RunSummary[] }>(`/runs${suffix}`);
  return payload.items;
}

export async function fetchRun(runId: string): Promise<RunDetail> {
  return request<RunDetail>(`/runs/${runId}`);
}

export async function rerun(
  baseRunId: string,
  overrides: Partial<AnalysisRequest>,
  note?: string,
): Promise<AnalysisResponse> {
  return request<AnalysisResponse>("/rerun", {
    method: "POST",
    body: JSON.stringify({ base_run_id: baseRunId, overrides, note }),
  });
}

export async function compareRuns(runA: string, runB: string): Promise<ComparisonResponse> {
  const query = new URLSearchParams({ run_a: runA, run_b: runB });
  return request<ComparisonResponse>(`/compare?${query.toString()}`, { method: "POST" });
}

export async function finaliseRun(runId: string): Promise<RunSummary> {
  return request<RunSummary>(`/runs/${runId}/finalise`, { method: "POST" });
}

export function exportRunHtml(runId: string): void {
  window.open(`${API_ROOT}/runs/${runId}/export/html`, "_blank", "noopener");
}

export const defaultAnalysisRequest: AnalysisRequest = {
  project_name: "Standard Packing Cell",
  throughput_target_pph: 2400,
  payload: {
    mass_kg_range: [0.1, 0.25],
    dimensions_mm_max: [90, 70, 60],
  },
  workspace: {
    pick_zone_m: [1.0, 0.8, 0.3],
    place_zone_m: [0.5, 0.8, 0.25],
  },
  max_capex_usd: 120000,
  max_footprint_m2: 5,
  allowed_families: ["cartesian", "gantry", "rod_link"],
  throughput_importance: 0.5,
  cost_importance: 0.3,
  footprint_importance: 0.2,
  seed: 42,
  total_candidates: 18,
  simulation: {
    time_horizon_s: 3600,
    contention_model: "kinodynamic_replanning",
  },
  sensitivity_analysis: {
    payload_variance_pct: 15,
  },
};

export function candidateScatterPoints(report: RunDetail["report"]) {
  return report.viable_candidates.map((candidate) => ({
    id: candidate.genotype_id,
    x: candidate.metrics.capex_estimated,
    y: candidate.metrics.throughput_pph,
    aux: `${candidate.family} / ${candidate.metrics.footprint_m2.toFixed(2)} m2`,
  }));
}
