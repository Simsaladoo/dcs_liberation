import json
import logging
import os
from pathlib import Path
from shutil import copyfile

import dcs

from game import persistence

global __dcs_saved_game_directory
global __dcs_installation_directory
global __dcs_server_installation_directory
global __dcs_server_saved_game_directory
global __last_save_file


USER_PATH = Path(os.environ["LOCALAPPDATA"]) / "DCSLiberation"

PREFERENCES_PATH = USER_PATH / "liberation_preferences.json"

# Repo-base config file: portable configuration that travels with the
# Liberation installation to new hardware. Stores the DCS installation
# directory so Liberation can auto-patch MissionScripting.lua on startup.
REPO_BASE = Path(__file__).resolve().parent.parent
CONFIG_PATH = REPO_BASE / "config.json"


def init():
    global __dcs_saved_game_directory
    global __dcs_installation_directory
    global __dcs_server_installation_directory
    global __dcs_server_saved_game_directory
    global __last_save_file
    global __ignore_empty_install_directory

    if PREFERENCES_PATH.exists():
        try:
            logging.debug("Loading Liberation preferences from %s", PREFERENCES_PATH)
            with PREFERENCES_PATH.open() as prefs:
                pref_data = json.load(prefs)
            __dcs_saved_game_directory = pref_data["saved_game_dir"]
            __dcs_installation_directory = pref_data["dcs_install_dir"]
            __dcs_server_installation_directory = pref_data.get(
                "dcs_server_install_dir", ""
            )
            __dcs_server_saved_game_directory = pref_data.get(
                "saved_game_server_dir", ""
            )
            __last_save_file = pref_data.get("last_save_file", "")
            __ignore_empty_install_directory = pref_data.get(
                "ignore_empty_install_directory", False
            )
            is_first_start = False
        except (KeyError, ValueError):
            # KeyError in case of missing contents, ValueError in case of decoding
            # errors from a corrupted file.
            __dcs_saved_game_directory = ""
            __dcs_installation_directory = ""
            __dcs_server_saved_game_directory = ""
            __last_save_file = ""
            __ignore_empty_install_directory = False
            is_first_start = True
    else:
        __last_save_file = ""
        __ignore_empty_install_directory = False
        __dcs_server_saved_game_directory = ""
        try:
            __dcs_saved_game_directory = (
                dcs.installation.get_dcs_saved_games_directory()
            )
            if os.path.exists(__dcs_saved_game_directory + ".openbeta"):
                __dcs_saved_game_directory = (
                    dcs.installation.get_dcs_saved_games_directory() + ".openbeta"
                )
        except:
            __dcs_saved_game_directory = ""
        try:
            __dcs_installation_directory = dcs.installation.get_dcs_install_directory()
        except:
            __dcs_installation_directory = ""

        is_first_start = True
    persistence.set_dcs_save_game_directory(Path(__dcs_saved_game_directory))
    _seed_config_json()
    return is_first_start


def _seed_config_json() -> None:
    """Seed the repo-base config.json with resolved DCS paths for any keys that
    are still empty, so config.json is populated and portable after first run.
    Only empty keys are filled in, so a user's manual config.json edits are kept."""
    if (
        not __dcs_installation_directory
        and not __dcs_saved_game_directory
        and not __dcs_server_installation_directory
    ):
        # Nothing resolved yet; nothing to seed.
        return
    data = {}
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open() as f:
                data = json.load(f)
        except ValueError:
            data = {}
    changed = False
    if not data.get("dcs_install_dir") and __dcs_installation_directory:
        data["dcs_install_dir"] = __dcs_installation_directory
        changed = True
    if not data.get("saved_game_dir") and __dcs_saved_game_directory:
        data["saved_game_dir"] = __dcs_saved_game_directory
        changed = True
    if not data.get("dcs_server_install_dir") and __dcs_server_installation_directory:
        data["dcs_server_install_dir"] = __dcs_server_installation_directory
        changed = True
    if not data.get("saved_game_server_dir") and __dcs_server_saved_game_directory:
        data["saved_game_server_dir"] = __dcs_server_saved_game_directory
        changed = True
    if changed:
        CONFIG_PATH.parent.mkdir(exist_ok=True, parents=True)
        with CONFIG_PATH.open("w") as f:
            json.dump(data, f, indent=2)


def setup(
    saved_game_dir, install_dir, server_install_dir=None, server_saved_game_dir=None
):
    global __dcs_saved_game_directory
    global __dcs_installation_directory
    global __dcs_server_installation_directory
    global __dcs_server_saved_game_directory
    __dcs_saved_game_directory = saved_game_dir
    __dcs_installation_directory = install_dir
    if server_install_dir is not None:
        __dcs_server_installation_directory = server_install_dir
    if server_saved_game_dir is not None:
        __dcs_server_saved_game_directory = server_saved_game_dir
    persistence.set_dcs_save_game_directory(Path(__dcs_saved_game_directory))
    save_dcs_install_dir_to_config(install_dir)
    save_saved_game_dir_to_config(saved_game_dir)
    if server_install_dir is not None:
        save_dcs_server_install_dir_to_config(server_install_dir)
    if server_saved_game_dir is not None:
        save_dcs_server_saved_game_dir_to_config(server_saved_game_dir)


def setup_last_save_file(last_save_file: str) -> None:
    global __last_save_file
    __last_save_file = last_save_file


def save_config():
    global __dcs_saved_game_directory
    global __dcs_installation_directory
    global __last_save_file
    global __ignore_empty_install_directory
    pref_data = {
        "saved_game_dir": __dcs_saved_game_directory,
        "saved_game_server_dir": __dcs_server_saved_game_directory,
        "dcs_install_dir": __dcs_installation_directory,
        "dcs_server_install_dir": __dcs_server_installation_directory,
        "last_save_file": __last_save_file,
        "ignore_empty_install_directory": __ignore_empty_install_directory,
    }
    PREFERENCES_PATH.parent.mkdir(exist_ok=True, parents=True)
    with PREFERENCES_PATH.open("w") as prefs:
        json.dump(pref_data, prefs, indent="  ")


def get_dcs_install_directory():
    global __dcs_installation_directory
    config_dir = load_dcs_install_dir_from_config()
    if config_dir:
        return config_dir
    return __dcs_installation_directory


def load_dcs_install_dir_from_config() -> str:
    """Read the DCS installation directory from the repo-base config.json."""
    if not CONFIG_PATH.exists():
        return ""
    try:
        with CONFIG_PATH.open() as f:
            data = json.load(f)
        return data.get("dcs_install_dir", "")
    except (ValueError, KeyError, OSError):
        return ""


def save_dcs_install_dir_to_config(path: str) -> None:
    """Persist the DCS installation directory to the repo-base config.json."""
    data = {}
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open() as f:
                data = json.load(f)
        except ValueError:
            data = {}
    data["dcs_install_dir"] = path
    CONFIG_PATH.parent.mkdir(exist_ok=True, parents=True)
    with CONFIG_PATH.open("w") as f:
        json.dump(data, f, indent=2)


def load_saved_game_dir_from_config() -> str:
    """Read the DCS saved games directory from the repo-base config.json."""
    if not CONFIG_PATH.exists():
        return ""
    try:
        with CONFIG_PATH.open() as f:
            data = json.load(f)
        return data.get("saved_game_dir", "")
    except (ValueError, KeyError, OSError):
        return ""


def save_saved_game_dir_to_config(path: str) -> None:
    """Persist the DCS saved games directory to the repo-base config.json."""
    data = {}
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open() as f:
                data = json.load(f)
        except ValueError:
            data = {}
    data["saved_game_dir"] = path
    CONFIG_PATH.parent.mkdir(exist_ok=True, parents=True)
    with CONFIG_PATH.open("w") as f:
        json.dump(data, f, indent=2)


def load_font_scale_from_config() -> float:
    """Read the UI font scale from the repo-base config.json."""
    if not CONFIG_PATH.exists():
        return 1.0
    try:
        with CONFIG_PATH.open() as f:
            data = json.load(f)
        return float(data.get("font_scale", 1.0))
    except (ValueError, KeyError, OSError):
        return 1.0


def save_font_scale_to_config(scale: float) -> None:
    """Persist the UI font scale to the repo-base config.json."""
    data = {}
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open() as f:
                data = json.load(f)
        except ValueError:
            data = {}
    data["font_scale"] = scale
    CONFIG_PATH.parent.mkdir(exist_ok=True, parents=True)
    with CONFIG_PATH.open("w") as f:
        json.dump(data, f, indent=2)


def get_saved_game_dir():
    global __dcs_saved_game_directory
    config_dir = load_saved_game_dir_from_config()
    if config_dir:
        return config_dir
    return __dcs_saved_game_directory


def get_dcs_server_install_directory():
    global __dcs_server_installation_directory
    config_dir = load_dcs_server_install_dir_from_config()
    if config_dir:
        return config_dir
    return __dcs_server_installation_directory


def load_dcs_server_install_dir_from_config() -> str:
    """Read the DCS dedicated server installation directory from the repo-base config.json."""
    if not CONFIG_PATH.exists():
        return ""
    try:
        with CONFIG_PATH.open() as f:
            data = json.load(f)
        return data.get("dcs_server_install_dir", "")
    except (ValueError, KeyError, OSError):
        return ""


def save_dcs_server_install_dir_to_config(path: str) -> None:
    """Persist the DCS dedicated server installation directory to the repo-base config.json."""
    data = {}
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open() as f:
                data = json.load(f)
        except ValueError:
            data = {}
    data["dcs_server_install_dir"] = path
    CONFIG_PATH.parent.mkdir(exist_ok=True, parents=True)
    with CONFIG_PATH.open("w") as f:
        json.dump(data, f, indent=2)


def get_dcs_server_saved_game_dir():
    global __dcs_server_saved_game_directory
    config_dir = load_dcs_server_saved_game_dir_from_config()
    if config_dir:
        return config_dir
    return __dcs_server_saved_game_directory


def load_dcs_server_saved_game_dir_from_config() -> str:
    """Read the DCS dedicated server saved games directory from the repo-base config.json."""
    if not CONFIG_PATH.exists():
        return ""
    try:
        with CONFIG_PATH.open() as f:
            data = json.load(f)
        return data.get("saved_game_server_dir", "")
    except (ValueError, KeyError, OSError):
        return ""


def save_dcs_server_saved_game_dir_to_config(path: str) -> None:
    """Persist the DCS dedicated server saved games directory to the repo-base config.json."""
    data = {}
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open() as f:
                data = json.load(f)
        except ValueError:
            data = {}
    data["saved_game_server_dir"] = path
    CONFIG_PATH.parent.mkdir(exist_ok=True, parents=True)
    with CONFIG_PATH.open("w") as f:
        json.dump(data, f, indent=2)


def ignore_empty_install_directory():
    global __ignore_empty_install_directory
    return __ignore_empty_install_directory


def set_ignore_empty_install_directory(value: bool):
    global __ignore_empty_install_directory
    __ignore_empty_install_directory = value


def get_last_save_file() -> Path | None:
    global __last_save_file
    if os.path.exists(__last_save_file):
        return Path(__last_save_file)
    else:
        return None


def replace_mission_scripting_file():
    # Prefer the dedicated server install dir when configured; fall back to the
    # regular client install dir. This allows patching MissionScripting.lua on a
    # server machine without overwriting the client path used to launch DCS.exe.
    install_dir = get_dcs_server_install_directory() or get_dcs_install_directory()
    mission_scripting_path = os.path.join(
        install_dir, "Scripts", "MissionScripting.lua"
    )
    liberation_scripting_path = "./resources/scripts/MissionScripting.lua"
    backup_scripting_path = "./resources/scripts/MissionScripting.original.lua"
    if install_dir != "" and os.path.isfile(mission_scripting_path):
        with open(mission_scripting_path, "r") as ms:
            current_file_content = ms.read()
        with open(liberation_scripting_path, "r") as libe_ms:
            liberation_file_content = libe_ms.read()

        # Save original file
        if current_file_content != liberation_file_content:
            copyfile(mission_scripting_path, backup_scripting_path)

        # Replace DCS file
        copyfile(liberation_scripting_path, mission_scripting_path)


def restore_original_mission_scripting():
    # Restore the same install dir that was patched: prefer the server dir,
    # fall back to the client dir.
    install_dir = get_dcs_server_install_directory() or get_dcs_install_directory()
    mission_scripting_path = os.path.join(
        install_dir, "Scripts", "MissionScripting.lua"
    )
    backup_scripting_path = "./resources/scripts/MissionScripting.original.lua"

    if (
        install_dir != ""
        and os.path.isfile(backup_scripting_path)
        and os.path.isfile(mission_scripting_path)
    ):
        copyfile(backup_scripting_path, mission_scripting_path)


# ---------------------------------------------------------------------------
# state.json discovery / reading
# Mirrors the Lua discoverDebriefingFilePath() in resources/plugins/base/
# dcs_liberation.lua so the Python side can locate the file DCS writes.
# ---------------------------------------------------------------------------

STATE_JSON_FILENAME = "state.json"


def discover_state_json_path() -> str | None:
    """Return the path to state.json if it exists, mirroring the Lua priority:

    1. LIBERATION_EXPORT_DIR        (dedicated server export directory)
    2. DCS dedicated server install dir
    3. DCS client install dir
    4. TEMP environment variable
    5. Saved Games / Missions folder
    6. Current working directory
    """
    # 1. LIBERATION_EXPORT_DIR (dedicated server)
    export_dir = os.getenv("LIBERATION_EXPORT_DIR")
    if export_dir:
        candidate = os.path.join(export_dir, STATE_JSON_FILENAME)
        if os.path.isfile(candidate):
            return candidate

    # 2. Dedicated server install dir
    server_install = get_dcs_server_install_directory()
    if server_install:
        candidate = os.path.join(server_install, STATE_JSON_FILENAME)
        if os.path.isfile(candidate):
            return candidate

    # 3. Client install dir
    client_install = get_dcs_install_directory()
    if client_install:
        candidate = os.path.join(client_install, STATE_JSON_FILENAME)
        if os.path.isfile(candidate):
            return candidate

    # 4. TEMP
    temp_dir = os.getenv("TEMP")
    if temp_dir:
        candidate = os.path.join(temp_dir, STATE_JSON_FILENAME)
        if os.path.isfile(candidate):
            return candidate

    # 5. Saved Games / Missions folder
    saved_game = get_saved_game_dir()
    if saved_game:
        candidate = os.path.join(saved_game, "Missions", STATE_JSON_FILENAME)
        if os.path.isfile(candidate):
            return candidate

    # 6. Current working directory
    candidate = os.path.join(os.getcwd(), STATE_JSON_FILENAME)
    if os.path.isfile(candidate):
        return candidate

    return None


def read_state_json(path: str | None = None) -> dict | None:
    """Read and parse state.json.

    Returns the decoded JSON dict, or None if the file cannot be found or parsed.
    DCS may still be writing the file, so callers should tolerate JSONDecodeError.
    """
    import json

    if path is None:
        path = discover_state_json_path()
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as state_file:
            return json.load(state_file)
    except (json.JSONDecodeError, OSError):
        return None


def state_json_mission_ended(path: str | None = None) -> bool | None:
    """Return the mission_ended flag from state.json, or None if unknown."""
    data = read_state_json(path)
    if data is None:
        return None
    return bool(data.get("mission_ended", False))
