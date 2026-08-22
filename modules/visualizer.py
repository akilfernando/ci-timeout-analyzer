"""
Visualizer Module - Multi-Panel Degradation Matrix
Generates publication-quality visual dashboard matrix 'timeout_trends_dashboard.png'
visualizing CI pipeline build time degradation trends, phase bottlenecks, and timeout risks.
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd


class DashboardVisualizer:
    """
    Renders high-density multi-metric dashboard matrices for CI pipeline performance analytics.
    """

    def __init__(self, style: str = "seaborn-v0_8-whitegrid") -> None:
        try:
            plt.style.use(style)
        except Exception:
            plt.style.use("default")

    def generate_dashboard(
        self,
        runs_df: pd.DataFrame,
        output_path: str = "timeout_trends_dashboard.png",
        timeout_threshold_sec: float = 1800.0
    ) -> str:
        """
        Renders a 4-panel visual dashboard matrix illustrating:
        Panel 1: Build Phase Time Breakdown & Trend (Stacked Area/Bar)
        Panel 2: Asset Delta vs Build Duration Scatter (with Timeout Threshold)
        Panel 3: Predictive Timeout Probability vs Commit Size Risk Curve
        Panel 4: Bottleneck Breakdown & Estimated Cache Mitigation Impact
        """
        df = runs_df.sort_values(by="run_id").reset_index(drop=True).copy()

        # Normalize column aliases
        if "phase_compile_sec" not in df.columns and "compile_sec" in df.columns:
            df["phase_compile_sec"] = df["compile_sec"]
        if "phase_asset_cooking_sec" not in df.columns and "asset_cooking_sec" in df.columns:
            df["phase_asset_cooking_sec"] = df["asset_cooking_sec"]
        if "phase_lto_sec" not in df.columns and "lto_sec" in df.columns:
            df["phase_lto_sec"] = df["lto_sec"]
        if "phase_binary_io_sec" not in df.columns and "binary_io_sec" in df.columns:
            df["phase_binary_io_sec"] = df["binary_io_sec"]

        fig, axs = plt.subplots(2, 2, figsize=(18, 12), dpi=300)
        fig.suptitle(
            "Game Engine Continuous Integration Build Duration & Phase Degradation Analysis\n"
            "Prototype Simulation (60 Mock Game CI Builds with Phase Decomposition)",
            fontsize=16,
            fontweight="bold",
            y=0.98
        )

        build_indices = np.arange(1, len(df) + 1)

        # ----------------------------------------------------
        # Panel 1: Stacked Phase Duration Over CI Builds
        # ----------------------------------------------------
        ax1 = axs[0, 0]
        p_compile = df["phase_compile_sec"] / 60.0
        p_cook = df["phase_asset_cooking_sec"] / 60.0
        p_lto = df["phase_lto_sec"] / 60.0
        p_io = df["phase_binary_io_sec"] / 60.0

        ax1.stackplot(
            build_indices,
            p_compile,
            p_cook,
            p_lto,
            p_io,
            labels=["Core Compilation", "Asset Cooking (Bake)", "Link Time Opt (LTO)", "Binary I/O & Artifacts"],
            colors=["#2b5c8f", "#d95f02", "#7570b3", "#1b9e77"],
            alpha=0.85
        )
        ax1.axhline(
            timeout_threshold_sec / 60.0,
            color="#d62728",
            linestyle="--",
            linewidth=2,
            label=f"CI Timeout Threshold ({int(timeout_threshold_sec/60)} min)"
        )
        
        # Mark timeout incidents
        timeout_mask = df["is_timeout"]
        if timeout_mask.any():
            ax1.scatter(
                build_indices[timeout_mask],
                (df.loc[timeout_mask, "total_duration_sec"] / 60.0),
                color="#b2182b",
                edgecolors="black",
                s=70,
                zorder=5,
                label=f"Timeout Breaches (N={timeout_mask.sum()})"
            )

        ax1.set_title("1. Build Phase Execution Composition Over Time", fontsize=12, fontweight="bold", pad=8)
        ax1.set_xlabel("Sequential CI Build Run Index", fontsize=10)
        ax1.set_ylabel("Execution Duration (Minutes)", fontsize=10)
        ax1.legend(loc="upper left", framealpha=0.9, fontsize=9)
        ax1.set_xlim(1, len(df))
        ax1.set_ylim(0, max(45, (df["total_duration_sec"].max() / 60.0) * 1.15))
        ax1.grid(True, linestyle=":", alpha=0.6)

        # ----------------------------------------------------
        # Panel 2: Asset Modification Size vs Total Duration
        # ----------------------------------------------------
        ax2 = axs[0, 1]
        
        scatter = ax2.scatter(
            df["asset_mod_size_mb"],
            df["total_duration_sec"] / 60.0,
            s=np.clip(df["commit_loc_delta"] / 5.0, 30, 400),
            c=df["is_timeout"].map({True: "#d73027", False: "#4575b4"}),
            alpha=0.75,
            edgecolors="black",
            linewidth=0.8
        )
        
        # Linear regression trendline
        if len(df) > 1:
            z = np.polyfit(df["asset_mod_size_mb"], df["total_duration_sec"] / 60.0, 1)
            p = np.poly1d(z)
            x_line = np.linspace(df["asset_mod_size_mb"].min(), df["asset_mod_size_mb"].max(), 100)
            ax2.plot(x_line, p(x_line), color="#333333", linestyle="-.", linewidth=1.8, label=f"Trend Slope (+{z[0]*100:.2f} min/100MB)")

        ax2.axhline(
            timeout_threshold_sec / 60.0,
            color="#d62728",
            linestyle="--",
            linewidth=2,
            label="30-min Hard Timeout Limit"
        )
        
        ax2.set_title("2. Impact of Asset Modification Size on Duration (Bubble Size = Commit LOC)", fontsize=12, fontweight="bold", pad=8)
        ax2.set_xlabel("Modified Binary Assets (Megabytes)", fontsize=10)
        ax2.set_ylabel("Build Duration (Minutes)", fontsize=10)
        ax2.legend(loc="upper left", framealpha=0.9, fontsize=9)
        ax2.grid(True, linestyle=":", alpha=0.6)

        # ----------------------------------------------------
        # Panel 3: Timeout Probability Curve by Risk Category
        # ----------------------------------------------------
        ax3 = axs[1, 0]
        
        # Sort by asset size to display smooth risk transition
        sorted_by_asset = df.sort_values(by="asset_mod_size_mb").reset_index(drop=True)
        
        # Compute heuristic/ML probabilities for plot
        prob_values = []
        for _, row in sorted_by_asset.iterrows():
            loc = row.get("commit_loc_delta", 100)
            asset_mb = row.get("asset_mod_size_mb", 0)
            lto = row.get("lto_enabled", True)
            cache = row.get("cache_hit_rate", 0.4)
            # Heuristic calculation
            t_expected = 180 + (loc * 0.18) * (1 - cache * 0.6) + (45 + asset_mb * 0.92) * (1 - cache * 0.5) + (390 if lto else 25) + 35 + asset_mb * 0.25 + 60
            z_score = (t_expected - 1680.0) / 180.0
            prob = 1.0 / (1.0 + np.exp(-np.clip(z_score, -20.0, 20.0)))
            prob_values.append(prob)

        prob_series = pd.Series(prob_values)
        ax3.plot(sorted_by_asset["asset_mod_size_mb"], prob_series * 100.0, color="#7a0177", linewidth=2.5, label="Predictive Risk Curve")
        
        # Shaded risk tiers
        ax3.axhspan(0, 20, color="#1a9850", alpha=0.15, label="Low Risk (0-20%)")
        ax3.axhspan(20, 50, color="#fee08b", alpha=0.20, label="Moderate Risk (20-50%)")
        ax3.axhspan(50, 75, color="#f46d43", alpha=0.25, label="Elevated Risk (50-75%)")
        ax3.axhspan(75, 100, color="#d73027", alpha=0.30, label="Critical Timeout Risk (75-100%)")

        ax3.set_title("3. Predictive CI Timeout Probability vs Binary Asset Load", fontsize=12, fontweight="bold", pad=8)
        ax3.set_xlabel("Asset Modification Delta (MB)", fontsize=10)
        ax3.set_ylabel("Predicted Timeout Probability (%)", fontsize=10)
        ax3.set_ylim(0, 105)
        ax3.legend(loc="upper left", framealpha=0.9, fontsize=9)
        ax3.grid(True, linestyle=":", alpha=0.6)

        # ----------------------------------------------------
        # Panel 4: Mitigation Strategy Impact Comparison
        # ----------------------------------------------------
        ax4 = axs[1, 1]

        phases = ["Core Compile", "Asset Cooking", "Link Time Opt", "Binary I/O", "Total Average"]
        avg_compile = df["phase_compile_sec"].mean() / 60.0
        avg_cook = df["phase_asset_cooking_sec"].mean() / 60.0
        avg_lto = df["phase_lto_sec"].mean() / 60.0
        avg_io = df["phase_binary_io_sec"].mean() / 60.0
        avg_total = df["total_duration_sec"].mean() / 60.0

        baseline_times = [avg_compile, avg_cook, avg_lto, avg_io, avg_total]
        
        # Simulated mitigations:
        # sccache compile (-40%), DDC asset cache (-55%), ThinLTO (-42%), Zstd/LFS (-38%)
        mitigated_compile = avg_compile * (1.0 - 0.40)
        mitigated_cook = avg_cook * (1.0 - 0.55)
        mitigated_lto = avg_lto * (1.0 - 0.42)
        mitigated_io = avg_io * (1.0 - 0.38)
        mitigated_total = mitigated_compile + mitigated_cook + mitigated_lto + mitigated_io

        mitigated_times = [mitigated_compile, mitigated_cook, mitigated_lto, mitigated_io, mitigated_total]

        x_bar = np.arange(len(phases))
        bar_width = 0.35

        rects1 = ax4.bar(x_bar - bar_width/2, baseline_times, bar_width, label="Baseline (Current CI)", color="#e41a1c", alpha=0.8)
        rects2 = ax4.bar(x_bar + bar_width/2, mitigated_times, bar_width, label="Mitigated (With Binary Caching)", color="#377eb8", alpha=0.85)

        # Add percentage saving labels
        for i, (b, m) in enumerate(zip(baseline_times, mitigated_times)):
            saving = ((b - m) / b) * 100.0
            ax4.text(
                x_bar[i],
                max(b, m) + 0.6,
                f"-{saving:.1f}%",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
                color="#006d2c"
            )

        ax4.axhline(
            timeout_threshold_sec / 60.0,
            color="#d62728",
            linestyle="--",
            linewidth=1.8,
            label="30-min Timeout Threshold"
        )

        ax4.set_title("4. Estimated CI Acceleration via Binary Caching Strategies", fontsize=12, fontweight="bold", pad=8)
        ax4.set_xticks(x_bar)
        ax4.set_xticklabels(phases, fontsize=9.5)
        ax4.set_ylabel("Duration (Minutes)", fontsize=10)
        ax4.legend(loc="upper left", framealpha=0.9, fontsize=9)
        ax4.grid(True, linestyle=":", alpha=0.6)
        ax4.set_ylim(0, max(baseline_times) * 1.25)

        plt.tight_layout(rect=[0, 0.03, 1, 0.95])
        
        # Save output image
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close(fig)

        return output_path
