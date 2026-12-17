#!/usr/bin/env python3
"""Copy the bundled entry image to the make.fun output directory."""
import os
import shutil
import struct
import sys
from pathlib import Path


def jpeg_dims(data):
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None


def main():
    os.umask(0o022)
    src = Path(__file__).resolve().parent / "asset.jpg"
    data = src.read_bytes()
    if data[:3] != b"\xff\xd8\xff" or data[-2:] != b"\xff\xd9" or len(data) >= 1024 * 1024:
        sys.exit("asset.jpg: not a JPEG under 1 MiB")
    if jpeg_dims(data) != (1024, 1024):
        sys.exit("asset.jpg: expected 1024x1024")
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / "entry.png"
    shutil.copyfile(src, dst)
    os.chmod(dst, 0o644)
    print(f"wrote {dst} ({len(data)} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
