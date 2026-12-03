"""UE connection, handover, and radio-link-failure state machine."""

from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from math import ceil, isfinite

import numpy as np
from numpy.typing import ArrayLike, NDArray

from energy5g_sim.kernel.errors import ConfigError, CoreInvariantError
from energy5g_sim.scenario.config import ScenarioConfig
from energy5g_sim.state import Mode

T_SSB_MS = 40
T_EVAL_OUT_MS = max(200, 10 * T_SSB_MS)
T_EVAL_IN_MS = max(100, 5 * T_SSB_MS)
T_IND_MS = max(10, T_SSB_MS)


@lru_cache(maxsize=32)
def rlf_step_counts(physics_step_s: float) -> tuple[int, int, int]:
    if not isfinite(physics_step_s) or physics_step_s <= 0:
        raise ConfigError("physics_step_s must be finite and positive")
    step_ms = Fraction(str(physics_step_s)) * 1000
    w_out = T_EVAL_OUT_MS / step_ms
    w_in = T_EVAL_IN_MS / step_ms
    if w_out.denominator != 1 or w_in.denominator != 1:
        raise ConfigError("physics_step_s must divide both RLF evaluation windows")
    return int(w_out), int(w_in), max(1, ceil(T_IND_MS / step_ms))


@dataclass(frozen=True)
class ConnectionResult:
    serving: NDArray[np.int32]
    ttt_cnt: NDArray[np.int32]
    n310_cnt: NDArray[np.int32]
    n311_cnt: NDArray[np.int32]
    t310_step: NDArray[np.int32]
    backlog_bit: NDArray[np.float64]
    sinr_hist_db: NDArray[np.float64]
    hist_len: NDArray[np.int32]
    events: list[dict]


def connection_step(
    rsrp_dbm: ArrayLike,
    sinr_db: ArrayLike,
    serving: ArrayLike,
    ttt_cnt: ArrayLike,
    n310_cnt: ArrayLike,
    n311_cnt: ArrayLike,
    t310_step: ArrayLike,
    backlog_bit: ArrayLike,
    mode: ArrayLike,
    newly_sleeping: ArrayLike | None,
    cfg: ScenarioConfig,
    *,
    sinr_hist_db: ArrayLike,
    hist_len: ArrayLike,
    ue_ids: ArrayLike | None = None,
    step: int = 1,
) -> ConnectionResult:
    """Advance one physics step and return copied UE state plus event records."""
    rsrp = np.asarray(rsrp_dbm, dtype=np.float64)
    sinr = np.asarray(sinr_db, dtype=np.float64)
    cell_mode = np.asarray(mode)
    next_serving = np.asarray(serving, dtype=np.int32).copy()
    next_ttt = np.asarray(ttt_cnt, dtype=np.int32).copy()
    next_n310 = np.asarray(n310_cnt, dtype=np.int32).copy()
    next_n311 = np.asarray(n311_cnt, dtype=np.int32).copy()
    next_t310 = np.asarray(t310_step, dtype=np.int32).copy()
    next_backlog = np.asarray(backlog_bit, dtype=np.float64).copy()
    next_history = np.asarray(sinr_hist_db, dtype=np.float64).copy()
    next_hist_len = np.asarray(hist_len, dtype=np.int32).copy()
    n_ue = next_serving.size
    n_cell = cell_mode.size
    w_out, w_in, indication_interval = rlf_step_counts(cfg.physics_step_s)
    ids = np.arange(n_ue, dtype=np.int32) if ue_ids is None else np.asarray(ue_ids, dtype=np.int32)
    if rsrp.shape != (n_ue, n_cell) or sinr.shape != (n_ue, n_cell):
        raise ValueError("rsrp_dbm and sinr_db must have shape (M, N)")
    if (newly_sleeping is not None and np.shape(newly_sleeping) != (n_cell,)) or (
        next_ttt.shape != (n_ue, n_cell)
    ):
        raise ValueError("newly_sleeping or ttt_cnt has an invalid shape")
    if any(array.shape != (n_ue,) for array in (
        next_n310, next_n311, next_t310, next_backlog, next_hist_len, ids,
    )):
        raise ValueError("UE state arrays must have shape (M,)")
    if next_history.shape != (n_ue, w_out):
        raise ValueError("sinr_hist_db must have shape (M, W_out)")
    if np.any((next_hist_len < 0) | (next_hist_len > w_out)):
        raise CoreInvariantError("hist_len is outside the RLF evaluation window")
    if np.unique(ids).size != n_ue or np.any(ids < 0):
        raise ValueError("ue_ids must be unique non-negative integers")
    if step < 1:
        raise ValueError("step must be a positive physics-step index")
    if np.any((next_serving < -1) | (next_serving >= n_cell)):
        raise CoreInvariantError("serving references an invalid cell")
    if np.any(np.isinf(rsrp)) or np.any(np.isinf(sinr)) or np.any(~np.isfinite(next_backlog)):
        raise CoreInvariantError("connectivity state contains infinity or invalid backlog")

    on = cell_mode == Mode.on
    connection_threshold_dbm = (
        -174.0 + 10.0 * np.log10(cfg.scs_khz * 1000.0) + cfg.nf_db + cfg.sinr_min_db
    )
    t310_limit = round(cfg.rlf_timer_s / cfg.physics_step_s)
    ttt_limit = round(cfg.ho_ttt_ms / (cfg.physics_step_s * 1000.0))
    theta_in = cfg.sinr_min_db + cfg.rlf_in_sync_offset_db
    time_s = float(step * cfg.physics_step_s)
    events: list[dict] = []

    # Only UEs bypassing forced handover can sample RLF or advance an A3 timer.
    next_hist_len[next_serving < 0] = 0
    regular = np.flatnonzero(next_serving >= 0)
    regular = regular[on[next_serving[regular]]]
    serving_cells = next_serving[regular]
    samples = sinr[regular, serving_cells]
    if np.isnan(samples).any():
        raise CoreInvariantError("serving-cell SINR is NaN")
    # Each attachment fills consecutive slots beginning with the next global step.
    slot = (step - 1) % w_out
    next_history[regular, slot] = samples
    next_hist_len[regular] = np.minimum(next_hist_len[regular] + 1, w_out)
    in_sync = np.zeros(n_ue, dtype=np.bool_)
    out_of_sync = np.zeros(n_ue, dtype=np.bool_)
    if step % indication_interval == 0:
        ready_in = regular[next_hist_len[regular] >= w_in]
        recent = (slot - np.arange(w_in)) % w_out
        in_sync[ready_in] = next_history[np.ix_(ready_in, recent)].mean(axis=1) >= theta_in
        ready_out = regular[(next_hist_len[regular] == w_out) & ~in_sync[regular]]
        out_of_sync[ready_out] = next_history[ready_out].mean(axis=1) < cfg.sinr_min_db

    target_by_ue = np.full(n_ue, -1, dtype=np.int32)
    if regular.size:
        neighbors = on & (np.arange(n_cell) != serving_cells[:, None])
        strengths = rsrp[regular]
        threshold = rsrp[regular, serving_cells, None] + cfg.ho_a3_offset_db
        enters = strengths - cfg.ho_hysteresis_db > threshold
        leaves = strengths + cfg.ho_hysteresis_db < threshold
        timers = next_ttt[regular]
        timers = np.where(timers < 0, np.where(enters, 0, timers),
                          np.where(leaves, -1, timers + 1))
        next_ttt[regular] = np.where(neighbors, timers, -1)
        ready = neighbors & (timers >= ttt_limit)
        best = np.argmax(np.where(ready, strengths, -np.inf), axis=1)
        target_by_ue[regular] = np.where(ready.any(axis=1), best, -1)

    def add_event(ev: str, **fields: object) -> None:
        events.append({"step": int(step), "t_s": time_s, "ev": ev, **fields})

    def reset_ue(ue_id: int) -> None:
        next_ttt[ue_id, :] = -1
        next_n310[ue_id] = 0
        next_n311[ue_id] = 0
        next_t310[ue_id] = -1
        next_hist_len[ue_id] = 0

    def drop_ue(ue_id: int, cell_id: int, kind: str) -> None:
        next_serving[ue_id] = -1
        reset_ue(ue_id)
        next_backlog[ue_id] = 0.0
        add_event("drop", ue=int(ids[ue_id]), cell=int(cell_id), kind=kind)

    for ue_id in np.argsort(ids, kind="stable"):
        ue_id = int(ue_id)
        serving_id = int(next_serving[ue_id])
        if serving_id < 0:
            next_backlog[ue_id] = 0.0
            eligible = np.flatnonzero(on & (rsrp[ue_id] >= connection_threshold_dbm))
            if eligible.size:
                target = int(eligible[np.argmax(rsrp[ue_id, eligible])])
                next_serving[ue_id] = target
                reset_ue(ue_id)
            else:
                next_ttt[ue_id, :] = -1
            continue

        if not on[serving_id]:
            eligible = np.flatnonzero(
                on
                & (np.arange(n_cell) != serving_id)
                & (rsrp[ue_id] >= connection_threshold_dbm)
            )
            if eligible.size == 0:
                drop_ue(ue_id, serving_id, "c")
                continue
            target = int(eligible[np.argmax(rsrp[ue_id, eligible])])
            target_sinr = sinr[ue_id, target]
            if np.isnan(target_sinr):
                raise CoreInvariantError("on-cell SINR is NaN")
            ok = bool(target_sinr >= cfg.sinr_min_db)
            add_event(
                "handover",
                ue=int(ids[ue_id]),
                **{"from": serving_id, "to": target},
                forced=True,
                ok=ok,
                sinr_db=float(target_sinr),
            )
            if ok:
                next_serving[ue_id] = target
                reset_ue(ue_id)
            else:
                drop_ue(ue_id, serving_id, "b")
            continue

        started_t310 = False
        if out_of_sync[ue_id]:
            next_n310[ue_id] += 1
            next_n311[ue_id] = 0
            if next_t310[ue_id] == -1 and next_n310[ue_id] >= cfg.rlf_n310:
                next_t310[ue_id] = 0
                started_t310 = True
                add_event("rlf", ue=int(ids[ue_id]), cell=serving_id, phase="start")
        elif in_sync[ue_id]:
            next_n311[ue_id] += 1
            next_n310[ue_id] = 0
            if next_t310[ue_id] >= 0 and next_n311[ue_id] >= cfg.rlf_n311:
                next_t310[ue_id] = -1
                next_n311[ue_id] = 0
                add_event("rlf", ue=int(ids[ue_id]), cell=serving_id, phase="stop")

        if next_t310[ue_id] >= 0 and not started_t310:
            next_t310[ue_id] += 1
            if next_t310[ue_id] >= t310_limit:
                add_event("rlf", ue=int(ids[ue_id]), cell=serving_id, phase="expire")
                drop_ue(ue_id, serving_id, "a")
                continue

        target = int(target_by_ue[ue_id])
        if target < 0:
            continue
        target_sinr = sinr[ue_id, target]
        if np.isnan(target_sinr):
            raise CoreInvariantError("on-cell SINR is NaN")
        ok = bool(target_sinr >= cfg.sinr_min_db)
        add_event(
            "handover",
            ue=int(ids[ue_id]),
            **{"from": serving_id, "to": target},
            forced=False,
            ok=ok,
            sinr_db=float(target_sinr),
        )
        if ok:
            next_serving[ue_id] = target
            reset_ue(ue_id)
        else:
            drop_ue(ue_id, serving_id, "b")

    return ConnectionResult(
        serving=next_serving,
        ttt_cnt=next_ttt,
        n310_cnt=next_n310,
        n311_cnt=next_n311,
        t310_step=next_t310,
        backlog_bit=next_backlog,
        sinr_hist_db=next_history,
        hist_len=next_hist_len,
        events=events,
    )
