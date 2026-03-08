from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
RUNS_DIR = RESULTS_DIR / "runs"
REPORTS_DIR = RESULTS_DIR / "reports"
MIN_CONTRAST_RATIO = 4.5
TEXT_CANDIDATES = ("#111827", "#f9fafb")


def main() -> None:
    st.set_page_config(page_title="Theta Benchmark Navigator", layout="wide")
    contrast_theme = _inject_style()
    st.title("Theta Benchmark Navigator")
    st.caption("2D analysis UI for architecture rankings, cost weightings, and seed-level spread.")

    run_options = _discover_runs()
    if not run_options:
        st.error("No run summaries found in results/runs. Run benchmark_runner.py first.")
        return

    latest = _latest_run_id()
    default_idx = run_options.index(latest) if latest in run_options else 0
    selected_run = st.sidebar.selectbox("Run", run_options, index=default_idx)
    summary = _load_summary(selected_run)
    run_files = [Path(p) for p in summary.get("run_files", []) if Path(p).exists()]
    config_snapshot = _load_config_snapshot(run_files)

    leaderboard_df = _flatten_leaderboard(summary)
    if leaderboard_df.empty:
        st.error("No leaderboard rows found in selected run.")
        return

    seed_df, rejection_df, generated_df = _load_seed_frames(run_files)
    _header_cards(summary, leaderboard_df)
    with st.sidebar.expander("Contrast Audit", expanded=False):
        st.dataframe(_contrast_audit_frame(contrast_theme), use_container_width=True, hide_index=True)

    tabs = st.tabs(
        [
            "Overview",
            "Cost & Scoring",
            "Robot Designs",
            "Statistical Spread",
            "Baseline Challenge",
            "Raw Tables",
        ]
    )

    with tabs[0]:
        _render_overview(summary, leaderboard_df, contrast_theme)
    with tabs[1]:
        _render_cost_scoring(summary, leaderboard_df, config_snapshot, contrast_theme)
    with tabs[2]:
        _render_designs(leaderboard_df, generated_df, rejection_df, contrast_theme)
    with tabs[3]:
        _render_spread(summary, leaderboard_df, seed_df, contrast_theme)
    with tabs[4]:
        _render_baseline(summary, leaderboard_df)
    with tabs[5]:
        _render_tables(leaderboard_df, generated_df, rejection_df, seed_df)


def _inject_style() -> dict[str, dict[str, Any]]:
    contrast_theme = _build_contrast_theme()
    app_text = contrast_theme["app"]["text"]
    card_text = contrast_theme["card"]["text"]
    input_text = contrast_theme["input"]["text"]
    sidebar_text = contrast_theme["sidebar"]["text"]
    table_text = contrast_theme["table"]["text"]
    css = """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&display=swap');
        html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; }
        .stApp {
            background:
              radial-gradient(circle at 0% 0%, rgba(255, 221, 179, 0.36) 0%, rgba(255, 255, 255, 0) 45%),
              radial-gradient(circle at 100% 0%, rgba(170, 220, 255, 0.25) 0%, rgba(255, 255, 255, 0) 40%),
              linear-gradient(180deg, #fffdf8 0%, #f8fbff 100%);
        }
        .stApp, .stApp * {
            color: __APP_TEXT__ !important;
        }
        .stMarkdown, .stCaption, .stText, .stSelectbox, .stSlider, .stDataFrame {
            color: __APP_TEXT__ !important;
        }
        input, textarea, [data-baseweb="select"] *, [data-testid="stSidebar"] * {
            color: __INPUT_TEXT__ !important;
        }
        .js-plotly-plot .plotly text {
            fill: __APP_TEXT__ !important;
        }
        div[data-testid="stMetric"] {
            background: #ffffffcc;
            border: 1px solid #eedec8;
            border-radius: 14px;
            padding: 8px 12px;
            color: __CARD_TEXT__ !important;
        }
        div[data-testid="stMetric"] * {
            color: __CARD_TEXT__ !important;
        }
        [data-testid="stSidebar"] {
            color: __SIDEBAR_TEXT__ !important;
        }
        div[data-testid="stDataFrame"] * {
            color: __TABLE_TEXT__ !important;
        }
        </style>
        """
    css = (
        css.replace("__APP_TEXT__", app_text)
        .replace("__INPUT_TEXT__", input_text)
        .replace("__CARD_TEXT__", card_text)
        .replace("__SIDEBAR_TEXT__", sidebar_text)
        .replace("__TABLE_TEXT__", table_text)
    )
    st.markdown(css, unsafe_allow_html=True)
    return contrast_theme


def _discover_runs() -> list[str]:
    run_ids = []
    for summary_path in sorted(RUNS_DIR.glob("run_*/summary.json"), reverse=True):
        run_ids.append(summary_path.parent.name.replace("run_", ""))
    return run_ids


def _latest_run_id() -> str | None:
    latest_path = REPORTS_DIR / "latest_run.json"
    if not latest_path.exists():
        return None
    data = json.loads(latest_path.read_text(encoding="utf-8"))
    return data.get("authoritative_run_id")


def _load_summary(run_id: str) -> dict[str, Any]:
    path = RUNS_DIR / f"run_{run_id}" / "summary.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing summary file for run {run_id}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return data


def _load_config_snapshot(run_files: list[Path]) -> dict[str, Any]:
    if not run_files:
        return {}
    first = json.loads(run_files[0].read_text(encoding="utf-8"))
    return first.get("config_snapshot", {})


def _flatten_leaderboard(summary: dict[str, Any]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for idx, row in enumerate(summary.get("global_leaderboard", []), start=1):
        candidate = row["candidate"]
        metrics = row["metrics"]
        flat: dict[str, Any] = {
            "rank": idx,
            "candidate_id": candidate["candidate_id"],
            "family": candidate["family"],
            "seed": candidate["seed"],
            "source": candidate.get("source", "search"),
            "mover_count": candidate["mover_count"],
            "score": metrics["score"],
            "utility_score": metrics.get("utility_score"),
            "throughput": metrics["throughput"],
            "capex": metrics["capex"],
            "complexity": metrics["complexity"],
            "conflict_penalty": metrics["conflict_penalty"],
            "trajectory_time_s": metrics.get("trajectory_time_s"),
            "energy_proxy": metrics.get("energy_proxy"),
            "waiting_time_s": metrics.get("waiting_time_s"),
            "mover_utilisation": metrics.get("mover_utilisation"),
        }
        for key, val in candidate.get("parameters", {}).items():
            flat[f"param_{key}"] = val
        rows.append(flat)
    return pd.DataFrame(rows)


def _load_seed_frames(run_files: list[Path]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    seed_rows: list[dict[str, Any]] = []
    rejection_rows: list[dict[str, Any]] = []
    generated_rows: list[dict[str, Any]] = []
    for file in run_files:
        payload = json.loads(file.read_text(encoding="utf-8"))
        seed_result = payload.get("seed_result", {})
        seed = payload.get("seed")
        ranked = seed_result.get("ranked_results", [])
        if ranked:
            top = ranked[0]
            seed_rows.append(
                {
                    "seed": seed,
                    "winner_family": top["candidate"]["family"],
                    "winner_score": top["metrics"]["score"],
                    "winner_throughput": top["metrics"]["throughput"],
                }
            )
        for row in seed_result.get("rejected_candidates", []):
            rejection_rows.append({"seed": seed, **row})
        for row in seed_result.get("generated_candidates", []):
            generated_rows.append({"seed": seed, **row})
    return pd.DataFrame(seed_rows), pd.DataFrame(rejection_rows), pd.DataFrame(generated_rows)


def _header_cards(summary: dict[str, Any], leaderboard_df: pd.DataFrame) -> None:
    top = leaderboard_df.iloc[0]
    repro = summary.get("reproducibility_summary", {})
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Run ID", summary.get("run_id", "n/a"))
    c2.metric("Top Family", top["family"])
    c3.metric("Top Score", f"{top['score']:.3f}")
    c4.metric("Seeds", str(repro.get("seed_count", "n/a")))
    c5.metric("Winner Agreement", f"{repro.get('winner_family_agreement_fraction', 0.0):.2f}")


def _render_overview(
    summary: dict[str, Any], df: pd.DataFrame, contrast_theme: dict[str, dict[str, Any]]
) -> None:
    st.subheader("Performance Tradeoff Map")
    max_rows = min(len(df), 3000)
    min_rows = min(100, max_rows)
    default_rows = min(max_rows, 800)
    top_n = st.slider("Rows shown in tradeoff plots", min_value=min_rows, max_value=max_rows, value=default_rows, step=1 if max_rows < 100 else 100)
    view = df.head(top_n).copy()
    fig = px.scatter(
        view,
        x="capex",
        y="throughput",
        color="family",
        size="mover_count",
        hover_data=["candidate_id", "seed", "score", "complexity", "conflict_penalty"],
        title="Throughput vs CapEx",
        color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
    )
    _apply_plotly_contrast(fig, contrast_theme)
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    with left:
        fig2 = px.box(
            view,
            x="family",
            y="score",
            points="outliers",
            color="family",
            title="Score Distribution by Family",
            color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
        )
        _apply_plotly_contrast(fig2, contrast_theme)
        st.plotly_chart(fig2, use_container_width=True)
    with right:
        coverage = summary.get("auditor_inputs", {}).get("candidate_count_per_family", {})
        coverage_df = pd.DataFrame({"family": list(coverage.keys()), "count": list(coverage.values())})
        fig3 = px.bar(
            coverage_df,
            x="family",
            y="count",
            color="family",
            title="Search Coverage per Family",
            color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
        )
        _apply_plotly_contrast(fig3, contrast_theme)
        st.plotly_chart(fig3, use_container_width=True)


def _render_cost_scoring(
    summary: dict[str, Any],
    df: pd.DataFrame,
    config: dict[str, Any],
    contrast_theme: dict[str, dict[str, Any]],
) -> None:
    st.subheader("Cost Function and Scoring Weights")
    cost_model = config.get("cost_model", {})
    scoring = config.get("scoring", {})
    component_costs = cost_model.get("component_costs", {})
    complexity_weights = cost_model.get("complexity_weights", {})
    utility = scoring.get("utility_score", {})

    c1, c2, c3 = st.columns(3)
    with c1:
        cc_df = pd.DataFrame({"component": list(component_costs.keys()), "weight": list(component_costs.values())})
        fig = px.bar(
            cc_df,
            x="component",
            y="weight",
            title="CapEx Component Proxies",
            color="component",
            color_discrete_sequence=px.colors.sequential.YlOrBr,
        )
        _apply_plotly_contrast(fig, contrast_theme)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        cw_df = pd.DataFrame({"term": list(complexity_weights.keys()), "weight": list(complexity_weights.values())})
        fig = px.bar(
            cw_df,
            x="term",
            y="weight",
            title="Complexity Weights",
            color="term",
            color_discrete_sequence=px.colors.sequential.Blues,
        )
        _apply_plotly_contrast(fig, contrast_theme)
        st.plotly_chart(fig, use_container_width=True)
    with c3:
        utility_df = pd.DataFrame(
            {
                "term": ["alpha_capex", "beta_complexity", "gamma_conflicts"],
                "weight": [utility.get("alpha", 0.0), utility.get("beta", 0.0), utility.get("gamma", 0.0)],
            }
        )
        fig = px.bar(
            utility_df,
            x="term",
            y="weight",
            title="Utility Coefficients",
            color="term",
            color_discrete_sequence=px.colors.sequential.PuBuGn,
        )
        _apply_plotly_contrast(fig, contrast_theme)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Mild What-If Perturbation")
    col_a, col_b, col_c, col_d, col_e = st.columns(5)
    linear_mult = col_a.slider("Linear axis x", 0.85, 1.15, 1.00, 0.01)
    rotary_mult = col_b.slider("Rotary joint x", 0.85, 1.15, 1.00, 0.01)
    gripper_mult = col_c.slider("Gripper x", 0.85, 1.15, 1.00, 0.01)
    throughput_mult = col_d.slider("Throughput target x", 0.85, 1.15, 1.00, 0.01)
    complexity_mult = col_e.slider("Complexity penalty x", 0.85, 1.15, 1.00, 0.01)

    perturb = _recompute_winners(
        summary=summary,
        leaderboard_df=df,
        config=config,
        linear_mult=linear_mult,
        rotary_mult=rotary_mult,
        gripper_mult=gripper_mult,
        throughput_mult=throughput_mult,
        complexity_mult=complexity_mult,
    )
    st.write(
        f"Winner mode: `{perturb['winner_mode']}` | Winner agreement: `{perturb['winner_agreement']:.2f}` | "
        f"Mean margin vs best Cartesian: `{perturb['mean_margin_vs_cartesian']:.2f}`"
    )
    winners_df = pd.DataFrame(perturb["seed_winners"])
    fig = px.bar(
        winners_df,
        x="seed",
        y="winner_score",
        color="winner_family",
        title="Perturbed Winner by Seed",
        color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
    )
    _apply_plotly_contrast(fig, contrast_theme)
    st.plotly_chart(fig, use_container_width=True)


def _render_designs(
    df: pd.DataFrame,
    generated_df: pd.DataFrame,
    rejection_df: pd.DataFrame,
    contrast_theme: dict[str, dict[str, Any]],
) -> None:
    st.subheader("Robot Design Space")
    numeric_columns = [c for c in df.columns if c.startswith("param_")] + [
        "throughput",
        "capex",
        "complexity",
        "conflict_penalty",
        "trajectory_time_s",
        "energy_proxy",
        "mover_count",
    ]
    x_col = st.selectbox("X axis", numeric_columns, index=numeric_columns.index("capex") if "capex" in numeric_columns else 0)
    y_col = st.selectbox("Y axis", numeric_columns, index=numeric_columns.index("throughput") if "throughput" in numeric_columns else 1)

    fig = px.scatter(
        df.head(1500),
        x=x_col,
        y=y_col,
        color="family",
        hover_data=["candidate_id", "seed", "score"],
        title=f"Design Projection: {x_col} vs {y_col}",
        color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
    )
    _apply_plotly_contrast(fig, contrast_theme)
    st.plotly_chart(fig, use_container_width=True)

    if not generated_df.empty and not rejection_df.empty:
        g = generated_df.groupby("family").size().rename("generated")
        r = rejection_df.groupby("family").size().rename("rejected")
        fr = pd.concat([g, r], axis=1).fillna(0.0).reset_index()
        fr["rejection_rate"] = fr["rejected"] / fr["generated"]
        fig = px.bar(
            fr,
            x="family",
            y="rejection_rate",
            color="family",
            title="Feasibility Screen Rejection Rate",
            color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
        )
        _apply_plotly_contrast(fig, contrast_theme)
        st.plotly_chart(fig, use_container_width=True)

        reason = rejection_df.groupby(["family", "rejection_reason"]).size().reset_index(name="count")
        fig = px.bar(
            reason,
            x="rejection_reason",
            y="count",
            color="family",
            barmode="group",
            title="Rejection Reasons by Family",
            color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
        )
        _apply_plotly_contrast(fig, contrast_theme)
        st.plotly_chart(fig, use_container_width=True)


def _render_spread(
    summary: dict[str, Any],
    df: pd.DataFrame,
    seed_df: pd.DataFrame,
    contrast_theme: dict[str, dict[str, Any]],
) -> None:
    st.subheader("Statistical Spread")
    if not seed_df.empty:
        fig = px.bar(
            seed_df,
            x="seed",
            y="winner_score",
            color="winner_family",
            title="Top Score by Seed",
            color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
        )
        _apply_plotly_contrast(fig, contrast_theme)
        st.plotly_chart(fig, use_container_width=True)
    fig = px.violin(
        df.head(2000),
        x="family",
        y="throughput",
        color="family",
        box=True,
        title="Throughput Spread by Family",
        color_discrete_sequence=["#f97316", "#0ea5e9", "#22c55e"],
    )
    _apply_plotly_contrast(fig, contrast_theme)
    st.plotly_chart(fig, use_container_width=True)
    seed_reports = summary.get("auditor_inputs", {}).get("seed_reports", [])
    if seed_reports:
        margin_df = pd.DataFrame(
            [{"seed": r["seed"], "score_margin_vs_baseline": r["score_margin_vs_baseline"]} for r in seed_reports]
        )
        fig = px.line(
            margin_df,
            x="seed",
            y="score_margin_vs_baseline",
            markers=True,
            title="Winner Margin vs Baseline Across Seeds",
        )
        _apply_plotly_contrast(fig, contrast_theme)
        st.plotly_chart(fig, use_container_width=True)


def _render_baseline(summary: dict[str, Any], df: pd.DataFrame) -> None:
    st.subheader("4-Cartesian Baseline Challenge")
    baseline_family = summary.get("baseline_family", "cartesian_multi_arm")
    baseline_df = df[(df["family"] == baseline_family) & (df["mover_count"] == 4)]
    if baseline_df.empty:
        baseline_df = df[df["family"] == baseline_family]

    top_global = df.iloc[0]
    top_base = baseline_df.sort_values("score", ascending=False).iloc[0] if not baseline_df.empty else None
    c1, c2, c3 = st.columns(3)
    c1.metric("Global Winner", f"{top_global['candidate_id']} ({top_global['family']})")
    if top_base is not None:
        c2.metric("Best Baseline", top_base["candidate_id"])
        c3.metric("Score Margin", f"{top_global['score'] - top_base['score']:.3f}")
    else:
        c2.metric("Best Baseline", "n/a")
        c3.metric("Score Margin", "n/a")

    compare_cols = ["candidate_id", "family", "seed", "throughput", "capex", "complexity", "conflict_penalty", "score"]
    if top_base is not None:
        table = pd.DataFrame([top_global[compare_cols], top_base[compare_cols]])
        st.dataframe(table, use_container_width=True)


def _render_tables(df: pd.DataFrame, generated_df: pd.DataFrame, rejection_df: pd.DataFrame, seed_df: pd.DataFrame) -> None:
    st.subheader("Raw Data Explorer")
    families = sorted(df["family"].unique().tolist())
    chosen = st.multiselect("Families", options=families, default=families)
    max_rows = min(len(df), 5000)
    min_rows = min(50, max_rows)
    default_rows = min(max_rows, 300)
    row_count = st.slider("Leaderboard rows", min_rows, max_rows, default_rows, step=1 if max_rows < 50 else 50)
    view = df[df["family"].isin(chosen)].head(row_count)
    st.dataframe(view, use_container_width=True)
    with st.expander("Generated candidates"):
        st.dataframe(generated_df.head(1000), use_container_width=True)
    with st.expander("Rejected candidates"):
        st.dataframe(rejection_df.head(1000), use_container_width=True)
    with st.expander("Seed winners"):
        st.dataframe(seed_df, use_container_width=True)


def _recompute_winners(
    summary: dict[str, Any],
    leaderboard_df: pd.DataFrame,
    config: dict[str, Any],
    linear_mult: float,
    rotary_mult: float,
    gripper_mult: float,
    throughput_mult: float,
    complexity_mult: float,
) -> dict[str, Any]:
    from theta_core.scoring import estimate_capex, score_candidate

    if not config:
        return {
            "winner_mode": "n/a",
            "winner_agreement": 0.0,
            "mean_margin_vs_cartesian": 0.0,
            "seed_winners": [],
        }

    scoring_cfg = deepcopy(config["scoring"])
    base_target = float(scoring_cfg["primary_objective"]["throughput_target_fruit_per_s"])
    scoring_cfg["primary_objective"]["throughput_target_fruit_per_s"] = base_target * throughput_mult

    cost_cfg = deepcopy(config["cost_model"])
    cost_cfg["component_costs"]["linear_axis"] *= linear_mult
    cost_cfg["component_costs"]["rotary_joint"] *= rotary_mult
    cost_cfg["component_costs"]["gripper"] *= gripper_mult

    run_id = summary.get("run_id")
    summary_path = RUNS_DIR / f"run_{run_id}" / "summary.json"
    rows = json.loads(summary_path.read_text(encoding="utf-8")).get("global_leaderboard", [])

    by_seed: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        candidate = row["candidate"]
        metrics = row["metrics"]
        capex = estimate_capex(candidate, cost_cfg)
        complexity = float(metrics["complexity"]) * complexity_mult
        scored = score_candidate(
            throughput=float(metrics["throughput"]),
            throughput_target=float(scoring_cfg["primary_objective"]["throughput_target_fruit_per_s"]),
            capex=capex,
            complexity=complexity,
            conflicts=float(metrics["conflict_penalty"]),
            scoring_cfg=scoring_cfg,
        )
        seed = int(candidate["seed"])
        by_seed.setdefault(seed, []).append(
            {
                "seed": seed,
                "winner_family": candidate["family"],
                "winner_score": scored.score,
                "family": candidate["family"],
                "candidate_id": candidate["candidate_id"],
            }
        )

    seed_winners: list[dict[str, Any]] = []
    margins: list[float] = []
    families = []
    for seed, options in sorted(by_seed.items()):
        options = sorted(options, key=lambda x: x["winner_score"], reverse=True)
        winner = options[0]
        seed_winners.append(winner)
        families.append(winner["winner_family"])
        cart = [x for x in options if x["family"] == "cartesian_multi_arm"]
        if cart:
            margins.append(winner["winner_score"] - cart[0]["winner_score"])

    winner_mode = max(set(families), key=families.count) if families else "n/a"
    agreement = (families.count(winner_mode) / len(families)) if families else 0.0
    return {
        "winner_mode": winner_mode,
        "winner_agreement": agreement,
        "mean_margin_vs_cartesian": sum(margins) / len(margins) if margins else 0.0,
        "seed_winners": seed_winners,
    }


def _build_contrast_theme() -> dict[str, dict[str, Any]]:
    app_bg = "#fffdf8"
    sidebar_bg = "#f8fbff"
    card_bg = _blend_hex("#ffffff", 0.8, app_bg)
    table_bg = "#ffffff"
    input_bg = "#ffffff"
    plot_bg = "#ffffff"
    backgrounds = {
        "app": app_bg,
        "sidebar": sidebar_bg,
        "card": card_bg,
        "table": table_bg,
        "input": input_bg,
        "plot": plot_bg,
    }
    out: dict[str, dict[str, Any]] = {}
    for name, bg in backgrounds.items():
        text, ratio = _best_text_for_background(bg)
        out[name] = {
            "background": bg,
            "text": text,
            "contrast_ratio": ratio,
            "passes_aa": ratio >= MIN_CONTRAST_RATIO,
        }
    return out


def _contrast_audit_frame(theme: dict[str, dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for surface, spec in theme.items():
        rows.append(
            {
                "surface": surface,
                "background": spec["background"],
                "text": spec["text"],
                "contrast_ratio": round(float(spec["contrast_ratio"]), 3),
                "passes_AA_4_5": bool(spec["passes_aa"]),
            }
        )
    return pd.DataFrame(rows)


def _apply_plotly_contrast(fig: Any, theme: dict[str, dict[str, Any]]) -> None:
    spec = theme["plot"]
    text_color = spec["text"]
    bg_color = spec["background"]
    fig.update_layout(
        paper_bgcolor=bg_color,
        plot_bgcolor=bg_color,
        font={"color": text_color},
        title={"font": {"color": text_color}},
        legend={"font": {"color": text_color}},
    )
    fig.update_xaxes(title_font={"color": text_color}, tickfont={"color": text_color})
    fig.update_yaxes(title_font={"color": text_color}, tickfont={"color": text_color})


def _best_text_for_background(background_hex: str) -> tuple[str, float]:
    best_color = TEXT_CANDIDATES[0]
    best_ratio = 0.0
    for candidate in TEXT_CANDIDATES:
        ratio = _contrast_ratio(candidate, background_hex)
        if ratio > best_ratio:
            best_ratio = ratio
            best_color = candidate
    return best_color, best_ratio


def _contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = _relative_luminance(_hex_to_rgb(fg_hex))
    l2 = _relative_luminance(_hex_to_rgb(bg_hex))
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def _relative_luminance(rgb: tuple[int, int, int]) -> float:
    def channel_to_linear(channel: int) -> float:
        c = channel / 255.0
        if c <= 0.04045:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    rl = channel_to_linear(r)
    gl = channel_to_linear(g)
    bl = channel_to_linear(b)
    return 0.2126 * rl + 0.7152 * gl + 0.0722 * bl


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.strip().lstrip("#")
    if len(hex_color) != 6:
        raise ValueError(f"Expected 6-digit hex color, got '{hex_color}'")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def _blend_hex(foreground_hex: str, alpha: float, background_hex: str) -> str:
    fr, fg, fb = _hex_to_rgb(foreground_hex)
    br, bg, bb = _hex_to_rgb(background_hex)
    r = round(alpha * fr + (1.0 - alpha) * br)
    g = round(alpha * fg + (1.0 - alpha) * bg)
    b = round(alpha * fb + (1.0 - alpha) * bb)
    return f"#{r:02x}{g:02x}{b:02x}"


if __name__ == "__main__":
    main()
