#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Install either pinned launch-site scenery archive into a native runtime."""
import argparse
import hashlib
import re
import shutil
import zipfile
from pathlib import Path, PurePosixPath

ARCHIVES = {
    "724854e90b57f13e21b7495bde9914f54dc0b68b071fa3b2d5d2e662fe79c5f7": "cape",
    "b4f57a3d34b0e98aa87f2a895ad10c647e8c756dd95c5ae4d0f24a834cd75ccf": "boca",
}

def destination(root, name):
    path = root.joinpath(*name.parts)
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Destination escapes the runtime: {path}")
    return path

def enable_cape(path):
    original = path.read_bytes()
    entry = b"DIR Earth\\BaseSpaceX CONTEXT SpaceX"
    if entry.lower() in (line.strip().lower() for line in original.splitlines()):
        return
    section = re.search(rb"(?im)^\s*BEGIN_SURFBASE[^\S\r\n]*(\r?\n)", original)
    if section is None:
        raise ValueError(f"Missing BEGIN_SURFBASE in {path}")
    pos = section.end()
    path.write_bytes(original[:pos] + entry + section[1] + original[pos:])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "assets", "planets"):
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args()
    assets, planets = args.assets.resolve(), args.planets.resolve()
    with args.archive.open("rb") as source:
        site = ARCHIVES.get(hashlib.file_digest(source, "sha256").hexdigest())
    if site is None:
        raise SystemExit("Unrecognized launch-site archive hash")
    with zipfile.ZipFile(args.archive) as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            name = PurePosixPath(entry.filename.replace(chr(92), "/"))
            if name.is_absolute() or ".." in name.parts or name.parts[0] not in {"Config","Doc","Meshes","Textures"}:
                raise ValueError(f"Unexpected scenery member: {name}")
            path = destination(assets, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as src, path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if name.parts[:3] in (("Textures", "Earth", "Surf"), ("Textures", "Earth", "Elev_mod")):
                tile = destination(planets, name)
                if tile != path:
                    tile.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, tile)
    if site == "cape":
        enable_cape(destination(assets, PurePosixPath("Config/Earth.cfg")))
        legacy_earth = destination(assets, PurePosixPath("Config/SpaceX/Earth2016.cfg"))
        if legacy_earth.is_file():
            enable_cape(legacy_earth)

if __name__ == "__main__":
    main()
