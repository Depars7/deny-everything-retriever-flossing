# SPDX-License-Identifier: MIT
"""Emit the entry image for the Deny Everything golden retriever bounty.

Copies the bundled asset.jpg (1024x1024, caption "I was just flossing.")
byte-for-byte to entry.png in $MAKEFUN_OUTPUT_DIR (default /output).
Pure standard library, deterministic: the output is always exactly the
asset's bytes.
"""

import os
import sys

MAX_BYTES = 1024 * 1024  # 1 MiB
EXPECTED_SIZE = (1024, 1024)  # (width, height)


def jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    """Return (width, height) from the first JPEG SOF marker, or None."""
    i = 2  # skip SOI (FF D8), already validated by caller
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            return None
        marker = data[i + 1]
        # Standalone markers (SOI/EOI/RSTn/TEM) carry no length payload.
        if marker == 0x01 or 0xD0 <= marker <= 0xD9:
            i += 2
            continue
        seg_len = int.from_bytes(data[i + 2 : i + 4], "big")
        if seg_len < 2 or i + 2 + seg_len > len(data):
            return None
        # SOF0-SOF15, excluding DHT (C4), JPG (C8) and DAC (CC).
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if seg_len < 7:
                return None
            height = int.from_bytes(data[i + 5 : i + 7], "big")
            width = int.from_bytes(data[i + 7 : i + 9], "big")
            return width, height
        if marker == 0xDA:  # SOS: scan data starts, no SOF found
            return None
        i += 2 + seg_len
    return None


def main() -> int:
    os.umask(0o022)

    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "asset.jpg")
    with open(src, "rb") as f:
        data = f.read()

    if len(data) >= MAX_BYTES:
        print(f"asset.jpg is {len(data)} bytes, must be under 1 MiB", file=sys.stderr)
        return 1
    if data[:2] != b"\xff\xd8":
        print("asset.jpg is not a JPEG (missing FF D8 magic)", file=sys.stderr)
        return 1
    dims = jpeg_dimensions(data)
    if dims != EXPECTED_SIZE:
        print(
            f"asset.jpg dimensions are {dims}, expected {EXPECTED_SIZE} (WxH)",
            file=sys.stderr,
        )
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    with open(dst, "wb") as f:
        f.write(data)
    os.chmod(dst, 0o644)
    print(f"wrote {dst} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
