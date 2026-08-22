"""
Game Engine CI Pipeline Timeout Analyzer - Main Orchestrator CLI
Prototype exploring phase decomposition, duration regression, and timeout mitigation for game builds.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
from typing import Any, Dict, List
import pandas as pd

from modules.jules_log_collector import JulesLogCollector
from modules.log_phase_extractor import LogPhaseExtractor, ExtractedPhases
from modules.predictive_model import TimeoutPredictor
from modules.recommendation_engine import RecommendationEngine
from modules.visualizer import DashboardVisualizer


def run_full_analysis(
    num_runs: int = 60,
    output_dashboard: str = "timeout_trends_dashboard.png",
    output_json: str = "timeout_analysis_results.json",
    log_dir: str = "data/synthetic_ci_logs",
    seed: int = 42
) -> Dict[str, Any]:
    """
    Executes the end-to-end CI pipeline timeout analysis workflow:
    1. Log generation / ingestion for simulated game CI builds
    2. Regex-based phase extraction (Compilation, Cooking, LTO, Binary I/O)
    3. Predictive heuristic and ML model training
    4. Mitigation recommendations generation
    5. Visual degradation dashboard rendering
    6. JSON metrics export
    """
    start_time = datetime.datetime.now(datetime.timezone.utc)
    print("=" * 80)
    print("GAME ENGINE CI PIPELINE TIMEOUT ANALYZER PROTOTYPE")
    print("Phase Decomposition & Duration Regression on Simulated Build Telemetry")
    print("=" * 80)
    print(f"[*] Execution Timestamp: {start_time.isoformat()}")
    print(f"[*] Analyzing target workload of {num_runs} simulated CI build runs...")

    # Step 1: Collect / Generate CI Logs
    print("\n[Step 1/5] Ingesting simulated continuous integration build logs...")
    collector = JulesLogCollector(output_dir=log_dir, seed=seed)
    raw_manifest = collector.generate_synthetic_suite(num_runs=num_runs)
    print(f"[+] Successfully generated and stored {len(raw_manifest)} CI build run logs in '{log_dir}'.")

    # Step 2: Extract Phases using Regex Module
    print("\n[Step 2/5] Running regex isolation engine across logs...")
    extractor = LogPhaseExtractor()
    extracted_records: List[ExtractedPhases] = []

    for entry in raw_manifest:
        log_file = entry["log_file"]
        if os.path.exists(log_file):
            extracted = extractor.extract_from_file(log_file)
            extracted_records.append(extracted)

    df_extracted = pd.DataFrame([r.to_dict() for r in extracted_records])
    # Normalize aliases
    if "phase_compile_sec" not in df_extracted.columns and "compile_sec" in df_extracted.columns:
        df_extracted["phase_compile_sec"] = df_extracted["compile_sec"]
    if "phase_asset_cooking_sec" not in df_extracted.columns and "asset_cooking_sec" in df_extracted.columns:
        df_extracted["phase_asset_cooking_sec"] = df_extracted["asset_cooking_sec"]
    if "phase_lto_sec" not in df_extracted.columns and "lto_sec" in df_extracted.columns:
        df_extracted["phase_lto_sec"] = df_extracted["lto_sec"]
    if "phase_binary_io_sec" not in df_extracted.columns and "binary_io_sec" in df_extracted.columns:
        df_extracted["phase_binary_io_sec"] = df_extracted["binary_io_sec"]
    if "commit_loc_delta" not in df_extracted.columns and "commit_loc" in df_extracted.columns:
        df_extracted["commit_loc_delta"] = df_extracted["commit_loc"]
    if "asset_mod_size_mb" not in df_extracted.columns and "asset_mb" in df_extracted.columns:
        df_extracted["asset_mod_size_mb"] = df_extracted["asset_mb"]
    if "asset_files_modified" not in df_extracted.columns:
        df_extracted["asset_files_modified"] = (df_extracted["asset_mod_size_mb"] / 15.0).astype(int).clip(lower=1)
    if "dependency_depth_delta" not in df_extracted.columns:
        df_extracted["dependency_depth_delta"] = 0
    if "lto_enabled" not in df_extracted.columns:
        df_extracted["lto_enabled"] = True
    print(f"[+] Extracted structured phase telemetry for {len(df_extracted)} builds.")

    # Step 3: Train Predictive Models & Evaluate
    print("\n[Step 3/5] Fitting Random Forest duration regressor & evaluating feature importances...")
    predictor = TimeoutPredictor()
    evaluation = predictor.fit(df_extracted)
    print(f"[+] Model Evaluation: Regressor MAE = {evaluation.duration_mae_sec:.2f}s | Classifier Accuracy = {evaluation.accuracy * 100:.1f}%")
    print("    Feature Importances:")
    for feat, imp in evaluation.feature_importances.items():
        print(f"     - {feat:<24}: {imp * 100:.1f}%")

    # Step 4: Run Mitigation Recommendation Engine
    print("\n[Step 4/5] Synthesizing CI pipeline acceleration recommendations...")
    avg_compile = float(df_extracted["phase_compile_sec"].mean())
    avg_asset_cook = float(df_extracted["phase_asset_cooking_sec"].mean())
    avg_lto = float(df_extracted["phase_lto_sec"].mean())
    avg_binary_io = float(df_extracted["phase_binary_io_sec"].mean())
    avg_total_duration = float(df_extracted["total_duration_sec"].mean())
    timeout_count = int(df_extracted["is_timeout"].sum())
    timeout_percentage = round((timeout_count / len(df_extracted)) * 100.0, 2)

    phase_averages_dict = {
        "compile_sec": avg_compile,
        "asset_cooking_sec": avg_asset_cook,
        "lto_sec": avg_lto,
        "binary_io_sec": avg_binary_io,
        "total_duration_sec": avg_total_duration
    }

    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(df_extracted, phase_averages_dict)
    for rec in recommendations:
        print(f"[+] [{rec.priority}] {rec.title}")
        print(f"    Target: {rec.target_phase} | Estimated Runtime Reduction: -{rec.estimated_time_reduction_percent:.1f}%")

    # Step 5: Render Visual Degradation Matrix Dashboard
    print("\n[Step 5/5] Rendering 300 DPI multi-panel visual telemetry dashboard...")
    visualizer = DashboardVisualizer()
    visualizer.generate_dashboard(df_extracted, output_path=output_dashboard)
    print(f"[+] Saved high-resolution dashboard to: '{output_dashboard}'")

    # Aggregate final report
    avg_compile = float(df_extracted["phase_compile_sec"].mean())
    avg_asset_cook = float(df_extracted["phase_asset_cooking_sec"].mean())
    avg_lto = float(df_extracted["phase_lto_sec"].mean())
    avg_binary_io = float(df_extracted["phase_binary_io_sec"].mean())
    avg_total_duration = float(df_extracted["total_duration_sec"].mean())
    timeout_count = int(df_extracted["is_timeout"].sum())
    timeout_percentage = round((timeout_count / len(df_extracted)) * 100.0, 2)

    analysis_results = {
        "meta": {
            "title": "Game Engine CI Pipeline Timeout & Build Phase Analysis",
            "prototype_type": "Synthetic Build Telemetry Simulation (60 Mock Runs)",
            "analysis_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "total_runs_analyzed": len(df_extracted),
            "timeout_threshold_seconds": 1800.0
        },
        "aggregate_metrics": {
            "total_runs": len(df_extracted),
            "timeout_runs_count": timeout_count,
            "timeout_rate_percent": timeout_percentage,
            "mean_total_duration_sec": round(avg_total_duration, 2),
            "mean_total_duration_min": round(avg_total_duration / 60.0, 2),
            "phase_averages_sec": {
                "core_compilation": round(avg_compile, 2),
                "asset_cooking": round(avg_asset_cook, 2),
                "link_time_optimization": round(avg_lto, 2),
                "massive_binary_io": round(avg_binary_io, 2)
            },
            "phase_percentages": {
                "core_compilation": round(avg_compile / avg_total_duration * 100.0, 2),
                "asset_cooking": round(avg_asset_cook / avg_total_duration * 100.0, 2),
                "link_time_optimization": round(avg_lto / avg_total_duration * 100.0, 2),
                "massive_binary_io": round(avg_binary_io / avg_total_duration * 100.0, 2)
            }
        },
        "model_evaluation": evaluation.to_dict(),
        "mitigation_recommendations": [rec.to_dict() for rec in recommendations],
        "sample_run_predictions": [
            {
                "scenario": "Small Bugfix Commit (50 LOC, 0 MB Assets, LTO=On)",
                "prediction": predictor.predict_risk(commit_loc_delta=50, asset_mod_size_mb=0.0, asset_files_modified=0, lto_enabled=True)
            },
            {
                "scenario": "Major Texture Update (120 LOC, 850 MB Assets, LTO=On)",
                "prediction": predictor.predict_risk(commit_loc_delta=120, asset_mod_size_mb=850.0, asset_files_modified=45, lto_enabled=True)
            },
            {
                "scenario": "Massive Level Asset Import (300 LOC, 1750 MB Assets, LTO=On)",
                "prediction": predictor.predict_risk(commit_loc_delta=300, asset_mod_size_mb=1750.0, asset_files_modified=120, lto_enabled=True)
            }
        ],
        "artifacts_generated": [
            output_dashboard,
            output_json
        ]
    }

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(analysis_results, f, indent=2)

    print(f"[+] Analysis results JSON exported to: '{output_json}'")
    print("=" * 80)
    print("ANALYSIS PROTOTYPE EXECUTION SUCCESSFUL")
    print("=" * 80)

    return analysis_results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Game Engine CI Pipeline Timeout Analyzer Prototype")
    parser.add_argument("--runs", type=int, default=60, help="Number of CI build runs to analyze")
    parser.add_argument("--dashboard", type=str, default="timeout_trends_dashboard.png", help="Output dashboard PNG path")
    parser.add_argument("--json-out", type=str, default="timeout_analysis_results.json", help="Output results JSON path")
    parser.add_argument("--log-dir", type=str, default="data/synthetic_ci_logs", help="Directory storing raw logs")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--eval-loc", type=int, default=None, help="Evaluate a specific commit LOC")
    parser.add_argument("--eval-asset-mb", type=float, default=None, help="Evaluate a specific asset size in MB")

    args = parser.parse_args()

    if args.eval_loc is not None and args.eval_asset_mb is not None:
        predictor = TimeoutPredictor()
        res = predictor.predict_risk(
            commit_loc_delta=args.eval_loc,
            asset_mod_size_mb=args.eval_asset_mb,
            asset_files_modified=max(1, int(args.eval_asset_mb / 20)),
            lto_enabled=True
        )
        print(json.dumps(res, indent=2))
        sys.exit(0)

    run_full_analysis(
        num_runs=args.runs,
        output_dashboard=args.dashboard,
        output_json=args.json_out,
        log_dir=args.log_dir,
        seed=args.seed
    )
