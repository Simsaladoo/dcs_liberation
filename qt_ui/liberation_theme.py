import json
import logging
import os
from typing import Dict

from PySide6.QtWidgets import QApplication

from game.settings import Settings

global __theme_index

THEME_PREFERENCES_FILE_PATH = "liberation_theme.json"

DEFAULT_THEME_INDEX = 1


# new themes can be added here
THEMES: Dict[int, Dict[str, str]] = {
    0: {
        "themeName": "Vanilla",
        "themeFile": "windows-style.css",
        "themeIcons": "medium",
    },
    1: {
        "themeName": "DCS World",
        "themeFile": "style-dcs.css",
        "themeIcons": "light",
    },
    2: {
        "themeName": "Monokai",
        "themeFile": "style-monokai.css",
        "themeIcons": "light",
    },
    3: {
        "themeName": "GitHub Dark",
        "themeFile": "style-github-dark.css",
        "themeIcons": "light",
    },
}


def init():
    global __theme_index

    __theme_index = DEFAULT_THEME_INDEX

    # Try to load theme from settings.yaml first. This lives in the DCS saved
    # games directory, so it survives exe rebuilds (unlike liberation_theme.json
    # which lives next to the exe).
    try:
        settings = Settings()
        settings.merge_player_settings()
        saved_index = settings.theme_index
        if saved_index in THEMES:
            set_theme_index(saved_index)
            logging.info("Loaded theme index %d from settings.yaml", saved_index)
            return
    except Exception:
        logging.exception("Unable to load theme from settings.yaml")

    # Fall back to liberation_theme.json.
    if os.path.isfile(THEME_PREFERENCES_FILE_PATH):
        try:
            with open(THEME_PREFERENCES_FILE_PATH) as prefs:
                pref_data = json.loads(prefs.read())
                __theme_index = pref_data["theme_index"]
                set_theme_index(__theme_index)
                logging.info(
                    "Loaded theme index %d from %s",
                    __theme_index,
                    THEME_PREFERENCES_FILE_PATH,
                )
        except:
            set_theme_index(DEFAULT_THEME_INDEX)
            logging.exception("Unable to change theme")
    else:
        set_theme_index(DEFAULT_THEME_INDEX)
        logging.info(
            "Using default theme because neither settings.yaml nor %s "
            "has a saved theme",
            THEME_PREFERENCES_FILE_PATH,
        )


# set theme index then use save_theme_config to save to file
def set_theme_index(x):
    global __theme_index
    __theme_index = x


# get theme index to reference other theme properties(themeName, themeFile, themeIcons)
def get_theme_index():
    global __theme_index
    return __theme_index


# get theme name based on current index
def get_theme_name():
    theme_name = THEMES[get_theme_index()]["themeName"]
    return theme_name


# get theme icon sub-folder name based on current index
def get_theme_icons():
    theme_icons = THEMES[get_theme_index()]["themeIcons"]
    return str(theme_icons)


# get theme stylesheet css based on current index
def get_theme_css_file():
    theme_file = THEMES[get_theme_index()]["themeFile"]
    return str(theme_file)


# save current theme index to json file and settings.yaml
def save_theme_config():
    # Save to liberation_theme.json for backward compatibility.
    pref_data = {"theme_index": get_theme_index()}
    with open(THEME_PREFERENCES_FILE_PATH, "w") as prefs:
        prefs.write(json.dumps(pref_data))

    # Also persist to settings.yaml so the theme survives exe rebuilds.
    try:
        settings = Settings()
        settings.merge_player_settings()
        settings.theme_index = get_theme_index()
        settings.save_player_settings()
        logging.info("Saved theme index %d to settings.yaml", get_theme_index())
    except Exception:
        logging.exception("Unable to save theme to settings.yaml")


# apply the currently selected theme stylesheet to the running QApplication
def apply_theme(app=None):
    if app is None:
        app = QApplication.instance()
    if app is None:
        logging.warning("No QApplication instance available to apply theme")
        return
    css_path = "./resources/stylesheets/" + get_theme_css_file()
    logging.info("Applying stylesheet: %s", css_path)
    with open(css_path, encoding="utf-8") as stylesheet:
        app.setStyleSheet(stylesheet.read())
