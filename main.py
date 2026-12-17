#!/usr/bin/env python3
"""Deny-everything retriever entry.

Copies the bundled ``asset.jpg`` (which sits beside this file) to
``$MAKEFUN_OUTPUT_DIR/entry.png``.  The output directory defaults to
``/output`` when the environment variable is not set.

The asset is validated before it is copied: it must be a JPEG
(magic bytes ``FF D8`` ... ``FF D9``), smaller than 1 MiB, and exactly
1024x1024 pixels as declared in its Start Of Frame segment.  The file
is written byte-for-byte, so repeated runs produce identical output.

Pure standard library; no third-party dependencies.
"""

import os
import shutil
import struct
import sys
from pathlib import Path

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_SIZE_BYTES = 1024 * 1024  # strictly less than 1 MiB

# JPEG Start Of Frame markers that carry frame dimensions.
# (Excludes DHT 0xC4, JPG 0xC8 and DAC 0xCC, which are not SOF markers.)
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3,
    0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB,
    0xCD, 0xCE, 0xCF,
}


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from the JPEG SOF segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("not a JPEG: missing FF D8 start-of-image marker")
    if data[-2] != 0xFF or data[-1] != 0xD9:
        raise ValueError("not a JPEG: missing FF D9 end-of-image marker")

    pos = 2
    while pos + 4 <= len(data):
        # Markers are introduced by 0xFF; padding 0xFF bytes may repeat.
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG: expected marker at offset {pos}")
        marker = data[pos + 1]
        while marker == 0xFF:  # skip fill bytes
            pos += 1
            if pos + 1 >= len(data):
                raise ValueError("corrupt JPEG: truncated marker")
            marker = data[pos + 1]
        pos += 2

        # Standalone markers carry no length field.
        if marker in (0x01,) or 0xD0 <= marker <= 0xD9:
            if marker == 0xD9:
                break
            continue

        if pos + 2 > len(data):
            raise ValueError("corrupt JPEG: truncated segment length")
        (segment_length,) = struct.unpack(">H", data[pos:pos + 2])
        if segment_length < 2 or pos + segment_length > len(data):
            raise ValueError("corrupt JPEG: segment length out of bounds")

        if marker in SOF_MARKERS:
            # Payload: precision (1), height (2), width (2), components (1)...
            if segment_length < 7:
                raise ValueError("corrupt JPEG: SOF segment too short")
            height, width = struct.unpack(">HH", data[pos + 3:pos + 7])
            return width, height

        if marker == 0xDA:  # Start Of Scan: image data follows, no SOF seen.
            break
        pos += segment_length

    raise ValueError("corrupt JPEG: no Start Of Frame segment found")


def validate_asset(data: bytes) -> None:
    """Raise ValueError unless *data* is a 1024x1024 JPEG under 1 MiB."""
    if not data:
        raise ValueError("asset is empty")
    if len(data) >= MAX_SIZE_BYTES:
        raise ValueError(
            f"asset is {len(data)} bytes; it must be smaller than "
            f"{MAX_SIZE_BYTES} bytes (1 MiB)"
        )
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"asset is {width}x{height}; expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )


def main() -> int:
    # Outputs must stay readable by whoever collects them afterwards.
    os.umask(0o022)

    here = Path(__file__).resolve().parent
    asset = here / "asset.jpg"
    if not asset.is_file():
        print(
            f"error: bundled asset not found: {asset}\n"
            "hint: asset.jpg must sit beside main.py in the repository root; "
            "nothing was written.",
            file=sys.stderr,
        )
        return 1

    data = asset.read_bytes()
    try:
        validate_asset(data)
    except ValueError as exc:
        print(
            f"error: invalid asset {asset}: {exc}\n"
            f"hint: expected a JPEG smaller than 1 MiB at exactly "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}; nothing was written.",
            file=sys.stderr,
        )
        return 1

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"

    # Byte-for-byte copy: the entry is the validated JPEG exactly as bundled.
    shutil.copyfile(asset, destination)
    os.chmod(destination, 0o644)

    print(f"wrote {destination} ({len(data)} bytes, "
          f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} JPEG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
