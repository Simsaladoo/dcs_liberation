from typing import Optional

from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QToolTip,
)

from game import Game
from game.squadrons import Pilot
from qt_ui.windows.QPlayerPilotsDetailsWindow import QPlayerPilotsDetailsWindow


class QPlayerPilotsWidget(QGroupBox):
    """Displays a summary of active player pilots in the campaign.

    Shows each player pilot's name, status, sorties flown, kills, and crashes.
    """

    def __init__(self, game_model) -> None:
        super().__init__("Players")
        self.setProperty("style", "IntelSummary")
        self.setToolTip("Active player pilots - status, sorties, kills, and crashes")
        self.setAttribute(Qt.WA_Hover, True)

        self.game_model = game_model
        self.game: Optional[Game] = None

        self.details = QPushButton()
        self.details.setMinimumHeight(50)
        self.details.setMinimumWidth(210)
        self.details.setToolTip("Open player pilot details window")
        self.details.clicked.connect(self.open_details)
        self.details.setEnabled(False)

        self.layout = QVBoxLayout()
        self.layout.addWidget(self.details)
        self.setLayout(self.layout)

        self.update_summary()

    def set_game(self, game: Optional[Game]) -> None:
        if game is None:
            return

        self.game = game
        self.details.setEnabled(bool(self._player_pilots()))
        self.update_summary()

    def _player_pilots(self) -> list[Pilot]:
        """Collect all player pilots from the player's air wing squadrons."""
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

    def update_summary(self) -> None:
        pilots = self._player_pilots()

        lines = []
        if not pilots:
            lines.append("No player pilots assigned.")
        else:
            for pilot in pilots:
                status_text = {
                    "Active": "Active",
                    "On leave": "On Leave",
                    "Dead": "Dead",
                }.get(pilot.status.value, pilot.status.value)
                lines.append(
                    f"{pilot.name} | {status_text} | "
                    f"Sorties: {pilot.record.missions_flown} | "
                    f"Kills: {pilot.record.kills} | "
                    f"Crashes: {pilot.record.crashes}"
                )

        self.details.setText("\n".join(lines))

    def event(self, event):
        if event.type() == QEvent.HoverMove and self.toolTip():
            QToolTip.showText(QCursor.pos(), self.toolTip(), self)
        elif event.type() == QEvent.HoverLeave:
            QToolTip.hideText()
        return super().event(event)

    def open_details(self) -> None:
        if self.game is None:
            return
        self.details_window = QPlayerPilotsDetailsWindow(self.game)
        self.details_window.show()
