#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Install checkout-owned configs and scenarios with the pinned upstream artwork and audio."""
import argparse
import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile

from install_inspiration4 import install as install_inspiration4
from install_legacy_audio import install as install_legacy_audio


def copy_input(source, destination):
    if destination.is_symlink():
        raise ValueError(f"Refusing a symlink destination: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as temp:
        staged = Path(temp.name)
        try:
            shutil.copyfileobj(source, temp)
            temp.close()
            staged.chmod(destination.stat().st_mode & 0o777 if destination.exists() else 0o644)
            os.replace(staged, destination)
        finally:
            staged.unlink(missing_ok=True)


def install(archive_path, assets, checkout):
    expected = json.loads((checkout / "UPSTREAM.json").read_text())["archive_sha256"]
    with archive_path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != expected:
            raise ValueError("Archive SHA-256 does not match UPSTREAM.json")
        with zipfile.ZipFile(source) as archive:
            for entry in archive.infolist():
                name = PurePosixPath(entry.filename.replace("\\", "/"))
                if name.is_absolute() or ".." in name.parts:
                    raise ValueError(f"Unsafe archive member: {name}")
                if entry.is_dir() or name.parts[0] not in {"Meshes", "Textures", "Textures2", "Sound", "Doc"}:
                    continue
                with archive.open(entry) as stream:
                    copy_input(stream, assets / name)

    # Both trees are included in source exports as well as Git checkouts.
    for tree in ("Config", "Scenarios"):
        directory = checkout / tree
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        for path in sorted(directory.rglob("*")):
            if path.is_file():
                with path.open("rb") as stream:
                    copy_input(stream, assets / path.relative_to(checkout))

    # Original scenarios refer to the stock ISS mesh by its 2016 name.
    old_iss = assets / "Meshes/ProjectAlpha_ISS.msh"
    current_iss = assets / "Meshes/ISS/ProjectAlpha_ISS.msh"
    if not old_iss.exists() and current_iss.is_file():
        shutil.copy2(current_iss, old_iss)
    # The supplied EVA mesh uses an absent visor diffuse map.
    eva_textures = assets / "Textures/DM2/SpaceX_EVA"
    visor = eva_textures / "gold_plated.dds"
    if not visor.is_file():
        shutil.copy2(eva_textures / "white_tex.dds", visor)
    install_legacy_audio(assets)
    install_inspiration4(assets)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    install(args.archive, args.assets, Path(__file__).resolve().parents[1])
    print("Installed verified upstream assets and checkout configs/scenarios into", args.assets)
