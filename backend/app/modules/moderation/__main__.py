"""Read and settle the reports about players. For operators.

Outside Docker, in backend/:  uv run python -m app.modules.moderation list
With Docker Compose:          docker compose exec backend python -m app.modules.moderation list

    list                                  the open reports, oldest first
    show REPORT                           one report, its game, who played, and what the
                                          reported person wrote in its chat
    settle REPORT upheld|dismissed        close it (--note "why")
    rename REPORT                         give the person a neutral name
    deactivate REPORT                     shut their account; a bot plays on for them

The last two also settle an open report as upheld (--note "why"), and the report keeps
when they happened. The game id leads to the replay: its first state and
entropy in ``games``, and its moves in ``game_moves``.
"""

import argparse
import asyncio
import sys
import uuid
from datetime import UTC, datetime

from app.dependencies import get_db_session, get_engine
from app.modules.games import GameBusyError
from app.modules.moderation.models import (
    REPORT_TEXT_MAX_LENGTH,
    PlayerReport,
    ReportOutcome,
)
from app.modules.moderation.repository import ReportRepository
from app.modules.moderation.sanctions import withdraw
from app.modules.play.dependencies import play_engine
from app.user.models import User
from app.user.profile import default_guest_name, default_player_name


def _say(line: str) -> None:
    """Write a line. Text of players cannot move the cursor or hide in the terminal."""
    safe = "".join(c if c.isprintable() else repr(c)[1:-1] for c in line)
    sys.stdout.write(f"{safe}\n")


def _note(text: str) -> str:
    if len(text) > REPORT_TEXT_MAX_LENGTH:
        raise argparse.ArgumentTypeError(f"at most {REPORT_TEXT_MAX_LENGTH} characters")
    return text


def _summary(report: PlayerReport) -> str:
    return (
        f"{report.id}  {report.created_at:%Y-%m-%d %H:%M}  {report.reason}  "
        f"{report.reported_name}  game {report.game_id}"
    )


async def _list(repo: ReportRepository, limit: int) -> int:
    reports = await repo.oldest_open(limit)
    for report in reports:
        _say(_summary(report))
    _say(f"{len(reports)} open reports" + (" or more" if len(reports) == limit else ""))
    return 0


async def _show(repo: ReportRepository, report_id: uuid.UUID) -> int:
    report = await repo.find(report_id)
    if report is None:
        _say("There is no such report")
        return 1
    _say(_summary(report))
    _say(f"text: {report.text or '-'}")
    _say(f"reporter: {report.reporter_id or 'deleted account'}")
    _say(f"reported: {report.reported_id or 'deleted account'}")
    if report.reported_id is not None:
        counts = await repo.count_about(report.reported_id)
        _say(
            f"reports about them: {counts.get(None, 0)} open, "
            f"{counts.get(ReportOutcome.UPHELD, 0)} upheld, "
            f"{counts.get(ReportOutcome.DISMISSED, 0)} dismissed"
        )
    if report.settled_at is not None:
        _say(
            f"settled: {report.outcome} on {report.settled_at:%Y-%m-%d %H:%M}, "
            f"note: {report.note or '-'}"
        )
    if report.renamed_at is not None:
        _say(f"renamed on {report.renamed_at:%Y-%m-%d %H:%M}")
    if report.deactivated_at is not None:
        _say(f"deactivated on {report.deactivated_at:%Y-%m-%d %H:%M}")
    if (game := await repo.game_of(report)) is not None:
        _say(f"game: {game.kind}, {game.status}, {game.seq} moves")
        for seat in game.seats:
            who = "bot" if seat.bot_level else "deleted account"
            if seat.player is not None:
                who = f"{seat.player.display_name} ({seat.user_id})"
            mark = "  <- reported" if seat.seat == report.reported_seat else ""
            how = seat.outcome or seat.bot_reason or "playing"
            _say(f"  seat {seat.seat}, {seat.colour}: {who}, {how}{mark}")
    if chat := await repo.chat_of(report):
        _say("they wrote in the chat (offensive words are masked):")
        for message in chat:
            _say(f"  {message.created_at:%Y-%m-%d %H:%M:%S}  {message.text}")
    return 0


async def _settle(
    repo: ReportRepository, report_id: uuid.UUID, outcome: ReportOutcome, note: str
) -> int:
    settled = await repo.settle(report_id, outcome, note or None, datetime.now(UTC))
    await repo.commit()
    _say(f"Settled: {outcome}" if settled else "No open report has this id")
    return 0 if settled else 1


async def _uphold(
    repo: ReportRepository, report_id: uuid.UUID, note: str
) -> tuple[PlayerReport, User] | None:
    """Hold the report and the account it is about, for a sanction. None: said why."""
    report = await repo.hold(report_id)
    if report is None:
        _say("There is no such report")
        return None
    if report.outcome == ReportOutcome.DISMISSED:
        _say("This report was dismissed")
        return None
    person = await repo.find_reported(report)
    if person is None:
        _say("The person deleted their account")
        return None
    if report.outcome is None:
        report.outcome = ReportOutcome.UPHELD
        report.settled_at = datetime.now(UTC)
    if note:
        report.note = note
    return report, person


async def _rename(repo: ReportRepository, report_id: uuid.UUID, note: str) -> int:
    held = await _uphold(repo, report_id, note)
    if held is None:
        return 1
    report, person = held
    old = person.display_name
    person.display_name = (
        default_guest_name() if person.is_guest else default_player_name()
    )
    report.renamed_at = datetime.now(UTC)
    await repo.commit()
    _say(f"Renamed: {old} is now {person.display_name}")
    return 0


async def _deactivate(repo: ReportRepository, report_id: uuid.UUID, note: str) -> int:
    held = await _uphold(repo, report_id, note)
    if held is None:
        return 1
    report, person = held
    person.is_active = False
    await repo.end_sessions(person.id)
    # Again is fine, such as after an error below. The first time is the one that counts.
    report.deactivated_at = report.deactivated_at or datetime.now(UTC)
    # Before the rest, so that they cannot enter anything new meanwhile.
    await repo.commit()
    _say(f"Deactivated: {person.display_name} ({person.id}), and signed out")
    try:
        games = await withdraw(person.id)
    except GameBusyError:
        _say("Their game was busy. Run this again, so that a bot takes their seat")
        return 1
    _say(f"A bot plays on in {games} running games")
    return 0


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.modules.moderation")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="the open reports, oldest first")
    listing.add_argument("--limit", type=int, default=50)
    show = commands.add_parser("show", help="one report and its game")
    settle = commands.add_parser("settle", help="close a report")
    rename = commands.add_parser("rename", help="give the person a neutral name")
    deactivate = commands.add_parser("deactivate", help="shut the person's account")
    for command in (show, settle, rename, deactivate):
        command.add_argument("report", type=uuid.UUID)
    settle.add_argument("outcome", type=ReportOutcome, choices=list(ReportOutcome))
    for command in (settle, rename, deactivate):
        command.add_argument("--note", type=_note, default="")
    return parser.parse_args()


async def main() -> int:
    arguments = _arguments()
    code = 1
    try:
        async for session in get_db_session():
            repo = ReportRepository(session)
            match arguments.command:
                case "list":
                    code = await _list(repo, arguments.limit)
                case "show":
                    code = await _show(repo, arguments.report)
                case "settle":
                    code = await _settle(
                        repo, arguments.report, arguments.outcome, arguments.note
                    )
                case "rename":
                    code = await _rename(repo, arguments.report, arguments.note)
                case "deactivate":
                    code = await _deactivate(repo, arguments.report, arguments.note)
    finally:
        await get_engine().dispose()
        await play_engine().dispose()
    return code


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
