"""Suite-wide pytest hooks: the e2e guards, and server output on failures.

The fixtures are in tests/e2e/conftest.py; read that file first.

These hooks live here, one level above tests/e2e, because pytest loads this
file in every process (the pytest-xdist controller too, which never loads
tests/e2e/conftest.py) and for every test under tests/. The guard logic is in
tests/e2e/guards.py.

With workers, the controller owns the Postgres container: it starts it after
the first worker collected the tests (so after Guard 1) and removes it at the end.
"""

from __future__ import annotations

import os
import shutil
import signal
import tempfile
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.guards import (
    LOG_MARK,
    OTHER_MARKS,
    RUN_STATE,
    SHARD_REPORTS,
    RunState,
    find_mock_usage,
    is_full_run,
    known_gaps_message,
    mock_usage_message,
    parse_shard,
    route_coverage_message,
    route_coverage_problems,
    shards_digest,
    write_shard_report,
)
from tests.e2e.shards import DurationRecorder, divide, read_durations
from tests.e2e.stack import SharedPostgres

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable

# Controller only: the run's Postgres, and the directory with its URL for the workers.
SHARED_POSTGRES = pytest.StashKey[SharedPostgres]()
SHARED_DIR = pytest.StashKey[Path]()
RECORDER = pytest.StashKey[DurationRecorder]()


def _interrupt_on_sigterm(signum: int, frame: Any) -> None:
    raise KeyboardInterrupt(f"stopped by signal {signum}")


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--shard",
        metavar="I/N",
        help="run the Ith of N parts with the same amount of work (tests/e2e/shards.py). "
        "`python -m tests.e2e.guards` then checks the route coverage of all N together",
    )
    parser.addoption(
        "--store-durations",
        action="store_true",
        help="store what each test took, for --shard (tests/e2e/shards.py)",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.stash[RUN_STATE] = RunState()
    if shard := config.getoption("shard"):
        parse_shard(shard)  # a wrong value stops the run here
    if config.getoption("store_durations") and not hasattr(config, "workerinput"):
        # The process that hears of every test: the controller, if there are workers.
        config.stash[RECORDER] = DurationRecorder()
        config.pluginmanager.register(config.stash[RECORDER])
    # SIGTERM (a CI cancel, `timeout`) stops the run like Ctrl+C: pytest then
    # runs the fixture teardown, which stops the server and the container.
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, _interrupt_on_sigterm)


@pytest.hookimpl(optionalhook=True)
def pytest_configure_node(node: Any) -> None:
    # pytest-xdist controller: tell the worker where the database URL will be.
    stash = node.config.stash
    if SHARED_DIR not in stash:
        stash[SHARED_DIR] = Path(tempfile.mkdtemp(prefix="e2e-backend-"))
    node.workerinput["e2e_template_url_file"] = str(stash[SHARED_DIR] / "url")


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_node_collection_finished(node: Any) -> None:
    # pytest-xdist controller: the scheduler sends out no test before this returns.
    stash = node.config.stash
    if SHARED_POSTGRES in stash:
        return
    stash[SHARED_POSTGRES] = SharedPostgres()
    try:
        url = stash[SHARED_POSTGRES].start()
    except RuntimeError as exc:
        cause = f"\nCause: {exc.__cause__!r}" if exc.__cause__ else ""
        pytest.exit(f"{exc}{cause}", returncode=pytest.ExitCode.INTERNAL_ERROR)
    (stash[SHARED_DIR] / "url").write_text(url, encoding="utf-8")


def pytest_unconfigure(config: pytest.Config) -> None:
    if (postgres := config.stash.get(SHARED_POSTGRES, None)) is not None:
        postgres.stop()
    if (shared_dir := config.stash.get(SHARED_DIR, None)) is not None:
        shutil.rmtree(shared_dir, ignore_errors=True)


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    # Guard 1: stop before any container starts if a test uses mocks.
    problems = find_mock_usage(items)
    if problems:
        raise pytest.UsageError(mock_usage_message(problems))
    if shard := config.getoption("shard"):
        index, total = parse_shard(shard)
        # The fixtures of a test are those of its function, which every kind of item has.
        tests = [(item.nodeid, getattr(item, "fixturenames", ())) for item in items]
        durations = read_durations()
        shards = divide(tests, total, durations)
        config.stash[RUN_STATE].suite = shards_digest(shards)
        mine = set(shards[index - 1])
        items[:] = [item for item in items if item.nodeid in mine]
        # Files with a long test first, or one worker still has it when the other is
        # done. The tests of a file stay together, because they share servers.
        longest: dict[Path, float] = {}
        for item in items:
            seconds = durations.get(item.nodeid, 0)
            longest[item.path] = max(longest.get(item.path, 0), seconds)
        items.sort(key=lambda item: (-longest[item.path], item.path))


def pytest_deselected(items: list[pytest.Item]) -> None:
    if items:
        items[0].config.stash[RUN_STATE].deselected += len(items)


@pytest.hookimpl(wrapper=True)
def pytest_fixture_setup(
    fixturedef: pytest.FixtureDef[Any], request: pytest.FixtureRequest
) -> Generator[None, object, object]:
    # Add up the time of the fixtures that a test starts for others too.
    state = request.config.stash[RUN_STATE]
    if fixturedef.scope == "function" or state.in_shared_setup:
        return (yield)
    state.in_shared_setup = True
    started = time.perf_counter()
    try:
        return (yield)
    finally:
        state.in_shared_setup = False
        state.shared_setup += time.perf_counter() - started


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    # On failure, show what the server printed during the test.
    report = yield
    state = item.config.stash[RUN_STATE]
    if call.when == "setup":
        report.shared_setup = round(state.shared_setup, 2)  # xdist sends it along
        state.shared_setup = 0
    log = state.server_log
    mark = item.stash.get(LOG_MARK, None)
    if report.failed and log is not None and mark is not None:
        output = log.render(mark)
        if output:
            report.sections.append(("Captured server output", output))
    if report.failed:
        marks = item.stash.get(OTHER_MARKS, {})
        for name, other in state.other_logs.items():
            if problems := other.problems(marks.get(name, 0)):
                report.sections.append((f"Warnings and errors of {name}", problems))
    return report


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node: object, error: object) -> None:
    # pytest-xdist controller: merge what each worker's server routed.
    output = getattr(node, "workeroutput", {})
    state = node.config.stash[RUN_STATE]  # type: ignore[attr-defined]
    state.route_hits.update(tuple(hit) for hit in output.get("e2e_route_hits", ()))
    state.deselected = max(state.deselected, output.get("e2e_deselected", 0))
    state.suite = state.suite or output.get("e2e_suite", "")
    state.stack_started |= output.get("e2e_stack_started", False)
    if message := output.get("e2e_stack_error"):
        pytest.exit(message, returncode=pytest.ExitCode.INTERNAL_ERROR)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    config = session.config
    state = config.stash[RUN_STATE]
    workeroutput = getattr(config, "workeroutput", None)
    if workeroutput is not None:
        # pytest-xdist worker: the controller runs the guard on merged data.
        workeroutput["e2e_route_hits"] = sorted(state.route_hits)
        workeroutput["e2e_deselected"] = state.deselected
        workeroutput["e2e_suite"] = state.suite
        workeroutput["e2e_stack_started"] = state.stack_started
        return
    if exitstatus not in (pytest.ExitCode.OK, pytest.ExitCode.TESTS_FAILED):
        return
    if session.shouldstop or session.shouldfail:
        return
    if not state.stack_started:
        # The stack never came up: the fixture error already explains why.
        return
    shard, is_full = config.getoption("shard"), is_full_run(config, state.deselected)
    if recorder := config.stash.get(RECORDER, None):
        recorder.store(is_full_run=is_full and not shard)
    if not is_full:
        return
    if shard:
        # Guard 2 needs every shard: `python -m tests.e2e.guards` runs it.
        folder = config.rootpath / SHARD_REPORTS
        state.shard_report = write_shard_report(folder, shard, state)
        return
    # Guard 2: every app route got a successful request.
    state.coverage_checked = True
    state.coverage_problems = route_coverage_problems(state.route_hits)
    if state.coverage_problems:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


def _annotate(reports: Iterable[Any]) -> None:
    """Show each failure on GitHub's page of the run, before all jobs have ended."""
    for report in reports:
        file, line, _ = report.location
        crash = getattr(report.longrepr, "reprcrash", None)
        said = crash.message if crash else str(report.longrepr)
        text = f"{report.nodeid}: {said[:500]}".replace("%", "%25").replace("\n", "%0A")
        print(f"\n::error file=backend/{file},line={(line or 0) + 1}::{text}")


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    state = terminalreporter.config.stash[RUN_STATE]
    if os.environ.get("GITHUB_ACTIONS"):
        stats = terminalreporter.stats
        _annotate([*stats.get("failed", ()), *stats.get("error", ())])
    if state.shard_report:
        terminalreporter.section("e2e shard", yellow=True)
        terminalreporter.line(
            f"{state.shard_report}: `python -m tests.e2e.guards` checks the route "
            "coverage when every shard has run"
        )
    if not state.coverage_checked:
        return
    if state.coverage_problems:
        terminalreporter.section("e2e route coverage", red=True, bold=True)
        terminalreporter.line(route_coverage_message(state.coverage_problems), red=True)
    terminalreporter.section("e2e known gaps", yellow=True)
    terminalreporter.line(known_gaps_message(), yellow=True)
