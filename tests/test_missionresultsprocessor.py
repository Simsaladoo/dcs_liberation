from unittest.mock import Mock

from game.squadrons.pilot import Pilot, PilotStatus
from game.sim.missionresultsprocessor import MissionResultsProcessor
from game.unitmap import FlyingUnit


class _FakeLosses:
    def __init__(self, losses) -> None:
        self.losses = losses


class _FakeDebriefing:
    def __init__(self, losses) -> None:
        self.air_losses = _FakeLosses(losses)


def _make_flight() -> Mock:
    flight = Mock()
    flight.squadron = Mock()
    flight.squadron.owned_aircraft = 5
    flight.unit_type = Mock()
    return flight


def test_killed_player_pilot_records_a_crash() -> None:
    pilot = Pilot("Ace", player=True)
    assert pilot.record.crashes == 0
    assert pilot.status is PilotStatus.Active

    game = Mock()
    game.settings.invulnerable_player_pilots = False

    processor = MissionResultsProcessor(game)
    processor.commit_air_losses(_FakeDebriefing([FlyingUnit(_make_flight(), pilot)]))

    assert pilot.status is PilotStatus.Dead
    assert pilot.record.crashes == 1


def test_enemy_pilot_loss_does_not_record_a_player_crash() -> None:
    pilot = Pilot("Enemy", player=False)
    assert pilot.record.crashes == 0

    game = Mock()
    game.settings.invulnerable_player_pilots = False

    processor = MissionResultsProcessor(game)
    processor.commit_air_losses(_FakeDebriefing([FlyingUnit(_make_flight(), pilot)]))

    assert pilot.status is PilotStatus.Dead
    assert pilot.record.crashes == 0


def test_invulnerable_player_pilot_is_not_killed_or_crashed() -> None:
    pilot = Pilot("Ace", player=True)
    assert pilot.record.crashes == 0

    game = Mock()
    game.settings.invulnerable_player_pilots = True

    processor = MissionResultsProcessor(game)
    processor.commit_air_losses(_FakeDebriefing([FlyingUnit(_make_flight(), pilot)]))

    assert pilot.status is PilotStatus.Active
    assert pilot.record.crashes == 0
