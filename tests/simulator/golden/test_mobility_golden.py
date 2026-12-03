from pathlib import Path

import numpy as np

from energy5g_sim import load
from energy5g_sim.mobility import move_ues

CFG = load(Path(__file__).resolve().parents[3] / "configs/scenarios/indoor_train.json")


def test_T_MOB_01_vd11_reflection():
    pos, heading = move_ues(CFG, [[119.99, 25, 1], [.01, 25, 1]], [0, np.pi])
    exact = [35993 / 300, 7 / 300]
    np.testing.assert_allclose(pos[:, 0], exact, rtol=0, atol=1e-9)
    np.testing.assert_allclose(exact, [119.976667, .023333], rtol=0, atol=5e-7)
    np.testing.assert_allclose(heading, [np.pi, 0], rtol=0, atol=1e-14)


def test_T_MOB_01_full_episode_positions_and_displacements():
    pos = np.array([[119.99, 49.995, 1], [.01, .01, 1]], dtype=np.float64)
    heading = np.array([.3, 4.], dtype=np.float64)
    limits = np.array([120., 50.])
    distance = CFG.ue_group_speed_kmh[0] / 3.6 * CFG.physics_step_s
    for _ in range(15_000):
        unreflected = pos[:, :2] + distance * np.column_stack((np.cos(heading), np.sin(heading)))
        expected = limits - np.abs(unreflected % (2 * limits) - limits)
        next_pos, heading = move_ues(CFG, pos, heading)
        assert np.all(np.abs(next_pos[:, :2] - expected) <= 1e-9)
        assert np.all((next_pos[:, :2] >= 0) & (next_pos[:, :2] <= limits))
        assert np.all(np.linalg.norm(next_pos - pos, axis=1) <= distance + 1e-9)
        pos = next_pos
