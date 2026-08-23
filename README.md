# Game Engine CI Pipeline Timeout & Build Phase Analyzer

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](https://python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An exploratory Python prototype developed by **Akil Fernando** investigating continuous integration build telemetry decomposition, bottleneck isolation, and predictive timeout modeling for game development pipelines.

---

> [!NOTE]
> **Exploratory Prototype & Synthetic Data Disclosure**
> This repository is an engineering prototype and architectural demonstration. The build logs, commit streams, and timing numbers included in `data/synthetic_ci_logs/` and `timeout_analysis_results.json` are **synthetically generated fixtures** designed to simulate game engine CI characteristics (multi-gigabyte binary assets, Whole-Program Link-Time Optimization, and headless baking). They demonstrate pipeline algorithms and telemetry analysis rather than empirical measurements of production studios.

---

## 1. Motivation

Continuous Integration (CI) pipelines in video game development face structural challenges that differ significantly from standard enterprise web software:

1. **Massive Binary Asset Overhead**: Game projects manage large textures, audio banks, and 3D meshes via Git LFS. Asset importing, compression (e.g., ASTC/ETC2), and baking pipelines frequently dominate total CI runtime.
2. **Heavy Link-Time Optimization (LTO)**: Monolithic C++/Rust/C# game engines require extensive whole-program optimization during release packaging, often causing pipeline timeouts on standard runners.
3. **Pipeline Non-Linearity**: Build durations scale non-linearly with asset modifications and compiler optimization passes, making static timeout thresholds prone to false failures.

This tool decomposes monolithic build logs into distinct execution phases and trains predictive models to forecast build durations and flag high-risk commits before dispatch.

---

## 2. Architecture & Pipeline

```
ci_timeout_analyzer/
├── run_analyzer.py                 # Main CLI pipeline orchestrator
├── requirements.txt                # Dependencies (scikit-learn, pandas, matplotlib)
├── data/
│   └── synthetic_ci_logs/          # 60 synthetic game engine CI build log fixtures
├── modules/
│   ├── jules_log_collector.py      # Telemetry generator & GitHub Actions log parser
│   ├── log_phase_extractor.py      # Regex isolator for CI build phases
│   ├── predictive_model.py         # Random Forest regressor & classifier
│   ├── recommendation_engine.py    # Rule-based pipeline mitigation engine
│   └── visualizer.py               # 4-panel visual dashboard generator
├── tests/
│   └── test_analyzer.py            # Unit & integration test suite
├── timeout_analysis_results.json   # Exported telemetry metrics & recommendations
└── timeout_trends_dashboard.png    # High-resolution visual summary dashboard
```

---

## 3. Key Components

### A. Phase-Based Log Decomposition (`log_phase_extractor.py`)
Uses regex isolation to parse monolithic CI logs into distinct execution phases:
* **Core Source Compilation** (C++/C# translation units)
* **Asset Cooking & Pipeline Baking** (Shaders, texture compression, navmesh)
* **Link-Time Optimization (LTO)** (Whole-program analysis, code generation)
* **Massive Binary I/O & Packaging** (Git LFS smudging, symbol stripping, packaging)

### B. Predictive Modeling (`predictive_model.py`)
* Evaluates feature importances across LOC delta, asset modification volume (MB), modified asset counts, compiler cache hit rate, and LTO flags.
* Trains a Random Forest regressor to predict continuous duration in seconds and a classifier to forecast timeout probability against a threshold (e.g., 30 minutes / 1800s).

### C. Rule-Based Mitigation Engine (`recommendation_engine.py`)
Generates actionable engineering recommendations based on identified bottlenecks:
* Recommending migration from monolithic Full LTO to LLVM ThinLTO (`-flto=thin=16`) to parallelize codegen partitions.
* Implementing Git LFS sparse checkouts (`--skip-smudge`) during headless CI validation.
* Dynamic runner re-routing for high-risk commit batches.

---

## 4. Setup & Usage

### Prerequisites
* Python 3.10 or newer

### Installation
```bash
# Clone the repository
git clone https://github.com/akilfernando/ci-timeout-analyzer.git
cd ci-timeout-analyzer

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Analyzer
```bash
# Run full telemetry analysis across fixtures
python run_analyzer.py

# Evaluate a specific simulated commit payload
python run_analyzer.py --eval-commit --loc 150 --assets-mb 900 --lto
```

### Running Tests
```bash
python -m unittest discover tests
```

---

## 5. License
Distributed under the MIT License. See [LICENSE](LICENSE) for details.
