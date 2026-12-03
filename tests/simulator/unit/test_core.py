from dataclasses import FrozenInstanceError, asdict, replace
from functools import wraps
from math import log10
from pathlib import Path

import numpy as np
import pytest

from energy5g_sim import (
    ConfigError,
    Core,
    CoreControl,
    CoreInvariantError,
    KpiRaw,
    build_core,
    energy,
    load,
)
from energy5g_sim.engine import sim
from energy5g_sim.propagation import InHOfficeChannel
from energy5g_sim.state import Mode

CFG = load(Path(__file__).resolve().parents[3] / "configs/scenarios/indoor_train.json")


def _control(sleep=False, tx=23.0):
    return CoreControl(np.full(12, sleep, dtype=bool), np.full(12, tx))


def _same_observation(first, second):
    for name, expected in asdict(first).items():
        np.testing.assert_array_equal(getattr(second, name), expected)


def test_T_RST_01_same_seed_and_reset_during_episode():
    first = Core()
    obs = first.reset(CFG, 7)
    assert np.all(obs.cell_mode == Mode.on)
    assert np.all(obs.cell_tx_dbm == 23) and np.all(first._cell.u_prev_ratio == 0)
    eta_h, rate = sim.design_rate(CFG)
    assert eta_h > 0
    assert first._demand_bps in [rate * CFG.traffic_scale * q for q in CFG.load_profile_ratios]
    strongest = np.argmax(first._ue.rsrp_dbm, axis=1)
    max_rsrp = first._ue.rsrp_dbm[np.arange(len(strongest)), strongest]
    threshold = -174 + 10 * log10(CFG.scs_khz * 1000) + CFG.nf_db + CFG.sinr_min_db
    np.testing.assert_array_equal(first._ue.serving, np.where(max_rsrp >= threshold, strongest, -1))
    assert first._ue.sinr_hist_db.shape == (len(strongest), 10)
    assert first._ue.sinr_hist_db.dtype == np.float64
    assert first._ue.hist_len.shape == (len(strongest),)
    assert first._ue.hist_len.dtype == np.int32
    assert not first._ue.hist_len.any()
    first.step(_control())
    assert first._ue.hist_len.any()
    first.step(_control(True))
    _same_observation(obs, first.reset(CFG, 7))
    assert not first._ue.hist_len.any()
    assert first.get_kpi_raw_episode().energy_kwh == 0
    assert first.get_episode_latency_samples().size == 0


def test_T_CON_03_reset_rejects_nonintegral_rlf_windows():
    with pytest.raises(ConfigError, match="physics_step_s must divide both RLF evaluation windows"):
        Core().reset(replace(CFG, physics_step_s=0.03), 7)


def test_T_TYPE_01_observation_step_and_render_are_independent_copies():
    core = Core()
    initial = core.reset(CFG, 7)
    initial.cell_cpu_pct[:] = -999
    with pytest.raises(FrozenInstanceError):
        initial.energy_kwh = 4
    result = core.step(_control())
    reference = build_core(CFG, 7).step(_control())
    _same_observation(reference.obs, result.obs)
    assert result.terminated is result.truncated is False
    assert isinstance(result.events, list)
    assert isinstance(result.kpi, KpiRaw)
    assert result.info["clipped"].dtype == np.bool_
    assert result.info["step_index"] == 1
    for field, dtype in {
        "cell_mode": np.int8, "cell_n_ue": np.int32, "cell_tx_dbm": np.float64,
        "cell_u_ratio": np.float64, "cell_cpu_pct": np.float64, "cell_p_w": np.float64,
    }.items():
        array = getattr(result.obs, field)
        assert array.shape == (12,) and array.dtype == dtype
    render = core.get_render_state()
    same = core.get_render_state()
    for field in render:
        np.testing.assert_array_equal(render[field], same[field])
    render["serving"][:] = -1
    assert np.any(core.get_render_state()["serving"] >= 0)


def test_T_STEP_01_truncates_at_600_and_rejects_601():
    core = build_core(replace(CFG, n_ue_per_trxp=0), 7)
    for step in range(1, 601):
        result = core.step(_control())
        assert result.truncated is (step == 600)
        assert result.terminated is False
    assert result.obs.sim_time_s == 600 and result.info["step_index"] == 600
    with pytest.raises(RuntimeError):
        core.step(_control())


@pytest.mark.parametrize("invalid, error", [
    (None, TypeError),
    (CoreControl([False] * 12, np.full(12, 23.)), TypeError),
    (CoreControl(np.zeros(12, dtype=int), np.full(12, 23.)), TypeError),
    (CoreControl(np.ones(12, dtype=bool), np.full(12, 23)), TypeError),
    (CoreControl(np.zeros(12, dtype=bool), [23.] * 12), TypeError),
    (CoreControl(np.ones((12, 1), dtype=bool), np.full(12, 23.)), ValueError),
    (CoreControl(np.ones(12, dtype=bool), np.full(1, 23.)), ValueError),
    (_control(True, np.nan), ValueError),
    (_control(True, np.inf), ValueError),
])
def test_T_ERR_01_invalid_control_is_rejected_before_state_changes(invalid, error):
    core = build_core(CFG, 7)
    before = core.get_render_state()
    with pytest.raises(error):
        core.step(invalid)
    after = core.get_render_state()
    for field in before:
        np.testing.assert_array_equal(after[field], before[field])
    expected = build_core(CFG, 7).step(_control())
    _same_observation(core.step(_control()).obs, expected.obs)


def test_T_ERR_01_reset_seed_and_calls_before_reset():
    core = Core()
    for method in (core.get_kpi_raw, core.get_render_state, lambda: core.step(_control())):
        with pytest.raises(RuntimeError):
            method()
    for seed, error in (("7", TypeError), (True, TypeError), (-1, ValueError)):
        with pytest.raises(error):
            core.reset(CFG, seed)


def test_T_ERR_01_clip_flags_include_sleep_and_waking():
    core = build_core(CFG, 7)
    sleep = _control(True, 0)
    asleep = core.step(CoreControl(sleep.sleep, sleep.tx_dbm.astype(np.float32)))
    assert asleep.kpi.n_clipped == 12 and np.all(asleep.info["clipped"])
    assert np.all(asleep.obs.cell_tx_dbm == 3)
    waking = core.step(_control(False, 40.))
    assert np.all(waking.obs.cell_mode == Mode.waking)
    assert np.all(waking.obs.cell_tx_dbm == 23)
    assert waking.kpi.n_clipped == 12 and np.all(waking.info["clipped"])
    assert waking.obs.n_connected == 0 and np.isnan(waking.obs.latency_mean_ms)
    assert core.step(_control()).obs.n_connected > 0


def test_T_ERR_01_reports_internal_invariant_failure_before_raising(monkeypatch, caplog):
    core = build_core(CFG, 7)

    def invalid_loss(cell_pos, ue_pos):
        shape = (len(ue_pos), len(cell_pos))
        return np.full(shape, np.nan), np.zeros(shape, dtype=bool)

    monkeypatch.setattr(core._channel, "loss_db", invalid_loss)
    with pytest.raises(CoreInvariantError, match="channel loss must be finite"):
        core.step(_control())
    assert "Physics step 1: channel loss must be finite" in caplog.text


def test_T_EDGE_01_empty_ue_state():
    core = build_core(replace(CFG, n_ue_per_trxp=0), 7)
    result = core.step(_control())
    assert result.kpi.n_ue == result.obs.n_connected == 0
    assert result.kpi.n_connected_mean == 0
    assert np.isnan([result.kpi.latency_mean_ms, result.kpi.latency_p95_ms]).all()
    assert core.get_render_state()["ue_pos_m"].shape == (0, 3)


def test_T_ORD_01_physics_order_and_control_application(monkeypatch):
    core = build_core(replace(CFG, n_ue_per_trxp=0), 7)
    calls = []
    def spy(owner, name):
        original = getattr(owner, name)
        @wraps(original)
        def record(*args, **kwargs):
            calls.append(name)
            return original(*args, **kwargs)
        monkeypatch.setattr(owner, name, record)

    spine = [
        (sim.mobility, "move_ues"), (InHOfficeChannel, "loss_db"), (sim, "rsrp_from_loss"),
        (sim, "sinr_matrix"), (sim.connectivity, "connection_step"), (sim.scheduling, "schedule"),
        (energy, "cpu"), (energy, "power"), (energy, "tick_wake"),
    ]
    for owner, name in [(energy, "apply_control"), *spine]:
        spy(owner, name)
    core.step(_control())
    assert calls == ["apply_control"] + [name for _, name in spine] * 25


def test_T_LOG_01a_core_emits_ordered_events_without_opening_files(monkeypatch):
    core = build_core(replace(CFG, episode_length_s=1.), 7)
    def forbid_open(*args, **kwargs):
        pytest.fail("Core attempted to open a file")
    monkeypatch.setattr("builtins.open", forbid_open)
    result = core.step(_control(True, 0.))
    assert result.truncated
    assert result.events[-1]["ev"] == "episode_end"
    assert set(result.events[-1]) == {"ev", "step", "t_s", *asdict(core.get_kpi_raw_episode())}
    assert [event["step"] for event in result.events] == sorted(
        event["step"] for event in result.events
    )
    assert {event["ev"] for event in result.events} == {"cell_mode", "clip", "drop", "episode_end"}
    for event in result.events:
        assert type(event["step"]) is int
        assert event["t_s"] == event["step"] * CFG.physics_step_s
    assert result.kpi.drop_c == sum(event["ev"] == "drop" for event in result.events)
