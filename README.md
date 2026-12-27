[![Logo](https://i.imgur.com/HJBT4BL.png)](https://shdwp.github.io/ukraine/)

(Github Readme Banner and Splash screen Artwork by Andriy Dankovych, CC BY-SA 4.0)

[![Patreon](https://img.shields.io/badge/patreon-become%20a%20patron-orange?logo=patreon)](https://patreon.com/dcsliberation)

[![Download](https://img.shields.io/github/downloads/dcs-liberation/dcs_liberation/total?label=Download)](https://github.com/dcs-liberation/dcs_liberation/releases)

[![Discord](https://img.shields.io/discord/595702951800995872?label=Discord&logo=discord)](https://discord.gg/bKrtrkJ)

[![codecov](https://codecov.io/gh/dcs-liberation/dcs_liberation/branch/develop/graph/badge.svg?token=EEQ7G76K2L)](https://codecov.io/gh/dcs-liberation/dcs_liberation)
[![GitHub pull requests](https://img.shields.io/github/issues-pr/dcs-liberation/dcs_liberation)](https://github.com/dcs-liberation/dcs_liberation)
[![GitHub issues](https://img.shields.io/github/issues/dcs-liberation/dcs_liberation)](https://github.com/dcs-liberation/dcs_liberation/issues)
![GitHub stars](https://img.shields.io/github/stars/dcs-liberation/dcs_liberation?style=social)

## About DCS Liberation

DCS Liberation is a [DCS World](https://www.digitalcombatsimulator.com/en/products/world/) turn based single-player or co-op dynamic campaign.
It is an external program that generates full and complex DCS missions and manage a persistent combat environment.

![Screenshot](https://user-images.githubusercontent.com/315852/120939254-0b4a9f80-c6cc-11eb-82f5-ce3f8d714bfe.png)

## Downloads

Latest release is available here : https://github.com/dcs-liberation/dcs_liberation/releases

To download preview builds of the next version of DCS Liberation, see https://github.com/dcs-liberation/dcs_liberation/wiki/Preview-builds.

## DCS bugs

These DCS bugs prevent us from improving AI behavior. Please upvote them! (But please
_don't_ spam them with comments):

* [A2A and SEAD escorts don't escort](https://forums.eagle.ru/topic/251798-options-for-alternate-ai-escort-behavior/?tab=comments#comment-4668033)
* [DEAD can't use mixed loadouts effectively](https://forums.eagle.ru/topic/271941-ai-rtbs-after-firing-decoys-despite-full-load-of-bombs/)

## Bugs and feature requests

If you need to report a bug or want to suggest a new feature, you can do this on our [bug tracker](https://github.com/dcs-liberation/dcs_liberation/issues). In either case, please use the search bar at the top of the page to see if it has already been reported. Note that you may need to remove the filter for open bugs if it's something we've recently fixed.

## Roadmap

Our plans for future releases can be found on our [Projects page](https://github.com/dcs-liberation/dcs_liberation/projects). Each planned release has a Project, and the page for that project has columns for to do, in progress, and done. Items in the Done column are in the [preview build](https://github.com/dcs-liberation/dcs_liberation/wiki/Preview-builds) for that release. Items in the To do column are planned to be added to that release.

## Resources

Tutorials, contributors and developer's guides are available in the project's [Wiki](https://github.com/dcs-liberation/dcs_liberation/wiki/)

## Special Thanks

First, a big thanks to shdwp, for starting the original DCS Liberation project.

Then, DCS Liberation uses [pydcs](http://github.com/pydcs/dcs) for mission generation, and nothing would be possible without this.
It also uses the popular [Mist](https://github.com/mrSkortch/MissionScriptingTools) lua framework for mission scripting.

Excellent lua scripts DCS Liberation uses as plugins:

* For the JTAC feature, DCS Liberation embeds Ciribob's JTAC Autolase [script](https://github.com/ciribob/DCS-JTACAutoLaze).
* Walder's [Skynet-IADS](https://github.com/walder/Skynet-IADS) is used for Integrated Air Defense System.

Please also show some support to these projects !

---

# Scripts

DCS Liberation ships with helper scripts at the repo root and under `scripts/`.

## `build.bat` — full source build

**Location:** repo root  
**Purpose:** Rebuilds the entire release from source: React frontend → PyInstaller exe → Inno Setup installer.  
**Run on:** your build machine (Windows).

### What it does

1. **Cleans** `build/` and `dist/` directories.
2. **Builds the React client** (`client/` → `client/build/`) using `npm run build`.
3. **Packages the Python app** with PyInstaller (`pyinstaller.spec`) into `dist\dcs_liberation\` and produces `build\dcs_liberation\liberation_main.exe`.
4. **Copies `config.json`** into `dist\dcs_liberation\` so the portable settings file ships with the exe.
5. **Builds the Inno Setup installer** (`installer\dcs_liberation.iss`) → `dist\dcs_liberation.exe`.

### Prerequisites

| Tool | How to install |
|------|----------------|
| Python 3 + venv | https://python.org — then `python -m venv venv && venv\Scripts\pip install -r requirements.txt` |
| Node.js + npm | https://nodejs.org/ (npm must be on PATH) |
| Inno Setup | Compiler (`ISCC.exe`) must be at `installer\ISCC.exe` |

### How to run

```cmd
cd F:\dcs_liberation
build.bat
```

### Outputs

```
build\dcs_liberation\liberation_main.exe    # The PyInstaller executable
dist\dcs_liberation\                        # PyInstaller output folder
dist\dcs_liberation.exe                     # Inno Setup installer
```

## `scripts\setup_dcs_server_firewall.ps1` — DCS server firewall automation

**Location:** `scripts\setup_dcs_server_firewall.ps1`  
**Purpose:** Creates Windows Firewall inbound rules for the DCS dedicated server ports (10308 TCP/UDP and 10309 TCP/UDP), scoped to `DCS.exe`/`DCS_server.exe`.  
**Run on:** the dedicated server machine, as Administrator.

### What it does

* Validates that `DCS.exe` (or `DCS_server.exe`) exists — either from `-DcsExe` or by probing common local/network install paths.
* Creates (or replaces) one firewall rule per port/protocol combination:
  * `DCS Liberation Server - Port 10308/TCP`
  * `DCS Liberation Server - Port 10308/UDP`
  * `DCS Liberation Server - Port 10309/TCP`
  * `DCS Liberation Server - Port 10309/UDP`
* Reports whether each port is currently LISTENING (helpful to confirm the server is actually running).

### How to run

```powershell
# Default — auto-detects DCS install path:
powershell -ExecutionPolicy Bypass -File .\scripts\setup_dcs_server_firewall.ps1

# If DCS is on a non-standard path (e.g. a network drive):
powershell -ExecutionPolicy Bypass -File .\scripts\setup_dcs_server_firewall.ps1 -DcsExe "Y:\SteamLibrary\steamapps\common\DCSWorld\bin\DCS.exe"
powershell -ExecutionPolicy Bypass -File .\scripts\setup_dcs_server_firewall.ps1 -DcsExe "C:\Program Files\Eagle Dynamics\DCS World Server\bin\DCS_server.exe"
```

**Important:** Run from an Administrator command prompt. If DCS is installed on a mapped network drive (e.g. `Y:`), the drive must be visible in the Administrator context (`net use Y:` in the admin prompt first, or use a UNC path).

## `setup_dcs_server_firewall.bat` — bat wrapper

**Location:** repo root  
**Purpose:** Convenience wrapper that calls the PowerShell script with the correct execution policy and pauses at the end so you can read the output.  
**Run on:** the dedicated server machine, as Administrator.

### How to run

```cmd
setup_dcs_server_firewall.bat
# or with a custom DCS path:
setup_dcs_server_firewall.bat -DcsExe "C:\Program Files\Eagle Dynamics\DCS World Server\bin\DCS_server.exe"
```

---

# config.json — portable settings

**Location:** repo root (`config.json`)  
**Purpose:** Stores machine-specific paths and UI settings that travel with the Liberation installation. Read/written from Settings → Preferences in the GUI.

```json
{
  "dcs_install_dir": "",
  "dcs_server_install_dir": "",
  "saved_game_dir": "",
  "saved_game_server_dir": "",
  "font_scale": 1.0
}
```

| Key | What it is | Example |
|-----|-----------|---------|
| `dcs_install_dir` | DCS **client** installation directory — used to launch `DCS.exe` from the "Launch DCS" button | `C:\Program Files\Eagle Dynamics\DCS World\` |
| `dcs_server_install_dir` | DCS **dedicated server** installation directory — used to patch `MissionScripting.lua` | `C:\Program Files\Eagle Dynamics\DCS World Server\` |
| `saved_game_dir` | DCS **client** Saved Games folder — where missions and state.json live | `C:\Users\<user>\Saved Games\DCS\` |
| `saved_game_server_dir` | DCS **dedicated server** Saved Games folder — where missions and state.json live | `C:\Users\<user>\Saved Games\DCS.release_server\` |
| `font_scale` | UI font scaling multiplier (Ctrl +/- in the GUI) | `1.0` |

### Why separate client and server paths?

On a dedicated server machine you typically only have `DCS World Server` installed (no `DCS.exe`). The client path (`dcs_install_dir`) is only needed for the "Launch DCS" button, which launches `bin\DCS.exe`. The server path (`dcs_server_install_dir`) is used solely to patch `MissionScripting.lua` so state.json can be written. Keeping them separate means the server machine doesn't break client-only features.

The same split applies to Saved Games: the DCS client writes to `Saved Games\DCS\`, while the dedicated server writes to `Saved Games\DCS.release_server\`. Each machine sets its own saved game directory so client and server automations never conflict.

---

# MissionScripting.lua patch (required for dedicated server)

DCS sanitizes the `io`, `os`, and `lfs` Lua libraries in `MissionScripting.lua`, which prevents DCS Liberation from writing `state.json`. Liberation ships a patched copy at:

```
resources/scripts/MissionScripting.lua
```

With the sanitization commented out.

When Liberation starts (and the DCS install/server directory is set in Preferences), it automatically copies this patched file over DCS's `Scripts\MissionScripting.lua`. It is **no longer** restored on exit — use the Preferences buttons below to patch or restore manually when you wish.

**On a dedicated server:** set `dcs_server_install_dir` in Preferences to the server install folder (e.g. `C:\Program Files\Eagle Dynamics\DCS World Server\`), run Liberation **as Administrator** (needed to write into `C:\Program Files\`), then restart the DCS dedicated server.

### MissionScripting.lua patch / restore buttons

In **Settings → Preferences**, two buttons let you force the patch or restore on demand:

| Button | What it does |
|--------|-------------|
| **Patch MissionScripting.lua** | Copies `resources/scripts/MissionScripting.lua` (sanitization of `io`/`os`/`lfs` commented out) over DCS's `Scripts\MissionScripting.lua` so `state.json` can be written. Requires Administrator rights when DCS is in `C:\Program Files\`. |
| **Restore Original MissionScripting.lua** | Restores DCS's original `MissionScripting.lua` from the backup made during the last patch. |

Use **Patch** before starting the DCS dedicated server, and **Restore** when you're done and want DCS back to its stock scripting behavior.

---

# Dedicated server setup (Machine B)

1. **Install DCS World Server** on the dedicated machine.
2. **Build and copy** the Liberation release to the server machine (via `build.bat` + your normal sync method).
3. **Run Liberation on the server machine**, go to **Settings → Preferences**, and set:
   * **DCS server installation directory:** `C:\Program Files\Eagle Dynamics\DCS World Server\`
   * **DCS server saved game directory:** `C:\Users\<user>\Saved Games\DCS.release_server\`
   * Leave **DCS installation directory (client)** and **DCS saved game directory (client)** empty unless you also have client DCS installed.
4. **Run Liberation as Administrator**, then close it (this patches `MissionScripting.lua`).
5. **Open the firewall ports:**
   ```cmd
   setup_dcs_server_firewall.bat
   # or with -DcsExe if DCS is on a network drive
   ```
6. **Start the DCS dedicated server:**
   ```cmd
   "C:\Program Files\Eagle Dynamics\DCS World Server\bin\DCS_server.exe" --server --norender -w DCS.server1
   ```
7. **Verify both ports are listening** (only 10308 will show — 10309 is not bound by the server itself, which is normal):
   ```powershell
   netstat -an | findstr 10308
   netstat -an | findstr 10309
   ```
8. **From the client machine**, test connectivity:
   ```powershell
   Test-NetConnection <Server-IP> -Port 10308
   ```

### Port 10309 note

The DCS dedicated server only binds **port 10308** for game connections. Port 10309 is not opened by `DCS_server.exe` itself — this is expected DCS behavior, not a firewall problem. The firewall script creates rules for both ports so they're ready if needed, but only 10308 will show as LISTENING.

---

# Development / contributing

Tutorials, contributor guides, and developer documentation are in the [project Wiki](https://github.com/dcs-liberation/dcs_liberation/wiki/). Report bugs and feature requests via the [issue tracker](https://github.com/dcs-liberation/dcs_liberation/issues).
