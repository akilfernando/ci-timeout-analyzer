"""
Comprehensive Test Suite for CI Pipeline Timeout Analyzer
Tests:
- Jules Log Collector (generation & format)
- Log Phase Extractor (Regex matching for Asset Cooking, LTO, Binary I/O)
- Predictive Model (Heuristic & ML training, inference, feature importance)
- Recommendation Engine (Rule-based mitigation generation)
- Visualizer (4-panel matrix generation)
- End-to-End Orchestrator Execution
"""

import os
import shutil
import tempfile
import unittest
import pandas as pd

from modules.jules_log_collector import JulesLogCollector
from modules.log_phase_extractor import LogPhaseExtractor, ExtractedPhases
from modules.predictive_model import TimeoutPredictor
from modules.recommendation_engine import RecommendationEngine
from modules.visualizer import DashboardVisualizer
from run_analyzer import run_full_analysis


class TestCITimeoutAnalyzer(unittest.TestCase):

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp(prefix="ci_test_")
        self.log_dir = os.path.join(self.temp_dir, "logs")

    def tearDown(self) -> None:
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_jules_log_collector_generation(self) -> None:
        """Test synthetic log generation for game engine CI pipelines."""
        collector = JulesLogCollector(output_dir=self.log_dir, seed=123)
        runs = collector.generate_synthetic_suite(num_runs=5)

        self.assertEqual(len(runs), 5)
        for r in runs:
            self.assertIn("run_id", r)
            self.assertIn("repo", r)
            self.assertIn("commit_loc_delta", r)
            self.assertIn("asset_mod_size_mb", r)
            self.assertTrue(os.path.exists(r["log_file"]))

    def test_log_phase_extractor_regex(self) -> None:
        """Test regex extraction of domain phases: Asset Cooking, LTO, Binary I/O."""
        sample_log = (
            "2026-03-01T10:00:00.000Z Target Repository: godotengine/godot @ commit a1b2c3d\n"
            "2026-03-01T10:00:01.000Z Modified Lines of Code: 250\n"
            "2026-03-01T10:00:02.000Z Modified Binary Assets: 15 files (450.0 MB)\n"
            "2026-03-01T10:00:03.000Z Compiler Cache Hit Rate: 45.0%\n"
            "2026-03-01T10:00:05.000Z ##[group]Step 1: Git LFS Smudge and Asset Ingestion\n"
            "2026-03-01T10:00:06.000Z git-lfs filter-process: Fetching 15 LFS objects (450.0 MB)\n"
            "2026-03-01T10:00:10.000Z ##[group]Step 3: Asset Cooking & Pipeline Baking\n"
            "2026-03-01T10:00:11.000Z godot --headless --import: Importing 15 assets into Derived Data Cache\n"
            "2026-03-01T10:00:12.000Z glslangValidator -V --target-env spirv1.5: Compiling shader kernels\n"
            "2026-03-01T10:00:13.000Z etcpack/astcenc: Compiling texture compression\n"
            "2026-03-01T10:00:14.000Z Asset cooking phase completed in 320.50s\n"
            "2026-03-01T10:00:15.000Z ##[group]Step 4: Link Time Optimization\n"
            "2026-03-01T10:00:16.000Z lto-wrapper: Running LTO optimization pass\n"
            "2026-03-01T10:00:17.000Z LLVM ThinLTO code generation: Merging cross-module symbol callgraphs\n"
            "2026-03-01T10:00:18.000Z LTO and whole-program linking completed in 410.20s\n"
            "2026-03-01T10:00:19.000Z ##[group]Step 5: Artifact Packaging\n"
            "2026-03-01T10:00:20.000Z strip --strip-debug: Stripping unneeded symbols\n"
            "2026-03-01T10:00:21.000Z tar -zcvf: Compressing build artifacts\n"
            "2026-03-01T10:00:22.000Z ##[error]Build timeout occurred!\n"
        )

        extractor = LogPhaseExtractor()
        res = extractor.extract_from_log_text(sample_log)

        self.assertEqual(res.repo, "godotengine/godot")
        self.assertEqual(res.commit_sha, "a1b2c3d")
        self.assertEqual(res.commit_loc, 250)
        self.assertEqual(res.asset_mb, 450.0)
        self.assertEqual(res.asset_cooking_sec, 320.50)
        self.assertEqual(res.lto_sec, 410.20)
        self.assertTrue(res.is_timeout)
        self.assertGreater(len(res.matched_asset_patterns), 0)
        self.assertGreater(len(res.matched_lto_patterns), 0)
        self.assertGreater(len(res.matched_io_patterns), 0)

    def test_predictive_model_fit_and_inference(self) -> None:
        """Test model training and risk classification."""
        collector = JulesLogCollector(output_dir=self.log_dir, seed=42)
        runs = collector.generate_synthetic_suite(num_runs=30)
        df = pd.DataFrame(runs)

        predictor = TimeoutPredictor(timeout_threshold_sec=1800.0)
        evaluation = predictor.fit(df)

        self.assertIsNotNone(evaluation)
        self.assertGreaterEqual(evaluation.accuracy, 0.70)
        self.assertGreater(len(evaluation.feature_importances), 0)

        # Risk inference test
        low_risk = predictor.predict_risk(commit_loc_delta=20, asset_mod_size_mb=0.0, asset_files_modified=0)
        self.assertIn(low_risk["risk_tier"], ["LOW", "MODERATE"])

        high_risk = predictor.predict_risk(commit_loc_delta=500, asset_mod_size_mb=1800.0, asset_files_modified=90)
        self.assertIn(high_risk["risk_tier"], ["ELEVATED", "CRITICAL"])
        self.assertGreater(high_risk["timeout_probability"], 0.40)

    def test_recommendation_engine(self) -> None:
        """Test automated mitigation recommendations generation."""
        recommender = RecommendationEngine()
        fake_df = pd.DataFrame([
            {"is_timeout": True, "total_duration_sec": 2000.0} for _ in range(10)
        ])
        phase_averages = {
            "asset_cooking_sec": 650.0,
            "lto_sec": 500.0,
            "binary_io_sec": 250.0,
            "total_duration_sec": 2000.0
        }
        recs = recommender.generate_recommendations(fake_df, phase_averages)
        self.assertGreaterEqual(len(recs), 3)

        rec_phases = [r.target_phase for r in recs]
        self.assertIn("Asset Cooking", rec_phases)
        self.assertIn("Link Time Optimization", rec_phases)
        self.assertIn("Massive Binary I/O", rec_phases)

    def test_visualizer_dashboard_generation(self) -> None:
        """Test dashboard rendering output."""
        collector = JulesLogCollector(output_dir=self.log_dir, seed=42)
        runs = collector.generate_synthetic_suite(num_runs=15)
        df = pd.DataFrame(runs)

        vis = DashboardVisualizer()
        out_png = os.path.join(self.temp_dir, "test_dashboard.png")
        generated_path = vis.generate_dashboard(runs_df=df, output_path=out_png)

        self.assertTrue(os.path.exists(generated_path))
        self.assertGreater(os.path.getsize(generated_path), 50000)

    def test_end_to_end_orchestration(self) -> None:
        """Test run_full_analysis complete workflow."""
        out_png = os.path.join(self.temp_dir, "test_end_to_end.png")
        out_json = os.path.join(self.temp_dir, "test_end_to_end.json")

        results = run_full_analysis(
            num_runs=20,
            output_dashboard=out_png,
            output_json=out_json,
            log_dir=self.log_dir,
            seed=99
        )

        self.assertTrue(os.path.exists(out_png))
        self.assertTrue(os.path.exists(out_json))
        self.assertEqual(results["aggregate_metrics"]["total_runs"], 20)
        self.assertIn("model_evaluation", results)
        self.assertIn("mitigation_recommendations", results)


if __name__ == "__main__":
    unittest.main()
