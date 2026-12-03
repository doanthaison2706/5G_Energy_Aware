"""Assemble the default Indoor simulation and start its first episode."""

from energy5g_sim.engine.sim import Core
from energy5g_sim.scenario.config import ScenarioConfig


def build_core(cfg: ScenarioConfig, seed: int) -> Core:
    core = Core()
    core.reset(cfg, seed)
    return core
