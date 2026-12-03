"""Run identity and input provenance."""

import hashlib
import json
import math
import subprocess
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

SCHEMA_VERSION = 1
TRACE_PROFILE = "full"
IDENTITY_FIELDS = (
    "cfg_hash",
    "core_version",
    "git_commit",
    "git_dirty",
    "source_tree_sha256",
    "scenario_sha256",
    "seed",
    "policy",
    "policy_params",
    "interference",
    "load_ratio",
    "experiment_params",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_load(load_ratio: float) -> str:
    if not math.isfinite(load_ratio) or load_ratio < 0:
        raise ValueError("load ratio must be finite and nonnegative")
    if load_ratio == 0:
        return "0"
    value = format(Decimal(str(load_ratio)), "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def run_id(manifest: dict) -> str:
    identity = {key: manifest[key] for key in IDENTITY_FIELDS}
    identity["load_ratio"] = canonical_load(float(identity["load_ratio"]))
    encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_tree_sha256(src: Path) -> str:
    digest = hashlib.sha256()
    files = [
        path.relative_to(src)
        for path in src.rglob("*")
        if path.is_file() and path.suffix not in (".pyc", ".pyo")
        and "__pycache__" not in path.parts and not any(p.endswith(".egg-info") for p in path.parts)
    ]
    if not files:
        raise ValueError(f"no simulator sources in {src}")
    for name in sorted(files, key=Path.as_posix):
        digest.update(name.as_posix().encode("utf-8") + b"\0")
        digest.update(bytes.fromhex(sha256_file(src / name)))
    return digest.hexdigest()


def git_revision(root: Path) -> tuple[str | None, bool | None]:
    if not (root / ".git").exists():
        return None, None
    cmd = ["git", "--no-optional-locks", "-C", str(root)]
    commit = subprocess.check_output([*cmd, "rev-parse", "HEAD"], text=True).strip()
    changes = subprocess.check_output([*cmd, "status", "--porcelain"], text=True)
    return commit, bool(changes)
