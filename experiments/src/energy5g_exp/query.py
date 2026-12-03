"""Query published experiment results with DuckDB."""

from collections.abc import Sequence
from pathlib import Path

import duckdb

from .storage import read_run


def query_run(
    run_dir: Path, sql: str, parameters: Sequence[object] = ()
) -> list[tuple[object, ...]]:
    """Run parameterized SQL against a validated run's episodes and events tables."""
    _, episodes, events = read_run(run_dir)
    with duckdb.connect() as connection:
        connection.register("episodes", episodes)
        connection.register("events", events)
        return connection.execute(sql, parameters).fetchall()
