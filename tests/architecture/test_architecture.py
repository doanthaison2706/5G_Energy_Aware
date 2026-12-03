import ast
import re
import shutil
import subprocess
import sysconfig
from pathlib import Path

import energy5g_sim

ROOT = Path(__file__).resolve().parents[2]
SIMULATOR = ROOT / "simulator" / "src" / "energy5g_sim"
FORBIDDEN = {
    "gym",
    "gymnasium",
    "torch",
    "scipy",
    "energy5g_ai",
    "energy5g_exp",
    "energy5g_web",
    "policies",
    "experiments",
}


def test_T_ARCH_01_imports_and_version():
    violations = []
    for path in sorted(SIMULATOR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [f"{node.module or ''}.{alias.name}" for alias in node.names]
            else:
                continue
            for module in modules:
                if FORBIDDEN.intersection(module.split(".")):
                    violations.append(f"{path.relative_to(ROOT)}:{node.lineno}: {module}")
    assert not violations, "\n".join(violations)

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    first_release = re.search(r"^## \[([^\]]+)\] - \d{4}-\d{2}-\d{2}$", changelog, re.M)
    assert first_release is not None
    assert first_release.group(1) == energy5g_sim.__version__


def test_T_ARCH_01_import_linter_contracts():
    cli = shutil.which("lint-imports", path=sysconfig.get_path("scripts"))
    assert cli is not None, "lint-imports is missing from the Python environment. Run uv sync."
    result = subprocess.run([cli], cwd=ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
