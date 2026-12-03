"""Versioned Parquet tables and atomic publication of one episode."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq

from .manifest import SCHEMA_VERSION, TRACE_PROFILE, sha256_file, utc_now

_METADATA = {
    b"schema_version": str(SCHEMA_VERSION).encode("ascii"),
    b"trace_profile": TRACE_PROFILE.encode("ascii"),
}
EPISODES = pa.schema(
    [
        pa.field("schema_version", pa.uint16(), nullable=False),
        pa.field("run_id", pa.string(), nullable=False),
        pa.field("seed", pa.int64(), nullable=False),
        pa.field("cfg_hash", pa.string(), nullable=False),
        pa.field("policy", pa.string(), nullable=False),
        pa.field("interference", pa.dictionary(pa.int8(), pa.string()), nullable=False),
        pa.field("load_ratio", pa.float64(), nullable=False),
        *(
            pa.field(name, pa.int32(), nullable=False)
            for name in ("n_physics_steps", "n_control_steps", "n_cells", "n_ue")
        ),
        *(
            pa.field(name, pa.float64(), nullable=False)
            for name in ("physics_dt_s", "control_dt_s")
        ),
        *(
            pa.field(name, pa.int64(), nullable=False)
            for name in ("drop_a", "drop_b", "drop_c", "ho_ok", "ho_fail", "ho_forced_ok",
                         "n_cpu_over", "n_prb_over", "n_clipped")
        ),
        *(
            pa.field(name, pa.float64(), nullable=False)
            for name in ("n_connected_mean", "latency_mean_ms", "latency_p95_ms", "cpu_max_pct",
                         "u_max_ratio", "energy_kwh", "power_mean_w")
        ),
        *(
            pa.field(name, pa.int64(), nullable=False)
            for name in (
                "latency_samples", "latency_cap_samples", "ue_with_drop", "eta_zero_samples"
            )
        ),
    ],
    metadata=_METADATA,
)
EVENTS = pa.schema(
    [
        pa.field("schema_version", pa.uint16(), nullable=False),
        pa.field("run_id", pa.string(), nullable=False),
        pa.field("step", pa.int32(), nullable=False),
        pa.field("ordinal", pa.int32(), nullable=False),
        pa.field("t_s", pa.float64(), nullable=False),
        pa.field("kind", pa.string(), nullable=False),
        pa.field("ue_id", pa.int32()),
        pa.field("cell_id", pa.int32()),
        pa.field("payload_json", pa.string(), nullable=False),
    ],
    metadata=_METADATA,
)
_TABLES = {"episodes.parquet": EPISODES, "events.parquet": EVENTS}


def _table_info(path: Path, schema: pa.Schema) -> dict:
    with pq.ParquetFile(path) as parquet:
        if not parquet.schema_arrow.equals(schema, check_metadata=True):
            raise ValueError(f"{path}: unexpected Parquet schema")
        return {"sha256": sha256_file(path), "rows": parquet.metadata.num_rows}


def publish_run(run_dir: Path, manifest: dict, episode: dict, events: list[dict]) -> None:
    if run_dir.exists():
        raise FileExistsError(run_dir)
    if not (run_dir.name == manifest["run_id"] == episode["run_id"]):
        raise ValueError("episode has the wrong run ID")
    event_keys = {(row["run_id"], row["step"], row["ordinal"]) for row in events}
    if len(event_keys) != len(events) or any(key[0] != run_dir.name for key in event_keys):
        raise ValueError("invalid event primary key")
    run_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".run-", dir=run_dir.parent) as tmp:
        staging = Path(tmp)
        outputs = {}
        for (name, schema), rows in zip(_TABLES.items(), ([episode], events), strict=True):
            table = pa.Table.from_pylist(rows, schema=schema)
            table.validate(full=True)
            if any(table[field.name].null_count for field in schema if not field.nullable):
                raise ValueError(f"{name}: required field is null")
            path = staging / name
            pq.write_table(table, path, compression="zstd", compression_level=3)
            outputs[name] = _table_info(path, schema)
            if outputs[name]["rows"] != len(rows):
                raise ValueError(f"{name}: unexpected row count")
        complete = {
            **manifest,
            "outputs": outputs,
            "completed_at_utc": utc_now(),
            "status": "complete",
        }
        (staging / "manifest.json").write_text(
            json.dumps(complete, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        staging.rename(run_dir)


def read_run(run_dir: Path) -> tuple[dict, pa.Table, pa.Table]:
    """Open both tables only after checking the published manifest."""
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("status") != "complete":
        raise ValueError(f"{run_dir}: manifest status is not complete")
    if manifest.get("run_id") != run_dir.name or run_dir.name.startswith("."):
        raise ValueError(f"{run_dir}: run directory does not match the manifest")
    if (manifest.get("schema_version"), manifest.get("trace_profile")) != (
        SCHEMA_VERSION, TRACE_PROFILE
    ):
        raise ValueError(f"{run_dir}: unsupported run schema or profile")
    for name, schema in _TABLES.items():
        if manifest["outputs"][name] != _table_info(run_dir / name, schema):
            raise ValueError(f"{run_dir / name}: output does not match the manifest")
    return manifest, pq.read_table(run_dir / "episodes.parquet"), pq.read_table(
        run_dir / "events.parquet"
    )
