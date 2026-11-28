# Preparing the native Orbiter host

For a fresh Ubuntu desktop, run `./install-ubuntu.sh` as described in the README. The instructions below are for developers supplying an existing host.

The add-ons use the native vessel ABI, SpaceX module admission table, Crew Dragon MFD plugin, the 2016 airfoil timing option and the native XRSound vessel-client bridge. A Windows Orbiter installation cannot serve as the base profile.

**Existing qualified host.** Pass its native launcher profile, matching source and Ninja engine build to `install.py`. The installer recognizes the qualified Linux host components both before and after ELF relocation. The base includes its own stock resources, celestial data, planetary archives and Lua/stock modules. For Inspiration4 its planetary kernel must cover September 2021.

**Building your own host.** Use a separate checkout of the public [native Orbiter source revision](https://github.com/dcajacob/orbiter-cross-platform/tree/0702cca393b81b2dcc4722b6de3e905eeae91256). Apply the bundled source patch before configuring your native engine and OpenGL client. It includes the scene/rendering changes, original Orbiter 2016 aerodynamic timing and corresponding source adjustments from the qualified build.

```sh
work="$HOME/.cache/orbiter-build"
mkdir -p "$work"
installer=$(pwd)
git clone https://github.com/dcajacob/orbiter-cross-platform.git "$work/orbiter"
git -C "$work/orbiter" checkout --detach 0702cca393b81b2dcc4722b6de3e905eeae91256
git -C "$work/orbiter" apply "$installer/host/qualifying-orbiter.patch"
```

Here `work` is an existing SSD scratch directory. Build your normal native Linux OpenGL profile from that checkout, including the production engine, cockpit support, celestial modules, native stock vessels, Qt launcher, Lua and XRSound. Use that engine's generated `native-sdk/OrbiterNativeBuild.h` in the profile. Native builds generate their own ABI identity. Use the same engine build directory for the base modules, the renderer and all four add-ons.

The engine CMake project is `Src/Orbiter/Production`. The renderer project is `OVP/OGLClient/Native`. Set its `ORBITER_ENGINE_BUILD` to the engine build directory and `ORBITER_RENDERER_DEPENDENCIES` to the cache of archives pinned in Orbiter's `OVP/OGLClient/dependencies.lock.json`. Build the engine targets `orbiter-production`, `orbiter_production_vessels`, and `native_xrsound` and renderer target `orbiter_ogl_native` as part of the base build. First confirm the original base profile opens a stock scenario in its normal launcher.

Run `python3 install.py --base "$profile" --orbiter-source "$work/orbiter" --engine-build "$engine_build" --renderer-module "$engine_build/NativeModules/Graphics/OGLClient.so" --output "$HOME/Games/Orbiter-SpaceX"`, with `profile` and `engine_build` pointing at your local profile and build. This route validates the prepared sources, relinks the frontend and sound bridge against your build, and stages them together with the engine libraries, matching OpenGL module and mesh shaders. Intermediate compiler outputs stay under your work directory. No private fork or login is used by the installer.

The Ubuntu qualification receipts apply to the recorded release build. A locally rebuilt engine can have a different ABI identity and binary hashes. Host changes are derived from the public Orbiter and XRSound sources. Their licenses are in this repository's host directory.

