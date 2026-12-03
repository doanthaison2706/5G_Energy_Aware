import json
import re
from collections import Counter
from dataclasses import FrozenInstanceError, fields
from hashlib import sha256
from pathlib import Path

import pytest

from energy5g_sim import ConfigError, CoreInvariantError, ScenarioConfig, load, load_pair
from energy5g_sim.scenario.config import cfg_hash

SCENARIOS = Path(__file__).resolve().parents[3] / "configs" / "scenarios"
ROOT = Path(__file__).resolve().parents[3]
TRAIN = SCENARIOS / "indoor_train.json"
TEST1 = SCENARIOS / "indoor_test1.json"


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def test_T_CFG_01_valid_train_has_88_frozen_fields():
    cfg = load(TRAIN)
    assert isinstance(cfg, ScenarioConfig)
    assert len(fields(cfg)) == 88
    assert {field.name for field in fields(cfg)} == set(_read(TRAIN))
    assert cfg.base_ref is None
    assert cfg.layer_sf_corr_dist_m == ((10, 6, None),)
    assert cfg.ue_group_floor_height_m == (None,)
    assert cfg.ue_group_n_floors_max_range == (None,)
    with pytest.raises(FrozenInstanceError):
        cfg.name = "rewritten"
    assert issubclass(ConfigError, ValueError)
    assert issubclass(CoreInvariantError, RuntimeError)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("unknown_key", 1),
        ("n_rb", None),
        ("schema_version", "0.3.0"),
        ("scenario", "dense_urban"),
        ("layer_carrier_ghz", ["4.0"]),
        ("layer_carrier_ghz", [True]),
        ("ho_a3_offset_db", True),
        ("ue_group_h_ut_m", [True]),
        ("n_rb", True),
        ("o2i_enabled", 0),
        ("layer_name", [None]),
        ("layer_sf_corr_dist_m", [[None, 6, 10]]),
        ("ue_group_floor_height_m", None),
        ("ue_group_n_floors_max_range", [[4, None]]),
        ("shifted_params", [4]),
    ],
)
def test_T_CFG_01_rejects_bad_keys_and_values(tmp_path, key, value):
    data = _read(TRAIN)
    data[key] = value
    with pytest.raises(ConfigError, match=key):
        load(_write(tmp_path / TRAIN.name, data))


def test_T_CFG_01_rejects_missing_key(tmp_path):
    data = _read(TRAIN)
    del data["n_rb"]
    with pytest.raises(ConfigError, match="missing scenario keys: n_rb"):
        load(_write(tmp_path / TRAIN.name, data))


@pytest.mark.parametrize("content", [b'{"name":', b"[]", b'{"n_rb": NaN}', b"\xff"])
def test_T_CFG_01_rejects_malformed_or_non_object_json(tmp_path, content):
    path = tmp_path / TRAIN.name
    path.write_bytes(content)
    with pytest.raises(ConfigError):
        load(path)


def test_T_CFG_01_float_fields_accept_json_integers(tmp_path):
    data = _read(TRAIN)
    data["layer_carrier_ghz"] = [4]
    cfg = load(_write(tmp_path / TRAIN.name, data))
    assert type(cfg.layer_carrier_ghz[0]) is int
    assert cfg.cfg_hash == cfg_hash(data)
    assert cfg.cfg_hash != load(TRAIN).cfg_hash


def test_T_CFG_01_accepts_fractional_parameters(tmp_path):
    data = _read(TRAIN)
    data.update(ho_a3_offset_db=0.5, ue_group_h_ut_m=[1.5])
    cfg = load(_write(tmp_path / TRAIN.name, data))
    assert cfg.ho_a3_offset_db == 0.5
    assert cfg.ue_group_h_ut_m == (1.5,)


@pytest.mark.parametrize(
    ("source", "base_ref"),
    [(TRAIN, TRAIN.name), (TEST1, None), (TEST1, 1)],
    ids=["train-string", "test1-null", "test1-number"],
)
def test_T_CFG_01_rejects_base_ref_for_role(tmp_path, source, base_ref):
    data = _read(source)
    data["base_ref"] = base_ref
    with pytest.raises(ConfigError, match="base_ref"):
        load(_write(tmp_path / source.name, data))


def test_T_CFG_02_valid_pair():
    train, test = load_pair(TRAIN, TEST1)
    assert train.role == "train"
    assert test.role == "test1"
    assert test.base_ref == TRAIN.name
    assert test.n_ue_per_trxp != train.n_ue_per_trxp


def test_T_CFG_02_R_8_4_table_and_json_keys_match_one_to_one():
    notes = (ROOT / "docs/params/indoor_params_notes.md").read_text(encoding="utf-8")
    _, heading, rest = notes.partition("## 2. Bảng tham số\n")
    assert heading
    section = rest.split("\n## ", 1)[0]
    rows = re.findall(r"^\|\s*`([^`]+)`\s*\|", section, re.M)
    assert len(rows) == len(set(rows)) == 88

    for file in ("indoor_train.json", "indoor_test1.json"):
        source = ROOT / "configs" / "scenarios" / file
        keys = json.loads(
            source.read_text(encoding="utf-8"),
            object_pairs_hook=lambda pairs: [key for key, _ in pairs],
        )
        assert len(keys) == 88
        assert Counter(keys) == Counter(rows), file


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("n_rb", 272),
        ("layer_name", ["a", "b"]),
        ("ue_group_env", []),
        ("role", "train"),
        ("base_ref", "other_train.json"),
        ("base_ref", None),
    ],
)
def test_T_CFG_02_rejects_invalid_pair(tmp_path, key, value):
    test = _read(TEST1)
    test[key] = value
    with pytest.raises(ConfigError, match=key):
        load_pair(TRAIN, _write(tmp_path / TEST1.name, test))


def test_T_CFG_02_rejects_invalid_train_role(tmp_path):
    train = _read(TRAIN)
    train.update(role="test1", base_ref=TRAIN.name)
    with pytest.raises(ConfigError, match="roles"):
        load_pair(_write(tmp_path / TRAIN.name, train), TEST1)


def test_T_CFG_02_hash_is_canonical(tmp_path):
    data = _read(TRAIN)
    original_hash = load(TRAIN).cfg_hash
    assert re.fullmatch(r"[0-9a-f]{16}", original_hash)
    canonical_json = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert original_hash == sha256(canonical_json.encode("utf-8")).hexdigest()[:16]
    assert cfg_hash(data) == cfg_hash(load(TRAIN)) == original_hash

    path = tmp_path / TRAIN.name
    reversed_data = dict(reversed(list(data.items())))
    assert load(_write(path, reversed_data)).cfg_hash == original_hash

    reversed_data["description"] += " (đã đổi)"
    changed_hash = load(_write(path, reversed_data)).cfg_hash
    assert re.fullmatch(r"[0-9a-f]{16}", changed_hash)
    assert changed_hash != original_hash
