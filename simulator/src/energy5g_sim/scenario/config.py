import json
from os import PathLike
from pathlib import Path
from types import UnionType
from typing import Any, NoReturn, get_args, get_origin

from ..kernel.errors import ConfigError
from .schema import FIELD_TYPES, IDENTITY_KEYS
from .schema import ScenarioConfig as ScenarioConfig
from .schema import cfg_hash as cfg_hash


def _reject_json_constant(token: str) -> NoReturn:
    raise ValueError(f"invalid JSON constant: {token}")


def _freeze(value: object, expected: object, label: str) -> object:
    if get_origin(expected) is UnionType:
        if value is None:
            return None
        expected = get_args(expected)[0]

    if get_origin(expected) is tuple:
        if not isinstance(value, list):
            raise ConfigError(f"{label} must be an array")
        item_types = get_args(expected)
        if len(item_types) == 2 and item_types[1] is Ellipsis:
            item_types = (item_types[0],) * len(value)
        if len(value) != len(item_types):
            raise ConfigError(f"{label} must contain {len(item_types)} items")
        return tuple(
            _freeze(item, item_type, f"{label}[{index}]")
            for index, (item, item_type) in enumerate(zip(value, item_types, strict=True))
        )

    if type(value) is expected or (expected is float and type(value) is int):
        return value
    raise ConfigError(f"{label} must have type {expected}")


def load(path: str | PathLike[str]) -> ScenarioConfig:
    """Load and validate an Indoor scenario JSON file."""
    try:
        data: object = json.loads(
            Path(path).read_text(encoding="utf-8"), parse_constant=_reject_json_constant
        )
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError("scenario JSON must contain an object")
    if unknown := data.keys() - FIELD_TYPES.keys():
        raise ConfigError(f"unknown scenario keys: {', '.join(sorted(unknown))}")
    if missing := FIELD_TYPES.keys() - data.keys():
        raise ConfigError(f"missing scenario keys: {', '.join(sorted(missing))}")

    values: dict[str, Any] = {}
    for name, expected in FIELD_TYPES.items():
        value = _freeze(data[name], expected, name)
        if isinstance(value, tuple) and name.startswith(("layer_", "ue_group_")):
            if len(value) != 1:
                raise ConfigError(f"{name} must contain exactly one item for Indoor")
        values[name] = value

    cfg = ScenarioConfig(**values)
    if cfg.schema_version != "0.4.0":
        raise ConfigError('schema_version must be "0.4.0"')
    if cfg.scenario != "indoor_hotspot":
        raise ConfigError('scenario must be "indoor_hotspot"')
    if cfg.role == "train" and cfg.base_ref is not None:
        raise ConfigError('base_ref must be null when role is "train"')
    if cfg.base_ref is None and cfg.role != "train":
        raise ConfigError('base_ref may be null only when role is "train"')
    return cfg


def load_pair(
    train_path: str | PathLike[str], test_path: str | PathLike[str]
) -> tuple[ScenarioConfig, ScenarioConfig]:
    """Load a train/test1 pair with only the declared differences."""
    train = load(train_path)
    test = load(test_path)
    if train.role != "train" or test.role != "test1":
        raise ConfigError('pair roles must be "train" and "test1", respectively')
    if test.base_ref != Path(train_path).name:
        raise ConfigError("test base_ref must match the train file name")
    if train.schema_version != test.schema_version or train.scenario != test.scenario:
        raise ConfigError("pair schema_version and scenario must match")

    allowed = IDENTITY_KEYS.union(test.shifted_params)
    unexpected = sorted(
        name for name in FIELD_TYPES.keys() - allowed if getattr(train, name) != getattr(test, name)
    )
    if unexpected:
        raise ConfigError(f"undeclared differences from train: {', '.join(unexpected)}")
    return train, test
