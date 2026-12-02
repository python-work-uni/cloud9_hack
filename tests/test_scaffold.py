"""T1.1 — root Python project scaffold and local validation gate."""

from __future__ import annotations

import subprocess

import pytest

from tests.helpers import (
    REPO_ROOT,
    dev_dependencies,
    read_pyproject,
    require,
    run_cli,
    run_cli_captured,
)

SUBCOMMANDS = ("ingest", "export", "qa", "build")


def test_pyproject_declares_project_toolchain_and_console_script() -> None:
    """AC-01: the project contract (Python 3.12, deps, dev tools, `c9-scout` script)."""
    data = read_pyproject()
    project = data["project"]

    assert project["name"] == "c9-scout"
    assert project["requires-python"].startswith(">=3.12")

    runtime = " ".join(project.get("dependencies", [])).lower()
    for dependency in ("duckdb", "zstandard", "pydantic"):
        assert dependency in runtime, f"{dependency} is not a runtime dependency"

    dev = " ".join(dev_dependencies(data)).lower()
    for dependency in ("pytest", "ruff", "mypy"):
        assert dependency in dev, f"{dependency} is not a dev dependency"

    assert project["scripts"]["c9-scout"] == "c9_scout.cli:main"


def test_uv_sync_exposes_the_console_script() -> None:
    """AC-02: `uv sync --dev` succeeds and `uv run c9-scout --help` exits 0."""
    sync = subprocess.run(
        ["uv", "sync", "--dev"], cwd=REPO_ROOT, capture_output=True, text=True
    )
    assert sync.returncode == 0, sync.stderr

    help_run = subprocess.run(
        ["uv", "run", "c9-scout", "--help"], cwd=REPO_ROOT, capture_output=True, text=True
    )
    assert help_run.returncode == 0, help_run.stderr
    for command in SUBCOMMANDS:
        assert command in help_run.stdout


def test_package_imports_and_reports_a_version() -> None:
    """AC-03: `src/c9_scout/__init__.py` exists and exposes a non-empty `__version__`."""
    package = require("c9_scout")

    assert (REPO_ROOT / "src" / "c9_scout" / "__init__.py").is_file()
    version = getattr(package, "__version__", None)
    assert isinstance(version, str) and version.strip(), "c9_scout.__version__ is not a string"


def test_cli_help_lists_all_four_subcommands(capsys) -> None:
    """AC-04a: top-level `--help` exits 0 and lists ingest, export, qa and build."""
    code, out, err = run_cli_captured(["--help"], capsys)

    assert code == 0, err
    for command in SUBCOMMANDS:
        assert command in out, f"`{command}` is missing from --help"


@pytest.mark.parametrize("command", SUBCOMMANDS)
def test_each_subcommand_help_exits_zero(command: str, capsys) -> None:
    """AC-04b: every subcommand responds to `--help` with exit code 0."""
    code, _out, err = run_cli_captured([command, "--help"], capsys)

    assert code == 0, f"`{command} --help` failed: {err}"


def test_unknown_subcommand_exits_non_zero_with_usage(capsys) -> None:
    """AC-05: an unknown subcommand exits non-zero and prints usage."""
    code, out, err = run_cli_captured(["bogus-command"], capsys)

    combined = (out + err).lower()
    assert code != 0
    assert "usage" in combined or "invalid choice" in combined


def test_cli_entry_point_is_callable_without_arguments(capsys) -> None:
    """AC-06: `main([])` behaves like bare `--help` (exit 0, usage printed)."""
    code, out, err = run_cli_captured([], capsys)

    assert code == 0, err
    assert "usage" in (out + err).lower()


def test_gate_tooling_is_configured_for_src_and_tests() -> None:
    """AC-07: ruff, mypy and pytest are configured to cover `src` and `tests`."""
    data = read_pyproject()

    assert "ruff" in data.get("tool", {}), "[tool.ruff] is not configured"
    assert "mypy" in data.get("tool", {}), "[tool.mypy] is not configured"
    pytest_config = data.get("tool", {}).get("pytest", {}).get("ini_options", {})
    assert "tests" in pytest_config.get("testpaths", []), "pytest testpaths is not `tests`"
    assert data["tool"]["mypy"].get("strict") is True, "mypy is not in strict mode"


def test_console_script_mapping_targets_an_importable_main() -> None:
    """AC-08: the declared script target `c9_scout.cli:main` resolves."""
    cli = require("c9_scout.cli")

    assert callable(getattr(cli, "main", None)) and run_cli(["--help"]) == 0
