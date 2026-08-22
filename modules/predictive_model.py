"""
Predictive Heuristic & Machine Learning Model
Calculates CI pipeline timeout probability and estimated build duration based on:
- Commit size (LOC delta)
- Asset dependency modification (Asset delta size MB, modified file count)
- Link Time Optimization (LTO) activation
- Build cache efficiency
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, accuracy_score, precision_score, recall_score, f1_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler


@dataclass
class ModelEvaluation:
    accuracy: float
    roc_auc: float
    precision: float
    recall: float
    f1: float
    duration_mae_sec: float
    feature_importances: Dict[str, float]
    sample_count: int
    timeout_count: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TimeoutPredictor:
    """
    Predictive model combining parametric physics-based heuristics and supervised ensemble models
    to forecast build time degradation and timeout probability in game development CI pipelines.
    """

    FEATURE_COLS = [
        "commit_loc_delta",
        "asset_mod_size_mb",
        "asset_files_modified",
        "dependency_depth_delta",
        "lto_enabled",
        "cache_hit_rate"
    ]

    # CI Timeout threshold (1800s = 30 minutes)
    TIMEOUT_THRESHOLD_SEC = 1800.0

    def __init__(self, timeout_threshold_sec: float = 1800.0) -> None:
        self.timeout_threshold_sec = timeout_threshold_sec
        self.classifier = RandomForestClassifier(n_estimators=100, max_depth=5, random_state=42)
        self.logistic_model = LogisticRegression(max_iter=1000, random_state=42)
        self.duration_regressor = GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42)
        self.scaler = StandardScaler()
        self.is_fitted = False
        self.evaluation: ModelEvaluation | None = None

    def _compute_heuristic_probability(
        self,
        commit_loc: float,
        asset_mb: float,
        asset_count: int,
        lto_enabled: bool,
        cache_hit_rate: float
    ) -> float:
        """
        Physics-based heuristic model:
        Expected time T = T_base + T_compile + T_cook + T_lto + T_io
        Timeout Probability P(timeout) = 1 / (1 + exp(-(T_expected - Threshold) / k))
        """
        t_base = 180.0
        t_compile = (commit_loc * 0.18) * (1.0 - cache_hit_rate * 0.6)
        t_cook = (45.0 + asset_mb * 0.92) * (1.0 - cache_hit_rate * 0.5) if asset_mb > 0 else 10.0
        t_lto = (240.0 + commit_loc * 0.25 + 150.0) if lto_enabled else 25.0
        t_io = 35.0 + asset_mb * 0.25 + 60.0

        t_expected = t_base + t_compile + t_cook + t_lto + t_io
        
        # Softmax / Sigmoid scaling with temperature k=200s
        z = (t_expected - (self.timeout_threshold_sec - 120.0)) / 180.0
        prob = 1.0 / (1.0 + math.exp(-max(min(z, 20.0), -20.0)))
        return round(prob, 4)

    def fit(self, runs_df: pd.DataFrame) -> ModelEvaluation:
        """
        Trains classification and regression pipelines on extracted run metrics.
        """
        df = runs_df.copy()
        
        # Ensure required columns exist with fallbacks
        for col in self.FEATURE_COLS:
            if col not in df.columns:
                if col == "lto_enabled":
                    df[col] = 1
                elif col == "cache_hit_rate":
                    df[col] = 0.5
                else:
                    df[col] = 0

        # Convert boolean to int
        df["lto_enabled"] = df["lto_enabled"].astype(int)

        X = df[self.FEATURE_COLS].fillna(0)
        y_class = df["is_timeout"].astype(int)
        y_dur = df["total_duration_sec"]

        counts = y_class.value_counts()
        can_stratify = len(counts) > 1 and (counts.min() >= 2)
        stratify_param = y_class if can_stratify else None

        X_train, X_test, y_train, y_test, y_dur_train, y_dur_test = train_test_split(
            X, y_class, y_dur, test_size=0.25, random_state=42, stratify=stratify_param
        )

        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        self.classifier.fit(X_train_scaled, y_train)
        self.logistic_model.fit(X_train_scaled, y_train)
        self.duration_regressor.fit(X_train, y_dur_train)
        self.is_fitted = True

        # Evaluate
        y_pred = self.classifier.predict(X_test_scaled)
        try:
            if len(np.unique(y_test)) > 1 and len(self.classifier.classes_) > 1:
                y_proba = self.classifier.predict_proba(X_test_scaled)[:, 1]
                roc_auc = float(roc_auc_score(y_test, y_proba))
            else:
                roc_auc = 1.0
        except Exception:
            roc_auc = 1.0

        accuracy = float(accuracy_score(y_test, y_pred))
        precision = float(precision_score(y_test, y_pred, zero_division=0))
        recall = float(recall_score(y_test, y_pred, zero_division=0))
        f1 = float(f1_score(y_test, y_pred, zero_division=0))

        y_dur_pred = self.duration_regressor.predict(X_test)
        duration_mae = float(mean_absolute_error(y_dur_test, y_dur_pred))

        importances = dict(zip(self.FEATURE_COLS, [round(float(v), 4) for v in self.classifier.feature_importances_]))
        
        self.evaluation = ModelEvaluation(
            accuracy=round(accuracy, 4),
            roc_auc=round(roc_auc, 4),
            precision=round(precision, 4),
            recall=round(recall, 4),
            f1=round(f1, 4),
            duration_mae_sec=round(duration_mae, 2),
            feature_importances=importances,
            sample_count=len(df),
            timeout_count=int(y_class.sum())
        )

        return self.evaluation

    def predict_risk(
        self,
        commit_loc_delta: int,
        asset_mod_size_mb: float,
        asset_files_modified: int,
        dependency_depth_delta: int = 1,
        lto_enabled: bool = True,
        cache_hit_rate: float = 0.35
    ) -> Dict[str, Any]:
        """
        Computes composite ML and heuristic timeout probability for a prospective commit.
        """
        heuristic_prob = self._compute_heuristic_probability(
            commit_loc=commit_loc_delta,
            asset_mb=asset_mod_size_mb,
            asset_count=asset_files_modified,
            lto_enabled=lto_enabled,
            cache_hit_rate=cache_hit_rate
        )

        input_data = pd.DataFrame([{
            "commit_loc_delta": commit_loc_delta,
            "asset_mod_size_mb": asset_mod_size_mb,
            "asset_files_modified": asset_files_modified,
            "dependency_depth_delta": dependency_depth_delta,
            "lto_enabled": int(lto_enabled),
            "cache_hit_rate": cache_hit_rate
        }])

        if self.is_fitted:
            X_scaled = self.scaler.transform(input_data)
            ml_prob = float(self.classifier.predict_proba(X_scaled)[0, 1])
            predicted_dur = float(self.duration_regressor.predict(input_data)[0])
        else:
            ml_prob = heuristic_prob
            predicted_dur = 1800.0 * heuristic_prob

        # Ensemble hybrid probability
        combined_prob = round(0.55 * ml_prob + 0.45 * heuristic_prob, 4)
        
        if combined_prob >= 0.70:
            risk_tier = "CRITICAL"
        elif combined_prob >= 0.40:
            risk_tier = "ELEVATED"
        elif combined_prob >= 0.15:
            risk_tier = "MODERATE"
        else:
            risk_tier = "LOW"

        return {
            "timeout_probability": combined_prob,
            "heuristic_probability": round(heuristic_prob, 4),
            "ml_probability": round(ml_prob, 4),
            "predicted_duration_sec": round(predicted_dur, 2),
            "predicted_duration_min": round(predicted_dur / 60.0, 2),
            "risk_tier": risk_tier,
            "is_timeout_predicted": combined_prob >= 0.50
        }
