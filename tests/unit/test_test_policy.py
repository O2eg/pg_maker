from types import SimpleNamespace

import pytest

from pg_maker.builders.autotools import verify_required_tests
from pg_maker.errors import CommandError, PreconditionError
from pg_maker.postgresql import recipe
from pg_maker.validation.test_policy import (
    require_package_test_policy,
    source_test_policy,
    verify_source_test_policy,
)


def branch_fixture(tmp_path, version="17.5"):
    config = {
        "defaults": {"validation": {"test_suites": ["standard", "long"]}},
        "postgresql_recipe": recipe(version),
    }
    return SimpleNamespace(
        config=config,
        variant={"build": {"options": {"openssl": True}}},
        branch="candidate",
        output=tmp_path,
        report={},
        request=SimpleNamespace(
            plan={"spec": {"goal": "package"}, "plan_hash": "plan"},
            lock={"lock_hash": "lock"},
        ),
    )


@pytest.mark.parametrize(
    "version,notify_freeze",
    [("17.7", False), ("17.8", True), ("18.1", False), ("18.2", True), ("19.0", True)],
)
@pytest.mark.parametrize("goal", ["package", "test-full"])
def test_long_policy_requires_non_skipped_evidence_for_every_declared_suite(
    tmp_path, version, notify_freeze, goal
):
    branch = branch_fixture(tmp_path, version)
    branch.request.plan["spec"]["goal"] = goal
    if goal == "test-full":
        branch.config["defaults"]["validation"]["test_suites"] = ["standard"]
    policy = source_test_policy(branch.config, branch.variant["build"], goal)
    paths = [
        "src/test/recovery/t/027_stream_regress.pl",
        "src/test/modules/xid_wraparound/t/001_emergency_vacuum.pl",
        "src/test/modules/xid_wraparound/t/002_limits.pl",
        "src/test/modules/xid_wraparound/t/003_wraparounds.pl",
    ]
    if notify_freeze:
        paths.append("src/test/modules/xid_wraparound/t/004_notify_freeze.pl")
    if version == "19.0":
        paths.append("src/test/modules/test_saslprep/t/001_saslprep_ranges.pl")
    inventory = {
        "extra_tests": " ".join(policy["extra_tests"]),
        "suites": [{"kind": "tap", "path": p} for p in paths],
    }
    world = {
        "passed": True,
        "results": [
            {"suite": suite, "passed": True, "observed": {"skip_all": ""}}
            for suite in inventory["suites"]
        ],
    }
    branch.report["test_policy"] = verify_source_test_policy(branch, inventory, world)
    if goal == "package":
        require_package_test_policy(branch)
    # A missing source file disappears from both discovery and check-world.
    for missing in paths:
        partial_inventory = {
            **inventory,
            "suites": [s for s in inventory["suites"] if s["path"] != missing],
        }
        partial_world = {
            **world,
            "results": [r for r in world["results"] if r["suite"]["path"] != missing],
        }
        with pytest.raises(PreconditionError, match="long test") as exc:
            verify_source_test_policy(branch, partial_inventory, partial_world)
        assert exc.value.details["pattern"] == missing
    # Extra scripts in a patched tree still need successful results.
    extra = {"kind": "tap", "path": "src/test/modules/xid_wraparound/t/005_vendor.pl"}
    with pytest.raises(PreconditionError, match="long test"):
        verify_source_test_policy(
            branch, {**inventory, "suites": [*inventory["suites"], extra]}, world
        )
    world["results"][-1]["observed"]["skip_all"] = "disabled"
    with pytest.raises(PreconditionError, match="long test"):
        verify_source_test_policy(branch, inventory, world)
    world["results"].pop()
    with pytest.raises(PreconditionError, match="long test"):
        verify_source_test_policy(branch, inventory, world)
    inventory["suites"] = inventory["suites"][:1]
    with pytest.raises(PreconditionError, match="long test"):
        verify_source_test_policy(branch, inventory, world)


def test_package_gate_rejects_evidence_from_different_policy_lock_or_plan(tmp_path):
    branch = branch_fixture(tmp_path)
    policy = source_test_policy(branch.config, branch.variant["build"], "package")
    evidence = {"passed": True, "policy": policy, "lock_hash": "lock", "plan_hash": "plan"}
    for key, value in (
        ("passed", False),
        ("policy", {}),
        ("lock_hash", "other"),
        ("plan_hash", "other"),
    ):
        branch.report["test_policy"] = {**evidence, key: value}
        with pytest.raises(PreconditionError, match="locked test policy"):
            require_package_test_policy(branch)
    branch.report["test_policy"] = evidence
    require_package_test_policy(branch)
    with pytest.raises(PreconditionError, match="inventory differs"):
        verify_source_test_policy(branch, {"extra_tests": "ssl"}, {"passed": True})


def test_recipe_required_tests_cannot_be_satisfied_by_unexecuted_ids():
    feature = {"spec": {"required_tests": [], "changes": [], "components": []}}
    world = {"passed": True, "results": []}
    with pytest.raises(CommandError, match="no successful evidence"):
        verify_required_tests(feature, {}, world, additional=["external.check"])
    report = {"components": [{"id": "external", "passed": True, "native_targets": ["check"]}]}
    assert "external.check" in verify_required_tests(
        feature, report, world, additional=["external.check"]
    )
