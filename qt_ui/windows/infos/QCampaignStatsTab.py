from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QGroupBox,
    QLabel,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from game import Game
from game.models.game_stats import GameStats


class QCampaignStatsTab(QWidget):
    """Campaign statistics displayed inline inside the Info Panel.

    Shows turn-by-turn force levels, mission-by-mission kill/capture
    summaries, and pilot activity — all compiled from game_stats and the
    stored debriefing records.
    """

    def __init__(self, game: Optional[Game]):
        super().__init__()
        self.game = game

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(8)

        # ---- Campaign summary ----
        self.summary_box = QGroupBox("Campaign Summary")
        self.summary_layout = QGridLayout()
        self.summary_box.setLayout(self.summary_layout)
        content_layout.addWidget(self.summary_box)

        # ---- Turn-by-turn force levels ----
        self.turns_box = QGroupBox("Turn-by-Turn Force Levels")
        self.turns_layout = QVBoxLayout()
        self.turns_box.setLayout(self.turns_layout)
        self.turns_table = QTableWidget(0, 7)
        self.turns_table.setHorizontalHeaderLabels(
            [
                "Turn",
                "Allied Aircraft",
                "Enemy Aircraft",
                "Allied Vehicles",
                "Enemy Vehicles",
                "Allied SAMs",
                "Enemy SAMs",
            ]
        )
        self.turns_table.horizontalHeader().setStretchLastSection(True)
        self.turns_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.turns_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.turns_table.setAlternatingRowColors(True)
        self.turns_layout.addWidget(self.turns_table)
        content_layout.addWidget(self.turns_box)

        # ---- Mission history ----
        self.missions_box = QGroupBox("Mission History")
        self.missions_layout = QVBoxLayout()
        self.missions_box.setLayout(self.missions_layout)
        self.missions_table = QTableWidget(0, 10)
        self.missions_table.setHorizontalHeaderLabels(
            [
                "Turn",
                "Mission Ended",
                "Player Aircraft Lost",
                "Enemy Aircraft Lost",
                "Player Ground Lost",
                "Enemy Ground Lost",
                "Base Captures",
                "Destroyed Statics",
                "Ordnance Used",
                "Total Casualties",
            ]
        )
        self.missions_table.horizontalHeader().setStretchLastSection(True)
        self.missions_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.missions_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.missions_table.setAlternatingRowColors(True)
        self.missions_layout.addWidget(self.missions_table)
        content_layout.addWidget(self.missions_box)

        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)

        self.refresh()

    def refresh(self) -> None:
        """Rebuild all tables from the current game state."""
        if self.game is None:
            self.turns_table.setRowCount(0)
            self.missions_table.setRowCount(0)
            while self.summary_layout.count():
                child = self.summary_layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
            self.summary_layout.addWidget(QLabel("No campaign loaded."))
            return
        self._build_summary()
        self._build_turns_table()
        self._build_missions_table()

    def _stat_label(self, key: str, value: str) -> QLabel:
        label = QLabel(f"<b>{key}:</b> {value}")
        label.setTextFormat(Qt.TextFormat.RichText)
        return label

    def _build_summary(self) -> None:
        while self.summary_layout.count():
            child = self.summary_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        stats: GameStats = self.game.game_stats
        debriefings = getattr(stats, "debriefings", [])

        total_player_air = sum(d.player_aircraft_killed for d in debriefings)
        total_enemy_air = sum(d.enemy_aircraft_killed for d in debriefings)
        total_player_ground = sum(d.player_ground_killed for d in debriefings)
        total_enemy_ground = sum(d.enemy_ground_killed for d in debriefings)
        total_captures = sum(d.base_captures for d in debriefings)
        total_statics = sum(d.destroyed_statics for d in debriefings)
        total_missions = len(debriefings)
        total_player_cas = sum(d.player_casualties for d in debriefings)
        total_enemy_cas = sum(d.enemy_casualties for d in debriefings)

        # Pilot activity
        total_missions_flown = 0
        total_crashes = 0
        total_flight_hours = 0.0
        if self.game is not None:
            for coalition in (self.game.blue, self.game.red):
                for package in coalition.ato.packages:
                    for flight in package.flights:
                        for pilot in flight.roster.iter_pilots():
                            if pilot is not None:
                                total_missions_flown += pilot.record.missions_flown
                                total_crashes += pilot.record.crashes
            total_flight_hours = sum(getattr(stats, "pilot_flight_hours", {}).values())

        row = 0
        cols = 3
        summary_items = [
            ("Missions flown", str(total_missions)),
            ("Total aircraft lost (player)", str(total_player_air)),
            ("Total aircraft lost (enemy)", str(total_enemy_air)),
            ("Total ground lost (player)", str(total_player_ground)),
            ("Total ground lost (enemy)", str(total_enemy_ground)),
            ("Total casualties (player)", str(total_player_cas)),
            ("Total casualties (enemy)", str(total_enemy_cas)),
            ("Base captures", str(total_captures)),
            ("Destroyed statics", str(total_statics)),
            ("Pilot sorties flown", str(total_missions_flown)),
            ("Pilot crashes", str(total_crashes)),
            ("Turns played", str(len(stats.data_per_turn))),
            ("Total flight hours (campaign)", f"{total_flight_hours:.1f}"),
        ]
        for key, value in summary_items:
            r = row // cols
            c = row % cols
            self.summary_layout.addWidget(self._stat_label(key, value), r, c)
            row += 1

    def _build_turns_table(self) -> None:
        stats: GameStats = self.game.game_stats
        self.turns_table.setRowCount(len(stats.data_per_turn))

        for row, turn_data in enumerate(stats.data_per_turn):
            self.turns_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
            self.turns_table.setItem(
                row, 1, QTableWidgetItem(str(turn_data.allied_units.aircraft_count))
            )
            self.turns_table.setItem(
                row, 2, QTableWidgetItem(str(turn_data.enemy_units.aircraft_count))
            )
            self.turns_table.setItem(
                row, 3, QTableWidgetItem(str(turn_data.allied_units.vehicles_count))
            )
            self.turns_table.setItem(
                row, 4, QTableWidgetItem(str(turn_data.enemy_units.vehicles_count))
            )
            self.turns_table.setItem(
                row, 5, QTableWidgetItem(str(turn_data.allied_units.sam_count))
            )
            self.turns_table.setItem(
                row, 6, QTableWidgetItem(str(turn_data.enemy_units.sam_count))
            )

        self.turns_table.resizeColumnsToContents()

    def _build_missions_table(self) -> None:
        debriefings = getattr(self.game.game_stats, "debriefings", [])
        self.missions_table.setRowCount(len(debriefings))

        for row, d in enumerate(debriefings):
            self.missions_table.setItem(row, 0, QTableWidgetItem(str(d.turn)))
            self.missions_table.setItem(
                row, 1, QTableWidgetItem("Yes" if d.mission_ended else "No")
            )
            self.missions_table.setItem(
                row, 2, QTableWidgetItem(str(d.player_aircraft_killed))
            )
            self.missions_table.setItem(
                row, 3, QTableWidgetItem(str(d.enemy_aircraft_killed))
            )
            self.missions_table.setItem(
                row, 4, QTableWidgetItem(str(d.player_ground_killed))
            )
            self.missions_table.setItem(
                row, 5, QTableWidgetItem(str(d.enemy_ground_killed))
            )
            self.missions_table.setItem(row, 6, QTableWidgetItem(str(d.base_captures)))
            self.missions_table.setItem(
                row, 7, QTableWidgetItem(str(d.destroyed_statics))
            )
            self.missions_table.setItem(row, 8, QTableWidgetItem(d.ordnance_used))
            self.missions_table.setItem(
                row, 9, QTableWidgetItem(str(d.player_casualties + d.enemy_casualties))
            )

        self.missions_table.resizeColumnsToContents()

    def setGame(self, game: Optional[Game]) -> None:
        self.game = game
        self.refresh()
