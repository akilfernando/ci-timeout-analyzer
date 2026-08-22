"""
Log Phase Extractor Module
Regular expression parsing engine for isolating domain-specific CI phases:
- Asset Cooking (Textures, Shaders, 3D Meshes, Audio)
- Link Time Optimization (LTO / LTCG)
- Massive Binary Input/Output (Git LFS, Stripping, Packaging)
"""

from __future__ import annotations

import re
import datetime
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class ExtractedPhases:
    run_id: Optional[str]
    commit_sha: Optional[str]
    repo: Optional[str]
    total_duration_sec: float
    asset_cooking_sec: float
    lto_sec: float
    binary_io_sec: float
    compile_sec: float
    other_sec: float
    is_timeout: bool
    timeout_reason: Optional[str]
    matched_asset_patterns: List[str]
    matched_lto_patterns: List[str]
    matched_io_patterns: List[str]
    commit_loc: Optional[int]
    asset_mb: Optional[float]
    cache_hit_rate: Optional[float]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class LogPhaseExtractor:
    """
    High-precision regex isolation engine for continuous integration logs.
    Extracts phase-specific timings and pattern matches from raw GitHub Actions and build system outputs.
    """

    # Regex patterns for Asset Cooking
    ASSET_COOKING_PATTERNS = [
        r"(?:godot\s+--headless\s+--import|Importing\s+\d+\s+assets)",
        r"(?:glslangValidator|spirv-opt|Compiling\s+shader|shader\s+cache)",
        r"(?:etcpack|astcenc|compress_texture|Texture2DArray\s+compression)",
        r"(?:baking\s+navmesh|baking\s+spatial\s+audio|Cooking\s+asset)",
        r"(?:\[ASSET_BAKE\]|Asset\s+cooking\s+phase)",
        r"(?:cook_assets|baking\s+pipeline|importing\s+textures)",
    ]

    # Regex patterns for Link Time Optimization (LTO)
    LTO_PATTERNS = [
        r"(?:lto-wrapper|Running\s+LTO\s+optimization)",
        r"(?:LLVM\s+ThinLTO|ThinLTO\s+code\s+generation)",
        r"(?:/LTCG(?::PGOPTIMIZE)?|fat-lto-objects)",
        r"(?:Whole\s+Program\s+Analysis|\[LTO_PHASE\])",
        r"(?:gold\s+linker|lld(?:\.exe)?|link\.exe|Linking\s+target\s+executable)",
        r"(?:Merging\s+cross-module\s+symbol\s+callgraphs)",
    ]

    # Regex patterns for Massive Binary I/O
    BINARY_IO_PATTERNS = [
        r"(?:git-lfs\s+filter-process|Git\s+LFS:\s+Downloading|Fetching\s+\d+\s+LFS)",
        r"(?:strip\s+--strip-debug|llvm-objcopy|dsymutil)",
        r"(?:tar\s+-[a-zA-Z0-9]*z?cvf|zstd\s+-[0-9]+|Compressing\s+build\s+artifacts)",
        r"(?:Uploading\s+artifact|Transferring\s+binary\s+payload)",
        r"(?:Downloading\s+large\s+binary\s+assets)",
    ]

    # Regex patterns for CI Timeout errors
    TIMEOUT_PATTERNS = [
        r"exceeded the maximum execution time of (?P<limit>\d+)",
        r"Build timeout occurred",
        r"Job timed out after \d+",
        r"The operation was canceled due to timeout",
        r"##\[error\](?:.*timeout.*|.*timed out.*)",
    ]

    # Metadata extraction patterns
    METADATA_PATTERNS = {
        "repo": r"Target Repository:\s+(?P<val>[a-zA-Z0-9_\-./]+)",
        "commit_sha": r"commit\s+(?P<val>[0-9a-fA-F]+)",
        "commit_loc": r"Modified Lines of Code:\s+(?P<val>\d+)",
        "asset_mb": r"Modified Binary Assets:\s+\d+\s+files\s+\((?P<val>[0-9.]+)\s+MB\)",
        "cache_hit_rate": r"Compiler Cache Hit Rate:\s+(?P<val>[0-9.]+)%",
    }

    TIMESTAMP_REGEX = r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?)"

    def __init__(self) -> None:
        self.asset_regexes = [re.compile(p, re.IGNORECASE) for p in self.ASSET_COOKING_PATTERNS]
        self.lto_regexes = [re.compile(p, re.IGNORECASE) for p in self.LTO_PATTERNS]
        self.io_regexes = [re.compile(p, re.IGNORECASE) for p in self.BINARY_IO_PATTERNS]
        self.timeout_regexes = [re.compile(p, re.IGNORECASE) for p in self.TIMEOUT_PATTERNS]
        self.meta_regexes = {k: re.compile(v, re.IGNORECASE) for k, v in self.METADATA_PATTERNS.items()}
        self.ts_regex = re.compile(self.TIMESTAMP_REGEX)

    def parse_timestamp(self, ts_str: str) -> Optional[datetime.datetime]:
        """Safely parse ISO timestamps from CI log lines."""
        clean_str = ts_str.rstrip("Z")
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.datetime.strptime(clean_str, fmt)
            except ValueError:
                continue
        return None

    def extract_from_log_text(self, log_text: str, filename: Optional[str] = None) -> ExtractedPhases:
        """
        Parses a full CI log text string and computes exact phase durations using
        regular expression matching and timestamp deltas.
        """
        lines = log_text.splitlines()
        matched_assets = set()
        matched_lto = set()
        matched_io = set()
        is_timeout = False
        timeout_reason = None

        meta_values: Dict[str, Any] = {
            "repo": None,
            "commit_sha": None,
            "commit_loc": None,
            "asset_mb": None,
            "cache_hit_rate": None,
        }

        # Track timestamps per identified phase
        phase_records: List[Tuple[datetime.datetime, str, str]] = []

        # Explicit duration markers (e.g. "completed in 120.5s")
        explicit_durations = {
            "asset_cooking": 0.0,
            "lto": 0.0,
            "binary_io": 0.0,
            "compile": 0.0,
        }

        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue

            # Check timeout
            for t_re in self.timeout_regexes:
                if t_re.search(line_str):
                    is_timeout = True
                    timeout_reason = line_str
                    break

            # Check metadata
            for key, m_re in self.meta_regexes.items():
                if meta_values[key] is None:
                    m = m_re.search(line_str)
                    if m:
                        val = m.group("val")
                        if key in ("commit_loc",):
                            meta_values[key] = int(val)
                        elif key in ("asset_mb",):
                            meta_values[key] = float(val)
                        elif key in ("cache_hit_rate",):
                            meta_values[key] = float(val) / 100.0
                        else:
                            meta_values[key] = val

            # Check explicit completion markers
            comp_m = re.search(r"(?:Asset cooking phase|\[ASSET_BAKE\].*?)\s+completed in\s+(?P<sec>[0-9.]+)s", line_str, re.IGNORECASE)
            if comp_m:
                explicit_durations["asset_cooking"] = float(comp_m.group("sec"))

            lto_comp_m = re.search(r"(?:LTO and whole-program linking|Linking debug binaries|\[LTO_PHASE\].*?)\s+completed in\s+(?P<sec>[0-9.]+)s", line_str, re.IGNORECASE)
            if lto_comp_m:
                explicit_durations["lto"] = float(lto_comp_m.group("sec"))

            cxx_comp_m = re.search(r"(?:Core compilation|\[CXX_BUILD\].*?)\s+completed in\s+(?P<sec>[0-9.]+)s", line_str, re.IGNORECASE)
            if cxx_comp_m:
                explicit_durations["compile"] = float(cxx_comp_m.group("sec"))

            io_comp_m = re.search(r"(?:Packaging and artifact transfer|\[BINARY_IO\].*?)\s+completed in\s+(?P<sec>[0-9.]+)s", line_str, re.IGNORECASE)
            if io_comp_m:
                explicit_durations["binary_io"] = float(io_comp_m.group("sec"))

            # Classify line into phase
            phase_type = "other"
            for a_re in self.asset_regexes:
                if a_re.search(line_str):
                    matched_assets.add(a_re.pattern)
                    phase_type = "asset_cooking"
                    break

            if phase_type == "other":
                for l_re in self.lto_regexes:
                    if l_re.search(line_str):
                        matched_lto.add(l_re.pattern)
                        phase_type = "lto"
                        break

            if phase_type == "other":
                for io_re in self.io_regexes:
                    if io_re.search(line_str):
                        matched_io.add(io_re.pattern)
                        phase_type = "binary_io"
                        break

            # Extract timestamp
            ts_m = self.ts_regex.search(line_str)
            if ts_m:
                parsed_dt = self.parse_timestamp(ts_m.group("ts"))
                if parsed_dt:
                    phase_records.append((parsed_dt, phase_type, line_str))

        # Calculate time spans
        asset_cooking_sec = explicit_durations["asset_cooking"]
        lto_sec = explicit_durations["lto"]
        binary_io_sec = explicit_durations["binary_io"]
        compile_sec = explicit_durations["compile"]
        total_duration_sec = 0.0

        if len(phase_records) >= 2:
            total_duration_sec = (phase_records[-1][0] - phase_records[0][0]).total_seconds()
            
            # If explicit durations not captured, accumulate by interval
            if asset_cooking_sec == 0.0 and lto_sec == 0.0:
                acc_times = {"asset_cooking": 0.0, "lto": 0.0, "binary_io": 0.0, "other": 0.0}
                for i in range(len(phase_records) - 1):
                    dt_span = (phase_records[i + 1][0] - phase_records[i][0]).total_seconds()
                    ptype = phase_records[i][1]
                    acc_times[ptype] = acc_times.get(ptype, 0.0) + max(0.0, dt_span)
                
                asset_cooking_sec = acc_times["asset_cooking"]
                lto_sec = acc_times["lto"]
                binary_io_sec = acc_times["binary_io"]

        # Default minimum estimation if log has metadata
        if total_duration_sec == 0.0:
            total_duration_sec = asset_cooking_sec + lto_sec + binary_io_sec + compile_sec

        other_sec = max(0.0, total_duration_sec - (asset_cooking_sec + lto_sec + binary_io_sec + compile_sec))

        # Infer run ID from filename if present
        run_id = None
        if filename:
            m = re.search(r"ci_run_(\d+)", filename)
            if m:
                run_id = m.group(1)

        return ExtractedPhases(
            run_id=run_id,
            commit_sha=meta_values["commit_sha"],
            repo=meta_values["repo"],
            total_duration_sec=round(total_duration_sec, 2),
            asset_cooking_sec=round(asset_cooking_sec, 2),
            lto_sec=round(lto_sec, 2),
            binary_io_sec=round(binary_io_sec, 2),
            compile_sec=round(compile_sec, 2),
            other_sec=round(other_sec, 2),
            is_timeout=is_timeout or (total_duration_sec >= 1800.0),
            timeout_reason=timeout_reason,
            matched_asset_patterns=sorted(list(matched_assets)),
            matched_lto_patterns=sorted(list(matched_lto)),
            matched_io_patterns=sorted(list(matched_io)),
            commit_loc=meta_values["commit_loc"],
            asset_mb=meta_values["asset_mb"],
            cache_hit_rate=meta_values["cache_hit_rate"]
        )

    def extract_from_file(self, file_path: str) -> ExtractedPhases:
        """Parses a log file from filesystem."""
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        return self.extract_from_log_text(content, filename=file_path)
