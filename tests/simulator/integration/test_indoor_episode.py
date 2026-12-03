from dataclasses import asdict
from time import perf_counter

import numpy as np
import pytest

from energy5g_sim import Core

SEED = 7


def _run_episode(cfg, control, *, block_global_rng=False):
    core = Core()
    start = perf_counter()
    core.reset(cfg, SEED)

    def reject_global_rng(*args, **kwargs):
        pytest.fail("the core used a global numpy.random function after reset")

    with pytest.MonkeyPatch.context() as patch:
        if block_global_rng:
            for name in dir(np.random):
                value = getattr(np.random, name)
                if not name.startswith("_") and callable(value) and not isinstance(value, type):
                    patch.setattr(np.random, name, reject_global_rng)

        for index in range(1, 601):
            if block_global_rng:
                core.get_render_state()
                core.get_kpi_raw()
            result = core.step(control)
            assert result.info["step_index"] == index
            assert result.terminated is False
            assert result.truncated is (index == 600)
            assert np.all(result.obs.cell_u_ratio <= 1)
        if not block_global_rng:
            core.get_kpi_raw()
            core.get_render_state()

    assert result.obs.sim_time_s == 600
    with pytest.raises(RuntimeError):
        core.step(control)
    episode = core.get_kpi_raw_episode()
    return result.obs, episode, perf_counter() - start


@pytest.fixture(scope="module")
def run_fixture_episode(indoor_configs, all_on, sleep_k):
    results = {}

    def run(role, policy):
        key = (role, policy)
        if key not in results:
            cfg = indoor_configs[role]
            policy_fixture = {"all_on": all_on, "sleep_k": sleep_k}[policy]
            results[key] = _run_episode(cfg, policy_fixture(cfg))
        return results[key]
    return run


@pytest.mark.parametrize("role", ["train", "test1"])
@pytest.mark.parametrize("policy", ["all_on", "sleep_k"])
def test_T_INT_01_episode_600_seconds(role, policy, run_fixture_episode):
    obs, kpi, elapsed = run_fixture_episode(role, policy)
    on = 12 if policy == "all_on" else 6
    sleeping = 12 - on
    exact_power = on * (13.6 + 4 * 10 ** (-.7)) + sleeping * 8.6
    exact_energy_wh = exact_power / 6
    np.testing.assert_allclose(
        [obs.energy_kwh * 1000, kpi.energy_kwh * 1000],
        [exact_energy_wh, exact_energy_wh], rtol=1e-9, atol=0,
    )
    if policy == "all_on":
        assert abs(exact_energy_wh - 28.7962) <= 5e-5
    assert not any("uplink" in name or name.startswith("ul_") for name in vars(kpi))
    assert kpi.drop_b == kpi.ho_fail
    print(
        f"INDOOR {role} {policy} seed={SEED} seconds={elapsed:.3f} "
        f"drops={kpi.drop_a}/{kpi.drop_b}/{kpi.drop_c} "
        f"mean_ms={kpi.latency_mean_ms:.6f} p95_ms={kpi.latency_p95_ms:.6f} "
        f"energy_Wh={kpi.energy_kwh * 1000:.12f}",
        flush=True,
    )


def test_T_PERF_01_measure_train_all_on_episode(run_fixture_episode):
    _, _, elapsed = run_fixture_episode("train", "all_on")
    print(f"PERF train all_on seed={SEED} seconds={elapsed:.6f}", flush=True)


@pytest.fixture(scope="module")
def repeated_episode(indoor_configs, all_on):
    cfg = indoor_configs["train"]
    return _run_episode(cfg, all_on(cfg), block_global_rng=True)


def test_T_REP_01_episode_is_bit_exact_after_reordered_calls(run_fixture_episode, repeated_episode):
    for expected, actual in zip(run_fixture_episode("train", "all_on")[:2], repeated_episode[:2]):
        for field, value in asdict(expected).items():
            assert np.asarray(value).tobytes() == np.asarray(getattr(actual, field)).tobytes(), field


def test_T_RNG_02_full_episode_works_with_global_rng_blocked(run_fixture_episode, repeated_episode):
    expected = run_fixture_episode("train", "all_on")[1]
    actual = repeated_episode[1]
    for field, value in asdict(expected).items():
        assert np.asarray(value).tobytes() == np.asarray(getattr(actual, field)).tobytes(), field
