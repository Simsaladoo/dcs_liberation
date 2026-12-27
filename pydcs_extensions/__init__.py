from .a4ec import *
from .f104 import *
from .f22a import *
from .f4 import *
from .frenchpack import *
from .hercules import *
from .highdigitsams import *
from .jas39 import *
from .ov10a import *
from .su57 import *
from .uh60l import *
from .fa18efg import *


def load_mods() -> None:
    """Loads all mods.

    Note that this function doesn't *do* anything. Its purpose is to prevent editors
    from removing `import pydcs_extensions` when it is "unused", because mod imports
    have side effects (unit types are registered with pydcs).
    """


# ---------------------------------------------------------------------------
# Payload scan fix for third-party aircraft payload files
# ---------------------------------------------------------------------------
# Some third-party DCS aircraft (e.g. the F-100D) write their UnitPayloads .lua
# files with a bare-key `unitType = "..."` instead of `["unitType"] = "..."`.
# pydcs's scanner only recognised the bracketed form, so those aircraft crashed
# Liberation with a KeyError when generating a mission. Some payload files also
# use Lua constructs (e.g. `function ...`) that pydcs's limited lua parser
# cannot handle. Patch pydcs at import time so the fix is tracked in this repo
# and ships in every release build.
import logging
import re

import dcs.lua as lua
from dcs.payloads import PayloadDirectories
from dcs.unittype import FlyingType


def _payload_scan_dir(cls):
    if FlyingType._payload_cache:
        return
    FlyingType._payload_cache = {}
    for payload_dir in PayloadDirectories.payload_dirs():
        if not payload_dir.exists():
            continue
        for payload_path in payload_dir.glob("*.lua"):
            if payload_path not in FlyingType._payload_cache:
                with payload_path.open("r", encoding="utf-8") as payload_file:
                    for line in payload_file:
                        g = re.search(r'["\']?unitType["\']?\s*=\s*"([^"]*)', line)
                        if g:
                            FlyingType._payload_cache[payload_path] = g.group(1)
                            break


def _load_payloads(cls):
    # avoid cyclic dependency
    if FlyingType._UnitPayloadGlobals is None:
        from dcs import task

        FlyingType._UnitPayloadGlobals = {
            v.internal_name: v.id for k, v in task.MainTask.map.items()
        }

    _payload_scan_dir(FlyingType)
    if cls.payloads is not None:
        return cls.payloads
    cls.payloads = {}

    for payload_dir in PayloadDirectories.payload_dirs():
        if not payload_dir.exists():
            continue
        for payload_path in payload_dir.glob("*.lua"):
            try:
                cached_unit_type = FlyingType._payload_cache[payload_path]
            except KeyError:
                continue
            if cached_unit_type == cls.id and payload_path.exists():
                try:
                    payload_main = lua.loads(
                        payload_path.read_text(),
                        _globals=FlyingType._UnitPayloadGlobals,
                    )
                except SyntaxError:
                    logging.getLogger("pydcs").warning(
                        "Skipping unparseable payload file %s", payload_path
                    )
                    continue
                pays = payload_main["unitPayloads"]
                if pays["unitType"] == cls.id:
                    for load in pays["payloads"].values():
                        name = load["name"]
                        # Payload directories are iterated in decreasing order of
                        # preference, so if we already have a payload matching the
                        # name, ignore it.
                        if name not in cls.payloads:
                            cls.payloads[load["name"]] = load

    return cls.payloads


FlyingType.scan_payload_dir = classmethod(_payload_scan_dir)
FlyingType.load_payloads = classmethod(_load_payloads)
