import logging
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QFont,
    QGuiApplication,
    QIcon,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

import re

import qt_ui.uiconstants as CONST
from game import Game, VERSION
from game.debriefing import Debriefing
from game.layout import LAYOUTS
from game.persistence import SaveManager
from game.server import EventStream, GameContext
from game.server.dependencies import QtCallbacks, QtContext
from game.theater import ControlPoint, MissionTarget, TheaterGroundObject
from game.turnstate import TurnState
from qt_ui import liberation_install
from qt_ui.dialogs import Dialog
from qt_ui.logging_handler import HookableInMemoryHandler
from qt_ui.models import GameModel
from qt_ui.simcontroller import SimController
from qt_ui.uiflags import UiFlags
from qt_ui.uncaughtexceptionhandler import UncaughtExceptionHandler
from qt_ui.widgets.QTopPanel import QTopPanel
from qt_ui.widgets.ato import QAirTaskingOrderPanel
from qt_ui.widgets.map.QLiberationMap import QLiberationMap
from qt_ui.windows.AirWingDialog import AirWingDialog
from qt_ui.windows.BugReportDialog import BugReportDialog
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
from qt_ui.windows.PendingTransfersDialog import PendingTransfersDialog
from qt_ui.windows.QDebriefingWindow import QDebriefingWindow
from qt_ui.windows.basemenu.QBaseMenu2 import QBaseMenu2
from qt_ui.windows.gameoverdialog import GameOverDialog
from qt_ui.windows.groundobject.QGroundObjectMenu import QGroundObjectMenu
from qt_ui.windows.infos.QInfoPanel import QInfoPanel
from qt_ui.windows.logs.QLogsWindow import QLogsWindow
from qt_ui.windows.newgame.QNewGameWizard import NewGameWizard
from qt_ui.windows.notes.QNotesWindow import QNotesWindow
from qt_ui.windows.preferences.QLiberationPreferencesWindow import (
    QLiberationPreferencesWindow,
)
from qt_ui.windows.settings.QSettingsWindow import QSettingsWindow
from qt_ui.windows.stats.QStatsWindow import QStatsWindow


class QLiberationWindow(QMainWindow):
    new_package_signal = Signal(MissionTarget)
    tgo_info_signal = Signal(TheaterGroundObject)
    control_point_info_signal = Signal(ControlPoint)

    def __init__(self, game: Game | None, ui_flags: UiFlags) -> None:
        super().__init__()

        self._uncaught_exception_handler = UncaughtExceptionHandler(self)

        self.game = game
        self.sim_controller = SimController(self.game)
        self.sim_controller.sim_update.connect(EventStream.put_nowait)
        self.game_model = GameModel(game, self.sim_controller)
        GameContext.set_model(self.game_model)

        # UI font scale (Ctrl +/- to adjust), persisted in repo-base config.json
        self.font_scale = liberation_install.load_font_scale_from_config()
        self.new_package_signal.connect(
            lambda target: Dialog.open_new_package_dialog(target, self)
        )
        self.tgo_info_signal.connect(self.open_tgo_info_dialog)
        self.control_point_info_signal.connect(self.open_control_point_info_dialog)
        QtContext.set_callbacks(
            QtCallbacks(
                lambda target: self.new_package_signal.emit(target),
                lambda tgo: self.tgo_info_signal.emit(tgo),
                lambda cp: self.control_point_info_signal.emit(cp),
            )
        )
        Dialog.set_game(self.game_model)
        self.ato_panel = QAirTaskingOrderPanel(self.game_model)
        self.info_panel = QInfoPanel(self.game)
        self.liberation_map = QLiberationMap(
            self.game_model, ui_flags.dev_ui_webserver, self
        )

        self.setGeometry(300, 100, 270, 100)
        self.updateWindowTitle()
        self.setWindowIcon(QIcon("./resources/icon.png"))
        self.statusBar().showMessage("Ready")

        self.initUi(ui_flags)
        self.initActions()
        self.initToolbar()
        self.initMenuBar()
        self.connectSignals()

        # Apply persisted font scale on top of the theme stylesheet
        self._apply_font_scale()

        # Default to a sensible windowed size on first launch if we don't have any
        # persistent configuration. Overridden by the saved configuration if it exists.
        screen = QGuiApplication.primaryScreen().availableSize()
        default_width = min(1400, screen.width())
        default_height = min(900, screen.height())
        self.setGeometry(
            (screen.width() - default_width) // 2,
            (screen.height() - default_height) // 2,
            default_width,
            default_height,
        )

        # But override it with the saved configuration if it exists.
        self._restore_window_geometry()

        # Show the window respecting the restored state. On first launch (no saved
        # state) this opens as a normal window, not maximized/fullscreen.
        if self.windowState() & Qt.WindowMaximized:
            self.showMaximized()
        else:
            self.showNormal()

        if self.game is None:
            last_save_file = liberation_install.get_last_save_file()
            if last_save_file:
                try:
                    logging.info("Loading last saved game : " + str(last_save_file))
                    game = SaveManager.load_player_save(last_save_file)
                    self.onGameGenerated(game)
                    self.updateWindowTitle(last_save_file if game else None)
                except:
                    logging.exception("Error loading latest save game")
            else:
                logging.info("No existing save game")
        else:
            self.onGameGenerated(self.game)

    def initUi(self, ui_flags: UiFlags) -> None:
        hbox = QSplitter(Qt.Horizontal)
        vbox = QSplitter(Qt.Vertical)
        hbox.addWidget(self.ato_panel)
        hbox.addWidget(vbox)
        vbox.addWidget(self.liberation_map)
        vbox.addWidget(self.info_panel)

        # Will make the ATO sidebar as small as necessary to fit the content. In
        # practice this means it is sized by the hints in the panel.
        hbox.setSizes([1, 10000000])
        vbox.setSizes([600, 100])

        vbox = QVBoxLayout()
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.addWidget(
            QTopPanel(
                self.game_model,
                self.sim_controller,
                ui_flags,
                self.reset_to_pre_sim_checkpoint,
            )
        )
        vbox.addWidget(hbox)

        central_widget = QWidget()
        central_widget.setLayout(vbox)
        self.setCentralWidget(central_widget)

    def connectSignals(self):
        GameUpdateSignal.get_instance().gameupdated.connect(self.setGame)
        GameUpdateSignal.get_instance().debriefingReceived.connect(self.onDebriefing)
        GameUpdateSignal.get_instance().game_generated.connect(self.onGameGenerated)

    def initActions(self):
        self.newGameAction = QAction("&New Game", self)
        self.newGameAction.setIcon(QIcon(CONST.ICONS["New"]))
        self.newGameAction.setToolTip("Start a new campaign")
        self.newGameAction.triggered.connect(self.newGame)
        self.newGameAction.setShortcut("CTRL+N")

        self.openAction = QAction("&Open", self)
        self.openAction.setIcon(QIcon(CONST.ICONS["Open"]))
        self.openAction.setToolTip("Open a saved campaign")
        self.openAction.triggered.connect(self.openFile)
        self.openAction.setShortcut("CTRL+O")

        self.saveGameAction = QAction("&Save", self)
        self.saveGameAction.setIcon(QIcon(CONST.ICONS["Save"]))
        self.saveGameAction.setToolTip("Save the current campaign")
        self.saveGameAction.triggered.connect(self.saveGame)
        self.saveGameAction.setShortcut("CTRL+S")

        self.saveAsAction = QAction("Save &As", self)
        self.saveAsAction.setIcon(QIcon(CONST.ICONS["Save"]))
        self.saveAsAction.setToolTip("Save the current campaign with a new name")
        self.saveAsAction.triggered.connect(self.saveGameAs)
        self.saveAsAction.setShortcut("CTRL+A")

        self.showAboutDialogAction = QAction("&About DCS Liberation", self)
        self.showAboutDialogAction.setIcon(QIcon.fromTheme("help-about"))
        self.showAboutDialogAction.setToolTip("Show information about DCS Liberation")
        self.showAboutDialogAction.triggered.connect(self.showAboutDialog)

        self.showLiberationPrefDialogAction = QAction("&Preferences", self)
        self.showLiberationPrefDialogAction.setIcon(CONST.ICONS["PluginsOptions"])
        self.showLiberationPrefDialogAction.setToolTip("Open preferences")
        self.showLiberationPrefDialogAction.triggered.connect(self.showLiberationDialog)

        self.openDiscordAction = QAction("&Discord Server", self)
        self.openDiscordAction.setIcon(CONST.ICONS["Discord"])
        self.openDiscordAction.setToolTip("Join the DCS Liberation Discord server")
        self.openDiscordAction.triggered.connect(
            lambda: webbrowser.open_new_tab(
                "https://" + "discord.gg" + "/" + "bKrt" + "rkJ"
            )
        )

        self.openGithubAction = QAction("&Github Repo", self)
        self.openGithubAction.setIcon(CONST.ICONS["Github"])
        self.openGithubAction.setToolTip("Open the DCS Liberation GitHub repository")
        self.openGithubAction.triggered.connect(
            lambda: webbrowser.open_new_tab(
                "https://github.com/Simsaladoo/dcs_liberation"
            )
        )

        self.bug_report_action = QAction("Report an &issue", self)
        self.bug_report_action.setIcon(CONST.ICONS["Bug"])
        self.bug_report_action.setToolTip("Report a bug or issue")
        self.bug_report_action.triggered.connect(self.show_bug_report_dialog)

        self.openLogsAction = QAction("Show &logs", self)
        self.openLogsAction.setToolTip("Show the application log files")
        self.openLogsAction.triggered.connect(self.showLogsDialog)

        self.openSettingsAction = QAction("Settings", self)
        self.openSettingsAction.setIcon(CONST.ICONS["Settings"])
        self.openSettingsAction.setToolTip("Open game settings")
        self.openSettingsAction.triggered.connect(self.showSettingsDialog)

        self.openStatsAction = QAction("Stats", self)
        self.openStatsAction.setIcon(CONST.ICONS["Statistics"])
        self.openStatsAction.setToolTip("Show campaign statistics")
        self.openStatsAction.triggered.connect(self.showStatsDialog)

        self.openNotesAction = QAction("Notes", self)
        self.openNotesAction.setIcon(CONST.ICONS["Notes"])
        self.openNotesAction.setToolTip("Show campaign notes")
        self.openNotesAction.triggered.connect(self.showNotesDialog)

        self.openAirWingAction = QAction("Air Wing", self)
        self.openAirWingAction.setToolTip("Manage squadrons and aircraft")
        self.openAirWingAction.triggered.connect(self.showAirWingDialog)

        self.openTransfersAction = QAction("Transfers", self)
        self.openTransfersAction.setToolTip("Manage pending unit transfers")
        self.openTransfersAction.triggered.connect(self.showTransfersDialog)

        self.importTemplatesAction = QAction("Import Layouts", self)
        self.importTemplatesAction.setToolTip("Import layout templates")
        self.importTemplatesAction.triggered.connect(self.import_templates)

        self.zoomInAction = QAction("Zoom &In", self)
        self.zoomInAction.setToolTip("Increase UI font size (Ctrl++)")
        self.zoomInAction.setShortcut("CTRL++")
        self.zoomInAction.triggered.connect(lambda: self._adjust_font_scale(+0.1))

        self.zoomOutAction = QAction("Zoom &Out", self)
        self.zoomOutAction.setToolTip("Decrease UI font size (Ctrl+-)")
        self.zoomOutAction.setShortcut("CTRL+-")
        self.zoomOutAction.triggered.connect(lambda: self._adjust_font_scale(-0.1))

        self.zoomResetAction = QAction("&Reset Zoom", self)
        self.zoomResetAction.setToolTip("Reset UI font size to default (Ctrl+0)")
        self.zoomResetAction.setShortcut("CTRL+0")
        self.zoomResetAction.triggered.connect(self._reset_font_scale)

        self.enable_game_actions(False)

    def enable_game_actions(self, enabled: bool):
        self.openSettingsAction.setVisible(enabled)
        self.openStatsAction.setVisible(enabled)
        self.openNotesAction.setVisible(enabled)

        # Also Disable SaveAction to prevent Keyboard Shortcut
        self.saveGameAction.setEnabled(enabled)
        self.saveGameAction.setVisible(enabled)
        self.saveAsAction.setEnabled(enabled)
        self.saveAsAction.setVisible(enabled)

    def _apply_font_scale(self) -> None:
        """Re-apply the current theme stylesheet with font sizes scaled by self.font_scale."""
        app = QApplication.instance()
        if app is None:
            return
        from qt_ui.liberation_theme import get_theme_css_file

        css_path = "./resources/stylesheets/" + get_theme_css_file()
        try:
            with open(css_path, encoding="utf-8") as stylesheet:
                css = stylesheet.read()
        except OSError:
            logging.exception("Unable to read stylesheet %s", css_path)
            return

        # Scale every `font-size: Npx;` declaration in the theme CSS.
        def _scale(match: re.Match) -> str:
            size = int(match.group(1))
            new_size = max(6, round(size * self.font_scale))
            return f"font-size: {new_size}px;"

        scaled_css = re.sub(r"font-size:\s*(\d+)px\s*;", _scale, css)
        app.setStyleSheet(scaled_css)

        # Also scale the application font as a fallback for widgets not covered by QSS.
        base_font = app.font()
        base_font.setPointSize(max(6, round(base_font.pointSize() * self.font_scale)))
        app.setFont(base_font)

    def _adjust_font_scale(self, delta: float) -> None:
        """Adjust the font scale by delta and persist it."""
        new_scale = max(0.5, min(2.0, round(self.font_scale + delta, 1)))
        if new_scale == self.font_scale:
            return
        self.font_scale = new_scale
        self._apply_font_scale()
        liberation_install.save_font_scale_to_config(self.font_scale)

    def _reset_font_scale(self) -> None:
        """Reset the font scale to default and persist it."""
        self.font_scale = 1.0
        self._apply_font_scale()
        liberation_install.save_font_scale_to_config(self.font_scale)

    def initToolbar(self):
        self.tool_bar = self.addToolBar("File")
        self.tool_bar.addAction(self.newGameAction)
        self.tool_bar.addAction(self.openAction)
        self.tool_bar.addAction(self.saveGameAction)

        self.links_bar = self.addToolBar("Links")
        self.links_bar.addAction(self.openDiscordAction)
        self.links_bar.addAction(self.openGithubAction)
        self.links_bar.addAction(self.bug_report_action)
        self.links_bar.addSeparator()
        self.links_bar.addAction(self.showLiberationPrefDialogAction)

        self.actions_bar = self.addToolBar("Actions")
        self.actions_bar.addAction(self.openSettingsAction)
        self.actions_bar.addAction(self.openStatsAction)
        self.actions_bar.addAction(self.openNotesAction)
        self.actions_bar.addAction(self.openAirWingAction)
        self.actions_bar.addAction(self.openTransfersAction)

    def initMenuBar(self):
        self.menu = self.menuBar()

        file_menu = self.menu.addMenu("&File")
        file_menu.addAction(self.newGameAction)
        file_menu.addAction(self.openAction)
        file_menu.addSeparator()
        file_menu.addAction(self.saveGameAction)
        file_menu.addAction(self.saveAsAction)
        file_menu.addSeparator()
        file_menu.addAction("Load &Backup...", self.show_backup_loader_dialog)
        file_menu.addSeparator()
        file_menu.addAction(self.showLiberationPrefDialogAction)
        file_menu.addSeparator()
        file_menu.addAction("E&xit", self.close)

        tools_menu = self.menu.addMenu("&Developer tools")
        tools_menu.addAction(self.importTemplatesAction)

        view_menu = self.menu.addMenu("&View")
        view_menu.addAction(self.zoomInAction)
        view_menu.addAction(self.zoomOutAction)
        view_menu.addAction(self.zoomResetAction)

        help_menu = self.menu.addMenu("&Help")
        help_menu.addAction(self.openDiscordAction)
        help_menu.addAction(self.openGithubAction)
        help_menu.addAction(
            "&Releases",
            lambda: webbrowser.open_new_tab(
                "https://github.com/dcs-liberation/dcs_liberation/releases"
            ),
        )
        help_menu.addAction(
            "&Online Manual",
            lambda: webbrowser.open_new_tab(
                "https://github.com/dcs-liberation/dcs_liberation/wiki"
            ),
        )
        help_menu.addAction(
            "&ED Forum Thread",
            lambda: webbrowser.open_new_tab(
                "https://forums.eagle.ru/showthread.php?t=214834"
            ),
        )
        help_menu.addAction(self.bug_report_action)
        help_menu.addAction(self.openLogsAction)

        help_menu.addSeparator()
        help_menu.addAction(self.showAboutDialogAction)

    @staticmethod
    def make_display_rule_action(
        display_rule, group: Optional[QActionGroup] = None
    ) -> QAction:
        def make_check_closure():
            def closure():
                display_rule.value = action.isChecked()

            return closure

        action = QAction(f"&{display_rule.menu_text}", group)

        if display_rule.menu_text in CONST.ICONS.keys():
            action.setIcon(CONST.ICONS[display_rule.menu_text])

        action.setCheckable(True)
        action.setChecked(display_rule.value)
        action.toggled.connect(make_check_closure())
        return action

    def newGame(self):
        wizard = NewGameWizard(self)
        wizard.show()

    def openFile(self):
        if (
            self.game is not None
            and self.game.save_manager.player_save_location is not None
        ):
            save_dir = str(self.game.save_manager.player_save_location)
        else:
            save_dir = str(SaveManager.default_save_directory())
        file = QFileDialog.getOpenFileName(
            self,
            "Select game file to open",
            dir=save_dir,
            filter="*.liberation.zip",
        )
        if file is not None and file[0] != "":
            try:
                game = SaveManager.load_player_save(Path(file[0]))
                GameUpdateSignal.get_instance().game_loaded.emit(game)

                self.updateWindowTitle(Path(file[0]))
            except Exception:
                logging.exception("Error loading save game %s", file[0])

    def reset_to_pre_sim_checkpoint(self) -> None:
        """Loads the game that was saved before pressing the take-off button.

        A checkpoint will be saved when the player presses take-off to save their state
        before the mission simulation begins. If the mission is aborted, we usually want
        to reset to the pre-simulation state to allow players to effectively "rewind",
        since they probably aborted so that they could make changes. Implementing rewind
        for real is impractical, but checkpoints are easy.
        """
        if self.game is None:
            raise RuntimeError(
                "Cannot reset to pre-sim checkpoint when no game is loaded"
            )
        GameUpdateSignal.get_instance().game_loaded.emit(
            self.game.save_manager.load_pre_sim_checkpoint()
        )

    def saveGame(self):
        logging.info("Saving game")

        if self.game.save_manager.player_save_location is not None:
            self.game.save_manager.save_player()
        else:
            self.saveGameAs()

    def saveGameAs(self):
        if (
            self.game is not None
            and self.game.save_manager.player_save_location is not None
        ):
            save_dir = str(self.game.save_manager.player_save_location)
        else:
            save_dir = str(SaveManager.default_save_directory())
        file = QFileDialog.getSaveFileName(
            self,
            "Save As",
            dir=save_dir,
            filter="*.liberation.zip",
        )
        if file is not None and file[0]:
            self.game.save_manager.save_player(override_destination=Path(file[0]))
            self.updateWindowTitle(Path(file[0]))

    def updateWindowTitle(self, save_path: Path | None = None) -> None:
        """
        to DCS Liberation - vX.X.X - file_name
        """
        window_title = f"DCS Liberation - v{VERSION}"
        if save_path:  # appending the file name to title as it is updated
            file_name = save_path.name.split(".liberation.zip")[0]
            window_title = f"{window_title} - {file_name}"
        self.setWindowTitle(window_title)

    def onGameGenerated(self, game: Game):
        self.updateWindowTitle()
        logging.info("On Game generated")
        self.game = game
        GameUpdateSignal.get_instance().game_loaded.emit(self.game)

    def setGame(self, game: Optional[Game]):
        try:
            self.game = game
            if self.info_panel is not None:
                self.info_panel.setGame(game)
            self.sim_controller.set_game(game)
            self.game_model.set(self.game)
        except AttributeError:
            logging.exception("Incompatible save game")
            QMessageBox.critical(
                self,
                "Could not load save game",
                "The save game you have loaded is incompatible with this "
                "version of DCS Liberation.\n"
                "\n"
                f"{traceback.format_exc()}",
                QMessageBox.Ok,
            )
            GameUpdateSignal.get_instance().updateGame(None)
        finally:
            self.enable_game_actions(self.game is not None)

    def showAboutDialog(self):
        contributors = [
            "shdwp",
            "Khopa",
            "ColonelPanic",
            "RndName",
            "Roach",
            "Malakhit",
            "Wrycu",
            "calvinmorrow",
            "JohanAberg",
            "Deus",
            "SiKruger",
            "Mustang-25",
            "bgreman",
            "magwo",
            "SnappyComebacks",
            "kavinsky",
            "Schneefl0cke",
            "pbzweihander",
            "Raskil",
            "nosv1",
            "jake-lewis",
            "teamMOYA",
            "benedikt-wegmann",
            "movq",
            "bbirchnz",
            "eddiwood",
            "root0fall",
            "calvinmorrow",
            "UKayeF",
            "Captain Cody",
            "steveveepee",
            "pedromagueija",
            "parithon",
            "TheCandianVendingMachine",
            "bwRavencl",
            "davidp57",
            "Plob",
            "Hawkmoon",
            "alrik11es",
            "Starfire13",
            "Hornet2041/Lion",
            "SgtFuzzle17",
            "Doc_of_Mur",
            "NickJZX",
            "Sith1144",
            "Raffson",
            "zhexu14",
            "ColonelAkirNakesh",
            "Nosajthedevil",
            "kivipe",
            "Chilli935",
            "DillieKoe",
        ]
        text = (
            "<h3>DCS Liberation "
            + VERSION
            + "</h3>"
            + "<b>Source code :</b> https://github.com/Simsaladoo/dcs_liberation"
            + "<h4>Authors</h4>"
            + "<p>DCS Liberation was originally developed by <b>shdwp</b>, DCS Liberation 2.0 is a partial rewrite based on this work by <b>Khopa</b>."
            "<h4>Contributors</h4>"
            + ", ".join(contributors)
            + "<h4>Special Thanks  :</h4>"
            "<b>rp-</b> <i>for the pydcs framework</i><br/>"
            "<b>Grimes (mrSkortch)</b> & <b>Speed</b> <i>for the MIST framework</i><br/>"
            "<b>Ciribob </b> <i>for the JTACAutoLase.lua script</i><br/>"
            "<b>Walder </b> <i>for the Skynet-IADS script</i><br/>"
            "<b>Anubis Yinepu </b> <i>for the Hercules Cargo script</i><br/>"
            '<a href="https://www.flaticon.com/free-icons/bug" title="bug icons" style="color: #ffffff">Bug icons created by Freepik - Flaticon</a><br />'
            'Contains information from <a href="https://osmdata.openstreetmap.de/" style="color: #ffffff">OpenStreetMap © OpenStreetMap contributors</a>, which is made available here under the <a href="https://opendatacommons.org/licenses/odbl/1-0/" style="color: #ffffff">Open Database License (ODbL)</a>.<br />'
            '<a href="https://download.geofabrik.de/index.html/" style="color: #ffffff">OpenStreetMap Data Extracts from Geofabrik</a><br />'
            '<a href="https://www.earthdata.nasa.gov/" style="color: #ffffff">NASA EarthData</a><br />'
            + "<h4>Splash Screen  :</h4>"
            + "Artwork by Andriy Dankovych (CC BY-SA) [https://www.facebook.com/AndriyDankovych]"
        )
        about = QMessageBox()
        about.setWindowTitle("About DCS Liberation")
        about.setIcon(QMessageBox.Icon.Information)
        about.setText(text)
        logging.info(about.textFormat())
        about.exec_()

    def showLiberationDialog(self):
        self.subwindow = QLiberationPreferencesWindow()
        self.subwindow.show()

    def load_backup(self, backup_path: Path) -> None:
        """Restore the game from a numbered save backup.

        The campaign keeps using the main autosave zip going forward; the backup is only
        used as the restore point. Future autosaves write back to the main save file so
        we don't overwrite the backup we just restored from.
        """
        game = SaveManager.load_player_save(backup_path)
        game.save_manager.player_save_location = None
        self.onGameGenerated(game)
        self.updateWindowTitle(backup_path)
        self.statusBar().showMessage(f"Restored save backup: {backup_path.name}")
        logging.info("Restored game from backup %s", backup_path)

    def show_backup_loader_dialog(self) -> None:
        """Open a dialog listing numbered save backups for the user to restore."""
        if self.game is None:
            QMessageBox.warning(
                self,
                "No campaign loaded",
                "Start or load a campaign before restoring a backup.",
            )
            return

        backups = self.game.save_manager.get_available_backups()
        if not backups:
            QMessageBox.information(
                self,
                "No backups",
                "No numbered save backups have been created yet. Backups are made "
                "automatically after each autosave.",
            )
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Load Save Backup")
        dialog.setMinimumSize(460, 300)

        layout = QVBoxLayout(dialog)
        layout.addWidget(
            QLabel(
                "Select a backup to restore (newest first). The current campaign "
                "continues using the main save file after restoring."
            )
        )

        list_widget = QListWidget()
        for backup in backups:
            stat = backup.stat()
            mtime = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            item = QListWidgetItem(f"{backup.name}  ({mtime})")
            item.setData(Qt.ItemDataRole.UserRole, str(backup))
            list_widget.addItem(item)
        list_widget.setCurrentRow(0)
        layout.addWidget(list_widget)

        btn_layout = QHBoxLayout()
        load_btn = QPushButton("Load Backup")
        cancel_btn = QPushButton("Cancel")
        btn_layout.addStretch()
        btn_layout.addWidget(load_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        def do_load() -> None:
            item = list_widget.currentItem()
            if not item:
                return
            self.load_backup(Path(item.data(Qt.ItemDataRole.UserRole)))
            dialog.accept()

        load_btn.clicked.connect(do_load)
        cancel_btn.clicked.connect(dialog.reject)
        dialog.exec()

    def showSettingsDialog(self) -> None:
        self.dialog = QSettingsWindow(self.game)
        self.dialog.show()

    def showStatsDialog(self):
        self.dialog = QStatsWindow(self.game)
        self.dialog.show()

    def showNotesDialog(self):
        self.dialog = QNotesWindow(self.game)
        self.dialog.show()

    def showAirWingDialog(self) -> None:
        self.dialog = AirWingDialog(self.game_model, self)
        self.dialog.show()

    def showTransfersDialog(self) -> None:
        self.dialog = PendingTransfersDialog(self.game_model)
        self.dialog.show()

    def import_templates(self):
        LAYOUTS.import_templates()

    def show_bug_report_dialog(self) -> None:
        self.dialog = BugReportDialog(self)
        self.dialog.show()

    def showLogsDialog(self):
        self.dialog = QLogsWindow()
        self.dialog.show()

    def onDebriefing(self, debrief: Debriefing):
        logging.info("On Debriefing")
        self.debriefing = QDebriefingWindow(debrief)
        self.debriefing.exec()

        state = self.game.check_win_loss()
        if state is not TurnState.CONTINUE:
            GameOverDialog(won=state is TurnState.WIN, parent=self).exec()
        else:
            self.game.pass_turn()
            GameUpdateSignal.get_instance().updateGame(self.game)

    def open_tgo_info_dialog(self, tgo: TheaterGroundObject) -> None:
        QGroundObjectMenu(self, tgo, tgo.control_point, self.game).show()

    def open_control_point_info_dialog(self, cp: ControlPoint) -> None:
        self._cp_dialog = QBaseMenu2(None, cp, self.game_model)
        self._cp_dialog.show()

    def _disconnect_log_signals(self) -> None:
        for handler in HookableInMemoryHandler.iter_registered_handlers():
            handler.clearHook()

    def _qsettings(self) -> QSettings:
        return QSettings("DCS Liberation", "Qt UI")

    def _restore_window_geometry(self) -> None:
        settings = self._qsettings()
        geometry = settings.value("geometry")
        window_state = settings.value("windowState")
        if geometry is not None:
            self.restoreGeometry(geometry)
        if window_state is not None:
            self.restoreState(window_state)

    def _save_window_geometry(self) -> None:
        settings = self._qsettings()
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("windowState", self.saveState())
        settings.sync()

    def closeEvent(self, event: QCloseEvent) -> None:
        result = QMessageBox.question(
            self,
            "Quit Liberation?",
            "Are you sure you want to quit? All unsaved progress will be lost.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if result == QMessageBox.Yes:
            try:
                self._disconnect_log_signals()
            finally:
                # Always persist window geometry, even if signal cleanup fails.
                self._save_window_geometry()
            super().closeEvent(event)
            self.dialog = None
            for window in QApplication.topLevelWidgets():
                window.close()
        else:
            event.ignore()
