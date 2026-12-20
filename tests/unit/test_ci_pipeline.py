import sys
from pathlib import Path

import pytest
import yaml

from pg_maker.config import load_config

ROOT = Path(__file__).resolve().parents[2]


def test_manual_ci_builds_both_postgresql_releases():
    workflow = yaml.safe_load((ROOT / ".github/workflows/tests.yml").read_text())
    job = workflow["jobs"]["postgresql"]
    versions = job["strategy"]["matrix"]["postgresql"]
    assert {"18.1", "19.0"} <= set(versions)
    build = next(step for step in job["steps"] if "ci_pipeline.py" in step.get("run", ""))
    assert build["env"]["PG_VERSION"] == "${{ matrix.postgresql }}"
    assert '--postgresql-version "$PG_VERSION"' in build["run"]
    upload = next(step for step in job["steps"] if "upload-artifact" in step.get("uses", ""))
    assert "${{ matrix.postgresql }}" in upload["with"]["name"]


@pytest.mark.parametrize(
    "version,ref,flags,goal",
    [
        ("18.1", "REL_18_1", [], "verified"),
        ("19.0", "REL_19_0", [], "verified"),
        ("19.0", "REL_19_0", ["--with-doc", "--skip-db-tests"], "package"),
    ],
)
def test_ci_selects_release_before_environment_preparation(
    tmp_path, monkeypatch, version, ref, flags, goal
):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import ci_pipeline

    root = tmp_path / "project"
    real_cli = ci_pipeline.cli
    calls = []

    def cli(*args):
        calls.append(args[0])
        if args[0] == "init":
            return real_cli(*args)
        if args[0] == "env":
            config = load_config(args[2]).data
            assert config["postgresql"]["version"] == version
            assert config["source"]["ref"] == ref
            assert config["defaults"]["validation"]["run_db_tests"] == (goal == "verified")
            assert config["documentation"]["enabled"] == ("--with-doc" in flags)
        if args[0] in ("plan", "build"):
            assert args[args.index("--goal") + 1] == goal
        return {"operation_id": args[0], "plan_hash": "hash"}

    monkeypatch.setattr(ci_pipeline, "cli", cli)
    monkeypatch.setattr(ci_pipeline.MakerService, "wait", lambda *_: {"status": "succeeded"})
    monkeypatch.setattr(ci_pipeline.signal, "signal", lambda *_: None)
    monkeypatch.setattr(
        sys,
        "argv",
        ["ci_pipeline.py", "--work", str(root), "--postgresql-version", version, *flags],
    )
    ci_pipeline.main()
    assert calls == ["init", "env", "resolve", "plan", "build"]
