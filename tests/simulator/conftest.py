from pathlib import Path

import numpy as np
import pytest

from energy5g_sim import CoreControl, load_pair

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def indoor_configs():
    scenarios = ROOT / "configs/scenarios"
    train, test1 = load_pair(scenarios / "indoor_train.json", scenarios / "indoor_test1.json")
    return {"train": train, "test1": test1}


@pytest.fixture(scope="module")
def all_on():
    def control(cfg):
        size = cfg.layout_rows * cfg.layout_sites_per_row * cfg.cells_per_site
        tx_dbm = np.full(size, cfg.layer_tx_max_dbm[0], dtype=np.float64)
        return CoreControl(np.zeros(size, dtype=bool), tx_dbm)
    return control


@pytest.fixture(scope="module")
def sleep_k(all_on):
    def control(cfg, k=6):
        full = all_on(cfg)
        return CoreControl(np.arange(full.sleep.size) >= k, full.tx_dbm)
    return control


@pytest.fixture(scope="module")
def sleep_alt(all_on):
    def control(cfg):
        full = all_on(cfg)
        row, column = np.indices((cfg.layout_rows, cfg.layout_sites_per_row))
        sleep = ((row + column) % 2 == 1).ravel()
        return CoreControl(np.repeat(sleep, cfg.cells_per_site), full.tx_dbm)
    return control
