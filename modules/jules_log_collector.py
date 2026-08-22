"""
Jules Log Collector & OSSGameBench CI Log Generator
Simulates and fetches GitHub Actions CI build logs for open-source game engines and interactive benchmarks.
"""

from __future__ import annotations

import os
import json
import random
import datetime
from typing import Any, Dict, List, Optional
import requests


class JulesLogCollector:
    """
    Collector and generator for continuous integration build logs representing
    OSSGameBench benchmark repositories (Godot Engine, OpenMW, Veloren).
    Supports GitHub Actions API ingestion as well as domain-accurate synthetic generation.
    """

    OSS_REPOSITORIES = [
        {"owner": "godotengine", "repo": "godot", "engine": "Godot C++", "build_system": "SConstruct"},
        {"owner": "OpenMW", "repo": "openmw", "engine": "OpenMW C++", "build_system": "CMake"},
        {"owner": "veloren", "repo": "veloren", "engine": "Veloren Rust", "build_system": "Cargo"},
        {"owner": "Revolutionary-Games", "repo": "Thrive", "engine": "Godot C#", "build_system": "SConstruct/MSBuild"}
    ]

    def __init__(self, output_dir: str = "data/synthetic_ci_logs", seed: int = 42) -> None:
        self.output_dir = output_dir
        self.seed = seed
        random.seed(seed)
        os.makedirs(self.output_dir, exist_ok=True)

    def fetch_github_actions_logs(
        self,
        owner: str,
        repo: str,
        token: Optional[str] = None,
        max_runs: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Attempts to query the GitHub Actions API for public workflow run logs.
        Falls back to synthesized domain logs if rate-limited or token is absent.
        """
        headers = {"Accept": "application/vnd.github.v3+json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        url = f"https://api.github.com/repos/{owner}/{repo}/actions/runs"
        try:
            response = requests.get(url, headers=headers, params={"per_page": max_runs}, timeout=5)
            if response.status_code == 200:
                data = response.json()
                runs = data.get("workflow_runs", [])
                results = []
                for run in runs:
                    results.append({
                        "run_id": run.get("id"),
                        "repo": f"{owner}/{repo}",
                        "commit_sha": run.get("head_sha", "unknown")[:8],
                        "status": run.get("status"),
                        "conclusion": run.get("conclusion"),
                        "created_at": run.get("created_at"),
                        "run_duration_sec": 1800 if run.get("conclusion") == "timed_out" else 900
                    })
                return results
        except Exception:
            pass  # Fall back to simulation

        return self.generate_synthetic_suite(num_runs=max_runs, repos=[f"{owner}/{repo}"])

    def generate_synthetic_suite(
        self,
        num_runs: int = 60,
        repos: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Generates realistic, timestamped CI log streams capturing:
        - Asset Cooking (Textures, Shaders, 3D Meshes, Audio)
        - Link Time Optimization (LTO, LTCG, ThinLTO)
        - Massive Binary I/O (Git LFS, Stripping, Artifact upload/download)
        - Commit metadata (LOC changed, asset delta MB, dependencies)
        """
        random.seed(self.seed)
        runs_data = []

        repo_choices = repos or [f"{r['owner']}/{r['repo']}" for r in self.OSS_REPOSITORIES]
        base_time = datetime.datetime(2026, 3, 1, 10, 0, 0, tzinfo=datetime.timezone.utc)

        for i in range(1, num_runs + 1):
            repo_name = random.choice(repo_choices)
            run_id = 100000 + i
            commit_sha = f"{random.randint(0x1000000, 0xFFFFFFF):07x}"
            timestamp = base_time + datetime.timedelta(hours=i * 3.5 + random.uniform(-1.0, 1.0))

            # Commit dynamics
            commit_loc_delta = int(random.expovariate(1 / 450) + 15)
            is_asset_heavy_commit = random.random() < 0.35
            is_lto_heavy_commit = random.random() < 0.40

            if is_asset_heavy_commit:
                asset_mod_size_mb = round(random.uniform(150.0, 1850.0), 2)
                asset_files_modified = random.randint(12, 140)
            else:
                asset_mod_size_mb = round(random.uniform(0.0, 45.0), 2)
                asset_files_modified = random.randint(0, 8)

            dependency_depth_delta = random.randint(0, 5)
            lto_enabled = is_lto_heavy_commit or (random.random() < 0.6)
            cache_hit_rate = round(random.uniform(0.05, 0.95), 3)

            # Phase durations in seconds
            # Base compilation
            base_compile_sec = 180 + (commit_loc_delta * 0.18) * (1.0 - cache_hit_rate * 0.6)
            
            # Asset cooking: heavy impact from asset_mod_size_mb
            if asset_mod_size_mb > 0:
                asset_cooking_sec = 45 + (asset_mod_size_mb * 0.92) * (1.0 - cache_hit_rate * 0.5)
            else:
                asset_cooking_sec = random.uniform(5.0, 20.0)

            # LTO phase: heavy linking time if LTO enabled
            if lto_enabled:
                lto_sec = 240 + (commit_loc_delta * 0.25) + random.uniform(50.0, 300.0)
            else:
                lto_sec = random.uniform(15.0, 40.0)

            # Massive Binary I/O: artifact packaging, Git LFS pull/push, debug symbols
            binary_io_sec = 35 + (asset_mod_size_mb * 0.25) + random.uniform(20.0, 120.0)

            total_duration_sec = base_compile_sec + asset_cooking_sec + lto_sec + binary_io_sec
            
            # Standard CI timeout threshold: 1800 seconds (30 minutes)
            timeout_threshold_sec = 1800.0
            is_timeout = total_duration_sec >= timeout_threshold_sec

            if is_timeout:
                status = "failure"
                conclusion = "timed_out"
                effective_duration_sec = timeout_threshold_sec
            else:
                status = "completed"
                conclusion = "success" if random.random() > 0.08 else "failure"
                effective_duration_sec = total_duration_sec

            # Construct simulated raw log text
            log_text = self._build_raw_log_stream(
                repo=repo_name,
                commit_sha=commit_sha,
                timestamp=timestamp,
                commit_loc=commit_loc_delta,
                asset_mb=asset_mod_size_mb,
                asset_count=asset_files_modified,
                lto_enabled=lto_enabled,
                cache_hit=cache_hit_rate,
                cooking_sec=asset_cooking_sec,
                lto_sec=lto_sec,
                binary_io_sec=binary_io_sec,
                compile_sec=base_compile_sec,
                is_timeout=is_timeout
            )

            # Save individual log file
            log_filename = f"ci_run_{run_id}_{commit_sha}.log"
            log_filepath = os.path.join(self.output_dir, log_filename)
            with open(log_filepath, "w", encoding="utf-8") as f:
                f.write(log_text)

            run_entry = {
                "run_id": run_id,
                "repo": repo_name,
                "commit_sha": commit_sha,
                "timestamp": timestamp.isoformat(),
                "log_file": log_filepath,
                "commit_loc_delta": commit_loc_delta,
                "asset_mod_size_mb": asset_mod_size_mb,
                "asset_files_modified": asset_files_modified,
                "dependency_depth_delta": dependency_depth_delta,
                "lto_enabled": lto_enabled,
                "cache_hit_rate": cache_hit_rate,
                "phase_asset_cooking_sec": round(asset_cooking_sec, 2),
                "phase_lto_sec": round(lto_sec, 2),
                "phase_binary_io_sec": round(binary_io_sec, 2),
                "phase_compile_sec": round(base_compile_sec, 2),
                "total_duration_sec": round(total_duration_sec, 2),
                "effective_duration_sec": round(effective_duration_sec, 2),
                "is_timeout": is_timeout,
                "status": status,
                "conclusion": conclusion
            }
            runs_data.append(run_entry)

        # Save metadata index
        manifest_path = os.path.join(self.output_dir, "runs_manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(runs_data, f, indent=2)

        return runs_data

    def _build_raw_log_stream(
        self,
        repo: str,
        commit_sha: str,
        timestamp: datetime.datetime,
        commit_loc: int,
        asset_mb: float,
        asset_count: int,
        lto_enabled: bool,
        cache_hit: float,
        cooking_sec: float,
        lto_sec: float,
        binary_io_sec: float,
        compile_sec: float,
        is_timeout: bool
    ) -> str:
        """Constructs synthetic log text matching GitHub Actions Runner and compiler outputs."""
        lines = []
        cur_time = timestamp

        def ts() -> str:
            return cur_time.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        lines.append(f"{ts()} ##[group]Operating System & Runner Environment")
        lines.append(f"{ts()} Runner: GitHub-Hosted Runner (Ubuntu 24.04 LTS, 4 vCPU, 16GB RAM)")
        lines.append(f"{ts()} Target Repository: {repo} @ commit {commit_sha}")
        lines.append(f"{ts()} Modified Lines of Code: {commit_loc}")
        lines.append(f"{ts()} Modified Binary Assets: {asset_count} files ({asset_mb:.2f} MB)")
        lines.append(f"{ts()} Compiler Cache Hit Rate: {cache_hit * 100:.1f}%")
        lines.append(f"{ts()} ##[endgroup]")

        # Binary I/O: Git LFS fetch
        cur_time += datetime.timedelta(seconds=binary_io_sec * 0.3)
        lines.append(f"{ts()} ##[group]Step 1: Git LFS Smudge and Asset Ingestion")
        lines.append(f"{ts()} git-lfs filter-process: Fetching {asset_count} LFS objects ({asset_mb:.2f} MB)")
        lines.append(f"{ts()} Git LFS: Downloading large binary assets payload: {asset_mb:.2f} MB complete.")
        lines.append(f"{ts()} ##[endgroup]")

        # Compilation phase
        cur_time += datetime.timedelta(seconds=compile_sec)
        lines.append(f"{ts()} ##[group]Step 2: Core Source Compilation")
        lines.append(f"{ts()} [CXX] Compiling engine core and subsystem targets...")
        lines.append(f"{ts()} ccache/sccache status: hit rate {cache_hit * 100:.1f}%, compiling remaining {commit_loc} LOC")
        lines.append(f"{ts()} [CXX_BUILD] Core compilation completed in {compile_sec:.2f}s")
        lines.append(f"{ts()} ##[endgroup]")

        # Asset Cooking Phase
        cur_time += datetime.timedelta(seconds=cooking_sec)
        lines.append(f"{ts()} ##[group]Step 3: Asset Cooking & Pipeline Baking")
        lines.append(f"{ts()} [ASSET_BAKE] Starting asset cooking pipeline...")
        lines.append(f"{ts()} godot --headless --import: Importing {asset_count} assets into Derived Data Cache")
        lines.append(f"{ts()} glslangValidator -V --target-env spirv1.5: Compiling shader kernels and caching SPIR-V bytecode")
        lines.append(f"{ts()} etcpack/astcenc: Compiling texture compression and generating Texture2DArray mipmaps")
        lines.append(f"{ts()} baking navmesh: Generating 3D scene physics and spatial audio impulse responses")
        lines.append(f"{ts()} [ASSET_BAKE] Asset cooking phase completed in {cooking_sec:.2f}s")
        lines.append(f"{ts()} ##[endgroup]")

        # Link Time Optimization (LTO) Phase
        cur_time += datetime.timedelta(seconds=lto_sec)
        lines.append(f"{ts()} ##[group]Step 4: Link Time Optimization & Monolithic Binary Generation")
        if lto_enabled:
            lines.append(f"{ts()} [LTO_PHASE] Starting Whole Program Analysis & LTO Code Generation")
            lines.append(f"{ts()} lto-wrapper: Running LTO optimization pass across 1,420 translation units")
            lines.append(f"{ts()} LLVM ThinLTO code generation: Merging cross-module symbol callgraphs")
            lines.append(f"{ts()} gold linker / lld: Linking target executable monolithic binary")
            lines.append(f"{ts()} [LTO_PHASE] LTO and whole-program linking completed in {lto_sec:.2f}s")
        else:
            lines.append(f"{ts()} [LINK_PHASE] Standard debug incremental link (LTO disabled)")
            lines.append(f"{ts()} gold linker: Linking debug binaries completed in {lto_sec:.2f}s")
        lines.append(f"{ts()} ##[endgroup]")

        # Final Binary I/O & Artifact Upload
        cur_time += datetime.timedelta(seconds=binary_io_sec * 0.7)
        lines.append(f"{ts()} ##[group]Step 5: Debug Symbol Stripping & Artifact Packaging")
        lines.append(f"{ts()} strip --strip-debug: Stripping unneeded symbols from release binaries")
        lines.append(f"{ts()} tar -zcvf: Compressing build artifacts and export templates")
        lines.append(f"{ts()} Uploading artifact ossgamebench-binaries.tar.gz ({asset_mb + 250:.2f} MB)")
        lines.append(f"{ts()} Transferring binary payload to GitHub Actions storage")
        lines.append(f"{ts()} [BINARY_IO] Packaging and artifact transfer completed in {binary_io_sec:.2f}s")
        lines.append(f"{ts()} ##[endgroup]")

        if is_timeout:
            lines.append(f"{ts()} ##[error]The job running on runner Hosted Agent has exceeded the maximum execution time of 30 minutes (1800s).")
            lines.append(f"{ts()} ##[error]Build timeout occurred! Canceling remaining job steps.")

        return "\n".join(lines)
