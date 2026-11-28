#!/usr/bin/env python3
"""Supply missing legacy OrbiterSound filenames from the installed XRSound assets."""
import argparse
import io
import os
import wave
from pathlib import Path
from tempfile import NamedTemporaryFile

def install_missing(destination, content):
    # Keep original sounds and allow concurrent add-on installations.
    if destination.is_file():
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as temp:
        tmp = Path(temp.name)
        try:
            temp.write(content)
            temp.flush()
            os.chmod(tmp, 0o644)
            try:
                os.link(tmp, destination)
            except FileExistsError:
                pass
        finally:
            tmp.unlink(missing_ok=True)

def install(assets):
    stock = assets / "XRSound/Default"
    dest = assets / "Sound/Vessel"
    for src, name in [("Docking.wav", "docking.wav"), ("Undocking.wav", "undocking.wav"),
                      ("Undocking Confirmed.wav", "undocking_radio.wav")]:
        if (stock / src).is_file() and not (dest / name).exists():
            install_missing(dest / name, (stock / src).read_bytes())
    output = dest / "countdown1.wav"
    digits = [stock / f"{n}.wav" for n in range(10, 0, -1)]
    if output.exists() or not all(p.is_file() for p in digits):
        return
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        for i, path in enumerate(digits):
            with wave.open(str(path), "rb") as src:
                fmt = src.getparams()[:3]
                if i == 0:
                    channels, width, rate = fmt
                    out.setnchannels(channels)
                    out.setsampwidth(width)
                    out.setframerate(rate)
                if fmt != (channels, width, rate) or src.getcomptype() != "NONE" or src.getnframes() > rate:
                    raise ValueError(f"Incompatible XRSound countdown sample: {path}")
                silence = (b"\x80" if width == 1 else b"\x00" * width) * channels
                out.writeframesraw(src.readframes(src.getnframes()) + silence * (rate - src.getnframes()))
    install_missing(output, data.getvalue())

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    install(parser.parse_args().assets)
