from pathlib import Path

from energy5g_sim import __version__

ROOT = Path(__file__).resolve().parents[3]


def test_T_REL_01_version_changelog_and_current_workspace_layout():
    assert __version__ == "0.2.0"
    metadata = (ROOT / "simulator/pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{__version__}"' in metadata
    assert 'requires-python = ">=3.10"' in metadata
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in changelog
    assert all(f"Bước {step} —" in changelog for step in range(1, 7))
    package = Path("simulator/src/energy5g_sim")
    paths = [
        "pyproject.toml", "tests/architecture", "docs",
        "configs/scenarios/indoor_train.json", "configs/scenarios/indoor_test1.json",
        *(package / name for name in (
            "engine", "propagation", "mobility", "link", "connectivity", "scheduling",
            "energy", "scenario", "kernel/rng.py", "kernel/errors.py", "state.py",
        )),
        *(f"tests/simulator/{name}" for name in ("unit", "invariants", "golden", "integration")),
    ]
    missing = [str(path) for path in paths if not (ROOT / path).exists()]
    assert not missing, missing
    planned = ("uv.lock", "ai", "experiments", "web/backend", "tests/ai", "tests/experiments")
    deferred = [path for path in planned if not (ROOT / path).exists()]
    print(f"REL {__version__}; not frozen; missing planned paths: {', '.join(deferred)}", flush=True)
