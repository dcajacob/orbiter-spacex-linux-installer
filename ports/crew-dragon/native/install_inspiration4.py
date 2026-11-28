"""Stage the original Inspiration4 entry against its Orbiter 2016 Earth frame."""
import os
import re
from pathlib import Path
from tempfile import mkstemp

SYSTEM = rb"SpaceX\Sol2016"
SCENARIO = Path("Scenarios/Crew Dragon 2022/Inspiration4/Reentry 18 Sept 2021.scn")


def _setting(data, key, value):
    pattern = rb"(?im)^([ \t]*" + key + rb"[ \t]*=[ \t]*)[^;\s]+"
    changed, count = re.subn(pattern, lambda match: match[1] + value, data)
    if count != 1:
        raise ValueError(f"Expected one {key.decode()} setting, found {count}")
    return changed


def _write(path, data):
    if path.is_file() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = mkstemp(dir=path.parent)
    staged = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        staged.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


def install(assets):
    config = assets / "Config"
    if not all((config / name).is_file() for name in ("Earth.cfg", "Sol.cfg")):
        print("After installing the base planet configs, rerun the asset installer to enable the 2016 Earth frame.")
        return
    earth = (config / "Earth.cfg").read_bytes()
    # These three constants come from Config/Earth.cfg in the Orbiter 2016 distribution.
    for key, value in ((b"SidRotOffset", b"4.88948754"), (b"SidRotPeriod", b"86164.10132"),
                       (b"Obliquity", b"0.4090928023")):
        earth = _setting(earth, key, value)
    system = _setting((config / "Sol.cfg").read_bytes(), b"Name", SYSTEM)
    earth_slot = re.compile(rb"(?im)^([ \t]*Planet\d+[ \t]*=[ \t]*)Earth(?=[ \t;\r\n]|$)")
    system, count = earth_slot.subn(lambda match: match[1] + rb"SpaceX\Earth2016", system)
    if count != 1:
        raise ValueError("Could not identify Earth in the installed Sol configuration")
    if not re.search(rb"(?im)^[ \t]*MarkerPath[ \t]*=", system):
        system += b"\r\nMarkerPath = Config\\Sol\\Marker\r\n"
    _write(config / "SpaceX/Earth2016.cfg", earth)
    _write(config / "SpaceX/Sol2016.cfg", system)

    # Preserve all supplied vessel, MFD, camera and epoch data byte for byte.
    path = assets / SCENARIO
    data = path.read_bytes()
    pattern = rb"(?im)^([ \t]*System[ \t]+)(?:Sol|SpaceX[\\/]Sol2016)(?=[ \t\r\n]|$)"
    updated, count = re.subn(pattern, lambda match: match[1] + SYSTEM, data)
    if count != 1:
        raise ValueError(f"Unexpected solar system in {path}")
    _write(path, updated)
