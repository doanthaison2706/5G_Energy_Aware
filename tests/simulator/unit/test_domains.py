import ast
from math import log10
from pathlib import Path

import numpy as np
import pytest
from numpy.random import Generator

from energy5g_sim import Core, CoreControl, connectivity, energy, load, mobility, scheduling
from energy5g_sim.propagation import InHOfficeChannel

ROOT = Path(__file__).resolve().parents[3]
CFG = load(ROOT / "configs/scenarios/indoor_train.json")


class ConstantChannel:
    def reset(self, cfg, rngs):
        assert all(isinstance(rng, Generator) for family in rngs.values() for rng in family)

    def loss_db(self, cell_pos_m, ue_pos_m):
        loss = self.median_loss_db(cell_pos_m, ue_pos_m)
        return loss, np.ones(loss.shape, dtype=bool)

    def median_loss_db(self, cell_pos_m, ue_pos_m):
        return np.full((len(ue_pos_m), len(cell_pos_m)), 80.)


def test_T_CH_02_core_calls_channel_then_computes_rsrp():
    core = Core(channel=ConstantChannel())
    core.reset(CFG, 7)
    core.step(CoreControl(np.zeros(12, dtype=bool), np.full(12, 23.)))
    np.testing.assert_allclose(core._ue.rsrp_dbm, 23 - 10 * log10(3276) - 80, rtol=0, atol=1e-9)


@pytest.mark.parametrize("option, domain, interface", [
    ("channel", InHOfficeChannel(), ("reset", "median_loss_db", "loss_db")),
    ("mobility_model", mobility, ("place_ues", "move_ues")),
    ("connectivity_model", connectivity, ("connection_step",)),
    ("scheduler", scheduling, ("schedule",)),
    ("energy_model", energy, ("init_cells", "apply_control", "cpu", "power", "tick_wake")),
])
def test_T_DOM_01_swap_one_domain_at_a_time(option, domain, interface):
    calls = set()
    def track(name):
        def call(*args, **kwargs):
            calls.add(name)
            return getattr(domain, name)(*args, **kwargs)
        return staticmethod(call)

    double = type("DomainDouble", (), {name: track(name) for name in interface})()
    core = Core(**{option: double})
    core.reset(CFG, 7)
    core.step(CoreControl(np.zeros(12, dtype=bool), np.full(12, 23.)))
    assert calls == set(interface)


def test_T_DOM_01_state_is_a_leaf_and_domains_do_not_import_one_another():
    package = ROOT / "simulator/src/energy5g_sim"
    domains = {"propagation", "mobility", "connectivity", "scheduling", "energy"}
    for path in [package / "state.py", *(p for name in domains for p in (package/name).glob("*.py"))]:
        ast_tree = ast.parse(path.read_text(encoding="utf-8"))
        forbidden = domains - {path.parent.name}
        for node in ast.walk(ast_tree):
            if isinstance(node, ast.Import):
                imports = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                imports = [node.module or "", *(alias.name for alias in node.names)]
            else:
                continue
            if path.name == "state.py":
                assert all(not name.startswith("energy5g_sim") for name in imports)
            assert not any(forbidden.intersection(name.split(".")) for name in imports)
