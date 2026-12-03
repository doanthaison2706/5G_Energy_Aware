"""Run and compare Indoor train episodes in the workspace checkout."""

import argparse
import json
import math
import os
import platform
import re
from collections import Counter
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

import numpy as np

from energy5g_sim import Core, CoreControl, ScenarioConfig, __version__, load

from .manifest import (
    SCHEMA_VERSION,
    TRACE_PROFILE,
    canonical_load,
    git_revision,
    run_id,
    sha256_file,
    source_tree_sha256,
    utc_now,
)
from .parity import compare_archives
from .scheduler import CountingScheduler
from .storage import publish_run

ROOT = Path(__file__).resolve().parents[3]
TRAIN = Path("configs/scenarios/indoor_train.json")
SRS = Path("3GPP/Hiện hành/SRS_Indoor.md")
SIMULATOR_SRC = Path("simulator/src")
LOCK = Path("uv.lock")
ARCHIVE = Path("tests/simulator/integration/_out")
CONTROL_STEPS = 600


def _input_hashes() -> dict[str, str]:
    hashes = {p.as_posix(): sha256_file(ROOT / p) for p in (TRAIN, SRS)}
    hashes[SIMULATOR_SRC.as_posix()] = source_tree_sha256(ROOT / SIMULATOR_SRC)
    if (ROOT / LOCK).is_file():
        hashes[LOCK.as_posix()] = sha256_file(ROOT / LOCK)
    return hashes


def _event_row(event: dict, run: str, ordinal: int) -> dict:
    payload = {
        key: None if isinstance(value, float) and not math.isfinite(value) else value
        for key, value in event.items()
        if key not in {"step", "t_s", "ev", "ue", "cell"}
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run,
        "step": event["step"],
        "ordinal": ordinal,
        "t_s": event["t_s"],
        "kind": event["ev"],
        "ue_id": event.get("ue"),
        "cell_id": event.get("cell"),
        "payload_json": json.dumps(payload, separators=(",", ":"), allow_nan=False),
    }


def _simulate(cfg: ScenarioConfig, manifest: dict) -> tuple[dict, list[dict]]:
    ticks = round(cfg.control_step_s / cfg.physics_step_s)
    if not (
        ticks > 0
        and ticks * cfg.physics_step_s == cfg.control_step_s
        and cfg.episode_length_s == CONTROL_STEPS * cfg.control_step_s
    ):
        raise ValueError("the scenario must contain 600 whole control steps")

    scheduler = CountingScheduler()
    core = Core(scheduler=scheduler)
    obs = core.reset(cfg, manifest["seed"])
    n_cells = len(obs.cell_mode)
    control = CoreControl(np.zeros(n_cells, dtype=bool), obs.cell_tx_dbm)
    events = []
    ordinals: Counter[int] = Counter()
    dropped_ues: set[int] = set()
    episode_ends = []
    for index in range(1, CONTROL_STEPS + 1):
        last_step = index * ticks
        final = index == CONTROL_STEPS
        result = core.step(control)
        if (
            result.terminated
            or result.truncated != final
            or scheduler.physics_steps != last_step
            or result.obs.sim_time_s != last_step * cfg.physics_step_s
        ):
            raise RuntimeError(f"unexpected episode progress at control step {index}")
        for event in result.events:
            step = event["step"]
            if not last_step - ticks < step <= last_step:
                raise RuntimeError(f"event outside control step {index}: physics step {step}")
            events.append(_event_row(event, manifest["run_id"], ordinals[step]))
            ordinals[step] += 1
            if event["ev"] == "drop":
                dropped_ues.add(event["ue"])
            elif event["ev"] == "episode_end":
                episode_ends.append(event)
    if len(episode_ends) != 1 or episode_ends[0]["step"] != scheduler.physics_steps:
        raise RuntimeError("expected exactly one episode_end at the final physics step")
    end = episode_ends[0]
    episode = {
        **{key: value for key, value in end.items() if key not in {"ev", "step", "t_s"}},
        **{
            key: manifest[key]
            for key in ("schema_version", "run_id", "seed", "cfg_hash", "policy", "interference")
        },
        "load_ratio": float(manifest["load_ratio"]),
        "n_physics_steps": scheduler.physics_steps,
        "n_control_steps": CONTROL_STEPS,
        "n_cells": n_cells,
        "physics_dt_s": cfg.physics_step_s,
        "control_dt_s": cfg.control_step_s,
        "latency_samples": scheduler.latency_samples,
        "latency_cap_samples": scheduler.latency_cap_samples,
        "eta_zero_samples": scheduler.eta_zero_samples,
        "ue_with_drop": len(dropped_ues),
    }
    return episode, events


def run_episode(*, seed: int, load_ratio: float, batch_id: str = "step18b-1") -> Path:
    """Run all_on with the default interference model (B) and publish both tables."""
    if type(seed) is not int or not 0 <= seed < 2**63:
        raise ValueError("seed must be a nonnegative signed 64-bit integer")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", batch_id):
        raise ValueError("batch ID must contain only letters, digits, underscores or hyphens")
    started = utc_now()
    load_key = canonical_load(load_ratio)
    before = _input_hashes()
    cfg = replace(load(ROOT / TRAIN), load_profile_ratios=(float(load_key),))
    if cfg.role != "train" or cfg.init_cell_state != "on":
        raise ValueError("all_on requires the train scenario with all cells initially on")
    srs_release = re.search(
        r"^> \*\*Bản ([\d.]+),", (ROOT / SRS).read_text(encoding="utf-8"), re.MULTILINE
    )
    if srs_release is None:
        raise ValueError("missing SRS version")
    git_commit, git_dirty = git_revision(ROOT)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "batch_id": batch_id,
        "cfg_hash": cfg.cfg_hash,
        "scenario_sha256": before[TRAIN.as_posix()],
        "core_version": __version__,
        "srs_version": srs_release[1],
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "source_tree_sha256": before[SIMULATOR_SRC.as_posix()],
        "run_kind": "trial",
        "seed": seed,
        "policy": "all_on",
        "policy_params": {},
        "interference": "B",
        "load_ratio": load_key,
        "experiment_params": {"scheduler": "default_with_sample_counts"},
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "platform": platform.platform(),
        "pyarrow_version": version("pyarrow"),
        "duckdb_version": version("duckdb"),
        "lock_sha256": before.get(LOCK.as_posix()),
        "trace_profile": TRACE_PROFILE,
        "started_at_utc": started,
    }
    manifest["run_id"] = run_id(manifest)
    data_root = Path(os.environ.get("ENERGY5G_RUNS_DIR") or ROOT / "runs").expanduser()
    run_dir = data_root / batch_id / manifest["run_id"]
    if run_dir.exists():
        raise FileExistsError(run_dir)
    episode, events = _simulate(cfg, manifest)
    after = _input_hashes()
    if before != after:
        raise RuntimeError("run inputs changed during the episode")
    manifest["inputs"] = {
        path: {"sha256_before": digest, "sha256_after": after[path]}
        for path, digest in before.items()
    }
    publish_run(run_dir, manifest, episode, events)
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run one all_on episode")
    run.add_argument("--seed", type=int, required=True)
    run.add_argument("--load-ratio", type=float, required=True)
    run.add_argument("--batch-id", default="step18b-1")
    compare = commands.add_parser("compare", help="compare published episodes with step15/17")
    compare.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        if args.command == "run":
            print(run_episode(seed=args.seed, load_ratio=args.load_ratio, batch_id=args.batch_id))
        else:
            for path, count in compare_archives(args.runs, ROOT / ARCHIVE).items():
                print(f"{path}: {count} exact comparisons")
    except (ValueError, RuntimeError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
