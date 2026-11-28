#!/bin/bash
set -eu
here=$(cd -- "$(dirname -- "$0")" && pwd)
case ${1:-} in -h|--help) exec python3 -B "$here/install.py" --help ;; esac
. /etc/os-release
if [[ $ID != ubuntu || $VERSION_ID != 26.04 || $(uname -m) != x86_64 ]]; then
    echo 'This release requires Ubuntu 26.04 on x86-64.' >&2
    exit 1
fi
packages=(build-essential cmake ninja-build binutils patchelf python3 ca-certificates libqt6widgets6 qt6-qpa-plugins qt6-wayland libglu1-mesa libopengl0 libglx-mesa0 libgl1-mesa-dri libglfw3 libpulse0 pulseaudio-utils fonts-dejavu-core libxcb-cursor0)
missing=()
for package in "${packages[@]}"; do
    if [[ $(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true) != 'install ok installed' ]]; then
        missing+=("$package")
    fi
done
if (( ${#missing[@]} )); then
    elevate=()
    if (( EUID != 0 )); then elevate=(sudo); fi
    "${elevate[@]}" apt-get update
    "${elevate[@]}" apt-get install -y --no-install-recommends "${missing[@]}"
fi
if [[ ${1:-} == --dependencies-only ]]; then exit 0; fi
exec python3 -B "$here/install.py" "$@"
