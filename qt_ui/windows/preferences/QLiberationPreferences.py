import os

from PySide6.QtGui import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from qt_ui import liberation_install, liberation_theme
from qt_ui.liberation_install import (
    load_dcs_install_dir_from_config,
    load_dcs_server_install_dir_from_config,
    load_dcs_server_saved_game_dir_from_config,
    restore_original_mission_scripting,
    replace_mission_scripting_file,
    save_dcs_install_dir_to_config,
    save_dcs_server_install_dir_to_config,
    save_dcs_server_saved_game_dir_to_config,
    save_saved_game_dir_to_config,
)
from qt_ui.liberation_theme import (
    THEMES,
    apply_theme,
    get_theme_index,
    set_theme_index,
)


class QLiberationPreferences(QFrame):
    def __init__(self):
        super(QLiberationPreferences, self).__init__()
        self.saved_game_dir = ""
        self.dcs_install_dir = ""
        self.dcs_server_install_dir = ""
        self.dcs_server_saved_game_dir = ""
        self.install_dir_ignore_warning = False

        self.dcs_install_dir = (
            load_dcs_install_dir_from_config()
            or liberation_install.get_dcs_install_directory()
        )
        self.dcs_server_install_dir = (
            load_dcs_server_install_dir_from_config()
            or liberation_install.get_dcs_server_install_directory()
        )
        self.saved_game_dir = liberation_install.get_saved_game_dir()
        self.dcs_server_saved_game_dir = (
            load_dcs_server_saved_game_dir_from_config()
            or liberation_install.get_dcs_server_saved_game_dir()
        )

        self.edit_dcs_install_dir = QLineEdit(self.dcs_install_dir)
        self.edit_dcs_server_install_dir = QLineEdit(self.dcs_server_install_dir)
        self.edit_saved_game_dir = QLineEdit(self.saved_game_dir)
        self.edit_server_saved_game_dir = QLineEdit(self.dcs_server_saved_game_dir)

        self.edit_dcs_install_dir.setMinimumWidth(300)
        self.edit_dcs_server_install_dir.setMinimumWidth(300)
        self.edit_saved_game_dir.setMinimumWidth(300)
        self.edit_server_saved_game_dir.setMinimumWidth(300)
        self.edit_saved_game_dir.setToolTip(
            "Path to your DCS Saved Games folder (client)"
        )
        self.edit_server_saved_game_dir.setToolTip(
            "Path to your DCS Saved Games folder (dedicated server)"
        )
        self.edit_dcs_install_dir.setToolTip(
            "Path to your DCS installation folder (client)"
        )
        self.edit_dcs_server_install_dir.setToolTip(
            "Path to your DCS dedicated server installation folder (for MissionScripting.lua patching)"
        )

        self.browse_saved_game = QPushButton("Browse...")
        self.browse_saved_game.clicked.connect(self.on_browse_saved_games)
        self.browse_saved_game.setToolTip(
            "Browse for the DCS Saved Games folder (client)"
        )
        self.browse_server_saved_game = QPushButton("Browse...")
        self.browse_server_saved_game.clicked.connect(
            self.on_browse_server_saved_game_dir
        )
        self.browse_server_saved_game.setToolTip(
            "Browse for the DCS Saved Games folder (dedicated server)"
        )
        self.browse_install_dir = QPushButton("Browse...")
        self.browse_install_dir.clicked.connect(self.on_browse_installation_dir)
        self.browse_install_dir.setToolTip("Browse for the DCS installation folder")
        self.browse_server_install_dir = QPushButton("Browse...")
        self.browse_server_install_dir.clicked.connect(
            self.on_browse_server_installation_dir
        )
        self.browse_server_install_dir.setToolTip(
            "Browse for the DCS dedicated server installation folder"
        )
        self.btn_patch_mission_scripting = QPushButton("Patch MissionScripting.lua")
        self.btn_patch_mission_scripting.clicked.connect(
            self.on_patch_mission_scripting
        )
        self.btn_patch_mission_scripting.setToolTip(
            "Copy the patched MissionScripting.lua over DCS's copy so state.json can be written. "
            "Requires Administrator rights when DCS is installed in C:\\Program Files\\."
        )
        self.btn_restore_mission_scripting = QPushButton(
            "Restore Original MissionScripting.lua"
        )
        self.btn_restore_mission_scripting.clicked.connect(
            self.on_restore_mission_scripting
        )
        self.btn_restore_mission_scripting.setToolTip(
            "Restore DCS's original MissionScripting.lua from the backup."
        )
        self.themeSelect = QComboBox()
        [self.themeSelect.addItem(y["themeName"]) for x, y in THEMES.items()]
        self.themeSelect.setToolTip("Select the application theme")

        self.initUi()

    def initUi(self):
        main_layout = QVBoxLayout()
        layout = QGridLayout()
        layout.addWidget(QLabel("<strong>Theme</strong>"), 0, 0)
        layout.addWidget(self.themeSelect, 0, 1, alignment=Qt.AlignRight)
        self.themeSelect.setCurrentIndex(get_theme_index())
        layout.addWidget(
            QLabel("<strong>DCS installation directory:</strong>"),
            1,
            0,
            alignment=Qt.AlignLeft,
        )
        layout.addWidget(self.edit_dcs_install_dir, 2, 0, alignment=Qt.AlignRight)
        layout.addWidget(self.browse_install_dir, 2, 1, alignment=Qt.AlignRight)
        layout.addWidget(
            QLabel("<strong>DCS saved game directory:</strong>"),
            3,
            0,
            alignment=Qt.AlignLeft,
        )
        layout.addWidget(self.edit_saved_game_dir, 4, 0, alignment=Qt.AlignRight)
        layout.addWidget(self.browse_saved_game, 4, 1, alignment=Qt.AlignRight)
        layout.addWidget(
            QLabel("<strong>DCS server saved game directory:</strong>"),
            5,
            0,
            alignment=Qt.AlignLeft,
        )
        layout.addWidget(self.edit_server_saved_game_dir, 6, 0, alignment=Qt.AlignRight)
        layout.addWidget(self.browse_server_saved_game, 6, 1, alignment=Qt.AlignRight)
        layout.addWidget(
            QLabel("<strong>DCS server installation directory:</strong>"),
            7,
            0,
            alignment=Qt.AlignLeft,
        )
        layout.addWidget(
            self.edit_dcs_server_install_dir, 8, 0, alignment=Qt.AlignRight
        )
        layout.addWidget(self.browse_server_install_dir, 8, 1, alignment=Qt.AlignRight)
        layout.addWidget(
            self.btn_patch_mission_scripting, 9, 0, 1, 2, alignment=Qt.AlignRight
        )
        layout.addWidget(
            self.btn_restore_mission_scripting, 10, 0, 1, 2, alignment=Qt.AlignRight
        )

        main_layout.addLayout(layout)
        main_layout.addStretch()

        self.setLayout(main_layout)

    def on_browse_saved_games(self):
        saved_game_dir = str(
            QFileDialog.getExistingDirectory(self, "Select DCS Saved Game Directory")
        )
        if saved_game_dir:
            self.saved_game_dir = saved_game_dir
            self.edit_saved_game_dir.setText(saved_game_dir)

    def on_browse_installation_dir(self):
        install_dir = str(
            QFileDialog.getExistingDirectory(self, "Select DCS Installation Directory")
        )
        if install_dir:
            self.dcs_install_dir = install_dir
            self.edit_dcs_install_dir.setText(install_dir)

    def on_browse_server_saved_game_dir(self):
        saved_game_dir = str(
            QFileDialog.getExistingDirectory(
                self, "Select DCS Server Saved Game Directory"
            )
        )
        if saved_game_dir:
            self.dcs_server_saved_game_dir = saved_game_dir
            self.edit_server_saved_game_dir.setText(saved_game_dir)

    def on_browse_server_installation_dir(self):
        install_dir = str(
            QFileDialog.getExistingDirectory(
                self, "Select DCS Dedicated Server Installation Directory"
            )
        )
        if install_dir:
            self.dcs_server_install_dir = install_dir
            self.edit_dcs_server_install_dir.setText(install_dir)

    def on_patch_mission_scripting(self):
        try:
            replace_mission_scripting_file()
            QMessageBox.information(
                self,
                "MissionScripting.lua patched",
                "The patched MissionScripting.lua was copied over DCS's copy.",
                QMessageBox.StandardButton.Ok,
            )
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Failed to patch MissionScripting.lua",
                str(exc),
                QMessageBox.StandardButton.Ok,
            )

    def on_restore_mission_scripting(self):
        try:
            restore_original_mission_scripting()
            QMessageBox.information(
                self,
                "MissionScripting.lua restored",
                "DCS's original MissionScripting.lua was restored from the backup.",
                QMessageBox.StandardButton.Ok,
            )
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Failed to restore MissionScripting.lua",
                str(exc),
                QMessageBox.StandardButton.Ok,
            )

    def apply(self):
        print("Applying changes")
        self.saved_game_dir = self.edit_saved_game_dir.text()
        self.dcs_install_dir = self.edit_dcs_install_dir.text()
        self.dcs_server_install_dir = self.edit_dcs_server_install_dir.text()
        self.dcs_server_saved_game_dir = self.edit_server_saved_game_dir.text()
        set_theme_index(self.themeSelect.currentIndex())

        # Persist to the portable repo-base config.json first, so hitting Apply
        # always updates config.json even if validation warns below.
        save_dcs_install_dir_to_config(self.dcs_install_dir)
        save_dcs_server_install_dir_to_config(self.dcs_server_install_dir)
        save_saved_game_dir_to_config(self.saved_game_dir)
        save_dcs_server_saved_game_dir_to_config(self.dcs_server_saved_game_dir)

        if not os.path.isdir(self.saved_game_dir):
            error_dialog = QMessageBox.critical(
                self,
                "Wrong DCS Saved Games directory.",
                self.saved_game_dir + " is not a valid directory",
                QMessageBox.StandardButton.Ok,
            )
            error_dialog.exec_()
            return False

        # Validate the client install dir only if it's set (it's used to launch
        # DCS.exe, so it needs bin/DCS.exe). The server install dir is only used
        # to patch MissionScripting.lua and does not need DCS.exe.
        if self.dcs_install_dir and not os.path.isdir(self.dcs_install_dir):
            error_dialog = QMessageBox.critical(
                self,
                "Wrong DCS installation directory.",
                self.dcs_install_dir + " is not a valid directory.",
                QMessageBox.StandardButton.Ok,
            )
            error_dialog.exec_()
            return False

        if (
            self.dcs_install_dir
            and not os.path.isdir(os.path.join(self.dcs_install_dir, "Scripts"))
            and os.path.isfile(os.path.join(self.dcs_install_dir, "bin", "DCS.exe"))
        ):
            error_dialog = QMessageBox.critical(
                self,
                "Wrong DCS installation directory.",
                self.dcs_install_dir + " is not a valid DCS installation directory",
                QMessageBox.StandardButton.Ok,
            )
            error_dialog.exec_()
            return False

        # Validate the server install dir only if it's set: it must be a
        # directory containing Scripts/MissionScripting.lua (a dedicated server
        # install does not have bin/DCS.exe).
        if self.dcs_server_install_dir:
            if not os.path.isdir(self.dcs_server_install_dir):
                error_dialog = QMessageBox.critical(
                    self,
                    "Wrong DCS server installation directory.",
                    self.dcs_server_install_dir + " is not a valid directory.",
                    QMessageBox.StandardButton.Ok,
                )
                error_dialog.exec_()
                return False
            if not os.path.isdir(os.path.join(self.dcs_server_install_dir, "Scripts")):
                error_dialog = QMessageBox.critical(
                    self,
                    "Wrong DCS server installation directory.",
                    self.dcs_server_install_dir
                    + " does not contain a Scripts folder. The server installation directory is used to patch MissionScripting.lua.",
                    QMessageBox.StandardButton.Ok,
                )
                error_dialog.exec_()
                return False

        if self.install_dir_ignore_warning and self.dcs_install_dir == "":
            warning_dialog = QMessageBox.warning(
                self,
                "The DCS Installation directory was not set",
                "You set an empty DCS Installation directory! "
                "<br/><br/>Without this directory, DCS Liberation can not replace the MissionScripting.lua for you and will not work properly. "
                "In this case, you need to edit the MissionScripting.lua yourself. The easiest way to do it is to replace the original file (&lt;dcs_installation_directory&gt;/Scripts/MissionScripting.lua) with the file in dcs-liberation distribution (&lt;dcs_liberation_installation&gt;/resources/scripts/MissionScripting.lua)."
                "<br/><br/>You can find more information on how to manually change this file in the Liberation Wiki (Page: Dedicated Server Guide) on GitHub.</p>"
                "<br/><br/>Are you sure that you want to leave the installation directory empty?"
                "<br/><br/><strong>This is only recommended for expert users!</strong>",
                QMessageBox.StandardButton.Yes,
                QMessageBox.StandardButton.No,
            )
            if warning_dialog == QMessageBox.No:
                return False

        liberation_install.setup(
            self.saved_game_dir,
            self.dcs_install_dir,
            self.dcs_server_install_dir,
            self.dcs_server_saved_game_dir,
        )
        liberation_install.save_config()
        liberation_theme.save_theme_config()
        apply_theme()
        return True
