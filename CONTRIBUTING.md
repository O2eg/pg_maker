# Contributing

Use Linux and Python 3.10 or newer. Install the checkout in a virtual environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python tools/generate_planning_schemas.py
.venv/bin/python tools/generate_publication_schemas.py
.venv/bin/python tools/check_release.py
.venv/bin/pytest -q tests/unit tests/contracts
```

The planning generator includes extension schemas; publication has a separate
generator. Run both and review generated changes with the matching interface contract. Keep every
project Markdown file in English, including examples and fixture descriptions.
PostgreSQL manuals produced by the utility can use configured languages. Preserve
upstream copyright/license notices in fixtures and generated artifacts.

Public changes need an updated MD contract and, where applicable, JSON Schema.
Use MakerService for CLI/API behavior, typed argv for commands, the shared logger,
durable state/events and owned-resource cleanup. Prefer small concrete adapters;
add protocols only at real replacement boundaries. See [architecture](docs/architecture.md)
and [interfaces](docs/interfaces/README.md).

## Tests and storage

Unit/contract tests do not require PostgreSQL builds. The test inventory fixture
uses local GNU Make to read small makefiles, including the PL/Perl `GNUmakefile`.
Small Docker tests are opt-in. Environment variables select available images.
The development pipeline fixture needs an image with Make and the current
non-root build user.

```bash
PG_MAKER_DEVELOPMENT_IMAGE=sha256:FULL_IMAGE_ID .venv/bin/pytest -q tests/integration/test_development_pipeline.py
```

This checks failed extension builds, Git fixes, core/component reuse, debug execution
and retention without starting a database. Other fixtures use PG_MAKER_DOCKER_IMAGE,
PG_MAKER_BUILD_IMAGE, PG_MAKER_PREPARATION_IMAGE, PG_MAKER_PACKAGE_ENVIRONMENTS and
PG_MAKER_DOC_ENVIRONMENTS. CI prepares its own fixture environments through
`tools/ci_pipeline.py --fixtures-only`. To reproduce one manual CI package job
with Docker, use a fresh work directory and select `18.1` or `19.0`.

```bash
.venv/bin/python tools/ci_pipeline.py --work /tmp/pg-maker-postgresql-19.0 --postgresql-version 19.0
```

Database builds run the standard core, contrib and extension suites by default.
`test-full` adds the expensive core suites. The PG_MAKER_BUILD_LOCK integration
fixture is a separate check, not a routine prerequisite for editing the Python utility.
Never treat a build with explicitly disabled tests as database qualification.
Check free disk before work; use [explicit cleanup](docs/development-storage.md) and
retain useful evidence. Do not put runs, inputs, environments, credentials or build
artifacts into Git.

## Distribution checks

```bash
.venv/bin/python -m build
.venv/bin/python -m twine check --strict dist/*
.venv/bin/python tools/check_release.py --dist dist
.venv/bin/python tools/smoke_wheel.py dist/*.whl
```

Use a distribution directory containing exactly one version. Release checks compare
all Markdown and runtime package files byte-for-byte between source, wheel and sdist,
and ensure test fixtures/tooling are present in sdist. Wheel smoke creates and removes
a temporary isolated environment, installs dependencies, checks entry points and
initializes/validates the generic and all bundled YC profiles outside checkout, imports
the runtime TOML helper without dev extras, and verifies installed-manual links.
CI runs unit/contracts and isolated wheel installation on Python 3.10 and 3.12.
These checks do not contact Docker.
Publication is described in [releasing](docs/releasing.md).
