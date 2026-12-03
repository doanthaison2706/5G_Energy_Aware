"""Opt-in all-on drop diagnosis and fixed-trace RLF replay."""

import csv
import os
from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np
import pytest

from energy5g_sim import Core, load
from energy5g_sim.connectivity import rlf_step_counts
from energy5g_sim.engine.design import design_rate
from energy5g_sim.state import Mode

OUT = Path(__file__).parent / "_out" / "step10"
CONFIGS = {"C0": -6, "C1": -8}
VARIANTS = {"current": (1, 1), "mean5": (5, 1), "n5": (1, 5), "mean5_n5": (5, 5)}
DISTANCE_BINS = (0, 5, 10, 20, np.inf)
SYNC_MARGIN_BINS = (0, 0.5, 1, 1.5, 2)


def _cause(sinr, snr, theta):
    if snr < theta:
        return "coverage"
    return "interference" if sinr < theta else "buffer"


class MeasuredCore(Core):
    def capture(self, key, cfg):
        self.key = key
        shape = (self._episode_steps, self._ue.serving.size)
        self.serving = np.empty(shape, dtype=np.int16)
        self.sinr = np.full(shape, np.nan)
        self.t310 = np.empty(shape, dtype=np.int16)
        self.noise_dbm = -174 + 10 * np.log10(cfg.scs_khz * 1000) + cfg.nf_db
        self.t310_limit = round(cfg.rlf_timer_s / cfg.physics_step_s)
        self.rlf_windows = rlf_step_counts(cfg.physics_step_s)
        self.start_snr = {}
        self.drop_rows = []
        self.drop_counts = Counter()
        self.prior_drops = Counter()
        self.awaiting_attach = {}
        self.u_sum = np.zeros_like(self._cell.u_prev_ratio)
        self.n_ue_sum = np.zeros_like(self.u_sum)
        self.steps = 0

    def _radio(self, cfg, channel, cell, pos):
        rsrp, self.radio_sinr = super()._radio(cfg, channel, cell, pos)
        return rsrp, self.radio_sinr

    def _physics(self, cfg, step, newly_sleeping):
        ue, cell = self._ue, self._cell
        old_serving, old_t310, old_count = ue.serving, ue.t310_step, cell.n_ue
        result = super()._physics(cfg, step, newly_sleeping)
        assert step == self.steps + 1
        self.steps = step
        slot = step - 1
        connected = np.flatnonzero(old_serving >= 0)
        self.serving[slot], self.t310[slot] = old_serving, old_t310
        self.sinr[slot, connected] = self.radio_sinr[connected, old_serving[connected]]
        assert np.all(cell.mode == Mode.on) and np.isfinite(ue.rsrp_dbm).all()
        assert np.all((0 <= cell.u_prev_ratio) & (cell.u_prev_ratio <= 1))
        assert np.all((0 <= cell.u_ratio) & (cell.u_ratio <= 1))
        self.u_sum += cell.u_prev_ratio
        self.n_ue_sum += old_count

        for user in np.flatnonzero((old_serving < 0) & (ue.serving >= 0)):
            if row := self.awaiting_attach.pop(user, None):
                row["reattach_step"] = step
                row["reattach_cell"] = int(ue.serving[user])
                row["same_cell"] = row["reattach_cell"] == row["serving"]

        drops = [event for event in result[0] if event["ev"] == "drop"]
        assert len(drops) == len({event["ue"] for event in drops})
        self.drop_counts.update(event["kind"] for event in drops)
        for event in result[0]:
            if event["ev"] == "rlf" and event["phase"] == "start":
                user, serving = event["ue"], event["cell"]
                self.start_snr[user] = ue.rsrp_dbm[user, serving] - self.noise_dbm

        if any(event["kind"] == "a" for event in drops):
            # The channel samples the same deterministic fields at these positions.
            _, los = self._channel.loss_db(cell.pos_m, ue.pos_m)
        for event in drops:
            user, serving = event["ue"], event["cell"]
            if event["kind"] == "a":
                assert event["step"] == step and serving == old_serving[user] >= 0
                assert ue.serving[user] == -1 and ue.backlog_bit[user] == 0
                assert user not in self.awaiting_attach
                assert old_t310[user] == self.t310_limit - 1
                row = self._drop_row(cfg, step, user, serving, los[user, serving], old_count)
                self.drop_rows.append(row)
                self.awaiting_attach[user] = row
            self.prior_drops[user] += 1
        return result

    def _drop_row(self, cfg, step, user, serving, los, old_count):
        cell, ue = self._cell, self._ue
        theta = cfg.sinr_min_db
        rsrp = float(ue.rsrp_dbm[user, serving])
        snr = rsrp - self.noise_dbm
        sinr = self.sinr[step - 1, user]
        start_step = step - self.t310_limit
        start_slot = start_step - 1
        start_sinr = self.sinr[start_slot, user]
        start_snr = self.start_snr[user]
        assert np.isfinite([rsrp, snr, sinr, start_snr, start_sinr]).all()
        assert sinr <= snr + 1e-10 and start_sinr <= start_snr + 1e-10
        w_out, w_in, interval = self.rlf_windows
        assert start_step % interval == 0
        start_window = self.sinr[start_step - w_out:start_step, user]
        assert start_window.size == w_out and start_window.mean() < theta
        if step % interval == 0:
            end_window = self.sinr[step - w_in:step, user]
            assert end_window.size == w_in and end_window.mean() < theta + cfg.rlf_in_sync_offset_db
        assert self.t310[start_slot, user] == -1 and self.serving[start_slot, user] == serving
        prev = start_slot - 1
        prev_sync = None
        if prev >= 0 and self.serving[prev, user] == serving and self.t310[prev, user] == -1:
            prev_sync = self.sinr[prev, user]
        x, y = ue.pos_m[user, :2]
        dx, dy = ue.pos_m[user, :2] - cell.pos_m[serving, :2]
        return {
            **self.key, "step": step, "ue": user, "serving": serving, "x_m": x, "y_m": y,
            "los": bool(los), "distance_2d_m": np.hypot(dx, dy), "rsrp_dbm": rsrp,
            "sinr_db": sinr, "snr_db": snr, "u_prev": cell.u_prev_ratio[serving],
            "serving_n_ue": int(old_count[serving]), "prior_drops": self.prior_drops[user],
            "reattach_step": None, "reattach_cell": None, "same_cell": None,
            "cause_at_expiry": _cause(sinr, snr, theta), "t310_start_step": start_step,
            "start_sinr_db": start_sinr, "start_snr_db": start_snr,
            "cause_at_start": _cause(start_sinr, start_snr, theta),
            "prev_sync_sinr_db": prev_sync,
            "prev_sync_margin_db": None if prev_sync is None else prev_sync - theta,
            "previous_t310": self.t310[step - 2, user] >= 0,
        }


def _smoothed_sinr(serving, sinr, window, *, mean_db=False):
    if window == 1:
        return sinr
    windows = np.lib.stride_tricks.sliding_window_view
    cells = windows(serving, window, axis=0)
    same_cell = (cells[..., 0] >= 0) & np.all(cells == cells[..., :1], axis=-1)
    values = sinr if mean_db else 10 ** (sinr / 10)
    averaged = windows(values, window, axis=0).mean(axis=-1)
    filtered = np.full_like(sinr, np.nan)
    if mean_db:
        filtered[window - 1:][same_cell] = averaged[same_cell]
        return filtered
    np.log10(averaged, where=same_cell, out=filtered[window - 1:])
    return 10 * filtered


def _replay(serving, sinr, theta, theta_in, limit, window, indications, *, rlf_windows=None):
    if rlf_windows is None:
        interval = 1
        sampled_out = sampled_in = _smoothed_sinr(serving, sinr, window)
    else:
        w_out, w_in, interval = rlf_windows
        sampled_out = _smoothed_sinr(serving, sinr, w_out, mean_db=True)
        sampled_in = _smoothed_sinr(serving, sinr, w_in, mean_db=True)
    n_ue = serving.shape[1]
    n310 = np.zeros(n_ue, dtype=int)
    n311 = np.zeros_like(n310)
    expiry = np.zeros_like(n310)
    previous = np.full(n_ue, -1)
    events = []
    for step, (cells, out_db, in_db) in enumerate(
        zip(serving, sampled_out, sampled_in, strict=True), start=1,
    ):
        reset = (cells < 0) | (cells != previous)
        n310[reset] = n311[reset] = expiry[reset] = 0
        previous = cells

        on_tick = step % interval == 0
        in_sync = on_tick & (in_db >= theta_in)
        out_sync = on_tick & (out_db < theta) & ~in_sync
        n310[out_sync] += 1
        n310[in_sync] = 0
        n311[in_sync] += 1
        n311[out_sync] = 0
        start = out_sync & (expiry == 0) & (n310 >= indications)
        stop = in_sync & (expiry != 0) & (n311 >= indications)
        expiry[start] = step + limit
        expiry[stop] = n311[stop] = 0
        expired = expiry == step
        events.extend((step, int(user)) for user in np.flatnonzero(expired))
        n310[expired] = n311[expired] = expiry[expired] = 0
    return events


def _check_replay():
    serving = np.zeros((15, 1), dtype=int)
    sinr = np.full(serving.shape, -7.0)
    expected = [(4, 8, 12), (8, 12), (8,), (12,)]
    for (window, count), steps in zip(VARIANTS.values(), expected, strict=True):
        assert _replay(serving, sinr, -6, -4, 3, window, count) == [(s, 0) for s in steps]
    serving[3] = -1
    sinr[3] = np.nan
    assert _replay(serving, sinr, -6, -4, 3, 5, 1) == [(12, 0)]


def _measure_episode(cfg, key, control):
    started = perf_counter()
    core = MeasuredCore()
    core.reset(cfg, key["seed"])
    core.capture(key, cfg)
    _, rate = design_rate(cfg)
    assert core._demand_bps == rate * cfg.traffic_scale and not control.sleep.any()
    controls = round(cfg.episode_length_s / cfg.control_step_s)
    for index in range(1, controls + 1):
        result = core.step(control)
        assert result.info["step_index"] == index and not result.terminated
        assert result.truncated == (index == controls)
    assert result.obs.sim_time_s == cfg.episode_length_s and core.steps == core._episode_steps
    kpi = core.get_kpi_raw_episode()
    assert np.isfinite(list(vars(kpi).values())).all()
    assert tuple(core.drop_counts[k] for k in "abc") == (kpi.drop_a, kpi.drop_b, kpi.drop_c)
    assert len(core.drop_rows) == kpi.drop_a and kpi.drop_b == kpi.ho_fail and kpi.drop_c == 0
    connected = core.serving >= 0
    assert np.array_equal(np.isnan(core.sinr), ~connected)
    assert np.isfinite(core.sinr[connected]).all()
    return core, kpi, perf_counter() - started


def _episode(cfg, key, control):
    started = perf_counter()
    core, kpi, sim_s = _measure_episode(cfg, key, control)
    connected = core.serving >= 0
    theta = cfg.sinr_min_db
    theta_in = theta + cfg.rlf_in_sync_offset_db
    sync = core.sinr[connected & (core.t310 == -1)] - theta

    replay_start = perf_counter()
    replay = {}
    for name, (window, indications) in VARIANTS.items():
        drop_events = _replay(
            core.serving, core.sinr, theta, theta_in, core.t310_limit, window, indications,
            rlf_windows=core.rlf_windows if name == "current" else None,
        )
        if name == "current":
            assert drop_events == [(row["step"], row["ue"]) for row in core.drop_rows]
        replay[name] = len(drop_events)
    replay_s = perf_counter() - replay_start
    np.savez_compressed(
        OUT / f"trace_{key['config']}_seed{key['seed']}.npz",
        step=np.arange(1, core.steps + 1), ue=np.arange(kpi.n_ue),
        serving=core.serving, sinr_db=core.sinr, t310=core.t310,
        physics_step_s=cfg.physics_step_s, theta_db=theta, theta_in_db=theta_in,
        t310_limit_steps=core.t310_limit,
    )
    # The upper edge of the SYNC buffer is exclusive.
    sync_hist = np.histogram(sync[sync < theta_in - theta], SYNC_MARGIN_BINS)[0]
    episode = {
        **key, "kpi_drop_a": kpi.drop_a, "kpi_drop_b": kpi.drop_b,
        "kpi_drop_c": kpi.drop_c, "n_ue": kpi.n_ue, "steps": core.steps,
        "none_samples": int((~connected).sum()), "sim_s": sim_s, "replay_s": replay_s,
        "runtime_s": perf_counter() - started, "sync_samples": sync.size, "sync_hist": sync_hist,
        "u_sum": core.u_sum, "n_ue_sum": core.n_ue_sum,
    }
    return episode, core.drop_rows, {**key, **replay}


def _pct(count, total):
    return 100 * count / total if total else None


def _summary(key, episodes, drops):
    count = len(drops)
    expiry = Counter(row["cause_at_expiry"] for row in drops)
    onset = Counter(row["cause_at_start"] for row in drops)
    drop_by_ue = Counter((row["config"], row["seed"], row["ue"]) for row in drops)
    rejoined = [row for row in drops if row["reattach_cell"] is not None]
    same = sum(row["same_cell"] for row in rejoined)
    los = sum(row["los"] for row in drops)
    distance = np.histogram([row["distance_2d_m"] for row in drops], DISTANCE_BINS)[0]
    prev_sync = [
        row["prev_sync_margin_db"] for row in drops if row["prev_sync_margin_db"] is not None
    ]
    prev_buffer = [value for value in prev_sync if 0 <= value < SYNC_MARGIN_BINS[-1]]
    sync_hist = np.sum([ep["sync_hist"] for ep in episodes], axis=0)
    sync_total = sum(ep["sync_samples"] for ep in episodes)
    summary = {
        **key, "drop_a": count,
        **{field: sum(ep[field] for ep in episodes) for field in (
            "kpi_drop_a", "kpi_drop_b", "kpi_drop_c", "none_samples",
            "sim_s", "replay_s", "runtime_s",
        )},
        **{f"expiry_{kind}": expiry[kind] for kind in ("interference", "coverage", "buffer")},
        **{f"expiry_{kind}_pct": _pct(expiry[kind], count)
           for kind in ("interference", "coverage", "buffer")},
        "onset_interference": onset["interference"], "onset_coverage": onset["coverage"],
        "onset_buffer": onset["buffer"],
        "onset_interference_pct": _pct(onset["interference"], count),
        "los": los, "nlos": count - los,
        **dict(zip(
            ("dist_lt5", "dist_5_lt10", "dist_10_lt20", "dist_ge20"), distance, strict=True,
        )),
        "ue_with_a": len(drop_by_ue), "ue_with_repeated_a": sum(n > 1 for n in drop_by_ue.values()),
        "reattached": len(rejoined), "reattach_pending": count - len(rejoined),
        "same_cell": same, "same_cell_pct": _pct(same, len(rejoined)),
        "prev_sync_samples": len(prev_sync), "prev_sync_buffer_samples": len(prev_buffer),
        "previous_t310": sum(row["previous_t310"] for row in drops),
        "sync_samples": sync_total, "sync_buffer_samples": int(sync_hist.sum()),
        "sync_buffer_pct": _pct(int(sync_hist.sum()), sync_total),
    }
    labels = ("0_lt0_5", "0_5_lt1", "1_lt1_5", "1_5_lt2")
    prev_hist = np.histogram(prev_buffer, SYNC_MARGIN_BINS)[0]
    for label, n_sync, n_prev in zip(labels, sync_hist, prev_hist, strict=True):
        summary[f"sync_margin_{label}"] = n_sync
        summary[f"prev_sync_margin_{label}"] = n_prev
    assert summary["kpi_drop_a"] == count == sum(expiry.values()) == sum(distance)
    assert count == onset["interference"] + onset["coverage"] + onset["buffer"]
    return summary


def _cells(key, episodes, drops):
    steps = sum(ep["steps"] for ep in episodes)
    u_mean = np.sum([ep["u_sum"] for ep in episodes], axis=0) / steps
    n_ue_mean = np.sum([ep["n_ue_sum"] for ep in episodes], axis=0) / steps
    rows = []
    for cell, (u, n_ue) in enumerate(zip(u_mean, n_ue_mean, strict=True)):
        events = [row for row in drops if row["serving"] == cell]
        rows.append({
            **key, "cell": cell, "drop_a": len(events), "drop_pct": _pct(len(events), len(drops)),
            "u_prev_at_drop_mean": mean(row["u_prev"] for row in events) if events else None,
            "n_ue_at_drop_mean": mean(row["serving_n_ue"] for row in events) if events else None,
            "u_prev_episode_mean": u, "n_ue_episode_mean": n_ue,
        })
    return rows


def _write(name, rows, *, out_dir=OUT):
    with (out_dir / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


@pytest.mark.skipif(os.getenv("ENERGY5G_STEP10") != "1", reason="opt-in six-episode diagnosis")
def test_indoor_step10_drop_diagnosis(indoor_configs, all_on):
    started = perf_counter()
    _check_replay()
    OUT.mkdir(parents=True, exist_ok=True)
    episodes, drops, replays = [], [], []
    for config, seed in product(CONFIGS, (0, 1, 2)):
        cfg = replace(
            indoor_configs["train"], sinr_min_db=CONFIGS[config], load_profile_ratios=(1.0,),
            rlf_in_sync_offset_db=2, rlf_n310=1, rlf_n311=1, design_peak_prb_ratio=0.75,
        )
        episode, events, replay = _episode(cfg, {"config": config, "seed": seed}, all_on(cfg))
        episodes.append(episode)
        drops.extend(events)
        replays.append(replay)
        print(f"STEP10 {config}/{seed}: {len(events)} drop (a), {episode['runtime_s']:.2f}s",
              flush=True)

    _write("drops_a.csv", drops)
    groups = [(ep["config"], ep["seed"]) for ep in episodes]
    groups.extend((config, "all") for config in CONFIGS)
    groups.append(("all", "all"))
    summaries, cells = [], []
    for config, seed in groups:
        key = {"config": config, "seed": seed}
        selected = [ep for ep in episodes if config in ("all", ep["config"])
                    and seed in ("all", ep["seed"])]
        selected_drops = [row for row in drops if config in ("all", row["config"])
                          and seed in ("all", row["seed"])]
        summaries.append(_summary(key, selected, selected_drops))
        cells.extend(_cells(key, selected, selected_drops))
        if seed == "all":
            replays.append({**key, **{
                name: sum(row[name] for row in replays if row["seed"] != "all"
                          and config in ("all", row["config"]))
                for name in VARIANTS
            }})
    _write("summary_b.csv", summaries)
    _write("cells_b.csv", cells)
    _write("replay_c.csv", replays)
    print(f"STEP10 completed in {perf_counter() - started:.2f}s", flush=True)


@pytest.mark.skipif(os.getenv("ENERGY5G_STEP12") != "1", reason="opt-in three-seed RLF diagnosis")
def test_T_CON_03_step12_train_all_on_diagnosis(all_on):
    train = Path(__file__).resolve().parents[3] / "configs/scenarios/indoor_train.json"
    cfg = replace(load(train), load_profile_ratios=(1.0,))
    assert (cfg.sinr_min_db, cfg.rlf_n310, cfg.rlf_n311) == (-8, 1, 1)
    control = all_on(cfg)
    rows = []
    for seed in (0, 1, 2):
        core, kpi, seconds = _measure_episode(cfg, {"seed": seed}, control)
        replay = _replay(
            core.serving, core.sinr, cfg.sinr_min_db,
            cfg.sinr_min_db + cfg.rlf_in_sync_offset_db, core.t310_limit, 1, cfg.rlf_n310,
            rlf_windows=core.rlf_windows,
        )
        assert replay == [(row["step"], row["ue"]) for row in core.drop_rows]
        rows.append({
            "seed": seed, "n_ue": kpi.n_ue, "drop_a": kpi.drop_a, "drop_b": kpi.drop_b,
            "drop_c": kpi.drop_c, "ue_with_drop": len(core.prior_drops),
            "drop_per_ue": (kpi.drop_a + kpi.drop_b + kpi.drop_c) / kpi.n_ue,
            "latency_mean_ms": kpi.latency_mean_ms,
            "latency_samples": core.get_episode_latency_samples().size, "runtime_s": seconds,
        })
        print(f"STEP12 {rows[-1]}", flush=True)

    totals = {key: sum(row[key] for row in rows) for key in (
        "n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "latency_samples", "runtime_s",
    )}
    rows.append({
        "seed": "all", **totals,
        "drop_per_ue": (totals["drop_a"] + totals["drop_b"] + totals["drop_c"]) / totals["n_ue"],
        "latency_mean_ms": sum(row["latency_mean_ms"] * row["latency_samples"] for row in rows)
        / totals["latency_samples"],
    })
    out_dir = OUT.with_name("step12")
    out_dir.mkdir(parents=True, exist_ok=True)
    _write("summary.csv", rows, out_dir=out_dir)
