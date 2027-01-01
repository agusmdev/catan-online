"""Count what happened in a finished game.

Only from what everybody could see: the public events, and the public view of the start
and of the end. So the numbers are the same for every reader and tell no secret. That is
why a stolen card is only a number (O-VIEW-5), and why ``victory_point`` cards appear in
the points at the end and not when they were bought (O-VIEW-6, O-VIEW-7).
"""

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, cast, get_args

from app.engine.contract import (
    CaravanasEvent,
    CardKind,
    ExpansionEvent,
    MurallasEvent,
    PublicEvent,
    PublicView,
    Resource,
    VoyagesEvent,
)
from app.modules.history.schemas import (
    CardsReceived,
    DiceCount,
    MurallasCounts,
    PointsAt,
    PointSources,
    ResourceTotals,
    SeatStatistics,
    TradeCount,
)

_RESOURCES = get_args(Resource)
_AWARD_POINTS = 2  # R-WIN-1


@dataclass(frozen=True)
class Statistics:
    turns: int
    moves: int
    dice: list[DiceCount]
    points_over_time: list[PointsAt]
    seats: list[SeatStatistics]


class _Seat:
    def __init__(self) -> None:
        # Cards by what happened to them.
        self.cards: dict[str, Counter[str]] = {
            kind: Counter()
            for kind in (
                "starting",
                "produced",
                "year_of_plenty",
                "monopoly",
                "lost_to_monopoly",
                "discarded",
                "given_to_players",
                "got_from_players",
                "given_to_supply",
                "got_from_supply",
            )
        }
        self.stolen = self.lost_to_theft = 0
        self.player_trades = self.supply_trades = 0

    def add(self, kind: str, cards: Any) -> None:
        self.cards[kind].update(cards)

    def total(self, kind: str) -> ResourceTotals:
        counts = self.cards[kind]
        # Goods without cards have no key, as in ``ResourceCounts``.
        totals = {
            kind: counts[kind]
            for kind in get_args(CardKind)
            if kind in _RESOURCES or counts[kind]
        }
        return cast("ResourceTotals", totals)


def count(
    start: PublicView,
    moves: Sequence[Iterable[PublicEvent]],
    end: PublicView,
    points_after: Sequence[list[int]] | None = None,
) -> Statistics:
    """``moves`` has the public events of each move, in order. ``points_after`` has the
    public points after each move, for a game with an expansion: it gives points in ways
    of its own, and only the engine counts them.
    """
    seats = [_Seat() for _ in start["players"]]
    dice: Counter[int] = Counter()
    turn = 0
    points = [player["public_points"] for player in start["players"]]
    over_time = [PointsAt(seq=0, turn=0, points=list(points))]
    for seq, events in enumerate(moves, 1):
        for event in events:
            if event["type"] == "turn_started":
                turn = event["number"]
            elif event["type"] == "dice_rolled":
                dice[sum(event["dice"])] += 1
            _count_cards(seats, event)
            _count_points(points, event)
        if points_after is not None and seq < len(moves):
            points = points_after[seq - 1]
        if points != over_time[-1].points:
            over_time.append(PointsAt(seq=seq, turn=turn, points=list(points)))
    return Statistics(
        turns=turn,
        moves=len(moves),
        dice=[DiceCount(total=total, count=dice[total]) for total in range(2, 13)],
        points_over_time=over_time,
        seats=[
            _seat_statistics(number, seat, end) for number, seat in enumerate(seats)
        ],
    )


def _count_cards(seats: list[_Seat], event: PublicEvent) -> None:
    match event["type"]:
        case "resources_produced":
            for gain in event["gains"]:
                seats[gain["seat"]].add("produced", gain["cards"])
        case "starting_resources":
            seats[event["seat"]].add("starting", event["cards"])
        case "year_of_plenty_taken":
            seats[event["seat"]].add("year_of_plenty", event["cards"])
        case "monopoly_taken":
            for loss in event["losses"]:
                cards = {event["resource"]: loss["count"]}
                seats[loss["seat"]].add("lost_to_monopoly", cards)
                seats[event["seat"]].add("monopoly", cards)
        case "cards_discarded":
            seats[event["seat"]].add("discarded", event["cards"])
        case "theft_hidden":
            seats[event["thief"]].stolen += 1
            seats[event["victim"]].lost_to_theft += 1
        case "trade_completed":
            for number, gave, got in (
                (event["seat"], event["give"], event["get"]),
                (event["partner"], event["get"], event["give"]),
            ):
                seats[number].player_trades += 1
                seats[number].add("given_to_players", gave)
                seats[number].add("got_from_players", got)
        case "supply_traded":
            seat = seats[event["seat"]]
            seat.supply_trades += 1
            seat.add("given_to_supply", {event["give"]: event["rate"]})
            seat.add("got_from_supply", {event["get"]: event.get("count", 1)})
        case "expansion":
            _count_expansion_cards(seats, event["event"])


def _count_expansion_cards(seats: list[_Seat], event: ExpansionEvent) -> None:
    """One case for each expansion. Mareas has none: its own moves give no cards."""
    match event["type"]:
        case "caravanas":
            _count_caravanas_cards(seats, event["event"])
        case "voyages":
            _count_voyages_cards(seats, event["event"])
        case "murallas":
            _count_murallas_cards(seats, event["event"])


def _count_caravanas_cards(seats: list[_Seat], event: CaravanasEvent) -> None:
    """Coins and favours buy from the supply. All else that gives cards is produced."""
    match event["type"]:
        case "cards_granted" | "ship_came":
            for gain in event["gains"]:
                seats[gain["seat"]].add("produced", gain["cards"])
        case "gift_taken":
            if event["source"] == "gift":
                seats[event["seat"]].add("produced", {event["resource"]: 1})
            else:
                seats[event["seat"]].supply_trades += 1
                seats[event["seat"]].add("got_from_supply", {event["resource"]: 1})
        case "cargo_taken":
            if event["resource"]:
                seats[event["seat"]].add("produced", {event["resource"]: 1})
        case "card_bought":
            seats[event["seat"]].supply_trades += 1
            seats[event["seat"]].add("got_from_supply", {event["resource"]: 1})
        case "card_sold":
            seats[event["seat"]].supply_trades += 1
            seats[event["seat"]].add("given_to_supply", {event["resource"]: 1})


def _count_voyages_cards(seats: list[_Seat], event: VoyagesEvent) -> None:
    """A raider keeps what it takes, for whoever drives it off."""
    match event["type"]:
        case "raider_robbed":
            seats[event["seat"]].lost_to_theft += 1
        case "raider_chased":
            seats[event["seat"]].stolen += sum(event["hoard"].values())
        case "favour_used" if event["people"] == "veluma":
            seats[event["seat"]].supply_trades += 1
            seats[event["seat"]].add("got_from_supply", event["cards"])


def _count_murallas_cards(seats: list[_Seat], event: MurallasEvent) -> None:
    """What a workshop makes is produced. A toll has the events of a theft."""
    match event["type"]:
        case "good_made":
            seats[event["seat"]].add("produced", {event["good"]: 1})
        case "cards_taken":
            seats[event["seat"]].add("produced", event["cards"])


def _count_points(points: list[int], event: PublicEvent) -> None:
    match event["type"]:
        # A city takes the place of a settlement, so each adds one.
        case "settlement_built" | "city_built":
            points[event["seat"]] += 1
        case "award_changed":
            if event["previous"] is not None:
                points[event["previous"]] -= _AWARD_POINTS
            if event["holder"] is not None:
                points[event["holder"]] += _AWARD_POINTS
        case "game_finished":
            points[:] = [result["points"] for result in event["results"]]


def _murallas_counts(seat: int, end: PublicView) -> MurallasCounts | None:
    part = end.get("expansion")
    if part is None or part["type"] != "murallas":
        return None
    own = {
        corner
        for corner, building in enumerate(end["buildings"])
        if building and building["seat"] == seat
    }
    standing = own - {*part["ruins"]}
    works, fair, watch = part["quarters"].values()
    return MurallasCounts(
        laurels=part["laurels"][seat],
        landmarks=len(standing & {*part["landmarks"].values()}),
        thriving=len(standing.intersection(works, fair, watch)),
        ruins=len(own) - len(standing),
    )


def _seat_statistics(number: int, seat: _Seat, end: PublicView) -> SeatStatistics:
    pieces = Counter(
        building["piece"]
        for building in end["buildings"]
        if building and building["seat"] == number
    )
    phase = end["phase"]
    if phase["type"] != "finished":
        raise ValueError("The game has not finished")
    result = phase["results"][number]
    murallas = _murallas_counts(number, end)
    # A ruin is worth 1 point less (R-RUIN-1).
    cities = 2 * pieces["city"] - (murallas.ruins if murallas else 0)
    # What pieces, awards and cards of the base game do not explain.
    base = (
        pieces["settlement"]
        + cities
        + _AWARD_POINTS * (end["longest_road"] == number)
        + _AWARD_POINTS * (end["largest_army"] == number)
        + result["victory_point_cards"]
    )
    return SeatStatistics(
        seat=number,
        received=CardsReceived(
            starting=seat.total("starting"),
            produced=seat.total("produced"),
            year_of_plenty=seat.total("year_of_plenty"),
            monopoly=seat.total("monopoly"),
        ),
        stolen=seat.stolen,
        lost_to_theft=seat.lost_to_theft,
        lost_to_monopoly=seat.total("lost_to_monopoly"),
        discarded=seat.total("discarded"),
        player_trades=TradeCount(
            count=seat.player_trades,
            given=seat.total("given_to_players"),
            received=seat.total("got_from_players"),
        ),
        supply_trades=TradeCount(
            count=seat.supply_trades,
            given=seat.total("given_to_supply"),
            received=seat.total("got_from_supply"),
        ),
        points=PointSources(
            settlements=pieces["settlement"],
            cities=cities,
            longest_road=_AWARD_POINTS if end["longest_road"] == number else 0,
            largest_army=_AWARD_POINTS if end["largest_army"] == number else 0,
            victory_point_cards=result["victory_point_cards"],
            expansion=result["points"] - base,
            total=result["points"],
        ),
        murallas=murallas,
    )
