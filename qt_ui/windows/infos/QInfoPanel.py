from PySide6.QtCore import Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QFrame,
    QGroupBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
)

from game import Game
from qt_ui.logging_handler import HookableInMemoryHandler
from qt_ui.windows.infos.QCampaignStatsTab import QCampaignStatsTab
from qt_ui.windows.infos.QInfoList import QInfoList


class QInfoPanel(QGroupBox):
    appendLogSignal = Signal(str)

    def __init__(self, game: Game):
        super(QInfoPanel, self).__init__("Info Panel")
        self.game = game

        self.informations_list = QInfoList(game)

        # Campaign statistics tab
        self.stats_tab = QCampaignStatsTab(game)

        # Application log pane
        self.log_textbox = QPlainTextEdit(self)
        self.log_textbox.setReadOnly(True)
        self.log_textbox.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.log_textbox.setStyleSheet(
            "font-family: 'Courier New', monospace; background: #1D2731;"
        )

        self.clear_logs_button = QPushButton("CLEAR")
        self.clear_logs_button.setProperty("style", "btn-primary")
        self.clear_logs_button.setFixedHeight(24)
        self.clear_logs_button.clicked.connect(self.clear_logs)

        log_layout = QVBoxLayout()
        log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.setSpacing(4)
        log_layout.addWidget(self.log_textbox)
        log_layout.addWidget(self.clear_logs_button)

        log_frame = QFrame()
        log_frame.setLayout(log_layout)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.informations_list, "Game Messages")
        self.tabs.addTab(self.stats_tab, "Campaign Stats")
        self.tabs.addTab(log_frame, "Application Logs")

        layout = QVBoxLayout()
        layout.addWidget(self.tabs)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 20, 0, 0)
        self.setLayout(layout)

        self._connect_logging_handler()

    def setGame(self, game):
        self.game = game
        self.informations_list.setGame(game)
        self.stats_tab.setGame(game)

    def update(self):
        self.informations_list.update_list()
        self.stats_tab.refresh()

    def _connect_logging_handler(self):
        try:
            self._logging_handler = next(
                HookableInMemoryHandler.iter_registered_handlers()
            )
        except StopIteration:
            self._logging_handler = None
            return

        self.log_textbox.setPlainText(self._logging_handler.log)
        self.log_textbox.moveCursor(QTextCursor.End)
        # The handler may be called from a non-GUI thread, so route through
        # a signal to marshal updates onto the main thread (same pattern as
        # QLogsWindow).
        self.appendLogSignal.connect(self.append_log)
        self._logging_handler.setHook(self.appendLogSignal.emit)

    def append_log(self, msg: str):
        self.log_textbox.appendPlainText(msg)
        self.log_textbox.moveCursor(QTextCursor.End)

    def clear_logs(self):
        if self._logging_handler is not None:
            self._logging_handler.clearLog()
        self.log_textbox.setPlainText("")
