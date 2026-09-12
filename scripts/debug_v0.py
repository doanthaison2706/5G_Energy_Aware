"""Verbose local debug runner for the V0 simulator stack.

This script is intentionally operational/debug-facing. Regression checks belong
in tests/ and should be run with pytest.

Run from the repository root:
    python3 scripts/debug_v0.py
"""

from __future__ import annotations

from pathlib import Path
import sys

from gymnasium.utils.env_checker import check_env
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.actions import ActionMapping, attach_action_trace
from simulation_ai.envs import V0GymEnv
from simulation_ai.reward import V0RewardFunction
from simulation_ai.scenarios import load_scenario
from simulation_ai.simulator import V0Simulator


def print_section(title: str) -> None:
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


def print_kv(label: str, value: object) -> None:
    print(f"{label:<30} {value}")


def debug_scenario() -> None:
    print_section("Scenario")
    scenario = load_scenario("indoor_hotspot")
    for key in (
        "scenario_id",
        "num_cells",
        "episode_steps",
        "time_step_s",
        "carrier_frequency_ghz",
        "system_bandwidth_hz",
        "latency_threshold_ms",
        "drop_call_threshold",
        "prb_usage_threshold",
        "cpu_usage_threshold",
    ):
        print_kv(key, scenario[key])


def debug_control_loop() -> None:
    print_section("Control Loop Rollout")
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    observation = simulator.reset(seed=42)
    print_kv("observation_shape", observation.shape)
    print_kv("observation_dtype", observation.dtype)
    print_kv("observation_finite", bool(np.all(np.isfinite(observation))))
    action_mapping = ActionMapping.from_config(V0_CONFIG.action)
    pending_action = action_mapping.decode(
        action_mapping.encode(1.0, OperationMode.PERFORMANCE)
    )
    print_kv("action_space_size", action_mapping.size)

    action_indices = [
        action_mapping.encode(0.5, OperationMode.GREEN),
        action_mapping.encode(0.8, OperationMode.BALANCED),
        action_mapping.encode(1.0, OperationMode.PERFORMANCE),
    ]

    print()
    print(
        f"{'step':>4} {'request':>7} {'applied':>7} {'mode':<12} {'power':>5} "
        f"{'load':>6} {'prb':>6} {'lat_ms':>8} {'drop':>6} "
        f"{'energy_w':>9} {'reward':>8}"
    )
    for action_index in action_indices:
        requested_action = action_mapping.decode(action_index)
        result = simulator.step(requested_action.as_core_control())
        attach_action_trace(
            result.info,
            requested_action=requested_action,
            applied_action=pending_action,
        )
        pending_action = requested_action
        info = result.info
        print(
            f"{info['step']:>4} {action_index:>7} {str(info['applied_action']['action_index']):>7} "
            f"{info['applied_action']['operation_mode']:<12} "
            f"{info['applied_action']['power_level']:>5.1f} "
            f"{info['traffic']['traffic_load']:>6.2f} "
            f"{info['network_metrics']['prb_usage']:>6.2f} "
            f"{info['network_metrics']['latency_ms']:>8.2f} "
            f"{info['network_metrics']['drop_call_risk']:>6.2f} "
            f"{info['energy_metrics']['consumption_power_w']:>9.2f} "
            f"{result.reward:>8.3f}"
        )


def debug_reward() -> None:
    print_section("Reward Components")
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    simulator.reset(seed=42)
    action_mapping = ActionMapping.from_config(V0_CONFIG.action)
    action_index = action_mapping.encode(0.5, OperationMode.GREEN)
    requested_action = action_mapping.decode(action_index)
    pending_action = action_mapping.decode(
        action_mapping.encode(1.0, OperationMode.PERFORMANCE)
    )
    result = simulator.step(requested_action.as_core_control())
    attach_action_trace(
        result.info,
        requested_action=requested_action,
        applied_action=pending_action,
    )
    reward = result.info["reward"]
    for key in (
        "energy_saving_term",
        "qos_violation_penalty",
        "switching_penalty",
        "latency_violation",
        "drop_call_violation",
        "prb_usage_violation",
        "cpu_usage_violation",
        "reward",
    ):
        print_kv(key, f"{reward[key]:.6f}")

    reward_fn = V0RewardFunction(V0_CONFIG.reward, load_scenario("indoor_hotspot"))
    print_kv("reward_function", reward_fn.__class__.__name__)


def debug_gym_env() -> None:
    print_section("Gymnasium Environment")
    env = V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=7)
    observation, info = env.reset(seed=7)
    print_kv("observation_space", env.observation_space)
    print_kv("action_space", env.action_space)
    print_kv("reset_info", info)
    print_kv("reset_obs_in_space", env.observation_space.contains(observation))

    total_reward = 0.0
    steps = 0
    terminated = False
    truncated = False
    while not (terminated or truncated) and steps < 20:
        action = int(env.action_space.sample())
        observation, reward, terminated, truncated, _ = env.step(action)
        total_reward += reward
        steps += 1

    print_kv("sampled_steps", steps)
    print_kv("sampled_total_reward", f"{total_reward:.3f}")
    print_kv("last_obs_in_space", env.observation_space.contains(observation))

    check_env(V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=42), skip_render_check=True)
    print_kv("gymnasium_check_env", "pass")


def main() -> None:
    print("V0 debug report")
    print_kv("config_version", V0_CONFIG.version)
    print_kv("experiment_name", V0_CONFIG.experiment_name)

    debug_scenario()
    debug_control_loop()
    debug_reward()
    debug_gym_env()
    

    print_section("Summary")
    print("debug_v0=pass")


if __name__ == "__main__":
    main()
