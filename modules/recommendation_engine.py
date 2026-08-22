"""
Mitigation Recommendation Engine
Generates automated mitigation recommendations and actionable binary caching strategies
for game development CI pipelines based on detected phase bottlenecks.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List
import pandas as pd


@dataclass
class MitigationStrategy:
    strategy_id: str
    target_phase: str
    priority: str
    title: str
    summary: str
    estimated_time_reduction_percent: float
    implementation_actions: List[str]
    config_snippet: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RecommendationEngine:
    """
    Analyzes CI run metrics and generates tailored, domain-specific binary caching
    and compiler optimization recommendations.
    """

    def generate_recommendations(
        self,
        runs_df: pd.DataFrame,
        phase_averages: Dict[str, float]
    ) -> List[MitigationStrategy]:
        """
        Analyzes the telemetry of CI runs and generates prioritized mitigation strategies.
        """
        recommendations: List[MitigationStrategy] = []

        asset_cooking_avg = phase_averages.get("asset_cooking_sec", 0.0)
        lto_avg = phase_averages.get("lto_sec", 0.0)
        binary_io_avg = phase_averages.get("binary_io_sec", 0.0)
        total_avg = phase_averages.get("total_duration_sec", 1.0)
        timeout_rate = float((runs_df["is_timeout"].sum() / len(runs_df)) * 100.0) if len(runs_df) > 0 else 0.0

        # 1. Asset Cooking Bottleneck Recommendation
        if (asset_cooking_avg / total_avg) > 0.25 or asset_cooking_avg > 250.0:
            recommendations.append(
                MitigationStrategy(
                    strategy_id="REC-ASSET-01",
                    target_phase="Asset Cooking",
                    priority="P0 (CRITICAL)" if timeout_rate > 20 else "P1 (HIGH)",
                    title="Implement Distributed Derived Data Cache (DDC) & Content-Addressed Pre-baking",
                    summary=(
                        f"Asset cooking accounts for {asset_cooking_avg:.1f}s ({asset_cooking_avg / total_avg * 100:.1f}%) "
                        "of build time on average. Heavy texture compression (ASTC/ETC2) and shader compilation "
                        "exhaust runner CPU budgets when raw asset hashes change."
                    ),
                    estimated_time_reduction_percent=55.0,
                    implementation_actions=[
                        "Mount persistent or S3/GCS-backed Derived Data Cache (.godot/imported or OSG cache) keyed by asset SHA-256.",
                        "Enforce ASTC texture compression fast-pass (--astc-quality=fast) in non-release CI matrix jobs.",
                        "Parallelize shader SPIR-V byte-code compilation using jobserver or multi-threaded worker pools.",
                        "Implement Git pre-commit content hashing to skip re-cooking unmodified mesh LODs."
                    ],
                    config_snippet=(
                        "# GitHub Actions Step: Restore Derived Data Cache\n"
                        "- name: Cache Imported Engine Assets\n"
                        "  uses: actions/cache@v4\n"
                        "  with:\n"
                        "    path: .godot/imported\n"
                        "    key: ${{ runner.os }}-assets-${{ hashFiles('assets/**', 'scenes/**') }}\n"
                        "    restore-keys: |\n"
                        "      ${{ runner.os }}-assets-"
                    )
                )
            )

        # 2. Link Time Optimization (LTO) Recommendation
        if (lto_avg / total_avg) > 0.20 or lto_avg > 300.0:
            recommendations.append(
                MitigationStrategy(
                    strategy_id="REC-LTO-02",
                    target_phase="Link Time Optimization",
                    priority="P0 (CRITICAL)" if lto_avg > 400.0 else "P1 (HIGH)",
                    title="Migrate to LLVM ThinLTO with Distributed Object Caching (sccache)",
                    summary=(
                        f"LTO whole-program optimization and code generation consumes {lto_avg:.1f}s "
                        f"({lto_avg / total_avg * 100:.1f}%) per build. Monolithic gold/lld linking blocks runner memory."
                    ),
                    estimated_time_reduction_percent=42.0,
                    implementation_actions=[
                        "Replace monolithic Full LTO (-flto=full) with LLVM ThinLTO (-flto=thin=16) for parallel partition codegen.",
                        "Enable split DWARF debug info (-gsplit-dwarf) to decouple massive symbol linking from executable generation.",
                        "Configure sccache with cloud storage (GCS/S3) for distributed C++/Rust translation unit caching.",
                        "Disable LTO on PR validation builds and enable only on scheduled nightly/release publishing runs."
                    ],
                    config_snippet=(
                        "# SConstruct / CMake Compiler Flags for CI\n"
                        "if env['CI']:\n"
                        "    env.Append(CCFLAGS=['-flto=thin', '-gsplit-dwarf'])\n"
                        "    env.Append(LINKFLAGS=['-fuse-ld=lld', '-Wl,--thinlto-jobs=16'])\n"
                        "    env['CCACHE'] = 'sccache'"
                    )
                )
            )

        # 3. Massive Binary I/O Recommendation
        if (binary_io_avg / total_avg) > 0.12 or binary_io_avg > 150.0:
            recommendations.append(
                MitigationStrategy(
                    strategy_id="REC-IO-03",
                    target_phase="Massive Binary I/O",
                    priority="P1 (HIGH)",
                    title="Enable Git LFS Sparse Smudging & Multi-Threaded Zstd Compression",
                    summary=(
                        f"Binary synchronization, artifact upload, and debug symbol stripping take {binary_io_avg:.1f}s "
                        f"({binary_io_avg / total_avg * 100:.1f}%) on average across game engine artifacts."
                    ),
                    estimated_time_reduction_percent=38.0,
                    implementation_actions=[
                        "Configure Git LFS to skip smudging high-resolution 4K/8K source textures during headless CI runs.",
                        "Utilize multi-threaded Zstandard compression (`zstd -T0 -3`) instead of gzip (`tar -zcvf`) for artifact archiving.",
                        "Employ `llvm-strip --strip-unneeded` and store symbols in dedicated Symbol Server rather than bundle zip.",
                        "Leverage GitHub Actions GHA Cache v4 with 10GB runner tiering."
                    ],
                    config_snippet=(
                        "# Sparse LFS Pull Step\n"
                        "- name: Selective Git LFS Checkout\n"
                        "  run: |\n"
                        "    git lfs install --skip-smudge\n"
                        "    git lfs pull --include=\"assets/core/**\" --exclude=\"assets/raw_4k/**\"\n"
                        "    tar --use-compress-program=\"zstd -T0 -3\" -cf artifacts.tar.zst bin/"
                    )
                )
            )

        # 4. Predictive Scheduler & Elastic Routing
        recommendations.append(
            MitigationStrategy(
                strategy_id="REC-SCHED-04",
                target_phase="CI Pipeline Scheduling",
                priority="P1 (HIGH)",
                title="Integrate Predictive Timeout Classifier into GitHub Actions Dispatch",
                summary=(
                    f"CI timeout rate currently stands at {timeout_rate:.1f}%. "
                    "Pre-evaluating commit metadata (LOC delta and asset modification size) prevents pipeline timeouts."
                ),
                estimated_time_reduction_percent=60.0,
                implementation_actions=[
                    "Run lightweight pre-flight commit scoring job (under 10 seconds) before initiating heavy matrix builds.",
                    "If commit timeout probability > 0.50, dynamically re-route build to 32-core high-memory runner with warm NVMe.",
                    "Automatically partition asset cooking and code compilation into parallel asynchronous matrix jobs."
                ],
                config_snippet=(
                    "# Dynamic Runner Routing Matrix\n"
                    "- name: Evaluate Commit Timeout Risk\n"
                    "  id: risk_eval\n"
                    "  run: python run_analyzer.py --eval-commit ${{ github.sha }}\n"
                    "- name: Dispatch to High-Memory Runner\n"
                    "  if: steps.risk_eval.outputs.risk_tier == 'CRITICAL'\n"
                    "  runs-on: [self-hosted, nvme-highmem, 32core]"
                )
            )
        )

        return recommendations
