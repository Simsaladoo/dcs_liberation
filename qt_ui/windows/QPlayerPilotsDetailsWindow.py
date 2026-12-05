from typing import Optional

from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from game import Game
from game.squadrons import Pilot
from qt_ui.uiconstants import ICONS


class QPlayerPilotsDetailsWindow(QDialog):
    """Detailed stats for every active player pilot in the campaign.

    Shows each player pilot's name, status, squadron, aircraft, sorties flown,
    kills, and crashes.
    """

    def __init__(self, game: Game) -> None:
        super().__init__()

        self.game = game
        self.setModal(True)
        self.setWindowTitle("Player Pilot Details")
        self.setWindowIcon(ICONS["Statistics"])
        self.setMinimumSize(600, 400)

        layout = QVBoxLayout()
        self.setLayout(layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        content_layout = QVBoxLayout()
        content.setLayout(content_layout)

        pilots = self._player_pilots()
        if not pilots:
            content_layout.addWidget(QLabel("No player pilots assigned."))
        else:
            for pilot in pilots:
                content_layout.addWidget(self._pilot_group(pilot))

        scroll.setWidget(content)
        layout.addWidget(scroll)

        okay = QPushButton("Okay")
        okay.clicked.connect(self.close)
        layout.addWidget(okay)

    def _player_pilots(self) -> list[Pilot]:
        pilots: list[Pilot] = []
        game = self.game
        if game is None:
            return pilots
        air_wing = game.air_wing_for(player=True)
        for squadron in air_wing.iter_squadrons():
            for pilot in squadron.current_roster:
                if pilot.player:
                    pilots.append(pilot)
        return pilots

    @staticmethod
    def _pilot_group(pilot: Pilot) -> QGroupBox:
        group = QGroupBox(pilot.name)
        grid = QGridLayout()
        grid.setContentsMargins(10, 10, 10, 10)

        status_text = {
            "Active": "Active",
            "On leave": "On Leave",
            "Dead": "Dead",
        }.get(pilot.status.value, pilot.status.value)

        grid.addWidget(QLabel("<b>Status:</b>"), 0, 0)
        grid.addWidget(QLabel(status_text), 0, 1)

        grid.addWidget(QLabel("<b>Sorties:</b>"), 1, 0)
        grid.addWidget(QLabel(str(pilot.record.missions_flown)), 1, 1)

        grid.addWidget(QLabel("<b>Kills:</b>"), 2, 0)
        grid.addWidget(QLabel(str(pilot.record.kills)), 2, 1)

        grid.addWidget(QLabel("<b>Crashes:</b>"), 3, 0)
        grid.addWidget(QLabel(str(pilot.record.crashes)), 3, 1)

        group.setLayout(grid)
        return group
