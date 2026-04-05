export type User = {
  id: string;
  email: string;
  display_name: string;
  role: "viewer" | "operator";
};

export type CandidateEntry = {
  rank: number;
  genotype_id: string;
  family: string;
  metrics: {
    throughput_pph: number;
    capex_estimated: number;
    utilisation_pct: number;
    footprint_m2: number;
  };
  tradeoffs: string[];
  failure_modes: string[];
};

export type ExecutiveReport = {
  schema_version: string;
  generated_at: string;
  project_name: string;
  recommendation_strength: string;
  recommended_architecture: {
    genotype_id: string;
    family: string;
  };
  viable_candidates: CandidateEntry[];
  assumptions: {
    confidence_level: string;
    fixed_assumptions: string[];
  };
  scope: {
    in_scope_task_classes: string[];
  };
};

export type AnalysisRequest = {
  project_name: string;
  throughput_target_pph: number;
  payload: {
    mass_kg_range: [number, number];
    dimensions_mm_max: [number, number, number];
  };
  workspace: {
    pick_zone_m: [number, number, number];
    place_zone_m: [number, number, number];
  };
  max_capex_usd: number;
  max_footprint_m2: number;
  allowed_families: string[];
  throughput_importance: number;
  cost_importance: number;
  footprint_importance: number;
  seed: number;
  total_candidates: number;
  simulation: {
    time_horizon_s: number;
    contention_model: string;
  };
  sensitivity_analysis: {
    payload_variance_pct: number;
  };
};

export type AnalysisResponse = {
  run_id: string;
  generated_at: string;
  feasible_count: number;
  report: ExecutiveReport;
};

export type RunSummary = {
  run_id: string;
  project_name: string;
  created_at: string;
  created_by_id: string;
  feasible_count: number;
  recommendation_strength: string;
  finalised: boolean;
  finalised_at?: string | null;
  operator_note?: string | null;
};

export type RunDetail = RunSummary & {
  request: AnalysisRequest;
  report: ExecutiveReport;
};

export type ComparisonResponse = {
  run_a_id: string;
  run_b_id: string;
  rank_order_identical: boolean;
  top_candidate_changed: boolean;
  summary: string;
  candidate_diffs: Array<{
    genotype_id: string;
    family: string;
    rank_in_a: number | null;
    rank_in_b: number | null;
    rank_changed: boolean;
    metric_deltas: Array<{
      metric: string;
      run_a_value: number;
      run_b_value: number;
      delta_pct: number;
    }>;
  }>;
};
