# SpaceX add-ons for native Linux Orbiter

Fly Falcon 9, Falcon Heavy, Crew Dragon and Starship in native OpenGL Orbiter on **Ubuntu 26.04 x86-64**. The installer supplies the compiled simulator, normal Qt launcher, OpenGL client, XRSound bridge and matching SDK headers. It obtains the original spacecraft, launch sites and stock Orbiter data over HTTPS and builds the four spacecraft ports automatically.

## Install and fly

1. Download the installer archive from [Releases](https://github.com/dcajacob/orbiter-spacex-linux-installer/releases/latest) and extract it.
2. Open a terminal in the extracted folder. Run these commands as your regular desktop user.

```sh
./install-ubuntu.sh
"$HOME/Games/Orbiter-SpaceX/launch-orbiter"
```

The first command asks for your Ubuntu password if system packages are missing. Allow **20 GB free** for the downloads, installation and temporary files. The default installation goes in `~/Games/Orbiter-SpaceX` and starts with XRSound at 5%.

The installer adds all **137 launcher entries**. Choose a scenario and click **Launch**. Open **Saved scenarios → SpaceX Flight Replays** for the 32 final replay saves, grouped by vehicle. The Crew Dragon folder includes the Inspiration4 splashdown at the 0.05-second Windows reference step. **SpaceX Verified Flights** contains 20 saved checkpoints and **SpaceX Showcase** contains four exterior views. The four vehicle folders contain the 81 original scenarios. Press **Space** to resume a paused simulation. In the original Inspiration4 reentry, press **L** once to arm the parachutes.

## Installation options

Use `./install-ubuntu.sh --help` for paths and compiler parallelism. For example, `./install-ubuntu.sh --output "$HOME/Games/SpaceX-test" --jobs 4` creates a second profile. Choose a new output directory. The installer verifies SHA-256 fingerprints on both new and cached inputs and only puts the profile at the chosen destination after the install succeeds.

Downloads are kept in `~/.cache/orbiter-spacex/downloads` for retries. Temporary compiler and extraction files use `~/.cache/orbiter-spacex/work`. Use `--cache` and `--work` to choose another disk. If you download the original ZIPs by hand, use the names listed in [the stock data manifest](fresh.py) and [the authors' archive manifest](data/archives.json), with a `.zip` extension.

Developers who already maintain a native profile and want to use their own Orbiter build can use [the existing-host instructions](HOST.md).

## Qualification

The release assets include individual launcher results for the 105 scenarios and checkpoints and the 32 installed replay saves on Ubuntu 26.04 with hardware OpenGL. A launcher check selects the scenario, launches the simulator, resumes it, makes a quicksave, checks that simulation time advanced and closes the flight. The separate flight qualification covers 32 replays. The launcher check drives the mouse and keyboard and should run on a dedicated X11 or Xwayland display with a private low-volume sink.

```sh
SPACEX_REQUIRE_DRI=1 python3 verify_launcher.py --runtime "$HOME/Games/Orbiter-SpaceX" --output "$HOME/launcher-check"
```

## Credits

The four original spacecraft add-ons are by BrianJ and the contributors credited in each archive. Their spacecraft, LC39A and Boca Chica scenery and original sounds come from the authors' Orbiter-Forum downloads. Planet and other stock data come from the pinned Orbiter releases. Each download retains its original terms. See the [native host notices](bootstrap/NOTICE.md) for Orbiter, XRSound and the bundled runtime components.

