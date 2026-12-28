from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from game import Game
    from game.debriefing import Debriefing


class FactionTurnMetadata:
    """
    Store metadata about a faction
    """

    aircraft_count: int = 0
    vehicles_count: int = 0
    sam_count: int = 0

    def __init__(self) -> None:
        self.aircraft_count = 0
        self.vehicles_count = 0
        self.sam_count = 0


class GameTurnMetadata:
    """
    Store metadata about a game turn
    """

    allied_units: FactionTurnMetadata
    enemy_units: FactionTurnMetadata

    def __init__(self) -> None:
        self.allied_units = FactionTurnMetadata()
        self.enemy_units = FactionTurnMetadata()


@dataclass
class DebriefingRecord:
    """
    A lightweight, serializable summary of a single mission debriefing.
    Stored so historical mission stats survive beyond the debriefing dialog.
    """

    turn: int
    mission_ended: bool
    player_aircraft_killed: int
    enemy_aircraft_killed: int
    player_ground_killed: int
    enemy_ground_killed: int
    base_captures: int
    destroyed_statics: int
    player_casualties: int
    enemy_casualties: int
    ordnance_used: str = ""


class GameStats:
    """
    Store statistics for the current game
    """

    def __init__(self) -> None:
        self.data_per_turn: List[GameTurnMetadata] = []
        self.debriefings: List[DebriefingRecord] = field(default_factory=list)
        self.pilot_flight_hours: dict[str, float] = field(default_factory=dict)

    def record_debriefing(self, debriefing: Debriefing, turn: int) -> None:
        """Store a summary of the given debriefing for historical stats."""
        # Backward compatibility with old save games pickled before these
        # attributes were added to GameStats.
        if not hasattr(self, "debriefings"):
            self.debriefings = []
        if not hasattr(self, "pilot_flight_hours"):
            self.pilot_flight_hours = {}
        ground = debriefing.dead_ground_units()
        player_ground = (
            len(list(ground.player_front_line))
            + len(list(ground.player_convoy))
            + len(list(ground.player_cargo_ships))
            + len(list(ground.player_airlifts))
            + len(list(ground.player_ground_objects))
            + len(list(ground.player_scenery))
            + len(list(ground.player_airfields))
        )
        enemy_ground = (
            len(list(ground.enemy_front_line))
            + len(list(ground.enemy_convoy))
            + len(list(ground.enemy_cargo_ships))
            + len(list(ground.enemy_airlifts))
            + len(list(ground.enemy_ground_objects))
            + len(list(ground.enemy_scenery))
            + len(list(ground.enemy_airfields))
        )

        record = DebriefingRecord(
            turn=turn,
            mission_ended=debriefing.state_data.mission_ended,
            player_aircraft_killed=len(debriefing.air_losses.player),
            enemy_aircraft_killed=len(debriefing.air_losses.enemy),
            player_ground_killed=player_ground,
            enemy_ground_killed=enemy_ground,
            base_captures=len(debriefing.base_captures),
            destroyed_statics=len(debriefing.state_data.destroyed_statics),
            player_casualties=player_ground + len(debriefing.air_losses.player),
            enemy_casualties=enemy_ground + len(debriefing.air_losses.enemy),
            ordnance_used=debriefing.state_data.ordnance_used,
        )
        self.debriefings.append(record)

        # Accumulate per-pilot flight time (seconds -> hours) across the campaign.
        for player_name, seconds in debriefing.state_data.pilot_flight_time.items():
            self.pilot_flight_hours[player_name] = (
                self.pilot_flight_hours.get(player_name, 0.0) + seconds / 3600.0
            )

    def update(self, game: Game) -> None:
        """
        Save data for current turn
        :param game: Game we want to save the data about
        """

        # Remove the current turn if its just an update for this turn
        if 0 < game.turn < len(self.data_per_turn):
            del self.data_per_turn[-1]

        turn_data = GameTurnMetadata()

        for cp in game.theater.controlpoints:
            if cp.captured:
                for squadron in cp.squadrons:
                    turn_data.allied_units.aircraft_count += squadron.owned_aircraft
                turn_data.allied_units.vehicles_count += sum(cp.base.armor.values())
            else:
                for squadron in cp.squadrons:
                    turn_data.enemy_units.aircraft_count += squadron.owned_aircraft
                turn_data.enemy_units.vehicles_count += sum(cp.base.armor.values())

        self.data_per_turn.append(turn_data)
