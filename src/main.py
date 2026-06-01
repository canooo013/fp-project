"""
main.py — Entry Point
======================
Runs the full functional data processing pipeline.
This file only orchestrates: it calls effects for I/O
and the pure pipeline for processing.

Flow:
  1. Load CSV  (effects.py)
  2. Run pipeline  (pipeline.py — pure)
  3. Aggregate  (pipeline.py — pure)
  4. Visualize  (visualize.py — pure)
  5. Save outputs  (effects.py)
  6. Print summary  (effects.py)
"""

import sys
import os

# Allow running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from monads import Left
from pipeline import (
    run_pipeline,
    aggregate_global_trend,
    aggregate_top_emitters_latest,
    aggregate_co2_vs_gdp,
    aggregate_by_country,
    compute_summary_stats,
    filter_major_economies,
)
from visualize import (
    plot_global_trend,
    plot_top_emitters,
    plot_co2_vs_gdp,
    plot_major_economies_trend,
    build_chart_json,
)
from effects import (
    load_csv,
    save_figure,
    save_json,
    save_dataframe_to_json,
    print_banner,
    print_summary,
    print_top_emitters,
    print_pipeline_result,
    log_error,
    ensure_output_dir,
)

# ── Paths ─────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH   = os.path.join(BASE_DIR, "data", "owid_co2.csv")
OUTPUT_DIR  = os.path.join(BASE_DIR, "output")
WEB_DIR     = os.path.join(BASE_DIR, "web")


def main() -> None:
    print_banner("CO₂ Emissions Analysis — Functional Programming Project")
    print(f"  Dataset : {DATA_PATH}")
    print(f"  Output  : {OUTPUT_DIR}")

    ensure_output_dir(OUTPUT_DIR)

    # ── STAGE 1: Load (effectful) ─────────────
    print_banner("Stage 1 — Loading Dataset")
    load_result = load_csv(DATA_PATH)

    if load_result.is_left():
        log_error(f"Could not load dataset: {load_result.error}")
        log_error("Make sure data/owid_co2.csv exists.")
        sys.exit(1)

    raw_df = load_result.get_or_else(None)
    print(f"  Loaded {len(raw_df):,} rows × {len(raw_df.columns)} columns")

    # ── STAGE 2: Pipeline (pure) ──────────────
    print_banner("Stage 2 — Running Pipeline")
    pipeline_result = run_pipeline(raw_df)
    print_pipeline_result(pipeline_result)

    if pipeline_result.is_left():
        log_error(pipeline_result.error)
        sys.exit(1)

    df = pipeline_result.get_or_else(None)
    print(f"  Clean rows: {len(df):,} | Countries: {df['country'].nunique()}")

    # ── STAGE 3: Aggregate (pure) ─────────────
    print_banner("Stage 3 — Aggregating")
    trend_df   = aggregate_global_trend(df)
    top_df     = aggregate_top_emitters_latest(df, n=15)
    scatter_df = aggregate_co2_vs_gdp(df)
    stats      = compute_summary_stats(df)

    print_summary(stats)
    print_top_emitters(top_df)

    # ── STAGE 4: Visualize (pure) ─────────────
    print_banner("Stage 4 — Generating Charts")

    charts = {
        "chart1_global_trend.png":       plot_global_trend(trend_df),
        "chart2_top_emitters.png":       plot_top_emitters(top_df),
        "chart3_co2_vs_gdp.png":         plot_co2_vs_gdp(scatter_df),
        "chart4_major_economies.png":    plot_major_economies_trend(df),
    }

    # ── STAGE 5: Save outputs (effectful) ─────
    print_banner("Stage 5 — Saving Outputs")

    for filename, fig in charts.items():
        path = os.path.join(OUTPUT_DIR, filename)
        result = save_figure(fig, path)
        if result.is_right():
            print(f"  ✓ Saved {filename}")
        else:
            log_error(f"Failed to save {filename}: {result.error}")

    # Save JSON for web front-end
    chart_data = build_chart_json(trend_df, top_df, scatter_df, stats)
    json_path  = os.path.join(OUTPUT_DIR, "chart_data.json")
    json_result = save_json(chart_data, json_path)
    if json_result.is_right():
        print(f"  ✓ Saved chart_data.json")
    else:
        log_error(f"Failed to save JSON: {json_result.error}")

    print_banner("Done")
    print("  Open output/ to view charts.")
    print(f"  Open web/index.html in a browser for the interactive dashboard.")


if __name__ == "__main__":
    main()
