# SpaceX add-ons for native Linux Orbiter

This source installer adds Falcon 9, Falcon Heavy, Starship and Crew Dragon to a copy of a working Ubuntu 26.04 x86-64 OpenGL Orbiter profile. It downloads the four original add-on ZIPs and the LC39A and Boca Chica scenery ZIPs from Orbiter-Forum, checks their SHA-256 hashes, applies the native port edits and builds the modules locally. The download URLs and fingerprints are in [data/archives.json](data/archives.json).

## Install

Start with a working native Orbiter Qt launcher profile, its matching Orbiter source tree and configured Ninja engine build. The base provides the stock spacecraft and planetary data, SPICE ephemerides, textures, native OpenGL client and XRSound resources. Use [HOST.md](HOST.md) to prepare a compatible build from public source when your installation does not already include the SpaceX host support.

On Ubuntu 26.04 install the add-on build tools:

```sh
sudo apt install build-essential cmake ninja-build python3 binutils patchelf patch git
```

Download and extract the installer release, or check out its release tag. From its top-level directory, run the following, substituting your actual paths. Choose a new output directory with space for a copy of the base profile and an SSD work directory.

```sh
export TMPDIR="$HOME/.cache/orbiter-build/tmp"
mkdir -p "$TMPDIR"
python3 install.py \
  --base /path/to/native-opengl-profile --output "$HOME/Games/Orbiter-SpaceX" \
  --orbiter-source /path/to/orbiter-source --engine-build /path/to/engine-build \
  --cache "$HOME/.cache/orbiter-author-archives" --work "$TMPDIR"
"$HOME/Games/Orbiter-SpaceX/launch-orbiter"
```

For a locally built host, add `--renderer-module /path/to/engine-build/NativeModules/Graphics/OGLClient.so` to the installer command. The profile copy gets its own writable saves directory and a 5% XRSound master volume. If the download site requires access through your browser, save the six exact archives in the cache as `falcon9.zip`, `falcon-heavy.zip`, `starship.zip`, `crew-dragon.zip`, `cape.zip` and `boca.zip`. The installer verifies cached downloads too. It stops before publishing the output directory on a hash mismatch or failed build.

## Fly

Open **SpaceX Verified Flights** for the 20 saved checkpoints, **SpaceX Showcase** for the four exterior views, or any of the 81 original scenarios. Click **Launch** and press **Space** if paused. In the original Inspiration4 reentry, press **L** once to arm the parachutes.

The 2026.11.27 qualification uses Ubuntu 26.04 x86-64, Xwayland, a Qt 6.10 launcher and Intel Mesa OpenGL 4.6. The software flight suite covers 32 replays. The separate hardware checks cover launcher startup, resume, quicksave and exit for all 105 entries. See the release assets for individual launcher results. To repeat the sweep, use a dedicated X11 or Xwayland desktop, a private 5% PulseAudio sink, and the command below. This script drives the pointer and keyboard on that display.

```sh
SPACEX_REQUIRE_DRI=1 python3 verify_launcher.py --runtime "$HOME/Games/Orbiter-SpaceX" --output "$TMPDIR/launcher-check"
```

## Credits and scope

Original spacecraft add-ons are by BrianJ and the contributors credited in each author's archive. The downloaded packages keep their original terms, including the restrictions on Falcon Heavy contributors' code. Respect the terms supplied with each original when using or sharing a locally built profile. This public release distributes installer code, port edits and simulator checkpoints. Users obtain the spacecraft and scenery packages directly from their sources. Original meshes, textures, sounds, Windows DLLs, and complete upstream spacecraft source files are excluded. The installer is an add-on for native Linux Orbiter; Windows and macOS have separate qualification requirements.

