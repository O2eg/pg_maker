# PostgreSQL 19.0 validation — 2026-12-20

The [19.0 release archive](https://www.postgresql.org/ftp/source/v19.0/) matched
the [catalog example](../interfaces/postgresql.md#select-postgresql-190). Both
package runs used the generic `my-feature` configuration, Debian 13 amd64
(`debian:trixie-20261104`), release mode, eight jobs, GCC 14.2, LLVM 19.1.7,
ICU and OpenSSL. The builds ran offline after input resolution, with the shared
build cache disabled. No managed profile was involved.

## Database tests and packages

The standard `package` run passed 21/21 steps with `package-verified` status.
It ran `make check` (243 core tests), `make check-world` and native checks for
pg_stat_statements, pg_stat_kcache 2.3.2 and pg_wait_sampling 1.1.11. The server,
client and libpq DEBs passed installation checks. These included the installed
server version, socket and TCP connections, crash recovery, dump/restore,
extension checks and data preservation across reinstall. Service management
used the project emulator.

The initial inventory counted 393 suites. The run also executed 16 PL/Perl
tests from `src/pl/plperl/GNUmakefile`. After fixing discovery, replaying the
standard logs against the corrected inventory verified 394 suites. Removing
`plperl_setup` from a copy of the output made reconciliation fail for PL/Perl.
The corrected inventory includes 629 regression tests in 89 suites, 164
isolation tests in 10 suites and 295 TAP scripts. The core suite is included
in these counts.

## Long suites

The first `test-full` run on tmpfs stopped during the emergency vacuum test.
Processes received SIGKILL near the container's 8 GiB limit. The retry used
the `package` goal with `spec.validation.test_suites: [standard, long]` and a
24 GiB memory limit in the temporary project. The resulting source-test
commands, environments and policies matched the `test-full` plan. The
`003_wraparounds.pl` data directory reached about 17 GiB on tmpfs.

The extended `check-world` run matched all 394 suites. Of 295 TAP scripts,
273 ran and 22 reported allowed skips for injection points (16), Windows (2),
OAuth (2), sepgsql (1) and DNS load balancing (1).

All six required long scripts completed without skips. The WAL consistency script
passed 11 assertions, four XID wraparound scripts passed 23 and the SASLprep
range test passed one. See the [test policy](../interfaces/build.md#expensive-source-suites)
for configuration and evidence requirements.

The retry passed 21/21 steps with `package-verified` status. The report listed
all 16 PL/Perl test IDs, all three components passed and the server, client and
libpq packages passed installed checks with `run_database: true`.

## Documentation

The original HTML contained two `APP-PSQL-PROMPTING-S` anchors. The catalog
rule changed only the lowercase ID in `psql-ref.sgml`. The English manual
passed native DocBook validation and HTML rendering. The offline checker
verified 1,155 pages and 33,322 references. Each of `APP-PSQL-PROMPTING-S`
and `APP-PSQL-PROMPTING-S-LC` occurred once, and the 19.0 release notes linked
to the former. This separate check covered DocBook HTML only.
